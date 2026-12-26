from custom_components.samsung_climate_ir.protocol import (
    SamsungAcCommand,
    SamsungAcMode,
)

from ..conftest import SWITCH_ENTITY_ID


async def test_starts_off(hass, loaded_entry):
    assert hass.states.get(SWITCH_ENTITY_ID).state == "off"


async def test_toggling_while_off_waits_for_the_next_frame(
    hass, loaded_entry, climate_call, switch_call, infrared_blaster
):
    await switch_call("turn_on")
    assert infrared_blaster.emitter.commands == []
    assert hass.states.get(SWITCH_ENTITY_ID).state == "on"
    await climate_call("set_hvac_mode", hvac_mode="heat")
    assert infrared_blaster.emitter.commands[-1].display is True


async def test_toggling_while_on_sends_the_whole_state(
    hass, loaded_entry, climate_call, switch_call, infrared_blaster
):
    await climate_call("set_hvac_mode", hvac_mode="cool")
    await switch_call("turn_on")
    command = infrared_blaster.emitter.commands[-1]
    assert (command.power, command.mode) == (True, SamsungAcMode.COOL)
    assert command.display is True
    await switch_call("turn_off")
    assert infrared_blaster.emitter.commands[-1].display is False
    assert hass.states.get(SWITCH_ENTITY_ID).state == "off"


async def test_the_remote_changes_the_display(
    hass, loaded_entry_with_receiver, infrared_blaster
):
    command = SamsungAcCommand(
        power=True, mode=SamsungAcMode.COOL, temperature=22, display=True
    )
    infrared_blaster.receiver.hear_timings(command.get_raw_timings())
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH_ENTITY_ID).state == "on"


async def test_follows_the_availability_of_the_emitter(
    hass, loaded_entry, infrared_blaster
):
    infrared_blaster.emitter.set_online(online=False)
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH_ENTITY_ID).state == "unavailable"
