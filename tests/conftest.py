from typing import TYPE_CHECKING

import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.ha_anthropic_theme.const import DOMAIN

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from homeassistant.core import HomeAssistant

THEMES_INCLUDE = "frontend:\n  themes: !include_dir_merge_named themes\n"


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog: pytest.LogCaptureFixture) -> Generator[None]:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


@pytest.fixture
def config_directory(hass: HomeAssistant, tmp_path: Path) -> Path:
    hass.config.config_dir = str(tmp_path)
    (tmp_path / "configuration.yaml").write_text(THEMES_INCLUDE)
    return tmp_path


@pytest.fixture
async def frontend(hass: HomeAssistant, config_directory: Path) -> None:
    assert await async_setup_component(hass, "frontend", {})
    await hass.async_block_till_done()


@pytest.fixture
async def setup_integration(hass: HomeAssistant, frontend: None) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Anthropic Theme")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
