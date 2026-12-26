import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ha_theme_kit.inventory.catalog.token_entry import TokenEntry

CATALOG_FILE = Path(__file__).resolve().parents[4] / "catalog" / "tokens.json"


@dataclass(frozen=True, slots=True)
class TokenCatalog:
    frontend_version: str
    core_version: str
    captured_at: str
    tokens: dict[str, TokenEntry]
    dynamic_families: dict[str, int] = field(default_factory=dict)

    def save(self, path: Path = CATALOG_FILE) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "frontend_version": self.frontend_version,
            "core_version": self.core_version,
            "captured_at": self.captured_at,
            "dynamic_families": self.dynamic_families,
            "tokens": [asdict(entry) for entry in sorted(self.tokens.values(), key=_sort_key)],
        }
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")

    @classmethod
    def load(cls, path: Path = CATALOG_FILE) -> TokenCatalog:
        payload = json.loads(path.read_text())
        tokens = {entry["name"]: TokenEntry(**entry) for entry in payload.pop("tokens")}
        return cls(tokens=tokens, **payload)

    def find(self, theme_key: str) -> TokenEntry | None:
        return self.tokens.get(f"--{theme_key.removeprefix('--')}")


def _sort_key(entry: TokenEntry) -> tuple[str, str, str]:
    return (entry.layer, entry.group, entry.name)
