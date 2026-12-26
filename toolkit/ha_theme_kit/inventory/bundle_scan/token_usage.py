from dataclasses import dataclass, field


@dataclass(slots=True)
class TokenUsage:
    chunks: set[str] = field(default_factory=set)
    fallbacks: set[str] = field(default_factory=set)
    host_values: set[str] = field(default_factory=set)
    """Values a component assigns on its own `:host`, which override a theme's value there."""
