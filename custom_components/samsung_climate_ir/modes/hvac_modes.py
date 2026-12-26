"""HVAC modes of Home Assistant and their values in the Samsung protocol."""

from homeassistant.components.climate import HVACMode

from ..protocol import SamsungAcMode

HVAC_MODE_TO_PROTOCOL: dict[HVACMode, SamsungAcMode] = {
    HVACMode.AUTO: SamsungAcMode.AUTO,
    HVACMode.COOL: SamsungAcMode.COOL,
    HVACMode.DRY: SamsungAcMode.DRY,
    HVACMode.FAN_ONLY: SamsungAcMode.FAN,
    HVACMode.HEAT: SamsungAcMode.HEAT,
}
PROTOCOL_TO_HVAC_MODE: dict[SamsungAcMode, HVACMode] = {
    mode: hvac_mode for hvac_mode, mode in HVAC_MODE_TO_PROTOCOL.items()
}
