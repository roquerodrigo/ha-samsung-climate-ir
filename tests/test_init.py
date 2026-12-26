import logging
import subprocess
import sys

from homeassistant.config_entries import ConfigEntryState

from .conftest import CLIMATE_ENTITY_ID, SWITCH_ENTITY_ID

PACKAGE = "custom_components.samsung_climate_ir"
IMPORT_EVERY_MODULE = f"""
import importlib, logging, pkgutil
logging.basicConfig(level=logging.WARNING, format="%(name)s: %(message)s")
package = importlib.import_module("{PACKAGE}")
for module in pkgutil.walk_packages(package.__path__, "{PACKAGE}."):
    importlib.import_module(module.name)
print("imported", module.name)
"""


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


async def test_setup_logs_no_warning(loaded_entry_with_receiver, caplog):
    records = [*caplog.get_records("setup"), *caplog.get_records("call")]
    assert not [
        record.getMessage()
        for record in records
        if record.name.startswith(PACKAGE) and record.levelno >= logging.WARNING
    ]


def test_importing_logs_no_warning():
    """Home Assistant reports some deprecations when the class is created."""
    result = subprocess.run(  # noqa: S603 -- runs this interpreter on a constant
        [sys.executable, "-c", IMPORT_EVERY_MODULE],
        capture_output=True,
        check=True,
        text=True,
    )
    assert result.stdout.startswith(f"imported {PACKAGE}.")
    assert PACKAGE not in result.stderr


async def test_each_entry_has_its_own_unit(loaded_entry, add_entry, climate_call):
    other = await add_entry(emitter_entity_id="infrared.other_emitter")
    before = other.runtime_data.unit.state
    await climate_call("set_hvac_mode", hvac_mode="heat")
    assert loaded_entry.runtime_data.unit.state != before
    assert other.runtime_data.unit.state == before


async def test_unloading_removes_the_listeners(hass, loaded_entry):
    unit = loaded_entry.runtime_data.unit
    assert len(unit._listeners) == 2
    await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert unit._listeners == set()
