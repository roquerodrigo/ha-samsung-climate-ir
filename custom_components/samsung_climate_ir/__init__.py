"""Samsung Climate IR integration for Home Assistant."""

from typing import TYPE_CHECKING, cast

from homeassistant.components.climate import HVACMode
from homeassistant.const import Platform

from .models import SamsungClimateIrData, SamsungClimateIrUnitState
from .modes import HVAC_MODE_TO_PROTOCOL
from .unit import SamsungClimateIrUnitController

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import SamsungClimateIrConfigData, SamsungClimateIrConfigEntry

PLATFORMS: tuple[Platform, ...] = (Platform.CLIMATE, Platform.SWITCH)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SamsungClimateIrConfigEntry,
) -> bool:
    """Set up Samsung Climate IR from a config entry."""
    config = cast("SamsungClimateIrConfigData", entry.data)
    first_mode = HVAC_MODE_TO_PROTOCOL[HVACMode(config["hvac_modes"][0])]
    entry.runtime_data = SamsungClimateIrData(
        unit=SamsungClimateIrUnitController(SamsungClimateIrUnitState(mode=first_mode)),
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: SamsungClimateIrConfigEntry,
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
