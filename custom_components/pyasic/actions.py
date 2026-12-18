# custom_components/pyasic_whatsminer/actions.py
from __future__ import annotations

import voluptuous as vol
from homeassistant.const import CONF_DEVICE_ID
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry as er
from homeassistant.helpers.typing import ConfigType
from homeassistant.const import CONF_DEVICE_ID

from .const import DOMAIN

ACTION_TYPES = {
    "start_mining": "Start Mining",
    "stop_mining": "Stop Mining",
    "reboot_miner": "Reboot Miner",
}

async def async_get_actions(hass: HomeAssistant, device_id: str) -> list[dict[str, str]]:
    device_registry = dr.async_get(hass)
    device = device_registry.devices[device_id]
    if device.model and DOMAIN in device.identifiers:
        return [
            {
                "device_id": device_id,
                "domain": DOMAIN,
                "type": action_type,
            }
            for action_type in ACTION_TYPES
        ]
    return []

ACTION_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_DEVICE_ID): cv.string,
        vol.Required("type"): vol.In(ACTION_TYPES),
    }
)

async def async_call_action_from_config(
        hass: HomeAssistant,
        config: ConfigType,
        variables: dict[str, ...],
        context: Context | None,
) -> None:
    device_id = config[CONF_DEVICE_ID]
    action_type = config["type"]

    entity_registry = er.async_get(hass)
    entries = er.async_entries_for_device(entity_registry, device_id)

    miner = None
    for entry in entries:
        if entry.domain == "switch" and entry.unique_id.endswith("_mining"):
            state = hass.states.get(entry.entity_id)
            if state:
                miner = hass.data[DOMAIN].get(entry.unique_id.split("_")[0])
                break

    if not miner or "miner" not in miner:
        raise ValueError("Miner not found for device")

    miner_obj = miner["miner"]

    if action_type == "start_mining":
        await miner_obj.resume_mining()
    elif action_type == "stop_mining":
        await miner_obj.stop_mining()
    elif action_type == "reboot_miner":
        await miner_obj.reboot()
    else:
        raise ValueError(f"Unknown action {action_type}")

    # Trigger refresh
    coordinator = miner["coordinator"]
    await coordinator.async_request_refresh()