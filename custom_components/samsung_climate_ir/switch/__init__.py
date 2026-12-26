"""Switch platform for samsung_climate_ir."""

from typing import TYPE_CHECKING

from .display_switch import SamsungClimateIrDisplaySwitch

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import SamsungClimateIrConfigEntry

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: SamsungClimateIrConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the display switch of an entry."""
    async_add_entities([SamsungClimateIrDisplaySwitch(entry)])
