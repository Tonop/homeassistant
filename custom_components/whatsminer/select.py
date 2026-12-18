# custom_components/whatsminer/select.py
from __future__ import annotations

import logging
from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .api import WhatsminerAPI

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
        hass: HomeAssistant,
        entry: ConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    api: WhatsminerAPI = hass.data[DOMAIN][entry.entry_id]["api"]
    async_add_entities([WhatsminerPowerModeSelect(coordinator, api, entry)])


class WhatsminerPowerModeSelect(CoordinatorEntity, SelectEntity):
    _attr_has_entity_name = True
    _attr_name = "Power Mode"
    _attr_options = ["low", "normal", "high"]
    _attr_icon = "mdi:power-plug"

    def __init__(
            self,
            coordinator,
            api: WhatsminerAPI,
            entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._api = api
        self._entry = entry  # Сохраняем entry
        self._attr_unique_id = f"{entry.entry_id}_power_mode"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"Whatsminer ({entry.data['host']})",
            "manufacturer": "MicroBT",
        }

    @property
    def current_option(self) -> str | None:
        if self.coordinator.data is not None:
            return self.coordinator.data.get("power_mode", "normal")
        return "normal"

    async def async_select_option(self, option: str) -> None:
        """Set power mode via API."""
        option = option.lower()
        if option not in self._attr_options:
            raise ValueError(f"Invalid option: {option}")

        # Сохраняем текущее значение на случай отката
        previous_option = self.current_option

        try:
            await self._api.set_power_mode(option)

            # Обновляем данные в координаторе
            if self.coordinator.data is None:
                self.coordinator.data = {}
            self.coordinator.data["power_mode"] = option

            # Сохраняем в options (синхронно — НЕ await!)
            new_options = {**self._entry.options, "power_mode": option}
            self.hass.config_entries.async_update_entry(  # ← БЕЗ await!
                self._entry, options=new_options
            )

            self.async_write_ha_state()

        except Exception as e:
            # Используем ГЛОБАЛЬНЫЙ _LOGGER, а не self._api._LOGGER
            _LOGGER.error("Failed to set power mode to %s: %s", option, e)

            # Восстанавливаем предыдущее значение в UI
            if self.coordinator.data is not None:
                self.coordinator.data["power_mode"] = previous_option
            self.async_write_ha_state()

            raise