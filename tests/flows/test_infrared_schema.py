import probatio
import pytest

from custom_components.samsung_climate_ir.flows import build_infrared_schema

from ..conftest import EMITTER_ENTITY_ID, RECEIVER_ENTITY_ID


async def test_the_modes_have_a_default(hass, infrared_blaster):
    data = build_infrared_schema(hass)({"emitter_entity_id": EMITTER_ENTITY_ID})
    assert data == {
        "emitter_entity_id": EMITTER_ENTITY_ID,
        "hvac_modes": ["cool", "dry", "fan_only", "heat"],
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"hvac_modes": []},
        {"hvac_modes": ["heat_cool"]},
        {"emitter_entity_id": RECEIVER_ENTITY_ID},
        {"receiver_entity_id": EMITTER_ENTITY_ID},
    ],
)
async def test_what_the_form_refuses(hass, infrared_blaster, changes):
    data = {"emitter_entity_id": EMITTER_ENTITY_ID, "hvac_modes": ["cool"], **changes}
    with pytest.raises(probatio.Invalid):
        build_infrared_schema(hass)(data)
