# custom_components/whatsminer/sensor.py
from __future__ import annotations

import json
import math
from typing import Any

# HA imports
from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfElectricPotential,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
    PERCENTAGE,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator
from homeassistant.util import dt as dt_util

# Local imports
from .const import DOMAIN, get_error_info, ErrorCategory


async def async_setup_entry(
        hass: HomeAssistant,
        entry: ConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    host = entry.data["host"]

    entities = [
        WhatsminerVoltageSensor(coordinator, entry),
        WhatsminerPowerSensor(coordinator, entry),
        WhatsminerPowerRateSensor(coordinator, entry),
        WhatsminerPowerLimitSensor(coordinator, entry),
        WhatsminerHashrateRealtimeSensor(coordinator, entry),
        WhatsminerHashrateAverageSensor(coordinator, entry),
        WhatsminerChipTempMaxSensor(coordinator, entry),
        WhatsminerEnvTempSensor(coordinator, entry),
        WhatsminerPsuTempSensor(coordinator, entry),
        WhatsminerUptimeSensor(coordinator, entry),
        WhatsminerElapsedSensor(coordinator, entry),
        WhatsminerFreqAvgSensor(coordinator, entry),
        WhatsminerErrorHistorySensor(coordinator, entry),
        WhatsminerPowerStateSensor(coordinator, entry),
        WhatsminerPowerModeSensor(coordinator, entry)
    ]

    async_add_entities(entities)


class WhatsminerBaseSensor(CoordinatorEntity, SensorEntity):
    """Базовый класс для всех сенсоров Whatsminer."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
            self,
            coordinator: DataUpdateCoordinator,
            entry: ConfigEntry,
            key: str,
            name: str,
            unique_id_suffix: str,
            icon: str | None = None,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{unique_id_suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Whatsminer ({entry.data['host']})",
            manufacturer="MicroBT",
            model="Whatsminer",
            configuration_url=f"http://{entry.data['host']}",
        )
        if icon:
            self._attr_icon = icon

    @property
    def native_value(self) -> float | int | str | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get(self._key)


class WhatsminerVoltageSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.VOLTAGE
    _attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:flash"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="voltage",
            name="Input Voltage",
            unique_id_suffix="voltage",
            icon="mdi:flash",
        )


class WhatsminerPowerSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:lightning-bolt"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="power",
            name="Power AVG",
            unique_id_suffix="power",
            icon="mdi:lightning-bolt",
        )


class WhatsminerPowerRateSensor(WhatsminerBaseSensor):
#    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "W/TH/s"
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:lightning-bolt"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="power_rt",
            name="Efficiency",
            unique_id_suffix="power_rt",
            icon="mdi:leaf",
        )


class WhatsminerPowerLimitSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:power-plug"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="power_limit",
            name="Power Limit",
            unique_id_suffix="power_limit",
            icon="mdi:power-plug",
        )


class WhatsminerHashrateRealtimeSensor(WhatsminerBaseSensor):
    _attr_device_class = None
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "TH/s"
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi-chart-line"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="hashrate_realtime",
            name="Hashrate (Realtime)",
            unique_id_suffix="hashrate_rt",
            icon="mdi:hash",
        )

    @property
    def native_value(self) -> float | None:
        if not self.coordinator.data:
            return None
        # коэффициент: 1 TH/s = 1e12 H/s
        hs_rt = self.coordinator.data.get("hs_rt")
        if hs_rt is not None:
            return hs_rt / 1e6
        return None


class WhatsminerHashrateAverageSensor(WhatsminerBaseSensor):
    _attr_device_class = None
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "TH/s"
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:chart-line-variant"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="hashrate_average",
            name="Hashrate (Average)",
            unique_id_suffix="hashrate_avg",
            icon="mdi:chart-line-variant",
        )

    @property
    def native_value(self) -> float | None:
        if not self.coordinator.data:
            return None
        # 1 TH/s = 1e6 MH/s
        mhs_av = self.coordinator.data.get("mhs_av")
        if mhs_av is not None:
            return mhs_av / 1e6
        return None


class WhatsminerChipTempMaxSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:thermometer-high"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="chip_temp_max",
            name="Chip Temperature (Max)",
            unique_id_suffix="chip_temp_max",
            icon="mdi:thermometer-high",
        )


class WhatsminerEnvTempSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:thermometer"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="env_temp",
            name="Environment Temperature",
            unique_id_suffix="env_temp",
            icon="mdi:thermometer",
        )


class WhatsminerPsuTempSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:thermometer"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="psu_temp",
            name="PSU Temperature",
            unique_id_suffix="psu_temp",
            icon="mdi:thermometer",
        )


    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "power_w": self.coordinator.data.get("power"),
            "power_rt_w": self.coordinator.data.get("power_rt"),
            "hashrate_ths": self.coordinator.data.get("hs_rt", 0) / 1e6 if self.coordinator.data else 0,
            "raw_value": self.coordinator.data.get("psu_temp"),
            "psu_data": self.coordinator.data.get("psu"),
        }


class WhatsminerUptimeSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:clock-outline"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="uptime_hours",
            name="Uptime",
            unique_id_suffix="uptime",
            icon="mdi:clock-outline",
        )


class WhatsminerElapsedSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:clock-outline"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="elapsed_hours",
            name="Elapsed",
            unique_id_suffix="elapsed",
            icon="mdi:clock-outline",
        )


class WhatsminerFreqAvgSensor(WhatsminerBaseSensor):
    _attr_device_class = None
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "MHz"
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:speedometer"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="freq_avg",
            name="Average Frequency",
            unique_id_suffix="freq_avg",
            icon="mdi:speedometer",
        )


class WhatsminerErrorHistorySensor(CoordinatorEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_name = "Error History"
    _attr_icon = "mdi:alert-circle-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, entry):
        CoordinatorEntity.__init__(self, coordinator)
        RestoreEntity.__init__(self)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_error_history"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"Whatsminer ({entry.data['host']})",
            "manufacturer": "MicroBT",
        }
        self._history = []

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if (state := await self.async_get_last_state()) and state.state not in ("unknown", "unavailable"):
            try:
                self._history = json.loads(state.state)
            except Exception:
                self._history = []

    @property
    def native_value(self):
        if self._history:
            last = max(self._history, key=lambda x: x["timestamp"])
            return dt_util.utc_from_timestamp(last["timestamp"])
        return None

    @property
    def extra_state_attributes(self):
        sorted_hist = sorted(self._history, key=lambda x: x["timestamp"], reverse=True)

        # Подсчёт по ВСЕМ категориям
        counts = {}
        for cat in ErrorCategory:
            counts[f"{cat.name.lower()}_errors"] = len([
                e for e in self._history if e.get("category") == cat.name.lower()
            ])

        return {
            "history": sorted_hist,
            "total": len(self._history),
            **counts,
            "critical_errors": len([e for e in self._history if e.get("critical")]),
        }

    @callback
    def _handle_coordinator_update(self):
        new_errors = self.coordinator.data.get("error_list", [])
        now = dt_util.utcnow().timestamp()

        for err in new_errors:
            code = err.get("error_code")
            ts = err.get("error_time")
            if not isinstance(code, int) or not isinstance(ts, (int, float)):
                continue

            # Проверка дубликата (±10 сек)
            if any(abs(h["timestamp"] - ts) < 10 and h["code"] == code for h in self._history):
                continue

            info = get_error_info(code, lang="ru")
            dt_aware = dt_util.as_local(dt_util.utc_from_timestamp(ts))
            self._history.append({
                "code": code,
                "description": info["description"],
                "category": info["category"],
                "critical": info["critical"],
                "fixes": info["fixes"],
                "timestamp": ts,
                "time_iso": dt_aware.isoformat(),
            })

        self._history = self._history[-200:]  # лимит
        self.async_write_ha_state()


class WhatsminerPowerStateSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["on", "off"]
    _attr_icon = "mdi:power-plug-outline"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="psu_powered",
            name="Power",
            unique_id_suffix="power_state",
            icon="mdi:power-plug",
        )

    @property
    def native_value(self) -> str | None:
        if not self.coordinator.data:
            return None
        return "on" if self.coordinator.data.get("psu_powered", False) else "off"


class WhatsminerPowerModeSensor(WhatsminerBaseSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["Low", "Normal", "High"]
    _attr_icon = "mdi:tune"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            key="power_mode_status",
            name="Power Mode",
            unique_id_suffix="power_mode_status",
            icon="mdi:tune",
        )

    @property
    def native_value(self) -> str | None:
        """Return the current power mode as a string."""
        if self.coordinator.data is not None:
            return self.coordinator.data.get("power_mode_status", "normal")
        return "normal"
