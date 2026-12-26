"""Anthropic Theme integration for Home Assistant."""

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryError
from homeassistant.util.file import WriteError

from .const import DOMAIN
from .installation import HaAnthropicThemeInstaller
from .models import HaAnthropicThemeData
from .support_module import HaAnthropicThemeFrontendModule

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import HaAnthropicThemeConfigEntry


async def async_setup_entry(
    hass: HomeAssistant, entry: HaAnthropicThemeConfigEntry
) -> bool:
    """Install the themes and load the support module on every frontend page."""
    theme_installer = HaAnthropicThemeInstaller(hass)
    entry.async_on_unload(theme_installer.clear_issues)
    try:
        installed_themes = await theme_installer.async_install()
    except (OSError, WriteError) as error:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="install_failed",
            translation_placeholders={
                "directory": str(theme_installer.target_directory),
                "error": str(error),
            },
        ) from error
    frontend_module = HaAnthropicThemeFrontendModule(hass)
    entry.async_on_unload(frontend_module.unregister)
    await frontend_module.async_register()
    entry.runtime_data = HaAnthropicThemeData(
        theme_installer=theme_installer,
        frontend_module=frontend_module,
        installed_themes=installed_themes,
    )
    entry.async_on_unload(theme_installer.async_watch_theme_reloads())
    return True


async def async_unload_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: HaAnthropicThemeConfigEntry,  # noqa: ARG001 -- part of the signature Home Assistant calls
) -> bool:
    """Allow the unload, which runs what the setup registered; the themes stay."""
    return True


async def async_remove_entry(
    hass: HomeAssistant,
    entry: HaAnthropicThemeConfigEntry,  # noqa: ARG001 -- part of the signature Home Assistant calls
) -> None:
    """Remove the installed theme files when the integration is deleted."""
    await HaAnthropicThemeInstaller(hass).async_uninstall()
