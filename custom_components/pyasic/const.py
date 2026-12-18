# custom_components/pyasic_whatsminer/const.py
from typing import Final

# 🔹 DOMAIN must match folder name and manifest.json
DOMAIN: Final = "pyasic"

# --- Safety Limits ---
MAX_IP_LENGTH: Final = 45  # IPv6 + zone ID
MAX_MAC_LENGTH: Final = 17  # XX:XX:XX:XX:XX:XX

# --- Sensor Keys ---
SENSOR_KEY_STATUS: Final = "status"
SENSOR_KEY_UPTIME: Final = "uptime"
SENSOR_KEY_FREQUENCY_AVG: Final = "frequency_avg"
SENSOR_KEY_FREQUENCY_INSTANT: Final = "frequency_instant"
SENSOR_KEY_ENV_TEMP: Final = "env_temp"
SENSOR_KEY_BOARD_TEMP_AVG: Final = "board_temp_avg"
SENSOR_KEY_BOARD_TEMP_MIN: Final = "board_temp_min"
SENSOR_KEY_BOARD_TEMP_MAX: Final = "board_temp_max"
SENSOR_KEY_CHIP_TEMP_AVG: Final = "chip_temp_avg"
SENSOR_KEY_POWER: Final = "power"
SENSOR_KEY_POWER_LIMIT: Final = "power_limit"
SENSOR_KEY_VOLTAGE_INPUT: Final = "voltage_input"
SENSOR_KEY_VOLTAGE_PSU: Final = "voltage_psu"
SENSOR_KEY_CURRENT: Final = "current"
SENSOR_KEY_HASHRATE: Final = "hashrate"
SENSOR_KEY_EFFICIENCY: Final = "efficiency"

# --- Control Keys ---
SWITCH_KEY_MINING: Final = "mining"
SELECT_KEY_MINING_MODE: Final = "mining_mode"
NUMBER_KEY_POWER_LIMIT: Final = "power_limit"

# --- Options ---
MINING_MODES: Final = ("power_tuning", "low_power", "high_performance")

# --- pyasic Settings Keys (from pyasic/settings/__init__.py) ---
# Default passwords
DEFAULT_WHATSMINER_RPC_PASSWORD: Final = "admin"

# Config keys (for entry.data & options)
CONF_HOST: Final = "host"
CONF_PASSWORD: Final = "password"

# Options (configurable via OptionsFlow)
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_RPC_TIMEOUT: Final = "rpc_timeout"
CONF_PING_RETRIES: Final = "ping_retries"
CONF_PING_TIMEOUT: Final = "ping_timeout"
CONF_GET_DATA_RETRIES: Final = "get_data_retries"

# Defaults (from pyasic.settings defaults)
DEFAULT_SCAN_INTERVAL: Final = 20  # seconds
DEFAULT_RPC_TIMEOUT: Final = 5
DEFAULT_PING_TIMEOUT: Final = 3
DEFAULT_PING_RETRIES: Final = 1
DEFAULT_GET_DATA_RETRIES: Final = 1

# Legacy UI config (deprecated, but kept for migration)
CONF_USE_DEFAULTS: Final = "use_defaults"
CONF_RPC_PASSWORD: Final = "rpc_password"
CONF_API_TIMEOUT: Final = "api_timeout"