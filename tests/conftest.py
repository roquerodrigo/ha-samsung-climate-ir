from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import (
    MockConfigEntry,
    MockModule,
    mock_integration,
    setup_test_component_platform,
)

from custom_components.samsung_climate_ir.const import DOMAIN

from .infrared_blaster import Emitter, Receiver

if TYPE_CHECKING:
    from collections.abc import Generator

EMITTER_ENTITY_ID = "infrared.test_emitter"
RECEIVER_ENTITY_ID = "infrared.test_receiver"
CLIMATE_ENTITY_ID = "climate.samsung_ac_ir"
SWITCH_ENTITY_ID = "switch.samsung_ac_ir_display"

CONFIG_DATA = {
    "emitter_entity_id": EMITTER_ENTITY_ID,
    "hvac_modes": ["cool", "heat", "dry", "fan_only"],
}


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog) -> Generator:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


@pytest.fixture
async def infrared_blaster(hass) -> SimpleNamespace:
    """Set up the infrared component with one emitter and one receiver."""
    blaster = SimpleNamespace(
        emitter=Emitter(EMITTER_ENTITY_ID), receiver=Receiver(RECEIVER_ENTITY_ID)
    )
    mock_integration(hass, MockModule("test"))
    setup_test_component_platform(hass, "infrared", [blaster.emitter, blaster.receiver])
    assert await async_setup_component(
        hass, "infrared", {"infrared": {"platform": "test"}}
    )
    await hass.async_block_till_done()
    return blaster


@pytest.fixture
def add_entry(hass, infrared_blaster):
    """Set up an entry, optionally with other data than the usual one."""

    async def add_entry(**overrides) -> MockConfigEntry:
        entry = MockConfigEntry(domain=DOMAIN, data={**CONFIG_DATA, **overrides})
        entry.add_to_hass(hass)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        return entry

    return add_entry


@pytest.fixture
async def loaded_entry(add_entry) -> MockConfigEntry:
    return await add_entry()


@pytest.fixture
async def loaded_entry_with_receiver(add_entry) -> MockConfigEntry:
    return await add_entry(receiver_entity_id=RECEIVER_ENTITY_ID)


@pytest.fixture
def climate_call(hass):
    async def climate_call(service, **data) -> None:
        await hass.services.async_call(
            "climate", service, {"entity_id": CLIMATE_ENTITY_ID, **data}, blocking=True
        )

    return climate_call


@pytest.fixture
def switch_call(hass):
    async def switch_call(service) -> None:
        await hass.services.async_call(
            "switch", service, {"entity_id": SWITCH_ENTITY_ID}, blocking=True
        )

    return switch_call
