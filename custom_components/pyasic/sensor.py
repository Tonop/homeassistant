# custom_components/pyasic_whatsminer/sensor.py
import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, cast

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, format_mac
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util.dt import utc_from_timestamp

from .pyasic.data import MinerData

from . import MinerCoordinator
from .const import DOMAIN, MAX_MAC_LENGTH

_LOGGER = logging.getLogger(__name__)


def _safe_format_mac(raw_mac: str | None) -> str | None:
    if not raw_mac:
        return None
    raw_mac = raw_mac.strip()[:MAX_MAC_LENGTH]
    try:
        return format_mac(raw_mac)
    except ValueError:
        return None


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator: MinerCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    miner = coordinator.miner
    data = coordinator.data

    # ——— Device Info ———
    mac = _safe_format_mac(miner.mac)
    device_info = {
        "identifiers": {(DOMAIN, entry.entry_id)},
        "name": f"{miner.ip} ({miner.make.value})",
        "manufacturer": "MicroBT" if miner.make.value == "WhatsMiner" else miner.make.value,
        "model": miner.model or "Unknown",
        "sw_version": getattr(miner, "fw_ver", None),
        "connections": {(CONNECTION_NETWORK_MAC, mac)} if mac else set(),
    }

    sensors = [
        MinerStatusSensor(coordinator, entry.entry_id, device_info),
        MinerTemperaturesSensor(coordinator, entry.entry_id, device_info),
        MinerPowerSensor(coordinator, entry.entry_id, device_info),
        MinerVoltageSensor(coordinator, entry.entry_id, device_info),
        MinerCurrentSensor(coordinator, entry.entry_id, device_info),
        MinerPerformanceSensor(coordinator, entry.entry_id, device_info),
        MinerErrorsSensor(coordinator, entry.entry_id, device_info),
    ]

    async_add_entities(sensors)


# ——— Базовый класс ———
class MinerAggregatedSensor(CoordinatorEntity[MinerCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
            self,
            coordinator: MinerCoordinator,
            entry_id: str,
            device_info: dict[str, Any],
            key: str,
            name: str,
            icon: str | None = None
    ):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = device_info
        self._key = key


# ——— 1.1: Статус ———
class MinerStatusSensor(MinerAggregatedSensor):
    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, device_info, "status", "Status", "mdi:state-machine")

    @property
    def native_value(self) -> str:
        data = self.coordinator.data
        return "mining" if data and data.is_mining else "stopped"

    @property
    def extra_state_attributes(self) -> dict[str, StateType]:
        data = self.coordinator.data
        if not data:
            return {}
        return {
            "uptime_seconds": int(data.uptime) if data.uptime else None,
            "elapsed": data.uptime,  # alias for UX
            "frequency_avg_mhz": round(data.frequency, 1) if data.frequency else None,
            "frequency_instant_mhz": None,  # WhatsMiner v3 не даёт мгновенную частоту — можно опционально добавить через доп. вызов, но оставим как заглушку
            "datetime": data.datetime,
            "timestamp": data.timestamp,
        }


# ——— 1.2: Температуры ———
class MinerTemperaturesSensor(MinerAggregatedSensor):
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_icon = "mdi:thermometer-lines"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, device_info, "temperatures", "Temperatures")

    @property
    def native_value(self) -> float | None:
        # primary state = avg board temp
        data = self.coordinator.data
        if not data:
            return None
        temps = [hb.temp for hb in data.hashboards if hb.temp is not None and hb.active]
        return round(sum(temps) / len(temps), 1) if temps else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if not data:
            return {}

        board_temps = [hb.temp for hb in data.hashboards if hb.temp is not None and hb.active]
        chip_temps = []
        for hb in data.hashboards:
            if hb.chip_temp is not None:
                chip_temps.append(hb.chip_temp)
            elif hb.temp is not None:
                # fallback: treat board temp as chip temp proxy
                chip_temps.append(hb.temp)

        board_avg = round(sum(board_temps) / len(board_temps), 1) if board_temps else None
        board_min = min(board_temps) if board_temps else None
        board_max = max(board_temps) if board_temps else None

        chip_avg = round(sum(chip_temps) / len(chip_temps), 1) if chip_temps else None
        chip_min = min(chip_temps) if chip_temps else None
        chip_max = max(chip_temps) if chip_temps else None

        return {
            "env_temp": data.env_temp,
            "board_temps": board_temps or [],
            "board_temp_avg": board_avg,
            "board_temp_min": board_min,
            "board_temp_max": board_max,
            "chip_temps": chip_temps or [],
            "chip_temp_avg": chip_avg,
            "chip_temp_min": chip_min,
            "chip_temp_max": chip_max,
            "psu_temp": None,  # not exposed by WhatsMiner v3 API
            "coolant_temp": None,  # ditto
        }


# ——— 1.3: Мощность ———
class MinerPowerSensor(MinerAggregatedSensor):
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_icon = "mdi:flash"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, device_info, "power", "Power")

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return data.wattage if data and data.wattage is not None else None

    # В классе MinerPowerSensor
    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if not data:
            return {}

        # Определяем режим
        mode = "unknown"
        power_mode = "normal"
        if data.config and data.config.mining_mode:
            mode = getattr(data.config.mining_mode, "mode", "unknown")
            power_mode = {
                "power_tuning": "normal",
                "low_power": "low",
                "high_performance": "high",
            }.get(mode, "normal")

        # Генерируем entity_id управляемых сущностей (по соглашению HA)
        entry_id = self._attr_unique_id.split("_", 1)[0]  # из 'abcd1234_power'
        return {
            "power_instant_w": data.wattage,
            "power_limit_w": data.wattage_limit,
            "power_mode": power_mode,
            "is_mining": data.is_mining,

            # 🔗 Control entity references (для фронтенда и автоматизаций)
            "control_entity_switch_mining": f"switch.{entry_id}_mining",
            "control_entity_select_mode": f"select.{entry_id}_mining_mode",
            "control_entity_number_power_limit": f"number.{entry_id}_power_limit",
        }


# ——— 1.4: Напряжение ———
class MinerVoltageSensor(MinerAggregatedSensor):
    _attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_icon = "mdi:sine-wave"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, device_info, "voltage", "Voltage")

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return data.voltage if data and data.voltage else None

    @property
    def extra_state_attributes(self) -> dict[str, StateType]:
        data = self.coordinator.data
        return {
            "input_voltage_v": data.voltage if data else None,
            "psu_voltage_v": None,  # WhatsMiner v3 не возвращает отдельно
        }


# ——— 1.5: Ток ———
class MinerCurrentSensor(MinerAggregatedSensor):
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_icon = "mdi:current-dc"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, device_info, "current", "Current")

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return data.current if data and data.current else None

    @property
    def extra_state_attributes(self) -> dict[str, StateType]:
        data = self.coordinator.data
        return {
            "input_current_a": data.current if data else None,
            "psu_current_a": None,
        }


# ——— 1.6: Производительность ———
class MinerPerformanceSensor(MinerAggregatedSensor):
    _attr_icon = "mdi:chart-line"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, device_info, "performance", "Performance")

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return round(data.hashrate / 1e12, 2) if data and data.hashrate else None

    @property
    def native_unit_of_measurement(self) -> str | None:
        return "TH/s"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if not data:
            return {}

        hashrate_ths = data.hashrate / 1e12 if data.hashrate else 0
        expected_ths = data.expected_hashrate or 0
        percent_expected = (
            round(hashrate_ths / expected_ths * 100, 1) if expected_ths > 0 else None
        )

        efficiency = None
        if data.wattage and hashrate_ths > 0:
            efficiency = round(data.wattage / hashrate_ths, 2)

        chips_active = sum(1 for hb in data.hashboards if hb.active and not hb.missing)
        chips_total = len(data.hashboards) * (data.hashboards[0].chips if data.hashboards else 0)

        return {
            "hashrate_ths": round(hashrate_ths, 2),
            "hashrate_percent_expected": percent_expected,
            "efficiency_j_th": efficiency,
            "total_chips": chips_total or data.total_chips or None,
            "chips_active": chips_active,
            "uptime_hash_seconds": None,  # требует отдельного трекинга — можно добавить в будущем
        }


# ——— 1.7: Ошибки ———
class MinerErrorsSensor(MinerAggregatedSensor):
    _attr_icon = "mdi:alert-octagon"

    def __init__(self, coordinator, entry_id, device_info):
        super().__init__(coordinator, entry_id, device_info, "errors", "Errors")

    @property
    def native_value(self) -> int:
        data = self.coordinator.data
        return len(data.errors) if data and data.errors else 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if not data or not data.errors:
            return {
                "has_errors": False,
                "last_error": None,
                "last_error_timestamp": None,
                "all_errors": [],
            }

        # Форматируем ошибки с временной меткой
        # pyasic возвращает `errors` как список str — предположим, что порядок = хронологический (последняя — в конце)
        error_list = [
            {
                "message": str(err),
                "timestamp": data.datetime,  # увы, pyasic не хранит время ошибки — используем время опроса как приближение
            }
            for err in data.errors
        ]

        last = error_list[-1] if error_list else None

        return {
            "has_errors": len(data.errors) > 0,
            "error_count": len(data.errors),
            "last_error": last["message"] if last else None,
            "last_error_timestamp": last["timestamp"] if last else None,
            "all_errors": error_list,
        }