from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StatusFillPair:
    tone: str
    first: str
    second: str
    distance: float
