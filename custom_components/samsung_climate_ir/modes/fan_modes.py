"""Fan modes of Home Assistant and their values in the Samsung protocol."""

from homeassistant.components.climate import FAN_AUTO, FAN_HIGH, FAN_LOW, FAN_MEDIUM

from ..const import FAN_TURBO
from ..protocol import SamsungAcFanSpeed

FAN_MODE_TO_PROTOCOL: dict[str, SamsungAcFanSpeed] = {
    FAN_AUTO: SamsungAcFanSpeed.AUTO,
    FAN_LOW: SamsungAcFanSpeed.LOW,
    FAN_MEDIUM: SamsungAcFanSpeed.MEDIUM,
    FAN_HIGH: SamsungAcFanSpeed.HIGH,
    FAN_TURBO: SamsungAcFanSpeed.TURBO,
}
PROTOCOL_TO_FAN_MODE: dict[SamsungAcFanSpeed, str] = {
    speed: fan_mode for fan_mode, speed in FAN_MODE_TO_PROTOCOL.items()
}
