import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.samsung_climate_ir.protocol import (
    SamsungAcFanSpecial,
    SamsungAcFanSpeed,
    SamsungAcMode,
    SamsungAcSwing,
)

from ..conftest import CLIMATE_ENTITY_ID


async def test_starts_off_at_22_degrees(hass, loaded_entry):
    state = hass.states.get(CLIMATE_ENTITY_ID)
    assert state.state == "off"
    assert state.attributes["temperature"] == 22.0


async def test_offers_the_modes_of_the_entry(hass, loaded_entry):
    modes = hass.states.get(CLIMATE_ENTITY_ID).attributes["hvac_modes"]
    assert modes == ["off", "cool", "heat", "dry", "fan_only"]


async def test_a_mode_turns_the_unit_on(
    hass, loaded_entry, climate_call, infrared_blaster
):
    await climate_call("set_hvac_mode", hvac_mode="cool")
    [command] = infrared_blaster.emitter.commands
    assert (command.power, command.mode) == (True, SamsungAcMode.COOL)
    assert command.temperature == 22
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "cool"


async def test_turning_off_and_on_keeps_the_mode(
    hass, loaded_entry, climate_call, infrared_blaster
):
    await climate_call("set_hvac_mode", hvac_mode="dry")
    await climate_call("turn_off")
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "off"
    await climate_call("turn_on")
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "dry"
    assert [
        (command.power, command.mode) for command in infrared_blaster.emitter.commands
    ] == [
        (True, SamsungAcMode.DRY),
        (False, SamsungAcMode.DRY),
        (True, SamsungAcMode.DRY),
    ]


async def test_turning_on_the_first_time_uses_the_first_mode_of_the_entry(
    hass, add_entry, climate_call, infrared_blaster
):
    await add_entry(hvac_modes=["heat", "dry"])
    await climate_call("turn_on")
    assert infrared_blaster.emitter.commands[-1].mode is SamsungAcMode.HEAT
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "heat"


async def test_the_temperature_is_sent_while_on(
    hass, loaded_entry, climate_call, infrared_blaster
):
    await climate_call("set_hvac_mode", hvac_mode="cool")
    await climate_call("set_temperature", temperature=18)
    assert infrared_blaster.emitter.commands[-1].temperature == 18
    assert hass.states.get(CLIMATE_ENTITY_ID).attributes["temperature"] == 18.0


async def test_the_temperature_may_come_with_a_mode(
    hass, loaded_entry, climate_call, infrared_blaster
):
    await climate_call("set_temperature", temperature=26, hvac_mode="heat")
    [command] = infrared_blaster.emitter.commands
    assert (command.power, command.mode) == (True, SamsungAcMode.HEAT)
    assert command.temperature == 26
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "heat"


@pytest.mark.usefixtures("loaded_entry")
@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("set_temperature", {"temperature": 25.0}),
        ("set_fan_mode", {"fan_mode": "low"}),
        ("set_swing_mode", {"swing_mode": "on"}),
        ("set_preset_mode", {"preset_mode": "wind_free"}),
    ],
)
async def test_what_is_set_while_off_is_only_kept(
    hass, climate_call, infrared_blaster, service, data
):
    await climate_call(service, **data)
    assert infrared_blaster.emitter.commands == []
    assert hass.states.get(CLIMATE_ENTITY_ID).attributes.items() >= data.items()


async def test_turbo_is_sent_as_the_powerful_feature(
    loaded_entry, climate_call, infrared_blaster
):
    await climate_call("set_hvac_mode", hvac_mode="cool")
    await climate_call("set_fan_mode", fan_mode="turbo")
    command = infrared_blaster.emitter.commands[-1]
    assert command.fan is SamsungAcFanSpeed.TURBO
    assert command.fan_special is SamsungAcFanSpecial.POWERFUL


async def test_wind_free_resets_the_fan_and_swing(
    hass, loaded_entry, climate_call, infrared_blaster
):
    await climate_call("set_hvac_mode", hvac_mode="cool")
    await climate_call("set_swing_mode", swing_mode="on")
    await climate_call("set_fan_mode", fan_mode="high")
    await climate_call("set_preset_mode", preset_mode="wind_free")
    command = infrared_blaster.emitter.commands[-1]
    assert command.fan_special is SamsungAcFanSpecial.WIND_FREE
    assert command.fan is SamsungAcFanSpeed.AUTO
    assert command.swing is SamsungAcSwing.OFF
    attributes = hass.states.get(CLIMATE_ENTITY_ID).attributes
    assert (attributes["fan_mode"], attributes["swing_mode"]) == ("auto", "off")


@pytest.mark.usefixtures("loaded_entry")
@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("set_fan_mode", {"fan_mode": "medium"}),
        ("set_swing_mode", {"swing_mode": "on"}),
        ("set_hvac_mode", {"hvac_mode": "heat"}),
        ("set_preset_mode", {"preset_mode": "none"}),
    ],
)
async def test_what_turns_wind_free_off(
    hass, climate_call, infrared_blaster, service, data
):
    await climate_call("set_hvac_mode", hvac_mode="cool")
    await climate_call("set_preset_mode", preset_mode="wind_free")
    await climate_call(service, **data)
    command = infrared_blaster.emitter.commands[-1]
    assert command.fan_special is SamsungAcFanSpecial.OFF
    assert hass.states.get(CLIMATE_ENTITY_ID).attributes["preset_mode"] == "none"


@pytest.mark.usefixtures("loaded_entry")
@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("set_hvac_mode", {"hvac_mode": "auto"}),
        ("set_temperature", {"temperature": 24, "hvac_mode": "auto"}),
    ],
)
async def test_a_mode_left_out_of_the_entry_is_rejected(
    hass, climate_call, infrared_blaster, service, data
):
    with pytest.raises(ServiceValidationError):
        await climate_call(service, **data)
    assert infrared_blaster.emitter.commands == []
    state = hass.states.get(CLIMATE_ENTITY_ID)
    assert (state.state, state.attributes["temperature"]) == ("off", 22.0)


async def test_follows_the_availability_of_the_emitter(
    hass, loaded_entry, infrared_blaster
):
    infrared_blaster.emitter.set_online(online=False)
    await hass.async_block_till_done()
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "unavailable"
    infrared_blaster.emitter.set_online(online=True)
    await hass.async_block_till_done()
    assert hass.states.get(CLIMATE_ENTITY_ID).state == "off"
