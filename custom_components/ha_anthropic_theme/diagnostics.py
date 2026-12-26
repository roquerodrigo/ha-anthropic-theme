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
    theme_installer = entry.runtime_data.theme_installer
    return {
        "installed_themes": list(theme_installer.installed_themes),
        "loaded_themes": sorted(
            theme_installer.loaded_themes.intersection(theme_installer.installed_themes)
        ),
        "themes_directory": str(theme_installer.target_directory),
        "frontend_module_url": entry.runtime_data.frontend_module.url,
    }
