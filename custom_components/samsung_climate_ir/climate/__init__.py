"""Climate platform for samsung_climate_ir."""

from typing import TYPE_CHECKING, cast

from .receiver_climate import SamsungClimateIrReceiverClimate
from .unit_climate import SamsungClimateIrClimate

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import SamsungClimateIrConfigData, SamsungClimateIrConfigEntry

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: SamsungClimateIrConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the climate entity of an entry, which has a receiver or not."""
    config = cast("SamsungClimateIrConfigData", entry.data)
    if receiver_entity_id := config.get("receiver_entity_id"):
        async_add_entities([SamsungClimateIrReceiverClimate(entry, receiver_entity_id)])
    else:
        async_add_entities([SamsungClimateIrClimate(entry)])
