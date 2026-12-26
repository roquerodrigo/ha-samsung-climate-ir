"""Command that brings the air conditioner to a state."""

from typing import TYPE_CHECKING

from ..protocol import (
    SamsungAcCommand,
    SamsungAcFanSpecial,
    SamsungAcFanSpeed,
    SamsungAcSwing,
)

if TYPE_CHECKING:
    from ..models import SamsungClimateIrUnitState


def build_command(state: SamsungClimateIrUnitState) -> SamsungAcCommand:
    """Return the command that carries the whole state."""
    fan = state.fan
    swing = SamsungAcSwing.BOTH if state.swing else SamsungAcSwing.OFF
    fan_special = SamsungAcFanSpecial.OFF
    if state.wind_free:
        fan = SamsungAcFanSpeed.AUTO
        swing = SamsungAcSwing.OFF
        fan_special = SamsungAcFanSpecial.WIND_FREE
    elif fan is SamsungAcFanSpeed.TURBO:
        fan_special = SamsungAcFanSpecial.POWERFUL
    return SamsungAcCommand(
        power=state.power,
        mode=state.mode,
        temperature=int(state.temperature),
        fan=fan,
        swing=swing,
        fan_special=fan_special,
        display=state.display,
    )
