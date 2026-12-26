"""Owner of the state the air conditioner is assumed to have."""

import asyncio
from typing import TYPE_CHECKING

from homeassistant.core import CALLBACK_TYPE, callback

from ..const import LOGGER
from .command_builder import build_command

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
            if state.power or send_while_off:
                command = build_command(state)
                await send(command)
                LOGGER.debug("Sent frame %s", command.build_frame().hex())
            self.async_replace(state)

    @callback
    def async_replace(self, state: SamsungClimateIrUnitState) -> None:
        """Assume another state and tell the entities about it."""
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
