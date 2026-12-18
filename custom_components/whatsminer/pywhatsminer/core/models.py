from dataclasses import dataclass
from typing import List
from typing import Optional
from dataclasses_json import dataclass_json

from datetime import datetime, timedelta


@dataclass_json
@dataclass
class Summary:
    elapsed: int
    mhs_av: float
    mhs_1m: float
    mhs_15m: float
    hs_rt: float
    freq_avg: int
    fan_speed_in: int
    fan_speed_out: int
    power: float
    power_rate: float
    pool_rejected_percent: float
    uptime: timedelta
    target_freq: int
    env_temp: float
    power_mode: str
    factory_ghs: int
    power_limit: int
    chip_temp_min: float
    chip_temp_max: float
    chip_temp_avg: float
    btminer_fast_boot: str
    hash_stable: bool
    hash_stable_cost_seconds: int
    when: int
    debug: bool
    status: str

    # Опциональные (могут отсутствовать)
    mhs_5s: Optional[float] = None
    mhs_5m: Optional[float] = None
    accepted: Optional[int] = None
    rejected: Optional[int] = None
    total_mh: Optional[float] = None
    temperature: Optional[float] = None
    pool_stale_percent: Optional[float] = None
    target_mhs: Optional[float] = None
    upfreq_complete: Optional[bool] = None
 #   when: Optional[datetime] = None
 #   status: Optional[str] = None


# TODO: Validate models, maybe incorrect. Needs some tests.
@dataclass_json
@dataclass
class Status:
    mineroff: bool
    mineroff_reason: str
    mineroff_time: datetime
    firmware_version: str
    power_mode: str
    power_limit_set: str
    hash_percent: str
    fast_mining: bool
    fast_hash: bool
    when: int

    status: Optional[str] = None

@dataclass_json
@dataclass
class PSU:
    name: str
    hw_version: str
    sw_version: str
    model: str
    enabled: bool
    iin: int
    vin: int
    pin: int
    fan_speed: int
    serial_no: str
    vendor: int
    temp0: float
    version: int

@dataclass_json
@dataclass
class Api:
    version: str
    firmware_version: str
    platform: str
    chip: str


@dataclass_json
@dataclass
class DevDetail:
    id: int
    name: str
    driver: str
    kernel: str
    model: str


@dataclass_json
@dataclass
class DevDetails:
    details: List[DevDetail]


@dataclass_json
@dataclass
class Dev:
    asc: int
    slot: int
    enabled: bool
    is_alive: bool
    temperature: float
    chip_frequency: int
    mhs_av: float
    mhs_5s: float
    mhs_1m: float
    mhs_5m: float
    mhs_15m: float
    hs_rate: float
    factory_ghs: int
    upfreq_complete: bool
    effective_chips: int
    pcb_serial_no: str
    chip_data: str
    chip_temp_min: float
    chip_temp_max: float
    chip_temp_avg: float
    chip_vol_diff: int


@dataclass_json
@dataclass
class Devs:
    devs: List[Dev]


@dataclass_json
@dataclass
class Pool:
    id: int
    url: str
    is_alive: bool
    priority: int
    quota: int
    getworks: int
    accepted: int
    rejected: int
    works: int
    discarded: int
    stale: int
    get_failures: int
    remote_failures: int
    user: str
    last_share_time: datetime
    stratum_is_active: bool
    stratum_difficulty: float
    pool_rejected_percent: float
    pool_stale_percent: float
    bad_works: int
    current_block_height: int
    current_block_version: int
    to_remove: bool


@dataclass_json
@dataclass
class Pools:
    pools: List[Pool]


@dataclass_json
@dataclass
class Info:
    ntp: List[str] # None = None
    ip: str # None = None
    proto: str # None = None
    netmask: str # None = None
    gateway: str # None = None
    dns: str # None = None
    hostname: str # None = None
    mac: str # None = None
    ledstat: str # None = None
    minersn: str # None = None
    powersn: str # None = None


@dataclass_json
@dataclass
class ErrorCode:
    code: int
    appeared_at: datetime


@dataclass_json
@dataclass
class Errors:
    codes = List[ErrorCode]
