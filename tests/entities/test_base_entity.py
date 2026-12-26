import asyncio

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.samsung_climate_ir.protocol import (
    SamsungAcFanSpeed,
    SamsungAcMode,
)

from ..conftest import CLIMATE_ENTITY_ID, EMITTER_ENTITY_ID, SWITCH_ENTITY_ID

COMMANDS = {
    "turn_on": {},
    "set_hvac_mode": {"hvac_mode": "heat"},
    "turn_off": {},
    "set_temperature": {"temperature": 27},
    "set_fan_mode": {"fan_mode": "high"},
    "set_swing_mode": {"swing_mode": "on"},
    "set_preset_mode": {"preset_mode": "wind_free"},
}


@pytest.fixture
def command(climate_call, switch_call):
    async def command(name) -> None:
        if name == "display":
            await switch_call("turn_on")
        else:
            await climate_call(name, **COMMANDS[name])

    return command


@pytest.fixture
async def unit_on(loaded_entry, command):
    """Return the unit after it was turned on."""
    await command("turn_on")
    return loaded_entry.runtime_data.unit


@pytest.mark.parametrize("name", [*list(COMMANDS)[1:], "display"])
async def test_a_command_that_fails_leaves_the_state_alone(
    hass, unit_on, command, infrared_blaster, name
):
    before = unit_on.state
    climate = hass.states.get(CLIMATE_ENTITY_ID)
    display = hass.states.get(SWITCH_ENTITY_ID)

    infrared_blaster.emitter.failure = HomeAssistantError("no answer")
    with pytest.raises(HomeAssistantError) as raised:
        await command(name)
    assert raised.value.translation_domain == "samsung_climate_ir"
    assert raised.value.translation_key == "command_failed"
    assert raised.value.translation_placeholders == {"error": "no answer"}
    assert unit_on.state == before
    assert hass.states.get(CLIMATE_ENTITY_ID) == climate
    assert hass.states.get(SWITCH_ENTITY_ID) == display

    infrared_blaster.emitter.failure = None
    await command(name)
    assert unit_on.state != before


async def test_the_unit_stays_off_after_it_failed_to_turn_on(
    hass, loaded_entry, command, infrared_blaster
):
    infrared_blaster.emitter.failure = HomeAssistantError("no answer")
    with pytest.raises(HomeAssistantError):
        await command("turn_on")
    infrared_blaster.emitter.failure = None
    await command("set_fan_mode")
    assert infrared_blaster.emitter.commands == []
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "off"


async def test_an_emitter_that_times_out_is_reported(
    unit_on, command, infrared_blaster
):
    before = unit_on.state
    infrared_blaster.emitter.failure = TimeoutError()
    with pytest.raises(HomeAssistantError) as raised:
        await command("set_fan_mode")
    assert raised.value.translation_key == "command_failed"
    assert raised.value.translation_placeholders == {"error": "no answer in time"}
    assert unit_on.state == before


async def test_a_command_cancelled_while_sending_is_assumed_sent(
    hass, unit_on, command, infrared_blaster
):
    infrared_blaster.emitter.may_send.clear()
    sending = asyncio.create_task(command("set_hvac_mode"))
    await asyncio.sleep(0.01)
    sending.cancel()
    with pytest.raises(asyncio.CancelledError):
        await sending
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "heat"

    infrared_blaster.emitter.may_send.set()
    await command("set_fan_mode")
    assert infrared_blaster.emitter.commands[-1].mode is SamsungAcMode.HEAT


async def test_a_command_cancelled_while_waiting_changes_nothing(
    hass, unit_on, command, infrared_blaster
):
    infrared_blaster.emitter.may_send.clear()
    sending = asyncio.create_task(command("set_hvac_mode"))
    await asyncio.sleep(0.01)
    waiting = asyncio.create_task(command("display"))
    await asyncio.sleep(0.01)
    waiting.cancel()
    infrared_blaster.emitter.may_send.set()
    await asyncio.gather(sending, waiting, return_exceptions=True)
    assert (unit_on.state.mode, unit_on.state.display) == (SamsungAcMode.HEAT, False)


async def test_an_emitter_that_is_gone_is_reported(hass, unit_on, command):
    await hass.data["infrared"].async_remove_entity(EMITTER_ENTITY_ID)
    hass.states.async_set(EMITTER_ENTITY_ID, "unknown")
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError) as raised:
        await command("set_fan_mode")
    assert raised.value.translation_key == "command_failed"


async def test_a_command_waits_for_the_one_being_sent(
    unit_on, command, infrared_blaster
):
    async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
        infrared_blaster.emitter.may_send.clear()
        tasks.create_task(command("set_hvac_mode"))
        await asyncio.sleep(0.01)
        tasks.create_task(command("display"))
        tasks.create_task(command("set_fan_mode"))
        await asyncio.sleep(0.01)
        mode_while_sending = unit_on.state.mode
        infrared_blaster.emitter.may_send.set()
    assert mode_while_sending is SamsungAcMode.COOL
    _, *commands = infrared_blaster.emitter.commands
    assert [sent.mode for sent in commands] == [SamsungAcMode.HEAT] * 3
    assert commands[-1].display is True
    assert commands[-1].fan is SamsungAcFanSpeed.HIGH


async def test_a_command_is_not_built_on_the_one_that_failed(
    unit_on, command, infrared_blaster
):
    infrared_blaster.emitter.may_send.clear()
    infrared_blaster.emitter.failure = HomeAssistantError("no answer")
    results = asyncio.gather(
        command("set_hvac_mode"), command("display"), return_exceptions=True
    )
    await asyncio.sleep(0.01)
    infrared_blaster.emitter.fail_once = True
    infrared_blaster.emitter.may_send.set()
    failure, success = await results
    assert isinstance(failure, HomeAssistantError)
    assert success is None
    sent = infrared_blaster.emitter.commands[-1]
    assert (sent.mode, sent.display) == (SamsungAcMode.COOL, True)
