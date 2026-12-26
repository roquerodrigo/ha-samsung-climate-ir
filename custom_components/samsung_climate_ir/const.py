"""Constants for samsung_climate_ir."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "samsung_climate_ir"

CONF_EMITTER_ENTITY_ID = "emitter_entity_id"
CONF_RECEIVER_ENTITY_ID = "receiver_entity_id"
CONF_HVAC_MODES = "hvac_modes"

FAN_TURBO = "turbo"
PRESET_WIND_FREE = "wind_free"
