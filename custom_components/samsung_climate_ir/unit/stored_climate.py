"""What the climate entity stores to bring its state back after a restart."""

from dataclasses import replace
from typing import TYPE_CHECKING

from homeassistant.components.climate import (
    ATTR_FAN_MODE,
    ATTR_HVAC_MODE,
    ATTR_PRESET_MODE,
    ATTR_SWING_MODE,
    PRESET_NONE,
    SWING_OFF,
    SWING_ON,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE

from ..const import PRESET_WIND_FREE
from ..modes import FAN_MODE_TO_PROTOCOL, HVAC_MODE_TO_PROTOCOL

if TYPE_CHECKING:
    from collections.abc import Collection

    from ..models import JsonObject, SamsungClimateIrUnitState


def restore_climate(
    state: SamsungClimateIrUnitState,
    stored: JsonObject,
    hvac_modes: Collection[HVACMode],
) -> SamsungClimateIrUnitState:
    """Return the state with what was stored, skipping what is missing or invalid."""
    if (hvac_mode := stored.get(ATTR_HVAC_MODE)) in hvac_modes:
        mode = HVAC_MODE_TO_PROTOCOL.get(HVACMode(str(hvac_mode)))
        state = replace(
            state,
            power=mode is not None,
            mode=state.mode if mode is None else mode,
        )
    if (fan := FAN_MODE_TO_PROTOCOL.get(str(stored.get(ATTR_FAN_MODE)))) is not None:
        state = replace(state, fan=fan)
    if (swing_mode := stored.get(ATTR_SWING_MODE)) in (SWING_OFF, SWING_ON):
        state = replace(state, swing=swing_mode == SWING_ON)
    if (preset_mode := stored.get(ATTR_PRESET_MODE)) in (PRESET_NONE, PRESET_WIND_FREE):
        state = replace(state, wind_free=preset_mode == PRESET_WIND_FREE)
    if (temperature := stored.get(ATTR_TEMPERATURE)) is not None:
        state = replace(state, temperature=float(str(temperature)))
    return state
