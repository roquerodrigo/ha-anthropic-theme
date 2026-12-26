"""What installations already rely on, written as the literal values they hold."""

import re
from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, DATA_THEMES
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry
from pytest_homeassistant.common import MockConfigEntry, async_capture_events

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant.typing import ClientSessionGenerator

DOMAIN = "ha_anthropic_theme"
SHIPPED_MODULE = Path(
    "custom_components/ha_anthropic_theme/frontend/ha-anthropic-theme.js"
).read_bytes()


async def set_up_stored_entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data={}, title="Anthropic Theme", version=1, minor_version=1
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def issue_ids(hass: HomeAssistant) -> set[str]:
    registry = issue_registry.async_get(hass)
    return {issue_id for domain, issue_id in registry.issues if domain == DOMAIN}


async def test_a_stored_entry_loads_unchanged(
    hass: HomeAssistant, frontend: None
) -> None:
    entry = await set_up_stored_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert (entry.version, entry.minor_version) == (1, 1)
    assert entry.data == {}
    assert entry.options == {}


async def test_the_theme_keeps_its_name_and_its_file(
    hass: HomeAssistant, frontend: None, config_directory: Path
) -> None:
    calls = async_capture_events(hass, "call_service")
    await set_up_stored_entry(hass)
    installed = sorted(
        str(path.relative_to(config_directory))
        for path in (config_directory / "themes").rglob("*.yaml")
    )
    assert installed == ["themes/ha_anthropic_theme/anthropic.yaml"]
    assert set(hass.data[DATA_THEMES]) == {"Anthropic"}
    assert [(call.data["domain"], call.data["service"]) for call in calls] == [
        ("frontend", "reload_themes")
    ]


async def test_the_copy_of_the_previous_domain_is_removed(
    hass: HomeAssistant, frontend: None, config_directory: Path
) -> None:
    previous = config_directory / "themes" / "ha_themes"
    previous.mkdir(parents=True)
    (previous / "anthropic.yaml").write_text("Anthropic: {}\n")
    await set_up_stored_entry(hass)
    assert not previous.exists()


async def test_the_module_keeps_its_url(
    hass: HomeAssistant, frontend: None, hass_client_no_auth: ClientSessionGenerator
) -> None:
    before = set(hass.data[DATA_EXTRA_MODULE_URL].urls)
    await set_up_stored_entry(hass)
    (url,) = set(hass.data[DATA_EXTRA_MODULE_URL].urls) - before
    assert re.fullmatch(
        r"/ha_anthropic_theme/ha-anthropic-theme\.js\?v=[0-9a-f]{12}", url
    )
    response = await (await hass_client_no_auth()).get(url)
    assert response.status == 200
    assert response.headers["Cache-Control"] == "public, max-age=2678400"
    assert await response.read() == SHIPPED_MODULE


async def test_the_repair_issues_keep_their_ids(
    hass: HomeAssistant, frontend: None, config_directory: Path
) -> None:
    configuration = config_directory / "configuration.yaml"
    configuration.write_text("homeassistant:\n")
    entry = await set_up_stored_entry(hass)
    assert issue_ids(hass) == {"themes_not_loaded"}

    configuration.write_text("frontend:\n  themes:\n    Broken: 12\n")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert issue_ids(hass) == {"themes_reload_failed"}


async def test_only_one_entry_is_accepted(hass: HomeAssistant, frontend: None) -> None:
    await set_up_stored_entry(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"
