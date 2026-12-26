import importlib.metadata
from datetime import UTC, datetime

from ha_theme_kit.inventory.browser_capture import RuntimeCapture
from ha_theme_kit.inventory.bundle_scan import BundleScan
from ha_theme_kit.inventory.catalog.token_catalog import TokenCatalog
from ha_theme_kit.inventory.catalog.token_entry import TokenEntry
from ha_theme_kit.inventory.classification import (
    classify_component_token,
    classify_global_token,
    is_private_token,
)


def build_catalog(runtime: RuntimeCapture, scan: BundleScan, frontend_version: str) -> TokenCatalog:
    tokens: dict[str, TokenEntry] = {}
    for name, light_value in runtime.light.declared.items():
        classification = classify_global_token(name)
        dark_value = runtime.dark.inline.get(name)
        tokens[name] = TokenEntry(
            name=name,
            layer=classification.layer,
            group=classification.group,
            light=light_value,
            dark=dark_value if dark_value not in (None, light_value) else None,
            resolved_light=runtime.light.computed.get(name),
            resolved_dark=runtime.dark.computed.get(name),
            reduced_motion=(runtime.light.conditional.get(name) or {}).get("value"),
        )
    for name, dark_value in runtime.dark.inline.items():
        if name not in tokens and not name.startswith("--rgb-"):
            classification = classify_global_token(name)
            tokens[name] = TokenEntry(
                name=name,
                layer=classification.layer,
                group=classification.group,
                dark=dark_value,
                resolved_dark=runtime.dark.computed.get(name),
            )
    for name, token_usage in scan.usage.items():
        if is_private_token(name):
            continue
        entry = tokens.get(name)
        if entry is None:
            classification = classify_component_token(name)
            entry = tokens[name] = TokenEntry(
                name=name, layer=classification.layer, group=classification.group
            )
            entry.fallbacks = sorted(token_usage.fallbacks)
            entry.host_values = sorted(token_usage.host_values)
        entry.consumers = len(token_usage.chunks)
    return TokenCatalog(
        frontend_version=frontend_version,
        core_version=importlib.metadata.version("homeassistant"),
        captured_at=datetime.now(UTC).date().isoformat(),
        tokens=tokens,
        dynamic_families=scan.dynamic_families,
    )
