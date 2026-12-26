"""Separation of the named colors that compete for meaning."""

from ha_theme_kit.theme.entity_separation.check import (
    DISTANCE_FLOOR,
    check_entity_separation,
    competing_pairs,
)
from ha_theme_kit.theme.entity_separation.entity_separation_pair import EntitySeparationPair
from ha_theme_kit.theme.entity_separation.entity_separation_report import EntitySeparationReport

__all__ = [
    "DISTANCE_FLOOR",
    "EntitySeparationPair",
    "EntitySeparationReport",
    "check_entity_separation",
    "competing_pairs",
]
