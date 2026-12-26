"""Infrared entities and modes persisted on the config entry."""

from typing import NotRequired, TypedDict


class SamsungClimateIrConfigData(TypedDict):
    """Infrared entities and modes persisted on the config entry."""

    emitter_entity_id: str
    receiver_entity_id: NotRequired[str]
    hvac_modes: list[str]
