"""
Changes to the state of the air conditioner, with what each one implies.

WindFree diffuses the air through a closed louver with the fan on auto. The
remote enforces it both ways: turning WindFree on resets the fan and swing, and
whatever contradicts it turns it off.
"""

from dataclasses import replace
from typing import TYPE_CHECKING

from ..protocol import SamsungAcFanSpeed, SamsungAcMode

if TYPE_CHECKING:
    from ..models import SamsungClimateIrUnitState

WIND_FREE_INCOMPATIBLE_MODES = frozenset({SamsungAcMode.HEAT, SamsungAcMode.FAN})


def switched_to(
    state: SamsungClimateIrUnitState,
    mode: SamsungAcMode | None,
) -> SamsungClimateIrUnitState:
    """Return the state turned on in a mode, or turned off when there is none."""
    if mode is None:
        return replace(state, power=False)
    return replace(
        state,
        power=True,
        mode=mode,
        wind_free=state.wind_free and mode not in WIND_FREE_INCOMPATIBLE_MODES,
    )


def with_fan(
    state: SamsungClimateIrUnitState,
    fan: SamsungAcFanSpeed,
) -> SamsungClimateIrUnitState:
    """Return the state with another fan speed."""
    return replace(
        state,
        fan=fan,
        wind_free=state.wind_free and fan is SamsungAcFanSpeed.AUTO,
    )


def with_swing(
    state: SamsungClimateIrUnitState,
    *,
    swing: bool,
) -> SamsungClimateIrUnitState:
    """Return the state with swing on or off."""
    return replace(state, swing=swing, wind_free=state.wind_free and not swing)


def with_wind_free(
    state: SamsungClimateIrUnitState,
    *,
    wind_free: bool,
) -> SamsungClimateIrUnitState:
    """Return the state with WindFree on or off."""
    if not wind_free:
        return replace(state, wind_free=False)
    return replace(state, wind_free=True, fan=SamsungAcFanSpeed.AUTO, swing=False)
