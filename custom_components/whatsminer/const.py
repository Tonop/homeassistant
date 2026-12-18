# custom_components/whatsminer/const.py
from enum import IntEnum
from typing import TypedDict, List

DOMAIN = "whatsminer"
DEFAULT_SCAN_INTERVAL = 5
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 3600


class ErrorCategory(IntEnum):
    FAN = 1
    POWER = 2
    THERMAL = 3
    HASHBOARD = 4
    CONTROL = 5
    NETWORK = 6
    FIRMWARE = 7
    ENVIRONMENT = 8
    SYSTEM = 9
    ANTIVIRUS = 10
    UNKNOWN = 99


class ErrorCodeInfo(TypedDict):
    code: int
    description_en: str
    description_ru: str
    category: ErrorCategory
    critical: bool
    fixes_en: List[str]
    fixes_ru: List[str]


# --- Точная таблица код → категория (MicroBT M5X/M6X) ---
_ERROR_CODE_CATEGORIES = {
    # POWER (2)
    202: ErrorCategory.POWER,  # PSU Fan / Overheat
    206: ErrorCategory.POWER,  # Input voltage low
    217: ErrorCategory.POWER,  # PSU comm error
    240: ErrorCategory.POWER,  # Low voltage protection
    271: ErrorCategory.POWER,  # Under-voltage protection
    329: ErrorCategory.POWER,  # PSU overtemp (M-series!)
    330: ErrorCategory.POWER,  # PSU overvoltage
    407: ErrorCategory.POWER,  # Hashboard power fault
    408: ErrorCategory.POWER,  # PSU offline
    409: ErrorCategory.POWER,  # PSU calibration error

    # THERMAL (3)
    350: ErrorCategory.THERMAL,  # Chip overheat
    351: ErrorCategory.THERMAL,  # Chip overheat (backup)
    352: ErrorCategory.THERMAL,  # Environment overheat
    353: ErrorCategory.THERMAL,  # Fan overheat

    # FAN (1)
    110: ErrorCategory.FAN,  # Fanin speed error
    111: ErrorCategory.FAN,  # Fanout speed error
    112: ErrorCategory.FAN,  # Fan comm error
    113: ErrorCategory.FAN,  # Fan PWM error

    # HASHBOARD (4)
    400: ErrorCategory.HASHBOARD,  # Hashboard offline
    401: ErrorCategory.HASHBOARD,  # Bad chips
    402: ErrorCategory.HASHBOARD,  # EEPROM error
    403: ErrorCategory.HASHBOARD,  # Chip ID error
    404: ErrorCategory.HASHBOARD,  # Loss balance
    405: ErrorCategory.HASHBOARD,  # Frequency timeout
    406: ErrorCategory.HASHBOARD,  # Probing error

    # SYSTEM (9)
    1007: ErrorCategory.SYSTEM,  # Unexpected power loss
    1008: ErrorCategory.SYSTEM,  # Watchdog reset
    1009: ErrorCategory.SYSTEM,  # Kernel panic
    1010: ErrorCategory.SYSTEM,  # btminer crash

    # FIRMWARE (7)
    700: ErrorCategory.FIRMWARE,  # Version mismatch
    701: ErrorCategory.FIRMWARE,  # Checksum error
    702: ErrorCategory.FIRMWARE,  # Parser error
    703: ErrorCategory.FIRMWARE,  # Xfer error

    # CONTROL (5)
    500: ErrorCategory.CONTROL,  # Control board offline
    501: ErrorCategory.CONTROL,  # Control board comm error

    # NETWORK (6)
    600: ErrorCategory.NETWORK,  # Pool connection lost
    601: ErrorCategory.NETWORK,  # DNS resolve failed

    # ENVIRONMENT (8)
    800: ErrorCategory.ENVIRONMENT,  # Env temp high
    801: ErrorCategory.ENVIRONMENT,  # Humidity high

    # ANTIVIRUS (10)
    1000: ErrorCategory.ANTIVIRUS,  # Antivirus trigger
}


# --- Переводы ---
_ERROR_DESC_TRANSLATION = {
    "Fanin": "Входной вентилятор", "Fanout": "Выходной вентилятор",
    "detect speed error": "ошибка определения скорости", "speed error": "ошибка скорости",
    "Deviation": "отклонение", "Power": "Питание", "probing error": "ошибка зондирования",
    "no power found": "питание не обнаружено", "mismatch": "несоответствие",
    "output voltage error": "ошибка выходного напряжения", "protecting": "защита",
    "over temperature": "перегрев", "over current": "перегрузка по току",
    "over voltage": "перенапряжение", "under voltage": "просадка напряжения",
    "communication error": "ошибка связи", "watchdog": "аппаратный watchdog",
    "temperature sensor": "датчик температуры", "detection error": "ошибка обнаружения",
    "reading error": "ошибка чтения", "eeprom error": "ошибка EEPROM",
    "chip id error": "ошибка идентификатора чипа", "bad chips": "неисправные чипы",
    "loss balance": "дисбаланс", "Environment temperature is high": "Высокая температура окружающей среды",
}

_FIX_TRANSLATION_EN_RU = {
    "Check the mains voltage": "Проверьте напряжение в сети",
    "Try changing the outlet/phase": "Попробуйте другую розетку/фазу",
    "Check PSU fan and ventilation": "Проверьте вентилятор БП и вентиляцию",
    "Clean PSU heatsink and ensure airflow": "Очистите радиатор БП и обеспечьте приток воздуха",
    "Check PSU power cable and connector": "Проверьте кабель питания и разъём БП",
    "Restart the miner; if persists — replace PSU": "Перезагрузите майнер; если ошибка сохраняется — замените БП",
    "Check the ambient temperature": "Проверьте температуру окружающей среды",
    "Make the environment cooler": "Снизьте температуру в помещении",
    "Replace the fan": "Замените вентилятор",
    "Clean the ASIC": "Очистите майнер от пыли",
    "Check the tightness of the screws": "Проверьте затяжку винтов",
    "Contact a technician": "Обратитесь к технику",
    "Reboot the miner": "Перезагрузите майнер",
    "Check the liquid flow rate": "Проверьте скорость потока жидкости",
    "Power off for 15 minutes": "Выключите на 15 минут",
    "Then turn it on, if the error persists, the power supply must be repaired": "Затем включите; если ошибка сохраняется — БП требует ремонта",
}


def _translate(text: str) -> str:
    for en, ru in _FIX_TRANSLATION_EN_RU.items():
        text = text.replace(en, ru)
    for en, ru in _ERROR_DESC_TRANSLATION.items():
        text = text.replace(en, ru)
    return text


# --- Полная база ошибок ---
_ERROR_EXCEL_ROWS = [
    # POWER
    (202, "PSU fan speed error / PSU over temperature", "Check PSU fan and ventilation."),
    (202, "PSU fan speed error / PSU over temperature", "Clean PSU heatsink and ensure airflow."),
    (206, "Power input voltage is low", "Check the mains voltage."),
    (206, "Power input voltage is low", "Try changing the outlet/phase."),
    (217, "PSU communication error / PSU offline", "Check PSU power cable and connector."),
    (217, "PSU communication error / PSU offline", "Restart the miner; if persists — replace PSU."),
    (240, "Low Voltage Protection for Power Output", "Check the mains voltage."),
    (271, "Power input under-voltage protection", "Check the mains voltage. The power supply needs 220~230 volts for optimum performance."),
    (329, "PSU over temperature", "Check PSU fan and ventilation."),
    (329, "PSU over temperature", "Ensure ambient temperature < 30°C."),
    (330, "PSU input over voltage", "Check for voltage spikes in grid."),
    (407, "Hashboard power fault", "Check hashboard power cable."),
    (408, "PSU offline", "Power cycle the miner."),
    (409, "PSU calibration error", "Contact MicroBT support."),

    # THERMAL
    (350, "Chip overheat", "Reduce ambient temperature."),
    (350, "Chip overheat", "Clean fans and heatsinks."),
    (351, "Chip overheat (backup sensor)", "Same as 350."),
    (352, "Environment temperature is high", "Improve cooling in room."),
    (353, "Fan overheat", "Check fan operation."),

    # FAN
    (110, "Fanin detect speed error", "Inspect fan for debris."),
    (110, "Fanin detect speed error", "Replace fan if faulty."),
    (111, "Fanout detect speed error", "Ensure nothing is blocking the airflow."),
    (112, "Fan communication error", "Check fan wiring."),
    (113, "Fan PWM error", "Replace fan controller."),

    # HASHBOARD
    (400, "Hashboard offline", "Reseat hashboard."),
    (401, "Bad chips", "Swap hashboards to isolate."),
    (402, "EEPROM error", "Reflash hashboard firmware."),
    (403, "Chip id error", "Hardware failure — replace board."),
    (404, "Loss balance", "Check power delivery."),
    (405, "Frequency Up Timeout", "Reduce target frequency."),
    (406, "Probing error", "Check connector integrity."),

    # SYSTEM
    (1007, "Unexpected power loss (AC dropout)", "Check UPS/generator."),
    (1008, "Watchdog reset", "Check for overheating or power instability."),
    (1009, "Kernel panic", "Update firmware."),
    (1010, "btminer crash", "Check logs for detail."),

    # FIRMWARE
    (700, "Software version error", "Download the correct firmware version."),
    (701, "Checksum error", "Re-download firmware."),
    (702, "Parser error", "Corrupted config — factory reset."),
    (703, "Xfer error", "Network issue during update."),

    # CONTROL
    (500, "Control board offline", "Power cycle miner."),
    (501, "Control board communication error", "Check internal cables."),

    # NETWORK
    (600, "Pool connection lost", "Check internet and pool status."),
    (601, "DNS resolve failed", "Set static DNS (e.g. 8.8.8.8)."),

    # ENVIRONMENT
    (800, "Environment temperature is high", "Improve room cooling."),
    (801, "Humidity is high", "Use dehumidifier."),

    # ANTIVIRUS
    (1000, "Antivirus trigger", "Contact MicroBT — possible tampering."),
]

# --- Генерация ERROR_CODES ---
ERROR_CODES: dict[int, ErrorCodeInfo] = {}

_raw: dict[int, dict] = {}
for code_str, err, fix in _ERROR_EXCEL_ROWS:
    code = int(code_str) if isinstance(code_str, (int, str)) and str(code_str).isdigit() else -1
    if code < 0:
        continue
    if code not in _raw:
        _raw[code] = {"names": set(), "fixes": []}
    _raw[code]["names"].add(err)
    if fix.strip():
        _raw[code]["fixes"].append(fix)

for code, data in _raw.items():
    desc_en = " | ".join(sorted(data["names"]))
    fixes_en = data["fixes"]
    desc_ru = _translate(desc_en)
    fixes_ru = [_translate(f) for f in fixes_en]

    cat = _ERROR_CODE_CATEGORIES.get(code, ErrorCategory.UNKNOWN)
    is_critical = cat in (
        ErrorCategory.POWER,
        ErrorCategory.THERMAL,
        ErrorCategory.HASHBOARD,
        ErrorCategory.SYSTEM,
        ErrorCategory.FIRMWARE,
    )

    ERROR_CODES[code] = {
        "code": code,
        "description_en": desc_en,
        "description_ru": desc_ru,
        "category": cat,
        "critical": is_critical,
        "fixes_en": fixes_en,
        "fixes_ru": fixes_ru,
    }


def get_error_info(code: int, lang: str = "en") -> dict:
    info = ERROR_CODES.get(code)
    if not info:
        return {
            "code": code,
            "description": f"Неизвестный код ошибки {code}",
            "category": ErrorCategory.UNKNOWN.name.lower(),
            "critical": False,
            "fixes": [],
        }
    return {
        "code": code,
        "description": info[f"description_{lang}"],
        "category": info["category"].name.lower(),
        "critical": info["critical"],
        "fixes": info[f"fixes_{lang}"],
    }