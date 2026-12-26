from dataclasses import dataclass

from ha_theme_kit.inventory.browser_capture.mode_snapshot import ModeSnapshot


@dataclass(frozen=True, slots=True)
class RuntimeCapture:
    light: ModeSnapshot
    dark: ModeSnapshot
