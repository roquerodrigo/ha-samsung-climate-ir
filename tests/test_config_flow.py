import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.samsung_climate_ir.const import DOMAIN

from .conftest import (
    CLIMATE_ENTITY_ID,
    CONFIG_DATA,
    EMITTER_ENTITY_ID,
    RECEIVER_ENTITY_ID,
)

USER_INPUT = {"emitter_entity_id": EMITTER_ENTITY_ID, "hvac_modes": ["cool", "heat"]}


@pytest.fixture
def user_flow(hass):
    async def user_flow(user_input):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"
        return await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=user_input
        )

    return user_flow


@pytest.fixture
def reconfigure(hass):
    async def reconfigure(entry, user_input):
        result = await entry.start_reconfigure_flow(hass)
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "reconfigure"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=user_input
        )
        await hass.async_block_till_done()
        return result

    return reconfigure


async def test_user_flow_aborts_without_an_emitter(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_emitter_entities"


@pytest.mark.parametrize("receiver", [{}, {"receiver_entity_id": RECEIVER_ENTITY_ID}])
async def test_user_flow_creates_the_entry(infrared_blaster, user_flow, receiver):
    result = await user_flow(USER_INPUT | receiver)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Samsung AC via Emitter"
    assert result["data"] == USER_INPUT | receiver


async def test_the_title_uses_the_name_the_user_gave_the_emitter(
    hass, infrared_blaster, user_flow
):
    er.async_get(hass).async_update_entity(EMITTER_ENTITY_ID, name="Test blaster")
    result = await user_flow(USER_INPUT)
    assert result["title"] == "Samsung AC via Test blaster"


async def test_user_flow_aborts_when_the_emitter_is_taken(loaded_entry, user_flow):
    result = await user_flow(USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_sets_the_loaded_entry_up_again_once(
    hass, loaded_entry, reconfigure
):
    setups = []
    loaded_entry.async_on_state_change(
        lambda: (
            setups.append(loaded_entry.state)
            if loaded_entry.state is ConfigEntryState.LOADED
            else None
        )
    )
    result = await reconfigure(loaded_entry, USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert loaded_entry.data == USER_INPUT
    assert setups == [ConfigEntryState.LOADED]
    modes = hass.states.get(CLIMATE_ENTITY_ID).attributes["hvac_modes"]
    assert modes == ["off", "cool", "heat"]


async def test_reconfigure_can_drop_the_receiver(
    loaded_entry_with_receiver, reconfigure
):
    await reconfigure(loaded_entry_with_receiver, USER_INPUT)
    assert "receiver_entity_id" not in loaded_entry_with_receiver.data


async def test_reconfigure_aborts_when_the_emitter_is_taken(
    hass, loaded_entry, reconfigure
):
    data = CONFIG_DATA | {"emitter_entity_id": "infrared.other_emitter"}
    other = MockConfigEntry(domain=DOMAIN, data=data)
    other.add_to_hass(hass)
    result = await reconfigure(other, USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert other.data == data


async def test_reconfigure_aborts_without_an_emitter(hass):
    entry = MockConfigEntry(domain=DOMAIN, data=CONFIG_DATA)
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_emitter_entities"
