"""Owner of the state the air conditioner is assumed to have."""

import asyncio
from typing import TYPE_CHECKING

from homeassistant.core import CALLBACK_TYPE, callback

from ..const import LOGGER
from .command_builder import build_command
from .command_reader import read_command

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from ..models import SamsungClimateIrUnitState
    from ..protocol import SamsungAcCommand


class SamsungClimateIrUnitController:
    """
    Owner of the state the air conditioner is assumed to have.

    A frame carries the whole state, display included, so the climate entity and
    the display switch change the same one.
    """

    def __init__(self, state: SamsungClimateIrUnitState) -> None:
        """Start from the state to assume when nothing was stored."""
        self._state = state
        self._listeners: set[CALLBACK_TYPE] = set()
        self._lock = asyncio.Lock()
        self._sending: SamsungClimateIrUnitState | None = None

    @property
    def state(self) -> SamsungClimateIrUnitState:
        """Return the state the air conditioner is assumed to have."""
        return self._state

    async def async_change(
        self,
        change: Callable[[SamsungClimateIrUnitState], SamsungClimateIrUnitState],
        send: Callable[[SamsungAcCommand], Awaitable[None]],
        *,
        send_while_off: bool = False,
    ) -> None:
        """
        Send the state a change leads to, and assume it once the frame is out.

        One change at a time, so each frame is built from what the previous one
        left. While the air conditioner is off, a change is only kept, and goes out
        with the frame that turns it on.
        """
        async with self._lock:
            state = change(self._state)
            if not state.power and not send_while_off:
                self.async_replace(state)
                return
            command = build_command(state)
            self._sending = state
            try:
                await send(command)
            except asyncio.CancelledError:
                # Nobody knows whether the frame left, and it most likely did.
                self._async_assume_sent()
                raise
            else:
                LOGGER.debug("Sent frame %s", command.build_frame().hex())
                self._async_assume_sent()
            finally:
                self._sending = None

    @callback
    def async_hear(self, command: SamsungAcCommand) -> None:
        """
        Assume the state a frame of the remote carries.

        While a frame is being sent, hearing the same one is the echo of the emitter.
        Another one is somebody using the remote, most likely after the frame left,
        so it stays when the send ends.
        """
        state = read_command(self._sending or self._state, command)
        if self._sending is not None:
            sent_frame = build_command(self._sending).build_frame()
            if command.build_frame() == sent_frame:
                state = self._sending
            self._sending = None
        self.async_replace(state)

    @callback
    def async_replace(self, state: SamsungClimateIrUnitState) -> None:
        """Assume a state and tell the entities about it."""
        self._state = state
        for listener in tuple(self._listeners):
            listener()

    @callback
    def async_add_listener(self, listener: CALLBACK_TYPE) -> CALLBACK_TYPE:
        """Call a listener after every change, until the returned callback runs."""
        self._listeners.add(listener)

        @callback
        def remove_listener() -> None:
            self._listeners.discard(listener)

        return remove_listener

    @callback
    def _async_assume_sent(self) -> None:
        """Assume the state being sent, unless a frame was heard meanwhile."""
        if self._sending is not None:
            self.async_replace(self._sending)
