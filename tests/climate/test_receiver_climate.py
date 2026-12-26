import asyncio

import pytest

from custom_components.samsung_climate_ir.protocol import (
    SamsungAcCommand,
    SamsungAcFanSpecial,
    SamsungAcFanSpeed,
    SamsungAcMode,
    SamsungAcSwing,
)

from ..conftest import CLIMATE_ENTITY_ID, RECEIVER_ENTITY_ID


@pytest.fixture
def press(hass, infrared_blaster):
    """Press a button of the remote, which sends the whole state."""

    async def press(**fields) -> None:
        command = SamsungAcCommand(
            **{"power": True, "mode": SamsungAcMode.COOL, "temperature": 22, **fields}
        )
        infrared_blaster.receiver.hear_timings(command.get_raw_timings())
        await hass.async_block_till_done()

    return press


async def test_the_remote_changes_the_state(hass, loaded_entry_with_receiver, press):
    await press(
        mode=SamsungAcMode.HEAT,
        temperature=28,
        fan=SamsungAcFanSpeed.HIGH,
        swing=SamsungAcSwing.BOTH,
    )
    state = hass.states.get(CLIMATE_ENTITY_ID)
    assert state.state == "heat"
    assert state.attributes["temperature"] == 28.0
    assert state.attributes["fan_mode"] == "high"
    assert state.attributes["swing_mode"] == "on"


async def test_turning_on_after_the_remote_turned_off_keeps_the_mode(
    hass, loaded_entry_with_receiver, press, climate_call, infrared_blaster
):
    await press(mode=SamsungAcMode.DRY)
    await press(power=False, mode=SamsungAcMode.COOL)
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "off"
    await climate_call("turn_on")
    assert infrared_blaster.emitter.commands[-1].mode is SamsungAcMode.DRY


@pytest.mark.usefixtures("loaded_entry_with_receiver")
@pytest.mark.parametrize(
    ("fields", "attribute", "value"),
    [
        ({"fan_special": SamsungAcFanSpecial.WIND_FREE}, "preset_mode", "wind_free"),
        ({"fan_special": SamsungAcFanSpecial.POWERFUL}, "fan_mode", "turbo"),
        ({"fan": SamsungAcFanSpeed.AUTO_ALTERNATE}, "fan_mode", "auto"),
        ({"swing": SamsungAcSwing.HORIZONTAL}, "swing_mode", "on"),
    ],
)
async def test_what_the_remote_calls_by_another_name(
    hass, press, fields, attribute, value
):
    await press(**fields)
    assert hass.states.get(CLIMATE_ENTITY_ID).attributes[attribute] == value


async def test_another_remote_is_ignored(
    hass, loaded_entry_with_receiver, infrared_blaster
):
    infrared_blaster.receiver.hear_timings([100, -100, 100])
    await hass.async_block_till_done()
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "off"


async def test_a_mode_left_out_of_the_entry_is_ignored(hass, add_entry, press):
    await add_entry(hvac_modes=["cool"], receiver_entity_id=RECEIVER_ENTITY_ID)
    await press(mode=SamsungAcMode.HEAT, temperature=24)
    state = hass.states.get(CLIMATE_ENTITY_ID)
    assert (state.state, state.attributes["temperature"]) == ("off", 22.0)


async def test_what_was_being_sent_stays_when_the_remote_is_heard_meanwhile(
    hass, loaded_entry_with_receiver, climate_call, infrared_blaster
):
    infrared_blaster.emitter.may_send.clear()
    async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
        tasks.create_task(climate_call("set_hvac_mode", hvac_mode="heat"))
        await asyncio.sleep(0.01)
        command = SamsungAcCommand(power=True, mode=SamsungAcMode.DRY, temperature=18)
        infrared_blaster.receiver.hear_timings(command.get_raw_timings())
        heard = hass.states.get(CLIMATE_ENTITY_ID).state
        infrared_blaster.emitter.may_send.set()
    assert heard == "dry"
    state = hass.states.get(CLIMATE_ENTITY_ID)
    assert (state.state, state.attributes["temperature"]) == ("heat", 22.0)
