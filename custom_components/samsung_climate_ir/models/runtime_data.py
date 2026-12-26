"""Runtime data stored on the config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..unit import SamsungClimateIrUnitController


@dataclass(frozen=True, slots=True)
class SamsungClimateIrData:
    """What a loaded entry of Samsung Climate IR holds."""

    unit: SamsungClimateIrUnitController


type SamsungClimateIrConfigEntry = ConfigEntry[SamsungClimateIrData]
