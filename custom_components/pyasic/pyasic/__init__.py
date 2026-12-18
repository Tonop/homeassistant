# custom_components/pyasic/pyasic/__init__.py
# Minimal self-contained __init__.py for local pyasic copy (v0.77.2)

# ✅ Export core functions directly
from .settings import Settings
from .miners.factory import get_miner
from .data import MinerData
from .config import MinerConfig
from .network import MinerNetwork

# ✅ Export miners (optional, but needed for type checks)
from .miners import (
    BaseMiner,
    UnknownMiner,
    # Add specific miners if needed, e.g.:
    # WhatsMiner,
    # Antminer,
)

# ✅ Version (mock, since importlib won't work)
__version__ = "0.77.2"

__all__ = [
    "get_miner",
    "MinerData",
    "MinerConfig",
    "MinerNetwork",
    "settings",
    "BaseMiner",
    "UnknownMiner",
]