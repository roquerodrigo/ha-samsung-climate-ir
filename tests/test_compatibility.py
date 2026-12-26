"""
Contract with the installations that already exist.

Nothing here can change without a migration: these are identifiers stored in the
registries of Home Assistant, attributes read by automations, the state stored
at the last shutdown and the frames a Samsung unit understands.
"""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_load_restore_state_from_storage,
)

CLIMATE = "climate.bedroom_air_conditioner"
DISPLAY = "switch.samsung_ac_ir_display"
EMITTER = "infrared.test_emitter"
RECEIVER = "infrared.test_receiver"

CLIMATE_ATTRIBUTES = {
    "hvac_modes": ["off", "cool", "heat", "dry", "fan_only"],
    "min_temp": 16.0,
    "max_temp": 30.0,
    "target_temp_step": 1.0,
    "fan_modes": ["auto", "low", "medium", "high", "turbo"],
    "preset_modes": ["none", "wind_free"],
    "swing_modes": ["off", "on"],
    "current_temperature": None,
    "temperature": 22.0,
    "fan_mode": "auto",
    "preset_mode": "none",
    "swing_mode": "off",
    "assumed_state": True,
    "friendly_name": "Samsung AC IR",
    "supported_features": 441,
}
DISPLAY_ATTRIBUTES = {
    "assumed_state": True,
    "friendly_name": "Samsung AC IR Display",
}


def stored(entity_id, state, attributes):
    """Return what a previous version left in ``core.restore_state``."""
    now = dt_util.utcnow().isoformat()
    return {
        "state": {
            "entity_id": entity_id,
            "state": state,
            "attributes": attributes,
            "last_changed": now,
            "last_reported": now,
            "last_updated": now,
            "context": {"id": "01J0000000000000000000000", "parent_id": None}
            | {"user_id": None},
        },
        "extra_data": None,
        "last_seen": now,
    }


@pytest.fixture
def start(hass, hass_storage, infrared_blaster):
    """Start Home Assistant with an entry of a previous version."""

    async def start(*stored_states, receiver=False, hvac_modes=None):
        data = {
            "emitter_entity_id": EMITTER,
            "hvac_modes": hvac_modes or ["cool", "heat", "dry", "fan_only"],
        }
        if receiver:
            data["receiver_entity_id"] = RECEIVER
        entry = MockConfigEntry(
            domain="samsung_climate_ir",
            title="Samsung AC via Test blaster",
            data=data,
        )
        entry.add_to_hass(hass)
        er.async_get(hass).async_get_or_create(
            "climate",
            "samsung_climate_ir",
            f"{entry.entry_id}_climate",
            config_entry=entry,
            suggested_object_id="bedroom_air_conditioner",
        )
        hass_storage["core.restore_state"] = {
            "version": 1,
            "key": "core.restore_state",
            "data": list(stored_states),
        }
        await async_mock_load_restore_state_from_storage(hass)
        assert await async_setup_component(hass, "samsung_climate_ir", {})
        await hass.async_block_till_done()
        return entry

    return start


@pytest.fixture
def act(hass):
    async def act(*actions):
        for service, value in actions:
            domain, name, field = {
                "mode": ("climate", "set_hvac_mode", "hvac_mode"),
                "temperature": ("climate", "set_temperature", "temperature"),
                "fan": ("climate", "set_fan_mode", "fan_mode"),
                "swing": ("climate", "set_swing_mode", "swing_mode"),
                "preset": ("climate", "set_preset_mode", "preset_mode"),
                "climate": ("climate", value, None),
                "display": ("switch", value, None),
            }[service]
            data = value if isinstance(value, dict) else {field: value} if field else {}
            await hass.services.async_call(
                domain,
                name,
                {"entity_id": CLIMATE if domain == "climate" else DISPLAY} | data,
                blocking=True,
            )

    return act


async def test_the_entry_still_loads(hass, start):
    entry = await start()
    assert entry.state is ConfigEntryState.LOADED
    assert (entry.version, entry.minor_version) == (1, 1)
    assert entry.title == "Samsung AC via Test blaster"
    assert entry.unique_id is None
    assert entry.options == {}
    assert entry.data == {
        "emitter_entity_id": EMITTER,
        "hvac_modes": ["cool", "heat", "dry", "fan_only"],
    }


@pytest.mark.parametrize("receiver", [False, True])
async def test_identifiers(hass, start, receiver):
    entry = await start(receiver=receiver)
    registry = er.async_get(hass)
    assert {
        (item.entity_id, item.unique_id, item.translation_key, item.entity_category)
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
    } == {
        (CLIMATE, f"{entry.entry_id}_climate", "samsung_ac", None),
        (DISPLAY, f"{entry.entry_id}_display", "display", "config"),
    }
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.identifiers == {("samsung_climate_ir", entry.entry_id)}
    assert (device.name, device.manufacturer, device.model) == (
        "Samsung AC IR",
        "Samsung",
        None,
    )


async def test_states_and_attributes(hass, start):
    await start()
    climate = hass.states.get(CLIMATE)
    display = hass.states.get(DISPLAY)
    assert (climate.state, display.state) == ("off", "off")
    assert climate.attributes.items() >= CLIMATE_ATTRIBUTES.items()
    assert display.attributes == DISPLAY_ATTRIBUTES


async def test_the_state_stored_by_a_previous_version_comes_back(
    hass, start, act, infrared_blaster
):
    await start(
        stored(
            CLIMATE,
            "heat",
            CLIMATE_ATTRIBUTES
            | {"temperature": 27.0, "fan_mode": "high", "swing_mode": "on"},
        ),
        stored(DISPLAY, "on", DISPLAY_ATTRIBUTES),
    )
    climate = hass.states.get(CLIMATE)
    assert climate.state == "heat"
    assert (
        climate.attributes.items()
        >= {
            "temperature": 27.0,
            "fan_mode": "high",
            "swing_mode": "on",
            "preset_mode": "none",
        }.items()
    )
    assert hass.states.get(DISPLAY).state == "on"
    assert infrared_blaster.emitter.frames == []

    await act(("temperature", 26))
    assert infrared_blaster.emitter.frames == ["02920F000000F001D2CE71A04BF0"]


async def test_the_preset_stored_by_a_previous_version_comes_back(
    hass, start, act, infrared_blaster
):
    await start(
        stored(
            CLIMATE,
            "off",
            CLIMATE_ATTRIBUTES | {"temperature": 18.0, "preset_mode": "wind_free"},
        ),
        stored(DISPLAY, "off", DISPLAY_ATTRIBUTES),
    )
    assert hass.states.get(CLIMATE).attributes["preset_mode"] == "wind_free"

    await act(("climate", "turn_on"))
    assert infrared_blaster.emitter.frames == ["02920F000000F001D2FE6B2011F0"]


COOL = ("mode", "cool")
ACTIONS = {
    "cool": [COOL],
    "heat": [("mode", "heat")],
    "dry": [("mode", "dry")],
    "fan only": [("mode", "fan_only")],
    "off again": [COOL, ("mode", "off")],
    "off when already off": [("climate", "turn_off")],
    "on without a mode": [("climate", "turn_on")],
    "back to the last mode": [
        ("mode", "dry"),
        ("climate", "turn_off"),
        ("climate", "turn_on"),
    ],
    "toggle": [("climate", "toggle"), ("climate", "toggle")],
    "limits of the temperature": [
        COOL,
        ("temperature", 16),
        ("temperature", 30),
        ("temperature", 22.5),
    ],
    "temperature with a mode": [
        ("temperature", {"temperature": 26, "hvac_mode": "heat"}),
        ("temperature", {"temperature": 20, "hvac_mode": "off"}),
    ],
    "every fan speed": [
        COOL,
        ("fan", "low"),
        ("fan", "medium"),
        ("fan", "high"),
        ("fan", "turbo"),
        ("fan", "auto"),
    ],
    "swing": [COOL, ("swing", "on"), ("swing", "off")],
    "WindFree resets the fan and swing": [
        COOL,
        ("fan", "high"),
        ("swing", "on"),
        ("preset", "wind_free"),
        ("preset", "none"),
    ],
    "a fan speed drops WindFree": [COOL, ("preset", "wind_free"), ("fan", "medium")],
    "the auto fan keeps WindFree": [COOL, ("preset", "wind_free"), ("fan", "auto")],
    "swing drops WindFree": [COOL, ("preset", "wind_free"), ("swing", "on")],
    "heat drops WindFree": [COOL, ("preset", "wind_free"), ("mode", "heat")],
    "fan only drops WindFree": [COOL, ("preset", "wind_free"), ("mode", "fan_only")],
    "dry keeps WindFree": [COOL, ("preset", "wind_free"), ("mode", "dry")],
    "WindFree while heating": [("mode", "heat"), ("preset", "wind_free")],
    "display while on": [COOL, ("display", "turn_on"), ("display", "turn_off")],
    "what was set while off": [
        ("temperature", 25),
        ("fan", "low"),
        ("swing", "on"),
        ("display", "turn_on"),
        COOL,
    ],
    "WindFree set while off": [("preset", "wind_free"), ("climate", "turn_on")],
}
FRAMES = {
    "cool": ["02920F000000F001E2FE616011F0"],
    "heat": ["02920F000000F001E2FE616041F0"],
    "dry": ["02920F000000F001E2FE616021F0"],
    "fan only": ["02920F000000F001D2FE616031F0"],
    "off again": ["02920F000000F001E2FE616011F0", "02B20F000000300102FF616011C0"],
    "off when already off": ["02B20F000000300102FF616011C0"],
    "on without a mode": ["02920F000000F001E2FE616011F0"],
    "back to the last mode": [
        "02920F000000F001E2FE616021F0",
        "02B20F000000300102FF616021C0",
        "02920F000000F001E2FE616021F0",
    ],
    "toggle": ["02920F000000F001E2FE616011F0", "02B20F000000300102FF616011C0"],
    "limits of the temperature": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F00102FF610011F0",
        "02920F000000F001D2FE61E011F0",
        "02920F000000F001E2FE616011F0",
    ],
    "temperature with a mode": [
        "02920F000000F001E2FE61A041F0",
        "02B20F000000300112FF614041C0",
    ],
    "every fan speed": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001D2FE616015F0",
        "02920F000000F001D2FE616019F0",
        "02920F000000F001C2FE61601BF0",
        "02920F000000F00192FE67601FF0",
        "02920F000000F001E2FE616011F0",
    ],
    "swing": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F00102CF616011F0",
        "02920F000000F001E2FE616011F0",
    ],
    "WindFree resets the fan and swing": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001C2FE61601BF0",
        "02920F000000F001E2CE61601BF0",
        "02920F000000F001C2FE6B6011F0",
        "02920F000000F001E2FE616011F0",
    ],
    "a fan speed drops WindFree": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001C2FE6B6011F0",
        "02920F000000F001D2FE616019F0",
    ],
    "the auto fan keeps WindFree": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001C2FE6B6011F0",
        "02920F000000F001C2FE6B6011F0",
    ],
    "swing drops WindFree": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001C2FE6B6011F0",
        "02920F000000F00102CF616011F0",
    ],
    "heat drops WindFree": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001C2FE6B6011F0",
        "02920F000000F001E2FE616041F0",
    ],
    "fan only drops WindFree": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001C2FE6B6011F0",
        "02920F000000F001D2FE616031F0",
    ],
    "dry keeps WindFree": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001C2FE6B6011F0",
        "02920F000000F001C2FE6B6021F0",
    ],
    "WindFree while heating": [
        "02920F000000F001E2FE616041F0",
        "02920F000000F001C2FE6B6041F0",
    ],
    "display while on": [
        "02920F000000F001E2FE616011F0",
        "02920F000000F001D2FE716011F0",
        "02920F000000F001E2FE616011F0",
    ],
    "what was set while off": ["02920F000000F001E2CE719015F0"],
    "WindFree set while off": ["02920F000000F001C2FE6B6011F0"],
}


@pytest.mark.parametrize("name", ACTIONS)
async def test_every_action_sends_the_same_frames(start, act, infrared_blaster, name):
    await start()
    await act(*ACTIONS[name])
    assert infrared_blaster.emitter.frames == FRAMES[name]


async def test_the_auto_mode_sends_the_same_frame(start, act, infrared_blaster):
    await start(hvac_modes=["auto"])
    await act(("climate", "turn_on"))
    assert infrared_blaster.emitter.frames == ["02920F000000F001F2FE616001F0"]


async def test_the_remote_updates_the_state_and_the_next_frame(
    hass, start, act, infrared_blaster
):
    await start(receiver=True)
    infrared_blaster.receiver.hear("02920F000000F001D2AE71C04BF0")
    climate = hass.states.get(CLIMATE)
    assert climate.state == "heat"
    assert (
        climate.attributes.items()
        >= {
            "temperature": 28.0,
            "fan_mode": "high",
            "swing_mode": "on",
            "preset_mode": "none",
        }.items()
    )
    assert hass.states.get(DISPLAY).state == "on"

    await act(("temperature", 24))
    assert infrared_blaster.emitter.frames == ["02920F000000F001E2CE71804BF0"]
