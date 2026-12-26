"""Runtime data stored on the config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..installation import HaAnthropicThemeInstaller
    from ..support_module import HaAnthropicThemeFrontendModule


@dataclass(frozen=True, slots=True)
class HaAnthropicThemeData:
    """What a loaded entry of Anthropic Theme holds."""

    theme_installer: HaAnthropicThemeInstaller
    frontend_module: HaAnthropicThemeFrontendModule
    installed_themes: tuple[str, ...]


type HaAnthropicThemeConfigEntry = ConfigEntry[HaAnthropicThemeData]
