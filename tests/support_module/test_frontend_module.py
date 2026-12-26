from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL

from custom_components.ha_anthropic_theme.support_module import (
    HaAnthropicThemeFrontendModule,
    frontend_module,
)

if TYPE_CHECKING:
    from pathlib import Path

    from homeassistant.core import HomeAssistant


@pytest.fixture
def module_directory(tmp_path: Path) -> Path:
    directory = tmp_path / "module"
    directory.mkdir()
    (directory / "ha-anthropic-theme.js").write_text("first")
    with patch.object(frontend_module, "FRONTEND_DIRECTORY", directory):
        yield directory


async def test_the_static_path_is_registered_once_per_process(
    hass: HomeAssistant, frontend: None
) -> None:
    with patch.object(
        hass.http,
        "async_register_static_paths",
        wraps=hass.http.async_register_static_paths,
    ) as register:
        await HaAnthropicThemeFrontendModule(hass).async_register()
        await HaAnthropicThemeFrontendModule(hass).async_register()
    assert register.await_count == 1


async def test_the_url_follows_the_content(
    hass: HomeAssistant, frontend: None, module_directory: Path
) -> None:
    module = HaAnthropicThemeFrontendModule(hass)
    await module.async_register()
    first = module.url
    assert first is not None
    module.unregister()
    await module.async_register()
    assert module.url == first
    module.unregister()

    (module_directory / "ha-anthropic-theme.js").write_text("second")
    await module.async_register()
    second = module.url
    assert second is not None
    assert second != first
    assert second.partition("?")[0] == first.partition("?")[0]
    assert first not in hass.data[DATA_EXTRA_MODULE_URL].urls
    assert second in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_unregistering_forgets_the_url_and_can_repeat(
    hass: HomeAssistant, frontend: None
) -> None:
    module = HaAnthropicThemeFrontendModule(hass)
    await module.async_register()
    url = module.url
    assert url in hass.data[DATA_EXTRA_MODULE_URL].urls
    module.unregister()
    module.unregister()
    assert module.url is None
    assert url not in hass.data[DATA_EXTRA_MODULE_URL].urls
