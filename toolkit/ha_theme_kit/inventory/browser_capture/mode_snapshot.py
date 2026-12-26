from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ModeSnapshot:
    declared: dict[str, str]
    conditional: dict[str, dict[str, str]]
    inline: dict[str, str]
    computed: dict[str, str]
