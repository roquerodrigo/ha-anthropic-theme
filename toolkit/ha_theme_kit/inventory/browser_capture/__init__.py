"""The tokens a running frontend declares, read in the browser in light and dark mode."""

from ha_theme_kit.inventory.browser_capture.capture import capture_runtime_tokens
from ha_theme_kit.inventory.browser_capture.runtime_capture import RuntimeCapture

__all__ = ["RuntimeCapture", "capture_runtime_tokens"]
