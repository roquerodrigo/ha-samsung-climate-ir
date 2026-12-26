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
def press(infrared_blaster):
    """Press a button of the remote, which sends the whole state."""

    async def press(**fields) -> None:
        command = SamsungAcCommand(
            **{"power": True, "mode": SamsungAcMode.COOL, "temperature": 22, **fields}
        )
        infrared_blaster.receiver.hear_timings(command.get_raw_timings())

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


async def test_turning_off_is_heard_in_a_mode_left_out_of_the_entry(
    hass, add_entry, press, climate_call
):
    await add_entry(hvac_modes=["cool"], receiver_entity_id=RECEIVER_ENTITY_ID)
    await climate_call("turn_on")
    await press(power=False, mode=SamsungAcMode.HEAT)
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "off"


@pytest.fixture
async def sending(loaded_entry_with_receiver, climate_call, infrared_blaster):
    """Return a command whose frame waits for the acknowledgement of the emitter."""
    infrared_blaster.emitter.may_send.clear()
    task = asyncio.create_task(
        climate_call("set_temperature", temperature=22.5, hvac_mode="heat")
    )
    await asyncio.sleep(0.01)
    yield task
    infrared_blaster.emitter.may_send.set()
    await asyncio.gather(task, return_exceptions=True)


async def test_the_remote_used_during_a_send_wins(
    hass, sending, press, infrared_blaster
):
    await press(mode=SamsungAcMode.DRY, temperature=18)
    infrared_blaster.emitter.may_send.set()
    await sending
    state = hass.states.get(CLIMATE_ENTITY_ID)
    assert (state.state, state.attributes["temperature"]) == ("dry", 18.0)


async def test_the_remote_turning_off_during_a_send_keeps_the_mode_sent(
    sending, press, loaded_entry_with_receiver, infrared_blaster
):
    await press(power=False, mode=SamsungAcMode.COOL)
    infrared_blaster.emitter.may_send.set()
    await sending
    state = loaded_entry_with_receiver.runtime_data.unit.state
    assert (state.power, state.mode) == (False, SamsungAcMode.HEAT)


async def test_the_echo_of_a_send_is_the_state_sent(
    hass, sending, press, infrared_blaster
):
    await press(mode=SamsungAcMode.HEAT, temperature=22)
    infrared_blaster.emitter.may_send.set()
    await sending
    state = hass.states.get(CLIMATE_ENTITY_ID)
    assert (state.state, state.attributes["temperature"]) == ("heat", 22.5)


async def test_the_remote_used_before_a_send_is_cancelled_wins(hass, sending, press):
    await press(mode=SamsungAcMode.DRY, temperature=18)
    sending.cancel()
    with pytest.raises(asyncio.CancelledError):
        await sending
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "dry"
