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

from ..const import PRESET_WIND_FREE
from ..modes import (
    FAN_MODE_TO_PROTOCOL,
    HVAC_MODE_TO_PROTOCOL,
    PROTOCOL_TO_FAN_MODE,
    PROTOCOL_TO_HVAC_MODE,
)

if TYPE_CHECKING:
    from collections.abc import Collection

    from ..models import JsonObject, SamsungClimateIrUnitState

LAST_HVAC_MODE = "last_hvac_mode"


def dump_climate(state: SamsungClimateIrUnitState) -> JsonObject:
    """
    Return the modes to store, with the names the attributes give them.

    A state stored without them is read the same way, from its attributes. The mode
    to turn on in is the only one that no attribute shows, while the unit is off.
    """
    mode = PROTOCOL_TO_HVAC_MODE[state.mode].value
    return {
        ATTR_HVAC_MODE: mode if state.power else HVACMode.OFF.value,
        LAST_HVAC_MODE: mode,
        ATTR_FAN_MODE: PROTOCOL_TO_FAN_MODE[state.fan],
        ATTR_SWING_MODE: SWING_ON if state.swing else SWING_OFF,
        ATTR_PRESET_MODE: PRESET_WIND_FREE if state.wind_free else PRESET_NONE,
    }


def restore_climate(
    state: SamsungClimateIrUnitState,
    stored: JsonObject,
    hvac_modes: Collection[HVACMode],
) -> SamsungClimateIrUnitState:
    """Return the state with what was stored, skipping what is missing or invalid."""
    hvac_mode = stored.get(ATTR_HVAC_MODE)
    for name in (stored.get(LAST_HVAC_MODE), hvac_mode):
        if name in hvac_modes and name != HVACMode.OFF:
            state = replace(state, mode=HVAC_MODE_TO_PROTOCOL[HVACMode(str(name))])
    if hvac_mode in hvac_modes:
        state = replace(state, power=hvac_mode != HVACMode.OFF)
    if (fan := FAN_MODE_TO_PROTOCOL.get(str(stored.get(ATTR_FAN_MODE)))) is not None:
        state = replace(state, fan=fan)
    if (swing_mode := stored.get(ATTR_SWING_MODE)) in (SWING_OFF, SWING_ON):
        state = replace(state, swing=swing_mode == SWING_ON)
    if (preset_mode := stored.get(ATTR_PRESET_MODE)) in (PRESET_NONE, PRESET_WIND_FREE):
        state = replace(state, wind_free=preset_mode == PRESET_WIND_FREE)
    return state
