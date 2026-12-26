"""Diagnostics payload returned for a config entry."""

from typing import TypedDict


class HaAnthropicThemeDiagnosticsPayload(TypedDict):
    """What Anthropic Theme reports; None for what only a loaded entry knows."""

    installed_themes: list[str] | None
    loaded_themes: list[str] | None
    themes_directory: str
    frontend_module_url: str | None
