# custom_components/whatsminer/__init__.py

import asyncio
import logging
from datetime import timedelta
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DOMAIN, DEFAULT_SCAN_INTERVAL
from .api import WhatsminerAPI

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor", "switch", "select", "number", "button"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    host = entry.data[CONF_HOST]
    port = entry.data[CONF_PORT]
    password = entry.data.get("password")

    api = WhatsminerAPI(host=host, port=port, password=password)
    scan_interval = entry.options.get("scan_interval", DEFAULT_SCAN_INTERVAL)
    scan_interval = max(5, min(3600, scan_interval))

    async def async_update_data():
        try:
            summary_resp = await api.get_summary()
            status_resp = await api.get_status()
            psu_resp = await api.get_psu()
            error_resp = await api.get_error_code()

            # === Извлекаем данные из Pydantic-моделей ===
            # Summary
            power = getattr(summary_resp, "power", 0.0)
            power_mode_status = getattr(summary_resp, "power_mode", None)
            power_rt = getattr(summary_resp, "power_rate", 0.0) # W/TH/s
            power_limit = getattr(summary_resp, "power_limit", 0)
            hs_rt = getattr(summary_resp, "hs_rt", 0)  # H/s
            mhs_av = getattr(summary_resp, "mhs_av", 0)  # MH/s
            freq_avg = getattr(summary_resp, "freq_avg", 0.0)  # MH
            chip_temp_max = getattr(summary_resp, "chip_temp_max", 0.0)
            env_temp = getattr(summary_resp, "env_temp", 0.0)
            uptime_td = getattr(summary_resp, "uptime", None)
            uptime_hours = uptime_td.total_seconds() / 3600 if uptime_td else 0.0
            elapsed = getattr(summary_resp, "elapsed", None)
            try:
                elapsed_hours = float(elapsed) / 3600.0 if elapsed is not None else 0.0
            except Exception as t:
                elapsed_hours = 0.0
                _LOGGER.debug("Failed to parse elapsed: %s", t)

            # PSU
            vin_raw = getattr(psu_resp, "vin", 0.0)
            try:
                # vin может быть str или int; иногда "N/A" → обрабатываем
                if isinstance(vin_raw, str) and vin_raw.isdigit():
                    voltage = int(vin_raw) / 100.0  # "3950" → 39.50 V
                elif isinstance(vin_raw, (int, float)):
                    voltage = float(vin_raw) / 100.0
                else:
                    voltage = 0.0
                    _LOGGER.debug("vin not numeric: %s", vin_raw)
            except Exception as e:
                voltage = 0.0
                _LOGGER.debug("Failed to parse vin: %s", e)
            psu_temp = getattr(psu_resp, "temp0", 0.0)

            # Status
            psu_powered = not getattr(status_resp, "mineroff", True)  # mineroff=True → выключен

            # --- Получение ошибок с логированием ---
            error_list = []
            try:
                _LOGGER.debug("[DEBUG] Отправлен запрос get_error_code в %s", dt_util.now())
                error_resp = await api.get_error_code()  # ← один вызов, внутри try
                _LOGGER.debug("[DEBUG] Получен ответ get_error_code в %s: %s", dt_util.now(), error_resp)

                if isinstance(error_resp, dict):
                    msg = error_resp.get("Msg", {})
                    error_code_obj = msg.get("error_code", {})
                    _LOGGER.debug("[DEBUG] Msg.error_code = %s (type: %s)", error_code_obj, type(error_code_obj))

                    if isinstance(error_code_obj, dict) and error_code_obj:
                        for code_str, time_str in error_code_obj.items():
                            try:
                                code = int(code_str)
                                if code == 0:
                                    continue
                                dt = dt_util.parse_datetime(time_str)
                                if not dt:
                                    _LOGGER.debug("Не удалось распарсить время: %s", time_str)
                                    continue

                                dt_aware = dt_util.as_local(dt.replace(tzinfo=None))
                                ts = dt_aware.timestamp()
                                time_iso = dt_aware.isoformat()

                                error_list.append({
                                    "error_code": code,
                                    "error_time": ts,  # ← корректный timestamp
                                    "time_str": time_str,  # ← опционально, для отладки
                                })
                            except Exception as e:
                                _LOGGER.warning("dict: не удалось обработать %s=%s: %s", code_str, time_str, e)

                    elif isinstance(error_code_obj, list) and error_code_obj:
                        for item in error_code_obj:
                            if isinstance(item, dict):
                                for code_str, time_str in item.items():  # ← КЛЮЧЕВОЕ: .items()
                                    try:
                                        code = int(code_str)
                                        if code == 0:
                                            continue
                                        dt = dt_util.parse_datetime(time_str)
                                        ts = dt.timestamp() if dt else 0.0
                                        if ts == 0.0:
                                            continue
                                        error_list.append({"error_code": code, "error_time": ts})
                                        _LOGGER.info("Добавлена ошибка %d от %s", code, time_str)
                                    except Exception as e:
                                        _LOGGER.warning("list: не удалось обработать %s=%s: %s", code_str, time_str, e)
                    else:
                        _LOGGER.info("Нет активных ошибок в error_code")

                else:
                    _LOGGER.warning("error_resp не dict: %s", type(error_resp))

            except Exception as e:
                _LOGGER.exception("Исключение при получении ошибок: %s", e)

            return {
                # Для сенсоров
                "voltage": voltage,
                "power": power,
                "power_mode_status": power_mode_status,
                "power_rt": power_rt,
                "power_limit": power_limit,
                "hs_rt": hs_rt,
                "mhs_av": mhs_av,
                "freq_avg": freq_avg,
                "chip_temp_max": chip_temp_max,
                "env_temp": env_temp,
                "psu_temp": psu_temp,
                "uptime_hours": uptime_hours,
                "elapsed_hours": elapsed_hours,
                "psu_powered": psu_powered,
#                "power_mode": await api.get_current_power_mode(),
#                "freq_percent": await api.get_current_frequency_percent(),
#                "freq_avg": await api.get_freq_avg(),

                # Для отладки (необязательно)
                "summary": summary_resp,
                "status": status_resp,
                "psu": psu_resp,
                "error_list": error_list,
            }

        except Exception as err:
            _LOGGER.error("Update failed: %s", err, exc_info=True)
            # Возвращаем минимально валидные значения, чтобы сенсоры не исчезали
            return {
                "voltage": 0.0,
                "power": 0.0,
                "power_rt": 0.0,
                "power_mode_status": None,
                "power_limit": 0,
                "hs_rt": 0,
                "mhs_av": 0,
                "chip_temp_max": 0.0,
                "env_temp": 0.0,
                "psu_temp": 0.0,
                "uptime_hours": 0.0,
                "elapsed_hours": 0.0,
                "psu_powered": False,
                "freq_avg": 0.0,
            }

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=f"{DOMAIN}_{host}",
        update_method=async_update_data,
        update_interval=timedelta(seconds=scan_interval),
    )
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "api": api,
        "coordinator": coordinator,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok