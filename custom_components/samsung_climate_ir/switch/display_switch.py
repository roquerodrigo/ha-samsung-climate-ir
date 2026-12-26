"""Switch of the panel light of the air conditioner."""

from dataclasses import replace
from typing import override

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON, EntityCategory

from ..entities import SamsungClimateIrEntity


class SamsungClimateIrDisplaySwitch(SamsungClimateIrEntity, SwitchEntity):
    """
    Panel light of the air conditioner.

    The protocol has no command for the display alone: toggling it sends the whole
    state again, or waits for the next frame while the air conditioner is off.
    """

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "display"

    @property
    @override
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self._entry_id}_display"

    @property
    @override
    def is_on(self) -> bool:
        """Return whether the panel light is assumed on."""
        return self._unit.state.display

    @override
    async def async_added_to_hass(self) -> None:
        """Restore the display."""
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is not None:
            self._unit.async_replace(
                replace(self._unit.state, display=last_state.state == STATE_ON),
            )

    @override
    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the panel light on."""
        await self._async_change_unit(lambda state: replace(state, display=True))

    @override
    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the panel light off."""
        await self._async_change_unit(lambda state: replace(state, display=False))
