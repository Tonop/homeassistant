# custom_components/pyasic_whatsminer/config_flow.py
"""Config flow for pyasic_whatsminer with DEBUG logging."""
from __future__ import annotations

import asyncio
import logging
import socket
import sys
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_HOST,
    CONF_PASSWORD,
    DEFAULT_WHATSMINER_RPC_PASSWORD,
    DOMAIN,
)

# 🔍 Включаем DEBUG для pyasic и этого компонента
_LOGGER = logging.getLogger(__name__)
_LOGGER.setLevel(logging.DEBUG)

# Также включим лог pyasic (если не переопределено)
logging.getLogger("pyasic").setLevel(logging.DEBUG)


class PyasicWhatsminerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
            self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            password = user_input.get(CONF_PASSWORD, DEFAULT_WHATSMINER_RPC_PASSWORD).strip()

            _LOGGER.debug("Starting miner connection test")
            _LOGGER.debug("  → Host: %s", host)
            _LOGGER.debug("  → Password: %s", "*" * len(password) if password else "(empty)")
            _LOGGER.debug("  → Python version: %s", sys.version)
            _LOGGER.debug("  → asyncio event loop: %s", asyncio.get_running_loop())

            try:
                # 🔹 Шаг 1: проверим сетевую доступность
                _LOGGER.debug("→ Step 1: Checking network reachability...")
                is_reachable = await self.hass.async_add_executor_job(_ping_host, host)
                _LOGGER.debug("  → Host %s is %s", host, "reachable" if is_reachable else "UNREACHABLE")
                if not is_reachable:
                    errors["base"] = "host_unreachable"
                    return self.async_show_form(
                        step_id="user",
                        data_schema=self._get_schema(user_input),
                        errors=errors,
                    )

                # 🔹 Шаг 2: пробуем получить майнер
                _LOGGER.debug("→ Step 2: Calling pyasic.get_miner(%s)...", host)
                miner = await self.hass.async_add_executor_job(
                    _get_miner_sync, host, password
                )

                if miner is None:
                    _LOGGER.error("❌ pyasic.get_miner() returned None")
                    errors["base"] = "cannot_connect"
                else:
                    _LOGGER.info("✅ Miner found: %s @ %s", miner.model or "Unknown", miner.ip)
                    return self.async_create_entry(
                        title=f"WhatsMiner @ {host}",
                        data={
                            CONF_HOST: host,
                            CONF_PASSWORD: password,
                        },
                    )

            except Exception as e:
                _LOGGER.exception("💥 Exception during miner connection:")
                errors["base"] = "unknown_error"

        return self.async_show_form(
            step_id="user",
            data_schema=self._get_schema(user_input),
            errors=errors,
        )

    def _get_schema(self, user_input):
        return vol.Schema(
            {
                vol.Required(CONF_HOST, default=user_input.get(CONF_HOST) if user_input else ""): str,
                vol.Optional(
                    CONF_PASSWORD,
                    default=user_input.get(CONF_PASSWORD, DEFAULT_WHATSMINER_RPC_PASSWORD) if user_input else DEFAULT_WHATSMINER_RPC_PASSWORD
                ): str,
            }
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlowHandler(config_entry)


# ==============================
# 🔧 BLOCKING HELPERS (run in executor)
# ==============================

def _ping_host(host: str, timeout: float = 2.0) -> bool:
    """Test if host is reachable via ICMP or TCP port 9527."""
    _LOGGER.debug("  → Pinging %s (ICMP + TCP 9527)", host)

    # ICMP (may fail in containers)
    try:
        _LOGGER.debug("    → Trying ICMP ping...")
        import subprocess
        result = subprocess.run(["ping", "-c", "1", "-W", "1", host], capture_output=True, text=True)
        if result.returncode == 0:
            _LOGGER.debug("    → ✅ ICMP ping succeeded")
            return True
    except Exception as e:
        _LOGGER.debug("    → ❌ ICMP ping failed: %s", e)

    # TCP fallback to port 9527 (WhatsMiner RPC)
    try:
        _LOGGER.debug("    → Trying TCP connect to %s:9527...", host)
        with socket.create_connection((host, 9527), timeout=timeout) as sock:
            _LOGGER.debug("    → ✅ TCP connect to 9527 succeeded")
            return True
    except Exception as e:
        _LOGGER.debug("    → ❌ TCP connect failed: %s", e)

    return False


def _get_miner_sync(host: str, password: str):
    """Blocking: initialize miner with full debug."""
    _LOGGER.debug("  → Entering _get_miner_sync(%s, password=***)", host)

    try:
        # 🔹 Импортируем pyasic
        _LOGGER.debug("    → Importing pyasic...")
        from .pyasic import get_miner, settings
        _LOGGER.debug("    → pyasic imported successfully. Version: %s", getattr(pyasic, "__version__", "unknown"))

        # 🔹 Устанавливаем пароль
        _LOGGER.debug("    → Setting default_whatsminer_rpc_password = %s", "*" * len(password))
        settings.update("default_whatsminer_rpc_password", password)

        # 🔹 Создаём event loop
        _LOGGER.debug("    → Creating new event loop...")
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            # 🔹 Вызываем get_miner
            _LOGGER.debug("    → Calling pyasic.get_miner(%s)...", host)
            miner = loop.run_until_complete(get_miner(host))

            if miner is None:
                _LOGGER.error("      ❌ pyasic.get_miner() returned None")
                return None

            _LOGGER.info("      ✅ Miner object created: %s", type(miner).__name__)
            _LOGGER.debug("      → Miner details: ip=%s, model=%s, make=%s", miner.ip, miner.model, miner.make)

            # 🔹 Пробуем получить данные (ping)
            _LOGGER.debug("      → Attempting miner.get_data()...")
            data = loop.run_until_complete(miner.get_data())
            _LOGGER.info("      ✅ get_data() succeeded. Hashrate: %s H/s", data.hashrate if data else "N/A")

            return miner

        finally:
            _LOGGER.debug("    → Closing event loop...")
            loop.close()

    except Exception as e:
        _LOGGER.exception("💥 Exception in _get_miner_sync:")
        raise


class OptionsFlowHandler(config_entries.OptionsFlow):
    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None) -> FlowResult:
        return self.async_create_entry(title="", data={})