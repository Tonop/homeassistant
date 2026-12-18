"""Support for reboot button for Whatsminer."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.button import ButtonEntity, ButtonDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
        hass: HomeAssistant,
        entry: ConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    api = hass.data[DOMAIN][entry.entry_id]["api"]

    async_add_entities([
        WhatsminerRebootButton(coordinator, entry, api),
        WhatsminerEnableInitButton(coordinator, entry, api),
        WhatsminerDisableInitButton(coordinator, entry, api),
    ])


class WhatsminerRebootButton(CoordinatorEntity, ButtonEntity):
    """Button to reboot the Whatsminer."""

    _attr_has_entity_name = True
    _attr_name = "Reboot"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_icon = "mdi:restart"
    _attr_entity_registry_enabled_default = False  # скрыта по умолчанию (опасная операция)

    def __init__(self, coordinator, entry: ConfigEntry, api) -> None:
        super().__init__(coordinator)
        self._api = api
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_reboot"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"Whatsminer ({entry.data['host']})",
            "manufacturer": "MicroBT",
        }

    async def async_press(self) -> None:
        """Handle the button press."""
        host = self._entry.data["host"]
        _LOGGER.warning("Reboot requested for miner %s", host)
        try:
            result = await self._api.reboot()
            _LOGGER.info("Reboot command sent to %s. Response: %s", host, result)
        except Exception as e:
            _LOGGER.error("Failed to reboot miner %s: %s", host, e)
            raise


class WhatsminerBaseInitButton(CoordinatorEntity, ButtonEntity):
    """Base class for init control buttons."""

    _attr_has_entity_name = True
    _attr_device_class = None  # custom action
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False  # скрыты по умолчанию (не очевидная операция)

    def __init__(
            self,
            coordinator,
            entry: ConfigEntry,
            api,
    ) -> None:
        super().__init__(coordinator)
        self.api = api
        self._host = entry.data["host"]
        self._name_base = f"Whatsminer ({self._host})"

        # Device info shared across entities
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": self._name_base,
            "manufacturer": "MicroBT",
        }

    async def _execute_command(self, command_name: str, command_func):
        _LOGGER.debug("Sending '%s' command to %s", command_name, self._name_base)
        try:
            result = await command_func()
            _LOGGER.debug("'%s' result: %s", command_name, result)
        except Exception as e:
            _LOGGER.error("Exception during '%s': %s", command_name, e)
            raise


class WhatsminerEnableInitButton(WhatsminerBaseInitButton):
    _attr_name = "Enable Miner Init"
    _attr_icon = "mdi:rocket-launch"

    def __init__(self, coordinator, entry, api):
        super().__init__(coordinator, entry, api)
        self._attr_unique_id = f"{entry.entry_id}_button_enable_miner_init"

    async def async_press(self) -> None:
        await self._execute_command("enable_btminer_init", self.api.enable_btminer_init)


class WhatsminerDisableInitButton(WhatsminerBaseInitButton):
    _attr_name = "Disable Miner Init"
    _attr_icon = "mdi:rocket-outline"

    def __init__(self, coordinator, entry, api):
        super().__init__(coordinator, entry, api)
        self._attr_unique_id = f"{entry.entry_id}_button_disable_miner_init"

    async def async_press(self) -> None:
        await self._execute_command("disable_btminer_init", self.api.disable_btminer_init)