"""Base entity for samsung_climate_ir."""

from typing import TYPE_CHECKING, cast, override

from homeassistant.components.infrared import InfraredEmitterConsumerEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity

from ..const import DOMAIN

if TYPE_CHECKING:
    from collections.abc import Callable

    from ..models import (
        SamsungClimateIrConfigData,
        SamsungClimateIrConfigEntry,
        SamsungClimateIrUnitState,
    )


class SamsungClimateIrEntity(InfraredEmitterConsumerEntity, RestoreEntity):
    """
    Entity that shows and changes a part of the state of the air conditioner.

    The state is assumed, because infrared only goes one way, and restored after a
    restart, because it cannot be read back.
    """

    _attr_assumed_state = True
    _attr_has_entity_name = True

    def __init__(self, entry: SamsungClimateIrConfigEntry) -> None:
        """Initialize with the emitter and the unit of the entry."""
        config = cast("SamsungClimateIrConfigData", entry.data)
        self._entry_id = entry.entry_id
        self._infrared_emitter_entity_id = config["emitter_entity_id"]
        self._unit = entry.runtime_data.unit

    @property
    @override
    def device_info(self) -> DeviceInfo:
        """Return the single device of the entry."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name="Samsung AC IR",
            manufacturer="Samsung",
        )

    @override
    async def async_added_to_hass(self) -> None:
        """Follow the changes made through the other entities and the remote."""
        await super().async_added_to_hass()
        self.async_on_remove(self._unit.async_add_listener(self.async_write_ha_state))

    async def _async_change_unit(
        self,
        change: Callable[[SamsungClimateIrUnitState], SamsungClimateIrUnitState],
        *,
        send_while_off: bool = False,
    ) -> None:
        """Send a change, which leaves the state alone when it fails."""
        try:
            await self._unit.async_change(
                change,
                self._send_command,
                send_while_off=send_while_off,
            )
        except (HomeAssistantError, TimeoutError) as error:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(error) or "no answer in time"},
            ) from error
