from dataclasses import dataclass, field


@dataclass(slots=True)
class TokenEntry:
    name: str
    layer: str
    group: str
    light: str | None = None
    dark: str | None = None
    resolved_light: str | None = None
    resolved_dark: str | None = None
    reduced_motion: str | None = None
    consumers: int = 0
    fallbacks: list[str] = field(default_factory=list)
    host_values: list[str] = field(default_factory=list)

    @property
    def is_derived(self) -> bool:
        return bool(self.light and "var(" in self.light)

    @property
    def theme_key(self) -> str:
        return self.name.removeprefix("--")
