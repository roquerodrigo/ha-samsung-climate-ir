"""An infrared blaster behind the real ``infrared`` component of Home Assistant."""

import asyncio
from typing import TYPE_CHECKING

from homeassistant.components.infrared import (
    InfraredEmitterEntity,
    InfraredReceivedSignal,
    InfraredReceiverEntity,
)

if TYPE_CHECKING:
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.samsung_climate_ir.protocol import SamsungAcCommand


def timings_of(frame: str) -> list[int]:
    """Spell out the signal of a frame, without the encoder under test."""
    content = bytes.fromhex(frame)
    timings = [550, -17550]
    for start in (0, 7):
        if start:
            timings.append(-3000)
        timings += [3000, -9000]
        for byte in content[start : start + 7]:
            for bit_index in range(8):
                timings += [500, -1500 if byte >> bit_index & 1 else -500]
        timings.append(500)
    return timings


def frame_of(timings: list[int]) -> str:
    """Read the frame of a signal and check every microsecond of it."""
    bits = [
        int(space == -1500)
        for start in (4, 120)
        for space in timings[start + 1 : start + 112 : 2]
    ]
    frame = (
        bytes(
            sum(bit << index for index, bit in enumerate(bits[start : start + 8]))
            for start in range(0, len(bits), 8)
        )
        .hex()
        .upper()
    )
    assert timings == timings_of(frame)
    return frame


class Emitter(InfraredEmitterEntity):
    """Emitter that records the frames it was asked to send."""

    _attr_has_entity_name = True
    _attr_name = "Emitter"

    def __init__(self, entity_id: str) -> None:
        self.entity_id = entity_id
        self._attr_unique_id = entity_id
        self._online = True
        self.frames: list[str] = []
        self.commands: list[SamsungAcCommand] = []
        self.failure: HomeAssistantError | TimeoutError | None = None
        self.fail_once = False
        self.may_send = asyncio.Event()
        self.may_send.set()

    @property
    def available(self) -> bool:
        return self._online

    def set_online(self, *, online: bool) -> None:
        self._online = online
        self.async_write_ha_state()

    async def async_send_command(self, command) -> None:
        frame = frame_of(command.get_raw_timings())
        assert (command.modulation, command.repeat_count) == (38000, 0)
        await self.may_send.wait()
        if (failure := self.failure) is not None:
            if self.fail_once:
                self.failure = None
            raise failure
        self.frames.append(frame)
        self.commands.append(command)


class Receiver(InfraredReceiverEntity):
    """Receiver that hears whatever the test plays."""

    _attr_has_entity_name = True
    _attr_name = "Receiver"

    def __init__(self, entity_id: str) -> None:
        self.entity_id = entity_id
        self._attr_unique_id = entity_id

    def hear(self, frame: str) -> None:
        self.hear_timings(timings_of(frame))

    def hear_timings(self, timings: list[int]) -> None:
        self._handle_received_signal(InfraredReceivedSignal(timings=timings))
