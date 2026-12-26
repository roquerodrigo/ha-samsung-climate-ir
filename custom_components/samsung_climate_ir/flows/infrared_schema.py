"""Form schema of the infrared entities and the modes of the unit."""

from typing import TYPE_CHECKING

import probatio
from homeassistant.components.climate import HVACMode
from homeassistant.components.infrared import DOMAIN as INFRARED_DOMAIN
from homeassistant.components.infrared import async_get_emitters, async_get_receivers
from homeassistant.helpers import selector

from ..const import CONF_EMITTER_ENTITY_ID, CONF_HVAC_MODES, CONF_RECEIVER_ENTITY_ID

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

HVAC_MODE_OPTIONS = [
    HVACMode.AUTO.value,
    HVACMode.COOL.value,
    HVACMode.DRY.value,
    HVACMode.FAN_ONLY.value,
    HVACMode.HEAT.value,
]
DEFAULT_HVAC_MODES = [
    HVACMode.COOL.value,
    HVACMode.DRY.value,
    HVACMode.FAN_ONLY.value,
    HVACMode.HEAT.value,
]


def build_infrared_schema(hass: HomeAssistant) -> probatio.Schema:
    """Return the form with the infrared entities available at the moment."""
    return probatio.Schema(
        {
            probatio.Required(CONF_EMITTER_ENTITY_ID): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=INFRARED_DOMAIN,
                    include_entities=async_get_emitters(hass),
                ),
            ),
            probatio.Optional(CONF_RECEIVER_ENTITY_ID): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=INFRARED_DOMAIN,
                    include_entities=async_get_receivers(hass),
                ),
            ),
            probatio.Required(
                CONF_HVAC_MODES,
                default=DEFAULT_HVAC_MODES,
            ): probatio.All(
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=HVAC_MODE_OPTIONS,
                        translation_key=CONF_HVAC_MODES,
                        mode=selector.SelectSelectorMode.LIST,
                        multiple=True,
                    ),
                ),
                probatio.Length(min=1),
            ),
        },
    )
