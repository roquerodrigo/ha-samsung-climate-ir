"""Restarts of Home Assistant, through what is written to its storage."""

import pytest
from homeassistant.core import State
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
from pytest_homeassistant.common import (
    async_mock_load_restore_state_from_storage,
    async_mock_restore_state_shutdown_restart,
    mock_restore_cache,
    mock_restore_cache_with_extra_data,
)

from custom_components.samsung_climate_ir.models import SamsungClimateIrUnitState
from custom_components.samsung_climate_ir.protocol import (
    SamsungAcFanSpeed,
    SamsungAcMode,
)

from .conftest import CLIMATE_ENTITY_ID, SWITCH_ENTITY_ID


@pytest.fixture
def restart(hass, hass_storage):
    """Set the entry up again from what is on disk, not from what is in memory."""

    async def restart(entry) -> SamsungClimateIrUnitState:
        await async_mock_restore_state_shutdown_restart(hass)
        await hass.config_entries.async_unload(entry.entry_id)
        await async_mock_load_restore_state_from_storage(hass)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        return entry.runtime_data.unit.state

    return restart


@pytest.fixture
async def heating_entry(loaded_entry, climate_call, switch_call):
    """Return the entry with every part of the state changed."""
    await climate_call("set_temperature", temperature=27, hvac_mode="heat")
    await climate_call("set_fan_mode", fan_mode="high")
    await climate_call("set_swing_mode", swing_mode="on")
    await switch_call("turn_on")
    return loaded_entry


@pytest.mark.parametrize("online", [True, False])
async def test_the_state_survives_whether_the_emitter_is_online_or_not(
    hass, heating_entry, infrared_blaster, restart, online
):
    infrared_blaster.emitter.set_online(online=online)
    await hass.async_block_till_done()
    assert await restart(heating_entry) == SamsungClimateIrUnitState(
        mode=SamsungAcMode.HEAT,
        power=True,
        temperature=27.0,
        fan=SamsungAcFanSpeed.HIGH,
        swing=True,
        display=True,
    )
    infrared_blaster.emitter.set_online(online=True)
    await hass.async_block_till_done()
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "heat"
    assert hass.states.get(SWITCH_ENTITY_ID).state == "on"


async def test_turning_on_after_a_restart_returns_to_the_last_mode(
    loaded_entry, climate_call, infrared_blaster, restart
):
    await climate_call("set_hvac_mode", hvac_mode="dry")
    await climate_call("set_preset_mode", preset_mode="wind_free")
    await climate_call("turn_off")
    state = await restart(loaded_entry)
    assert (state.power, state.mode, state.wind_free) == (
        False,
        SamsungAcMode.DRY,
        True,
    )
    await climate_call("turn_on")
    assert infrared_blaster.emitter.commands[-1].mode is SamsungAcMode.DRY


async def test_a_temperature_in_fahrenheit_is_restored_in_celsius(
    hass, add_entry, climate_call, infrared_blaster
):
    hass.config.units = US_CUSTOMARY_SYSTEM
    state = State(CLIMATE_ENTITY_ID, "cool", {"temperature": 72, "fan_mode": "auto"})
    mock_restore_cache(hass, [state])
    await add_entry()
    assert hass.states.get(CLIMATE_ENTITY_ID).attributes["temperature"] == 72
    await climate_call("set_fan_mode", fan_mode="low")
    assert infrared_blaster.emitter.commands[-1].temperature == 22


async def test_a_temperature_out_of_range_is_not_restored(hass, add_entry):
    mock_restore_cache(hass, [State(CLIMATE_ENTITY_ID, "cool", {"temperature": 162})])
    entry = await add_entry()
    assert entry.runtime_data.unit.state.temperature == 22.0


@pytest.mark.parametrize("stored", ["unavailable", "unknown"])
async def test_nothing_is_made_up_from_an_unavailable_state(hass, add_entry, stored):
    mock_restore_cache(
        hass, [State(CLIMATE_ENTITY_ID, stored), State(SWITCH_ENTITY_ID, stored)]
    )
    entry = await add_entry()
    assert entry.runtime_data.unit.state == SamsungClimateIrUnitState(
        mode=SamsungAcMode.COOL
    )


async def test_extra_data_that_is_not_ours_is_skipped(hass, add_entry):
    mock_restore_cache_with_extra_data(
        hass,
        [
            (State(CLIMATE_ENTITY_ID, "off"), {"other": 1}),
            (State(SWITCH_ENTITY_ID, "off"), {"display": "yes"}),
        ],
    )
    entry = await add_entry()
    assert entry.runtime_data.unit.state == SamsungClimateIrUnitState(
        mode=SamsungAcMode.COOL
    )
