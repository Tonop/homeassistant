# custom_components/whatsminer/number.py
from __future__ import annotations

import logging

from homeassistant.components.number import NumberEntity, NumberDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfElectricPotential,
    UnitOfTemperature,
    UnitOfTime,
    PERCENTAGE,
    UnitOfPower,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class PowerLimitNumber(RestoreEntity, NumberEntity):
    _attr_has_entity_name = True
    _attr_name = "Power Limit Control"
    _attr_device_class = NumberDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_native_min_value = 1000
    _attr_native_max_value = 10000
    _attr_native_step = 100
    _attr_icon = "mdi:power-plug"

    def __init__(self, api, entry: ConfigEntry) -> None:
        self._api = api
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_power_limit_set"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Whatsminer ({entry.data['host']})",
            manufacturer="MicroBT",
        )
        self._target_power_limit = 0  # локальное хранилище

    async def async_added_to_hass(self) -> None:
        """Восстанавливаем последнее установленное значение."""
        await super().async_added_to_hass()
        if (state := await self.async_get_last_state()) and state.state not in ("unknown", "unavailable"):
            try:
                self._target_power_limit = float(state.state)
            except (TypeError, ValueError):
                self._target_power_limit = 0

    @property
    def native_value(self) -> float | None:
        """Возвращаем НАШЕ установленное значение, а не текущий лимит ASIC."""
        return self._target_power_limit

    async def async_set_native_value(self, value: float) -> None:
        watts = int(round(value))
        _LOGGER.debug("Setting power limit to %d W (command)", watts)
        try:
            # Отправляем команду в ASIC
            await self._api.adjust_power_limit(watts)
            #  Обновляем локальное состояние — даже если ASIC примет значение с задержкой
            self._target_power_limit = float(watts)
            self.async_write_ha_state()
        except Exception as e:
            _LOGGER.error("Failed to set power limit to %d W: %s", watts, e)
            raise


class SetFrequencyOffsetNumber(CoordinatorEntity, NumberEntity):
    _attr_has_entity_name = True
    _attr_name = "Target Frequency Offset"
    _attr_device_class = None
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = -100
    _attr_native_max_value = 100
    _attr_native_step = 5
    _attr_icon = "mdi:tune-variant"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._api = coordinator.hass.data[DOMAIN][entry.entry_id]["api"]
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_set_target_frequency"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"Whatsminer ({entry.data['host']})",
            "manufacturer": "MicroBT",
        }

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.get("freq_percent", 0.0)

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self._api.set_target_frequency(int(value))
            await self.coordinator.async_request_refresh()
            self.async_write_ha_state()
        except Exception as e:
            _LOGGER.error("Failed to set target frequency offset to %d%%: %s", value, e)
            raise

async def async_setup_entry(
        hass: HomeAssistant,
        entry: ConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    api = hass.data[DOMAIN][entry.entry_id]["api"]
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([
        SetFrequencyOffsetNumber(coordinator, entry),
        PowerLimitNumber(api, entry),
    ])

