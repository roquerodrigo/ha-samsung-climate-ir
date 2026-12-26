import pytest
from homeassistant.components.climate import HVACMode

from custom_components.samsung_climate_ir.models import SamsungClimateIrUnitState
from custom_components.samsung_climate_ir.protocol import (
    SamsungAcFanSpeed,
    SamsungAcMode,
)
from custom_components.samsung_climate_ir.unit import dump_climate, restore_climate

INITIAL = SamsungClimateIrUnitState(mode=SamsungAcMode.COOL)
HVAC_MODES = list(HVACMode)


@pytest.mark.parametrize("power", [True, False])
@pytest.mark.parametrize("mode", SamsungAcMode)
def test_everything_stored_comes_back(mode, power):
    state = SamsungClimateIrUnitState(
        mode=mode, power=power, fan=SamsungAcFanSpeed.TURBO, swing=True, wind_free=True
    )
    assert restore_climate(INITIAL, dump_climate(state), HVAC_MODES) == state


@pytest.mark.parametrize(
    "stored",
    [
        {},
        {"hvac_mode": "unavailable"},
        {"hvac_mode": "heat", "last_hvac_mode": "heat"},
        {"hvac_mode": None, "fan_mode": "gale", "swing_mode": 1, "preset_mode": "eco"},
    ],
)
def test_what_is_missing_or_not_offered_is_skipped(stored):
    hvac_modes = [HVACMode.OFF, HVACMode.COOL]
    assert restore_climate(INITIAL, stored, hvac_modes) == INITIAL


def test_the_display_is_left_alone():
    state = SamsungClimateIrUnitState(mode=SamsungAcMode.COOL, display=True)
    assert restore_climate(state, dump_climate(INITIAL), HVAC_MODES).display is True
