from typing import TYPE_CHECKING
from unittest.mock import patch

from atomicwrites import AtomicWriter
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, DATA_THEMES
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.helpers import issue_registry
from pytest_homeassistant.common import MockConfigEntry

from custom_components.ha_anthropic_theme.const import (
    DOMAIN,
    ISSUE_THEMES_NOT_LOADED,
    ISSUE_THEMES_RELOAD_FAILED,
)
from custom_components.ha_anthropic_theme.installation import HaAnthropicThemeInstaller
from custom_components.ha_anthropic_theme.installation.theme_installer import (
    PACKAGED_THEMES,
)
from custom_components.ha_anthropic_theme.support_module import (
    HaAnthropicThemeFrontendModule,
)

if TYPE_CHECKING:
    from pathlib import Path

    import pytest
    from homeassistant.core import HomeAssistant


THEMES_INCLUDE = "frontend:\n  themes: !include_dir_merge_named themes\n"


def packaged_theme_files() -> set[str]:
    return {path.name for path in PACKAGED_THEMES.glob("*.yaml")}


def issue(
    hass: HomeAssistant, issue_id: str = ISSUE_THEMES_NOT_LOADED
) -> issue_registry.IssueEntry | None:
    return issue_registry.async_get(hass).async_get_issue(DOMAIN, issue_id)


async def reload_themes(hass: HomeAssistant) -> None:
    await hass.services.async_call("frontend", "reload_themes", blocking=True)
    await hass.async_block_till_done()


async def test_setup_installs_and_loads_the_themes(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    installed = config_directory / "themes" / DOMAIN
    assert {path.name for path in installed.glob("*.yaml")} == packaged_theme_files()
    names = setup_integration.runtime_data.theme_installer.installed_themes
    assert names
    assert set(names) <= set(hass.data[DATA_THEMES])
    assert (
        issue_registry.async_get(hass).async_get_issue(DOMAIN, ISSUE_THEMES_NOT_LOADED)
        is None
    )


async def test_setup_registers_the_module_under_a_content_hash(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    url = setup_integration.runtime_data.frontend_module.url
    assert url is not None
    assert url.startswith(f"/{DOMAIN}/ha-anthropic-theme.js?v=")
    assert url in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_failed_install_does_not_load_the_module(
    hass: HomeAssistant,
    frontend: None,
    config_directory: Path,
) -> None:
    (config_directory / "themes").write_text("not a directory")
    modules_before = set(hass.data[DATA_EXTRA_MODULE_URL].urls)
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Anthropic Theme")
    entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.reason is not None
    assert "Failed to install the themes" in entry.reason
    assert set(hass.data[DATA_EXTRA_MODULE_URL].urls) == modules_before


async def test_unload_stops_loading_the_module_and_keeps_the_themes(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    url = setup_integration.runtime_data.frontend_module.url
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    assert setup_integration.state is ConfigEntryState.NOT_LOADED
    assert url not in hass.data[DATA_EXTRA_MODULE_URL].urls
    assert any((config_directory / "themes" / DOMAIN).glob("*.yaml"))


async def test_reload_registers_the_module_again(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    assert await hass.config_entries.async_reload(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert setup_integration.state is ConfigEntryState.LOADED
    url = setup_integration.runtime_data.frontend_module.url
    assert url in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_removal_deletes_the_installed_themes(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    installed_names = setup_integration.runtime_data.theme_installer.installed_themes
    assert await hass.config_entries.async_remove(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert not (config_directory / "themes" / DOMAIN).exists()
    assert not set(installed_names) & set(hass.data[DATA_THEMES])


async def test_theme_reload_clears_the_issue_once_the_include_is_added(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    (config_directory / "configuration.yaml").write_text("homeassistant:\n")
    await reload_themes(hass)
    assert issue(hass) is not None

    (config_directory / "configuration.yaml").write_text(THEMES_INCLUDE)
    await reload_themes(hass)
    assert issue(hass) is None


async def test_theme_reload_clears_a_previous_reload_failure(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    (config_directory / "configuration.yaml").write_text(
        "frontend:\n  themes:\n    Broken: 12\n"
    )
    outdated = next((config_directory / "themes" / DOMAIN).glob("*.yaml"))
    outdated.write_text("Outdated: {}\n")
    assert await hass.config_entries.async_reload(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert issue(hass, ISSUE_THEMES_RELOAD_FAILED) is not None

    (config_directory / "configuration.yaml").write_text(THEMES_INCLUDE)
    await reload_themes(hass)
    assert issue(hass, ISSUE_THEMES_RELOAD_FAILED) is None
    assert issue(hass) is None


async def test_unload_removes_the_issue_and_stops_watching_reloads(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    (config_directory / "configuration.yaml").write_text("homeassistant:\n")
    await reload_themes(hass)
    assert issue(hass) is not None

    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    assert issue(hass) is None

    await reload_themes(hass)
    assert issue(hass) is None


async def test_disabling_the_entry_removes_the_issue(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    (config_directory / "configuration.yaml").write_text("homeassistant:\n")
    await reload_themes(hass)
    assert issue(hass) is not None

    assert await hass.config_entries.async_set_disabled_by(
        setup_integration.entry_id, ConfigEntryDisabler.USER
    )
    await hass.async_block_till_done()

    assert setup_integration.state is ConfigEntryState.NOT_LOADED
    assert issue(hass) is None
    await reload_themes(hass)
    assert issue(hass) is None


async def test_removal_succeeds_when_the_theme_reload_fails(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    (config_directory / "configuration.yaml").write_text(
        "frontend:\n  themes:\n    Broken: 12\n"
    )

    assert await hass.config_entries.async_remove(setup_integration.entry_id)
    await hass.async_block_till_done()

    assert not (config_directory / "themes" / DOMAIN).exists()
    assert issue(hass) is None
    assert issue(hass, ISSUE_THEMES_RELOAD_FAILED) is None


async def test_removing_an_entry_that_failed_setup_leaves_nothing_behind(
    hass: HomeAssistant,
    frontend: None,
    config_directory: Path,
) -> None:
    modules_before = set(hass.data[DATA_EXTRA_MODULE_URL].urls)
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Anthropic Theme")
    entry.add_to_hass(hass)
    with patch.object(
        HaAnthropicThemeInstaller,
        "_synchronize_files",
        side_effect=PermissionError("read-only"),
    ):
        assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert set(hass.data[DATA_EXTRA_MODULE_URL].urls) == modules_before
    assert not (config_directory / "themes" / DOMAIN).exists()


async def test_a_theme_file_that_cannot_be_written_explains_the_failed_setup(
    hass: HomeAssistant, frontend: None
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Anthropic Theme")
    entry.add_to_hass(hass)
    with patch.object(AtomicWriter, "commit", side_effect=OSError("disk full")):
        assert not await hass.config_entries.async_setup(entry.entry_id)

    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.error_reason_translation_key == "install_failed"
    assert entry.reason is not None
    assert "Failed to install the themes" in entry.reason
    assert "disk full" in entry.reason


async def test_a_setup_that_fails_after_the_install_leaves_no_issue(
    hass: HomeAssistant, frontend: None, config_directory: Path
) -> None:
    (config_directory / "configuration.yaml").write_text("homeassistant:\n")
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Anthropic Theme")
    entry.add_to_hass(hass)
    with patch.object(
        HaAnthropicThemeFrontendModule,
        "_content_digest",
        side_effect=FileNotFoundError("ha-anthropic-theme.js"),
    ):
        assert not await hass.config_entries.async_setup(entry.entry_id)

    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert issue(hass) is None


async def test_changing_the_default_theme_keeps_a_reload_failure(
    hass: HomeAssistant, setup_integration: MockConfigEntry, config_directory: Path
) -> None:
    (config_directory / "configuration.yaml").write_text(
        "frontend:\n  themes:\n    Broken: 12\n"
    )
    next((config_directory / "themes" / DOMAIN).glob("*.yaml")).write_text("Old: {}\n")
    assert await hass.config_entries.async_reload(setup_integration.entry_id)
    await hass.async_block_till_done()

    for name in ("Anthropic", "default"):
        await hass.services.async_call(
            "frontend", "set_theme", {"name": name}, blocking=True
        )
        await hass.async_block_till_done()
    assert issue(hass, ISSUE_THEMES_RELOAD_FAILED) is not None

    (config_directory / "configuration.yaml").write_text(THEMES_INCLUDE)
    await reload_themes(hass)
    assert issue(hass, ISSUE_THEMES_RELOAD_FAILED) is None


async def test_removal_succeeds_without_a_configuration_file(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    config_directory: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    (config_directory / "configuration.yaml").unlink()

    assert await hass.config_entries.async_remove(setup_integration.entry_id)
    await hass.async_block_till_done()

    assert not (config_directory / "themes" / DOMAIN).exists()
    assert issue(hass, ISSUE_THEMES_RELOAD_FAILED) is None
    assert "Error calling entry remove callback" not in caplog.text
