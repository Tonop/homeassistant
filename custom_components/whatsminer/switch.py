# custom_components/whatsminer/switch.py
from __future__ import annotations

import logging
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
        hass: HomeAssistant,
        entry: ConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    api = hass.data[DOMAIN][entry.entry_id]["api"]
    async_add_entities([WhatsminerPowerSwitch(api, entry)])


class WhatsminerPowerSwitch(RestoreEntity, SwitchEntity):
    _attr_has_entity_name = True
    _attr_name = "Power Control"
    _attr_icon = "mdi:power"
    _attr_device_class = "switch"  # или "outlet"

    def __init__(
            self,
            api,
            entry: ConfigEntry,
    ) -> None:
        self.api = api
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_power_control"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Whatsminer ({entry.data['host']})",
            manufacturer="MicroBT",
        )
        self._last_command_state = False  # по умолчанию — выключен

    async def async_added_to_hass(self) -> None:
        """Восстанавливаем последнее отправленное состояние."""
        await super().async_added_to_hass()
        if (state := await self.async_get_last_state()) and state.state in ("on", "off"):
            self._last_command_state = state.state == "on"

    @property
    def is_on(self) -> bool | None:
        """Возвращаем НАШЕ представление — не то, что в ASIC, а то, что мы отправили."""
        return self._last_command_state

    async def async_turn_on(self, **kwargs) -> None:
        _LOGGER.debug("Sending power ON command to %s", self._attr_device_info["name"])
        try:
            result = await self.api.power_on()
            _LOGGER.debug("Power ON result: %s", result)

#            code = result.get("Code")
#            if code == 255:
#                msg = result.get("Msg", "Unknown error")
#                _LOGGER.error("Power ON failed: %s", msg)
#                raise Exception(f"Command failed: {msg}")

#            # Успешная команда → обновляем локальное состояние
            self._last_command_state = True
            self.async_write_ha_state()

        except Exception as e:
            _LOGGER.error("Failed to turn ON: %s", e)
            raise

    async def async_turn_off(self, **kwargs) -> None:
        _LOGGER.debug("Sending power OFF command to %s", self._attr_device_info["name"])
        try:
            result = await self.api.power_off()
            _LOGGER.debug("Power OFF result: %s", result)

            code = result.get("Code")
            if code == 255:
                msg = result.get("Msg", "Unknown error")
                _LOGGER.error("Power OFF failed: %s", msg)
                raise Exception(f"Command failed: {msg}")

            # Успешная команда → обновляем локальное состояние
            self._last_command_state = False
            self.async_write_ha_state()

        except Exception as e:
            _LOGGER.error("Failed to turn OFF: %s", e)
            raise