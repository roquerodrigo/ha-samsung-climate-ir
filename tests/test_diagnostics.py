from custom_components.samsung_climate_ir.diagnostics import (
    async_get_config_entry_diagnostics,
)
from tests.conftest import CLIMATE_ENTITY_ID, EMITTER_ENTITY_ID, SWITCH_ENTITY_ID


async def test_diagnostics_payload(hass, loaded_entry):
    payload = await async_get_config_entry_diagnostics(hass, loaded_entry)

    assert payload["entry_data"]["emitter_entity_id"] == EMITTER_ENTITY_ID
    entity_ids = {state["entity_id"] for state in payload["entity_states"]}
    assert entity_ids == {CLIMATE_ENTITY_ID, SWITCH_ENTITY_ID}
