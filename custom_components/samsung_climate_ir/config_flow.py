"""Config flow for samsung_climate_ir."""

from typing import TYPE_CHECKING

from homeassistant.components.infrared import async_get_emitters
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import entity_registry as er

from .const import CONF_EMITTER_ENTITY_ID, DOMAIN
from .flows import build_infrared_schema

if TYPE_CHECKING:
    from .models import SamsungClimateIrConfigData


class SamsungClimateIrFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow for Samsung Climate IR."""

    VERSION = 1

    # Home Assistant declares ``dict[str, Any] | None`` for the input of the
    # steps; the narrower type is what the form schema guarantees.
    async def async_step_user(  # type: ignore[override]
        self,
        user_input: SamsungClimateIrConfigData | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if not async_get_emitters(self.hass):
            return self.async_abort(reason="no_emitter_entities")
        if user_input is not None:
            self._abort_if_emitter_is_taken(user_input)
            return self.async_create_entry(
                title=self._entry_title(user_input),
                data=user_input,
            )
        return self.async_show_form(
            step_id="user",
            data_schema=build_infrared_schema(self.hass),
        )

    async def async_step_reconfigure(
        self,
        user_input: SamsungClimateIrConfigData | None = None,
    ) -> ConfigFlowResult:
        """Edit the infrared entities and the modes of an existing entry."""
        if not async_get_emitters(self.hass):
            return self.async_abort(reason="no_emitter_entities")
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            self._abort_if_emitter_is_taken(user_input)
            return self.async_update_reload_and_abort(
                entry,
                title=self._entry_title(user_input),
                data=user_input,
            )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                build_infrared_schema(self.hass),
                entry.data,
            ),
        )

    def _abort_if_emitter_is_taken(
        self,
        user_input: SamsungClimateIrConfigData,
    ) -> None:
        """Abort when another entry already sends through the emitter."""
        self._async_abort_entries_match(
            {CONF_EMITTER_ENTITY_ID: user_input["emitter_entity_id"]},
        )

    def _entry_title(self, user_input: SamsungClimateIrConfigData) -> str:
        """Return the title that tells the entries apart, by their emitter."""
        entity_id = user_input["emitter_entity_id"]
        entity = er.async_get(self.hass).async_get(entity_id)
        name = (entity.name or entity.original_name) if entity else None
        return f"Samsung AC via {name or entity_id}"
