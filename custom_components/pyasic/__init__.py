# custom_components/pyasic_whatsminer/__init__.py
"""pyasic WhatsMiner integration."""
import asyncio
import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_HOST,
    CONF_PASSWORD,
    DEFAULT_PING_RETRIES,
    DEFAULT_PING_TIMEOUT,
    DEFAULT_RPC_TIMEOUT,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["sensor", "switch", "select", "number"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    host = entry.data[CONF_HOST]
    password = entry.data[CONF_PASSWORD]

    # ✅ Load miner in executor — no blocking in event loop
    try:
        miner = await hass.async_add_executor_job(_get_miner_sync, host, password)
        if miner is None:
            raise ConfigEntryNotReady(f"Miner not found at {host}")
    except Exception as e:
        _LOGGER.error("Failed to initialize miner at %s: %s", host, e)
        raise ConfigEntryNotReady from e

    # ✅ Apply runtime settings from options
    options = entry.options
    rpc_timeout = options.get("rpc_timeout", DEFAULT_RPC_TIMEOUT)
    ping_timeout = options.get("ping_timeout", DEFAULT_PING_TIMEOUT)
    ping_retries = options.get("ping_retries", DEFAULT_PING_RETRIES)

    await hass.async_add_executor_job(
        _apply_settings_sync, rpc_timeout, ping_timeout, ping_retries
    )

    scan_interval = options.get("scan_interval", 20)
    coordinator = MinerCoordinator(
        hass,
        miner,
        timedelta(seconds=scan_interval),
    )
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "coordinator": coordinator,
        "miner": miner,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


def _get_miner_sync(host: str, password: str):
    """Blocking: get miner and verify."""
    import pyasic
    pyasic.settings.update("default_whatsminer_rpc_password", password)

    loop = asyncio.new_event_loop()
    try:
        miner = loop.run_until_complete(pyasic.get_miner(host))
        return miner
    finally:
        loop.close()


def _apply_settings_sync(rpc_timeout: int, ping_timeout: int, ping_retries: int):
    """Blocking: apply pyasic settings."""
    import pyasic
    pyasic.settings.update("api_function_timeout", rpc_timeout)
    pyasic.settings.update("network_ping_timeout", ping_timeout)
    pyasic.settings.update("network_ping_retries", ping_retries)


class MinerCoordinator(DataUpdateCoordinator):
    def __init__(
            self, hass: HomeAssistant, miner: Any, update_interval: timedelta
    ):
        self.miner = miner
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{miner.ip}",
            update_interval=update_interval,
        )

    async def _async_update_data(self):
        try:
            data = await self.miner.get_data()
            # ✅ Augment with missing fields (voltage, current, frequency)
            data.voltage = await self._safe_get_voltage()
            data.current = await self._safe_get_current()
            data.frequency = await self._safe_get_frequency()
            return data
        except Exception as e:
            raise UpdateFailed(f"Update failed: {e}") from e

    async def _safe_get_voltage(self):
        try:
            resp = await self.miner.api.voltage()
            return float(resp.get("vol")) if resp and "vol" in resp else None
        except Exception:
            return None

    async def _safe_get_current(self):
        try:
            resp = await self.miner.api.current()
            return float(resp.get("i")) if resp and "i" in resp else None
        except Exception:
            return None

    async def _safe_get_frequency(self):
        try:
            resp = await self.miner.api.frequency()
            freqs = [f for f in resp.values() if isinstance(f, (int, float))]
            return round(sum(freqs) / len(freqs), 1) if freqs else None
        except Exception:
            return None