"""State a command of the remote leaves the air conditioner in."""

from typing import TYPE_CHECKING

from ..models import SamsungClimateIrUnitState
from ..protocol import SamsungAcFanSpecial, SamsungAcFanSpeed, SamsungAcSwing

if TYPE_CHECKING:
    from ..protocol import SamsungAcCommand


def read_command(
    state: SamsungClimateIrUnitState,
    command: SamsungAcCommand,
) -> SamsungClimateIrUnitState:
    """Return the state after a command, which keeps the mode when it turns off."""
    fan = command.fan
    if command.fan_special is SamsungAcFanSpecial.POWERFUL:
        fan = SamsungAcFanSpeed.TURBO
    elif fan is SamsungAcFanSpeed.AUTO_ALTERNATE:
        fan = SamsungAcFanSpeed.AUTO
    return SamsungClimateIrUnitState(
        power=command.power,
        mode=command.mode if command.power else state.mode,
        temperature=float(command.temperature),
        fan=fan,
        swing=command.swing is not SamsungAcSwing.OFF,
        wind_free=command.fan_special is SamsungAcFanSpecial.WIND_FREE,
        display=command.display,
    )
