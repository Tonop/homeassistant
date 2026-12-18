# custom_components/pyasic_whatsminer/number.py
import asyncio
import logging
from typing import Any

from homeassistant.components.number import NumberDeviceClass, NumberEntity
from homeassistant.const import UnitOfPower
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .pyasic.miners import BaseMiner
from .pyasic.config import MinerConfig

from . import MinerCoordinator
from .const import DOMAIN, NUMBER_KEY_POWER_LIMIT

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator: MinerCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    miner: BaseMiner = coordinator.miner
    device_info = {"identifiers": {(DOMAIN, entry.entry_id)}}
    async_add_entities([MinerPowerLimitNumber(coordinator, miner, entry.entry_id, device_info)])


class MinerPowerLimitNumber(CoordinatorEntity, NumberEntity):
    _attr_device_class = NumberDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_native_min_value = 0
    _attr_native_max_value = 10000
    _attr_native_step = 10
    _attr_icon = "mdi:flash-outline"
    _attr_has_entity_name = True

    def __init__(self, coordinator: MinerCoordinator, miner: BaseMiner, entry_id: str, device_info: dict[str, Any]):
        super().__init__(coordinator)
        self.miner = miner
        self._attr_unique_id = f"{entry_id}_{NUMBER_KEY_POWER_LIMIT}"
        self._attr_translation_key = NUMBER_KEY_POWER_LIMIT
        self._attr_name = "Power Limit"
        self._attr_device_info = device_info

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return float(data.wattage_limit) if data and data.wattage_limit else None

    # В MinerPowerLimitNumber.async_set_native_value
    async def async_set_native_value(self, value: float) -> None:
        try:
            cfg = await self.miner.get_config()
            if hasattr(cfg.mining_mode, "power"):
                cfg.mining_mode.power = int(value)
                await self.miner.send_config(cfg)
                await asyncio.sleep(0.8)
                await self.coordinator.async_request_refresh()
            else:
                raise ValueError("Power limit not modifiable in current mining mode")
        except Exception as e:
            _LOGGER.error("Failed to set power limit to %d W: %s", int(value), e)
            raise