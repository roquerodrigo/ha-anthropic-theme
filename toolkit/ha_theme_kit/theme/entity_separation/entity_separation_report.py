from dataclasses import dataclass, field

from ha_theme_kit.theme.entity_separation.entity_separation_pair import EntitySeparationPair


@dataclass(frozen=True, slots=True)
class EntitySeparationReport:
    close_pairs: list[EntitySeparationPair]
    unresolved: list[tuple[str, str]] = field(default_factory=list)
    """Mode and name of each named color the theme sets that does not resolve to a color."""

    @property
    def passes(self) -> bool:
        return not self.close_pairs and not self.unresolved
