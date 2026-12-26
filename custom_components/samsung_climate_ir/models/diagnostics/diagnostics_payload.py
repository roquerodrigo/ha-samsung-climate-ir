"""Payload of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..json_types import JsonObject


class SamsungClimateIrDiagnosticsPayload(TypedDict):
    """Payload of the diagnostics dump, without what tells the home apart."""

    version: int
    data: JsonObject
    emitter_available: bool
    receiver_available: bool | None
    unit: JsonObject | None
