import pytest

from custom_components.samsung_climate_ir.models import SamsungClimateIrUnitState
from custom_components.samsung_climate_ir.protocol import (
    SamsungAcFanSpeed,
    SamsungAcMode,
)
from custom_components.samsung_climate_ir.unit import (
    switched_to,
    with_fan,
    with_swing,
    with_wind_free,
)

WIND_FREE = SamsungClimateIrUnitState(
    mode=SamsungAcMode.COOL, power=True, wind_free=True
)


@pytest.mark.parametrize(
    ("mode", "wind_free"),
    [
        (SamsungAcMode.AUTO, True),
        (SamsungAcMode.COOL, True),
        (SamsungAcMode.DRY, True),
        (SamsungAcMode.FAN, False),
        (SamsungAcMode.HEAT, False),
    ],
)
def test_the_modes_that_keep_wind_free(mode, wind_free):
    state = switched_to(WIND_FREE, mode)
    assert (state.power, state.mode, state.wind_free) == (True, mode, wind_free)


def test_turning_off_keeps_the_rest():
    state = switched_to(WIND_FREE, None)
    assert (state.power, state.mode, state.wind_free) == (
        False,
        SamsungAcMode.COOL,
        True,
    )


def test_only_the_auto_fan_keeps_wind_free():
    assert with_fan(WIND_FREE, SamsungAcFanSpeed.AUTO).wind_free
    assert not with_fan(WIND_FREE, SamsungAcFanSpeed.LOW).wind_free


def test_swing_turns_wind_free_off():
    assert with_swing(WIND_FREE, swing=False).wind_free
    assert not with_swing(WIND_FREE, swing=True).wind_free


def test_wind_free_resets_the_fan_and_swing():
    state = SamsungClimateIrUnitState(
        mode=SamsungAcMode.COOL, fan=SamsungAcFanSpeed.HIGH, swing=True
    )
    assert with_wind_free(state, wind_free=False) == state
    state = with_wind_free(state, wind_free=True)
    assert (state.wind_free, state.fan, state.swing) == (
        True,
        SamsungAcFanSpeed.AUTO,
        False,
    )
