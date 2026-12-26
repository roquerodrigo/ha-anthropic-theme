from dataclasses import dataclass, field

from ha_theme_kit.theme.status_fills.status_fill_pair import StatusFillPair


@dataclass(frozen=True, slots=True)
class StatusFillReport:
    mode: str
    background: str | None
    fills: dict[str, str]
    darker_than_background: list[str]
    close_pairs: list[StatusFillPair]
    unresolved: list[str] = field(default_factory=list)
    """The background role and fill tokens that do not resolve to a measurable color."""

    @property
    def passes(self) -> bool:
        return not self.darker_than_background and not self.close_pairs and not self.unresolved
