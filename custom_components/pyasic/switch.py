# custom_components/pyasic_whatsminer/switch.py
import asyncio
import logging
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .pyasic.miners import BaseMiner

from . import MinerCoordinator
from .const import DOMAIN, SWITCH_KEY_MINING

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    coordinator: MinerCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    miner: BaseMiner = coordinator.miner
    device_info = {"identifiers": {(DOMAIN, entry.entry_id)}}

    async_add_entities([MinerMiningSwitch(coordinator, miner, entry.entry_id, device_info)])


class MinerMiningSwitch(CoordinatorEntity, SwitchEntity):
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:power"
    _attr_has_entity_name = True

    def __init__(self, coordinator: MinerCoordinator, miner: BaseMiner, entry_id: str, device_info: dict[str, Any]):
        super().__init__(coordinator)
        self.miner = miner
        self._attr_unique_id = f"{entry_id}_{SWITCH_KEY_MINING}"
        self._attr_translation_key = SWITCH_KEY_MINING
        self._attr_name = "Mining"
        self._attr_device_info = device_info

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        return data.is_mining if data else None

    # В MinerMiningSwitch
    async def async_turn_on(self, **kwargs: Any) -> None:
        try:
            await self.miner.resume_mining()
            # Ждём, чтобы miner API применил состояние
            await asyncio.sleep(1.5)
            await self.coordinator.async_request_refresh()
        except Exception as e:
            _LOGGER.error("Failed to resume mining on %s: %s", self.miner.ip, e)
            raise

    async def async_turn_off(self, **kwargs: Any) -> None:
        try:
            success = await self.miner.stop_mining()
            await asyncio.sleep(1.5)
            await self.coordinator.async_request_refresh()

            # Fallback, если после refresh всё ещё mining == True
            data = self.coordinator.data
            if data and data.is_mining:
                _LOGGER.warning("Stop mining failed, triggering reboot-stop fallback")
                await self.miner.reboot()
                await asyncio.sleep(6)
                await self.coordinator.async_request_refresh()
        except Exception as e:
            _LOGGER.error("Failed to stop mining on %s: %s", self.miner.ip, e)
            raise