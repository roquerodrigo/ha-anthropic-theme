from typing import TYPE_CHECKING

from homeassistant.components.frontend import DATA_THEMES
from pytest_homeassistant.common import MockConfigEntry

from custom_components.ha_anthropic_theme.const import DOMAIN
from custom_components.ha_anthropic_theme.diagnostics import (
    async_get_config_entry_diagnostics,
)

if TYPE_CHECKING:
    from pathlib import Path

    from homeassistant.core import HomeAssistant


async def test_diagnostics_report_installed_and_loaded_themes(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    diagnostics = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert diagnostics["installed_themes"] == ["Anthropic"]
    assert diagnostics["loaded_themes"] == sorted(diagnostics["installed_themes"])
    assert diagnostics["themes_directory"].endswith(f"themes/{DOMAIN}")
    assert diagnostics["frontend_module_url"].startswith(
        f"/{DOMAIN}/ha-anthropic-theme.js?v="
    )


async def test_diagnostics_of_an_entry_that_failed_to_load(
    hass: HomeAssistant, frontend: None, config_directory: Path
) -> None:
    (config_directory / "themes").write_text("not a directory")
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Anthropic Theme")
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)

    assert await async_get_config_entry_diagnostics(hass, entry) == {
        "installed_themes": None,
        "loaded_themes": None,
        "themes_directory": str(config_directory / "themes" / DOMAIN),
        "frontend_module_url": None,
    }


async def test_diagnostics_of_an_unloaded_entry(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert diagnostics["installed_themes"] is None
    assert diagnostics["frontend_module_url"] is None


async def test_diagnostics_tell_an_installed_theme_that_is_not_loaded(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    hass.data[DATA_THEMES] = {"Another": {}}
    diagnostics = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert diagnostics["installed_themes"] == ["Anthropic"]
    assert diagnostics["loaded_themes"] == []
