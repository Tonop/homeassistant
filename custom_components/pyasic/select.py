# custom_components/pyasic_whatsminer/select.py
import asyncio
import logging
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .pyasic.miners import BaseMiner
from .pyasic.config import MinerConfig

from . import MinerCoordinator
from .const import DOMAIN, MINING_MODES, SELECT_KEY_MINING_MODE

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator: MinerCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    miner: BaseMiner = coordinator.miner
    device_info = {"identifiers": {(DOMAIN, entry.entry_id)}}
    async_add_entities([MinerMiningModeSelect(coordinator, miner, entry.entry_id, device_info)])


class MinerMiningModeSelect(CoordinatorEntity, SelectEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:tune"

    def __init__(self, coordinator: MinerCoordinator, miner: BaseMiner, entry_id: str, device_info: dict[str, Any]):
        super().__init__(coordinator)
        self.miner = miner
        self._attr_unique_id = f"{entry_id}_{SELECT_KEY_MINING_MODE}"
        self._attr_translation_key = SELECT_KEY_MINING_MODE
        self._attr_name = "Mining Mode"
        self._attr_options = list(MINING_MODES)
        self._attr_device_info = device_info

    @property
    def current_option(self) -> str | None:
        data = self.coordinator.data
        if not data or not data.config:
            return None
        mode = getattr(data.config.mining_mode, "mode", "power_tuning")
        return mode if mode in self._attr_options else "power_tuning"

    # В MinerMiningModeSelect.async_select_option
    async def async_select_option(self, option: str) -> None:
        mode_map = {
            "normal": "power_tuning",
            "low": "low_power",
            "high": "high_performance",
        }
        internal_mode = mode_map.get(option, option)

        try:
            cfg = await self.miner.get_config()
            if hasattr(cfg.mining_mode, "mode"):
                cfg.mining_mode.mode = internal_mode
                # Устанавливаем power, если требуется (например, не 0)
                if internal_mode == "power_tuning" and not hasattr(cfg.mining_mode, "power"):
                    cfg.mining_mode.power = 3500  # default fallback
                await self.miner.send_config(cfg)
                await asyncio.sleep(1)
                await self.coordinator.async_request_refresh()
            else:
                raise ValueError(f"Mode {internal_mode} not supported by current config")
        except Exception as e:
            _LOGGER.error("Failed to set mining mode to %s: %s", option, e)
            raise