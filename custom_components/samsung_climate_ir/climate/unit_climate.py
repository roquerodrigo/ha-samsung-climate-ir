"""Climate entity of the air conditioner."""

from dataclasses import replace
from typing import TYPE_CHECKING, cast, override

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    PRESET_NONE,
    SWING_OFF,
    SWING_ON,
    ClimateEntityFeature,
    HVACMode,
    RestoreClimate,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.helpers.restore_state import RestoredExtraData

from ..const import PRESET_WIND_FREE
from ..entities import SamsungClimateIrEntity
from ..modes import (
    FAN_MODE_TO_PROTOCOL,
    HVAC_MODE_TO_PROTOCOL,
    PROTOCOL_TO_FAN_MODE,
    PROTOCOL_TO_HVAC_MODE,
)
from ..protocol import MAX_TEMPERATURE, MIN_TEMPERATURE
from ..unit import (
    dump_climate,
    restore_climate,
    switched_to,
    with_fan,
    with_swing,
    with_wind_free,
)

if TYPE_CHECKING:
    from ..models import (
        JsonObject,
        SamsungClimateIrConfigData,
        SamsungClimateIrConfigEntry,
    )

FAN_MODES = list(FAN_MODE_TO_PROTOCOL)
PRESET_MODES = [PRESET_NONE, PRESET_WIND_FREE]
SWING_MODES = [SWING_OFF, SWING_ON]


class SamsungClimateIrClimate(SamsungClimateIrEntity, RestoreClimate):
    """Air conditioner controlled through an infrared emitter."""

    _attr_fan_modes = FAN_MODES
    _attr_max_temp = float(MAX_TEMPERATURE)
    _attr_min_temp = float(MIN_TEMPERATURE)
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_preset_modes = PRESET_MODES
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.FAN_MODE
        | ClimateEntityFeature.SWING_MODE
        | ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_swing_modes = SWING_MODES
    _attr_target_temperature_step = 1.0
    _attr_translation_key = "samsung_ac"

    def __init__(self, entry: SamsungClimateIrConfigEntry) -> None:
        """Initialize with the modes the user picked for the unit."""
        super().__init__(entry)
        config = cast("SamsungClimateIrConfigData", entry.data)
        self._configured_modes = [HVACMode(mode) for mode in config["hvac_modes"]]

    @property
    @override
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self._entry_id}_climate"

    @property
    @override
    def hvac_modes(self) -> list[HVACMode]:
        """Return the modes the user picked, plus off."""
        return [HVACMode.OFF, *self._configured_modes]

    @property
    @override
    def hvac_mode(self) -> HVACMode:
        """Return the mode the unit is assumed to be in."""
        if not self._unit.state.power:
            return HVACMode.OFF
        return PROTOCOL_TO_HVAC_MODE[self._unit.state.mode]

    @property
    @override
    def native_target_temperature(self) -> float:
        """Return the target temperature."""
        return self._unit.state.temperature

    @property
    @override
    def fan_mode(self) -> str:
        """Return the fan speed."""
        return PROTOCOL_TO_FAN_MODE[self._unit.state.fan]

    @property
    @override
    def swing_mode(self) -> str:
        """Return whether the louver swings."""
        return SWING_ON if self._unit.state.swing else SWING_OFF

    @property
    @override
    def preset_mode(self) -> str:
        """Return whether WindFree is on."""
        return PRESET_WIND_FREE if self._unit.state.wind_free else PRESET_NONE

    # ``RestoreClimate`` stores the temperature and reads it back by name, so the
    # modes travel next to it.
    @property
    @override
    def extra_restore_state_data(self) -> RestoredExtraData:  # type: ignore[override]
        """Return everything but the display, which stays when unavailable."""
        return RestoredExtraData(
            {
                **super().extra_restore_state_data.as_dict(),
                **dump_climate(self._unit.state),
            },
        )

    @override
    async def async_added_to_hass(self) -> None:
        """Restore everything but the display."""
        await super().async_added_to_hass()
        state = restore_climate(
            self._unit.state,
            await self._async_get_stored_modes(),
            self.hvac_modes,
        )
        stored = await self.async_get_last_climate_data(validate_range=True)
        if stored and (temperature := stored.native_target_temperature) is not None:
            state = replace(state, temperature=temperature)
        self._unit.async_replace(state)

    @override
    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Switch to a mode, which turns the unit on or off."""
        self._valid_mode_or_raise("hvac", hvac_mode, self.hvac_modes)
        mode = HVAC_MODE_TO_PROTOCOL.get(hvac_mode)
        await self._async_change_unit(
            lambda state: switched_to(state, mode),
            send_while_off=True,
        )

    @override
    async def async_turn_on(self) -> None:
        """Turn on in the last mode the unit was in."""
        await self._async_change_unit(lambda state: switched_to(state, state.mode))

    @override
    async def async_set_temperature(self, **kwargs: float | str) -> None:
        """Set the target temperature, and the mode when one is given."""
        temperature = float(kwargs[ATTR_TEMPERATURE])
        if (hvac_mode := kwargs.get(ATTR_HVAC_MODE)) is None:
            await self._async_change_unit(
                lambda state: replace(state, temperature=temperature),
            )
            return
        self._valid_mode_or_raise("hvac", str(hvac_mode), self.hvac_modes)
        mode = HVAC_MODE_TO_PROTOCOL.get(HVACMode(str(hvac_mode)))
        await self._async_change_unit(
            lambda state: switched_to(replace(state, temperature=temperature), mode),
            send_while_off=True,
        )

    @override
    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """Set the fan speed."""
        fan = FAN_MODE_TO_PROTOCOL[fan_mode]
        await self._async_change_unit(lambda state: with_fan(state, fan))

    @override
    async def async_set_swing_mode(self, swing_mode: str) -> None:
        """Turn swing on or off."""
        swing = swing_mode == SWING_ON
        await self._async_change_unit(lambda state: with_swing(state, swing=swing))

    @override
    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Turn WindFree on or off."""
        wind_free = preset_mode == PRESET_WIND_FREE
        await self._async_change_unit(
            lambda state: with_wind_free(state, wind_free=wind_free),
        )

    async def _async_get_stored_modes(self) -> JsonObject:
        """Return the stored modes, from the last state when it came without them."""
        if (extra_data := await self.async_get_last_extra_data()) is not None:
            return extra_data.as_dict()
        if (last_state := await self.async_get_last_state()) is not None:
            return {**last_state.attributes, ATTR_HVAC_MODE: last_state.state}
        return {}
