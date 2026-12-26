import json
import re
from pathlib import Path

import pytest

TRANSLATIONS = Path("custom_components/ha_anthropic_theme/translations")


def flatten_keys(tree: dict, prefix: str = "") -> set[str]:
    keys = set()
    for key, value in tree.items():
        path = f"{prefix}.{key}" if prefix else key
        keys |= flatten_keys(value, path) if isinstance(value, dict) else {path}
    return keys


@pytest.mark.parametrize(
    "locale",
    sorted(path.stem for path in TRANSLATIONS.glob("*.json") if path.stem != "en"),
)
def test_locales_share_the_english_keys(locale: str) -> None:
    english = json.loads((TRANSLATIONS / "en.json").read_text())
    other = json.loads((TRANSLATIONS / f"{locale}.json").read_text())
    assert flatten_keys(other) == flatten_keys(english)


@pytest.mark.parametrize(
    "locale", sorted(path.stem for path in TRANSLATIONS.glob("*.json"))
)
def test_no_translation_is_empty(locale: str) -> None:
    def empty_keys(tree: dict, prefix: str = "") -> list[str]:
        return [
            key
            for name, value in tree.items()
            for key in (
                empty_keys(value, f"{prefix}{name}.")
                if isinstance(value, dict)
                else [f"{prefix}{name}"] * (not value.strip())
            )
        ]

    translations = json.loads((TRANSLATIONS / f"{locale}.json").read_text())
    assert empty_keys(translations) == []


def placeholders(tree: dict, prefix: str = "") -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for key, value in tree.items():
        if isinstance(value, dict):
            found |= placeholders(value, f"{prefix}{key}.")
        else:
            found[f"{prefix}{key}"] = set(re.findall(r"\{(\w+)\}", value))
    return found


@pytest.mark.parametrize(
    "locale",
    sorted(path.stem for path in TRANSLATIONS.glob("*.json") if path.stem != "en"),
)
def test_locales_share_the_english_placeholders(locale: str) -> None:
    english = json.loads((TRANSLATIONS / "en.json").read_text())
    other = json.loads((TRANSLATIONS / f"{locale}.json").read_text())
    assert any(placeholders(english).values())
    assert placeholders(other) == placeholders(english)
