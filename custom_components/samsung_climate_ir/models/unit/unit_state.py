"""State the air conditioner is assumed to have."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ...protocol import SamsungAcFanSpeed

if TYPE_CHECKING:
    from ...protocol import SamsungAcMode


@dataclass(frozen=True, slots=True)
class SamsungClimateIrUnitState:
    """
    State the air conditioner is assumed to have, which is what a frame carries.

    The mode outlives a power off: the frame that turns the unit off carries one
    too, and turning it on without choosing another returns to it.
    """

    mode: SamsungAcMode
    power: bool = False
    temperature: float = 22.0
    fan: SamsungAcFanSpeed = SamsungAcFanSpeed.AUTO
    swing: bool = False
    wind_free: bool = False
    display: bool = False
