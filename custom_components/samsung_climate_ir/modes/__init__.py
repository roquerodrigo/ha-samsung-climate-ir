"""Climate modes of Home Assistant and their values in the Samsung protocol."""

from .fan_modes import FAN_MODE_TO_PROTOCOL, PROTOCOL_TO_FAN_MODE
from .hvac_modes import HVAC_MODE_TO_PROTOCOL, PROTOCOL_TO_HVAC_MODE

__all__ = [
    "FAN_MODE_TO_PROTOCOL",
    "HVAC_MODE_TO_PROTOCOL",
    "PROTOCOL_TO_FAN_MODE",
    "PROTOCOL_TO_HVAC_MODE",
]
