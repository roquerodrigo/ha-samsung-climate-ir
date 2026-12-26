"""Payload of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..config import SamsungClimateIrConfigData
    from ..json_types import JsonObject


class SamsungClimateIrDiagnosticsPayload(TypedDict):
    """Payload of the diagnostics dump."""

    entry_data: SamsungClimateIrConfigData
    entity_states: list[JsonObject]
