"""Diagnostics support for samsung_climate_ir."""

from dataclasses import asdict
from typing import TYPE_CHECKING, cast

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE

from .const import CONF_EMITTER_ENTITY_ID, CONF_RECEIVER_ENTITY_ID

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import (
        SamsungClimateIrConfigData,
        SamsungClimateIrConfigEntry,
        SamsungClimateIrDiagnosticsPayload,
    )

TO_REDACT: frozenset[str] = frozenset({CONF_EMITTER_ENTITY_ID, CONF_RECEIVER_ENTITY_ID})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: SamsungClimateIrConfigEntry,
) -> SamsungClimateIrDiagnosticsPayload:
    """
    Return diagnostics without the infrared entities, whose names tell rooms.

    They are also asked for when the setup failed, and the runtime data only
    exists on a loaded entry.
    """
    config = cast("SamsungClimateIrConfigData", entry.data)
    receiver_entity_id = config.get("receiver_entity_id")
    unit = None
    if entry.state is ConfigEntryState.LOADED:
        state = entry.runtime_data.unit.state
        unit = asdict(state) | {"mode": state.mode.name, "fan": state.fan.name}
    return {
        "version": entry.version,
        "data": async_redact_data(entry.data, TO_REDACT),
        "emitter_available": _is_available(hass, config["emitter_entity_id"]),
        "receiver_available": _is_available(hass, receiver_entity_id)
        if receiver_entity_id
        else None,
        "unit": unit,
    }


def _is_available(hass: HomeAssistant, entity_id: str) -> bool:
    """Tell whether an infrared entity is there and online."""
    state = hass.states.get(entity_id)
    return state is not None and state.state != STATE_UNAVAILABLE
