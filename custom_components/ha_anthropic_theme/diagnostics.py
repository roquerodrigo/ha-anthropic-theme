"""Diagnostics support for ha_anthropic_theme."""

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntryState

from .installation import HaAnthropicThemeInstaller

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import HaAnthropicThemeConfigEntry, HaAnthropicThemeDiagnosticsPayload


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: HaAnthropicThemeConfigEntry,
) -> HaAnthropicThemeDiagnosticsPayload:
    """
    Report which themes are installed and whether the frontend loads them.

    Diagnostics are also asked for when the setup failed, and the runtime data only
    exists on a loaded entry.
    """
    if entry.state is not ConfigEntryState.LOADED:
        return {
            "installed_themes": None,
            "loaded_themes": None,
            "themes_directory": str(HaAnthropicThemeInstaller(hass).target_directory),
            "frontend_module_url": None,
        }
    runtime = entry.runtime_data
    return {
        "installed_themes": list(runtime.installed_themes),
        "loaded_themes": sorted(
            set(runtime.installed_themes) & runtime.theme_installer.loaded_themes
        ),
        "themes_directory": str(runtime.theme_installer.target_directory),
        "frontend_module_url": runtime.frontend_module.url,
    }
