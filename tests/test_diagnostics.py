import json

from homeassistant.config_entries import ConfigEntryState

from custom_components.samsung_climate_ir.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import (
    CLIMATE_ENTITY_ID,
    EMITTER_ENTITY_ID,
    RECEIVER_ENTITY_ID,
    SWITCH_ENTITY_ID,
)


async def test_diagnostics_of_a_loaded_entry(
    hass, loaded_entry_with_receiver, climate_call, infrared_blaster
):
    await climate_call("set_hvac_mode", hvac_mode="heat")
    diagnostics = await async_get_config_entry_diagnostics(
        hass, loaded_entry_with_receiver
    )
    assert diagnostics == {
        "version": 1,
        "data": {
            "emitter_entity_id": "**REDACTED**",
            "receiver_entity_id": "**REDACTED**",
            "hvac_modes": ["cool", "heat", "dry", "fan_only"],
        },
        "emitter_available": True,
        "receiver_available": True,
        "unit": {
            "mode": "HEAT",
            "power": True,
            "temperature": 22.0,
            "fan": "AUTO",
            "swing": False,
            "wind_free": False,
            "display": False,
        },
    }
    dump = json.dumps(diagnostics)
    identifiers = [
        loaded_entry_with_receiver.entry_id,
        loaded_entry_with_receiver.title,
        *(EMITTER_ENTITY_ID, RECEIVER_ENTITY_ID, CLIMATE_ENTITY_ID, SWITCH_ENTITY_ID),
    ]
    assert not [identifier for identifier in identifiers if identifier in dump]


async def test_diagnostics_tell_that_the_emitter_is_offline(
    hass, loaded_entry, infrared_blaster
):
    infrared_blaster.emitter.set_online(online=False)
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["emitter_available"] is False
    assert diagnostics["receiver_available"] is None


async def test_diagnostics_of_an_entry_that_failed_to_load(hass, add_entry):
    entry = await add_entry(hvac_modes=["unsupported"])
    assert entry.state is ConfigEntryState.SETUP_ERROR
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["unit"] is None
