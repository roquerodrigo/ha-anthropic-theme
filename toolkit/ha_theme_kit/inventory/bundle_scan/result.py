from dataclasses import dataclass

from ha_theme_kit.inventory.bundle_scan.token_usage import TokenUsage


@dataclass(frozen=True, slots=True)
class BundleScan:
    usage: dict[str, TokenUsage]
    dynamic_families: dict[str, int]
    """Name prefixes the frontend completes at runtime, such as `--state-${domain}-…`."""
