import pytest

from custom_components.samsung_climate_ir.models import SamsungClimateIrUnitState
from custom_components.samsung_climate_ir.protocol import (
    SamsungAcFanSpeed,
    SamsungAcMode,
)
from custom_components.samsung_climate_ir.unit.command_builder import build_command
from custom_components.samsung_climate_ir.unit.command_reader import read_command

OFF = SamsungClimateIrUnitState(mode=SamsungAcMode.DRY)


@pytest.mark.parametrize("mode", SamsungAcMode)
@pytest.mark.parametrize(
    "fan", [fan for fan in SamsungAcFanSpeed if fan is not fan.AUTO_ALTERNATE]
)
@pytest.mark.parametrize("swing", [True, False])
def test_the_state_read_back_is_the_state_sent(mode, fan, swing):
    state = SamsungClimateIrUnitState(
        mode=mode, power=True, temperature=19.0, fan=fan, swing=swing, display=True
    )
    assert read_command(OFF, build_command(state)) == state


def test_wind_free_overrides_the_fan_and_swing_in_the_frame():
    state = SamsungClimateIrUnitState(
        mode=SamsungAcMode.COOL,
        power=True,
        fan=SamsungAcFanSpeed.TURBO,
        swing=True,
        wind_free=True,
    )
    assert build_command(state).build_frame().hex() == "02920f000000f001c2fe6b6011f0"


def test_turning_off_keeps_the_mode():
    command = build_command(SamsungClimateIrUnitState(mode=SamsungAcMode.COOL))
    assert read_command(OFF, command).mode is SamsungAcMode.DRY


def test_the_temperature_is_sent_without_its_fraction():
    state = SamsungClimateIrUnitState(mode=SamsungAcMode.COOL, temperature=22.9)
    assert build_command(state).temperature == 22
