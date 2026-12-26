from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EntitySeparationPair:
    mode: str
    first: str
    second: str
    distance: float
