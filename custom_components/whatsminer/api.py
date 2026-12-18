# custom_components/whatsminer/api.py
import asyncio
import logging
from typing import Any, Dict

from .pywhatsminer.client import Client

_LOGGER = logging.getLogger(__name__)


class WhatsminerAPI:
    def __init__(self, host: str, port: int = 4028, password: str | None = None):
        # ❗ Клиент создаётся ЗДЕСЬ — синхронно, но в HA это вызовется в executor
        # → поэтому делаем ленивую инициализацию через _client_factory
        self._host = host
        self._port = port
        self._password = password
        self._client = None

    def _get_client(self):
        """Синхронный фабричный метод — безопасен для run_in_executor."""
        if self._client is None:
            self._client = Client(ip=self._host, port=self._port, password=self._password)
        return self._client

    # === Все методы — async для HA, но вызывают синхронный клиент в executor ===

    async def get_summary(self) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.System.get_summary)

    async def get_status(self) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.System.get_status)

    async def get_psu(self) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.Power.get_psu)

    async def set_power_mode(self, mode: str) -> None:
        mode = mode.lower()
        if mode not in ("low", "normal", "high"):
            raise ValueError(f"Invalid power mode: {mode}")
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        await loop.run_in_executor(None, client.Power.switch_mode, mode)

    async def set_target_frequency(self, offset_percent: int) -> None:
        if not -100 <= offset_percent <= 100:
            raise ValueError("Offset must be between -100 and 100")
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        await loop.run_in_executor(None, client.Config.set_target_frequency, offset_percent)

    async def get_current_power_mode(self) -> str:
        status = await self.get_status()
        mode = getattr(status, "power_mode", "normal")
        return mode.lower() if isinstance(mode, str) else "normal"

    async def get_current_frequency_percent(self) -> int:
        status = await self.get_status()
        raw = getattr(status, "hash_percent", "0")
        try:
            return int(raw)
        except (ValueError, TypeError):
            return 0

    async def get_freq_avg(self) -> float:
        summary = await self.get_summary()
        return getattr(summary, "freq_avg", 0.0)

    # === Новые команды (ваш запрос) ===

    async def power_on(self) -> dict:
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.Power.on)

    async def power_off(self) -> dict:
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.Power.off)

    async def enable_btminer_init(self) -> dict:
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.Config.enable_btminer_init)

    async def disable_btminer_init(self) -> dict:
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.Config.disable_btminer_init)

    async def adjust_power_limit(self, watts: int) -> dict:
        if not (0 <= watts <= 99999):
            raise ValueError("Power limit must be 0–99999 W (per API §3.26)")
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.Power.adjust_limit, watts)

    async def reboot(self) -> dict:
        # === Reboot the miner's control board (full system reboot). ===
        loop = asyncio.get_running_loop()
        client = await loop.run_in_executor(None, self._get_client)
        return await loop.run_in_executor(None, client.System.reboot)

    async def get_error_code(self) -> dict:
        try:
            loop = asyncio.get_running_loop()
            client = await loop.run_in_executor(None, self._get_client)
            raw_data = await loop.run_in_executor(None, client.System.get_error_codes)
            _LOGGER.debug("Raw response from /get_error_code: %s", raw_data)
            return raw_data
        except Exception as e:
            _LOGGER.error("Failed to get error code from ASIC: %s", e, exc_info=True)
            return {"error": str(e)}

    # === Свойства для совместимости с вашим switch/number (не обязательны) ===
    @property
    def power(self):
        return self._get_client().Power

    @property
    def system(self):
        return self._get_client().System