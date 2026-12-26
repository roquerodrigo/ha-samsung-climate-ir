"""Climate entity of an air conditioner whose remote is also heard."""

from typing import TYPE_CHECKING, override

from homeassistant.components.infrared import InfraredReceiverConsumerEntity
from homeassistant.core import callback

from ..const import LOGGER
from ..modes import PROTOCOL_TO_HVAC_MODE
from ..protocol import SamsungAcCommand
from ..unit import read_command
from .unit_climate import SamsungClimateIrClimate

if TYPE_CHECKING:
    from homeassistant.components.infrared import InfraredReceivedSignal

    from ..models import SamsungClimateIrConfigEntry


class SamsungClimateIrReceiverClimate(
    SamsungClimateIrClimate,
    InfraredReceiverConsumerEntity,
):
    """Air conditioner that also follows what its remote sends."""

    def __init__(
        self,
        entry: SamsungClimateIrConfigEntry,
        receiver_entity_id: str,
    ) -> None:
        """Initialize with the receiver that hears the remote."""
        super().__init__(entry)
        self._infrared_receiver_entity_id = receiver_entity_id

    @override
    @callback
    def _handle_signal(self, signal: InfraredReceivedSignal) -> None:
        """Assume the state a frame of the remote carries."""
        command = SamsungAcCommand.from_raw_timings(signal.timings)
        if command is None:
            LOGGER.debug("Ignored a signal that is not a Samsung AC frame")
            return
        hvac_mode = PROTOCOL_TO_HVAC_MODE[command.mode]
        if command.power and hvac_mode not in self.hvac_modes:
            LOGGER.debug("Ignored a frame in a mode left out: %s", hvac_mode)
            return
        LOGGER.debug("Heard frame %s", command.build_frame().hex())
        self._unit.async_replace(read_command(self._unit.state, command))
