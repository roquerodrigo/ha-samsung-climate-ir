from homeassistant.config_entries import ConfigEntryState

from .conftest import CLIMATE_ENTITY_ID, SWITCH_ENTITY_ID


async def test_setup_adds_the_entities(hass, loaded_entry):
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert hass.states.get(CLIMATE_ENTITY_ID) is not None
    assert hass.states.get(SWITCH_ENTITY_ID) is not None


async def test_unload(hass, loaded_entry):
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "unavailable"


async def test_an_unloaded_entry_no_longer_hears_the_remote(
    hass, loaded_entry_with_receiver, infrared_blaster
):
    unit = loaded_entry_with_receiver.runtime_data.unit
    before = unit.state
    await hass.config_entries.async_unload(loaded_entry_with_receiver.entry_id)
    infrared_blaster.receiver.hear("02920F000000F001D2AE71C04BF0")
    assert unit.state == before
