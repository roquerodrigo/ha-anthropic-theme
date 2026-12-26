"""Installs the packaged themes where Home Assistant loads themes from."""

import shutil
from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.components.frontend import DATA_THEMES
from homeassistant.components.frontend import DOMAIN as FRONTEND_DOMAIN
from homeassistant.const import EVENT_THEMES_UPDATED
from homeassistant.core import Event, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry
from homeassistant.util.file import write_utf8_file_atomic
from homeassistant.util.yaml import load_yaml_dict

from ..const import (
    DOMAIN,
    ISSUE_THEMES_NOT_LOADED,
    ISSUE_THEMES_RELOAD_FAILED,
    LOGGER,
    PREVIOUS_DOMAIN,
    THEMES_DIRECTORY,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Collection

    from homeassistant.core import CALLBACK_TYPE, HomeAssistant

PACKAGED_THEMES = Path(__file__).parent.parent / THEMES_DIRECTORY
RELOAD_THEMES_SERVICE = "reload_themes"


class HaAnthropicThemeInstaller:
    """
    Copies the packaged theme files into `<config>/themes/ha_anthropic_theme/`.

    Home Assistant only loads themes from the `frontend: themes:` YAML and replaces
    anything else on every `frontend.reload_themes`, so the themes are installed as
    files the standard `!include_dir_merge_named themes` picks up. The themes are
    reloaded only when a file changed or the frontend does not serve them yet. A
    repair issue explains the fix when the reload fails or the configuration does not
    include that directory, and is re-checked after every reload that works.

    The integration used to be published as `ha_themes`, which installed the same
    themes into `<config>/themes/ha_themes/`. A copy left there defines the same theme
    names, and Home Assistant would keep either one at random, so it is removed.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the installer to a Home Assistant instance."""
        self._hass = hass
        self._installed_themes: tuple[str, ...] = ()
        self._checked_themes: Collection[str] | None = None

    @property
    def target_directory(self) -> Path:
        """Directory the themes are installed into."""
        return Path(self._hass.config.path(THEMES_DIRECTORY, DOMAIN))

    @property
    def previous_target_directory(self) -> Path:
        """Directory the integration installed its themes into before its rename."""
        return Path(self._hass.config.path(THEMES_DIRECTORY, PREVIOUS_DOMAIN))

    @property
    def installed_themes(self) -> tuple[str, ...]:
        """Names of the themes the installed files define, once installed."""
        return self._installed_themes

    @property
    def loaded_themes(self) -> frozenset[str]:
        """Names of the themes the frontend currently serves."""
        themes = self._hass.data.get(DATA_THEMES)
        return frozenset(themes) if themes else frozenset()

    @property
    def _are_themes_loaded(self) -> bool:
        """Whether the frontend serves every installed theme."""
        return set(self._installed_themes) <= self.loaded_themes

    async def async_install(self) -> None:
        """Install or update the theme files and reload the themes if needed."""
        files_changed = await self._hass.async_add_executor_job(self._synchronize_files)
        self._installed_themes = await self._hass.async_add_executor_job(
            self._read_packaged_theme_names
        )
        reload_error = None
        if files_changed or not self._are_themes_loaded:
            reload_error = await self._async_reload_themes()
        self._update_issues(reload_error)
        LOGGER.debug(
            "Installed themes %s into %s", self._installed_themes, self.target_directory
        )

    async def async_uninstall(self) -> None:
        """Remove the installed theme files and reload the frontend themes."""
        await self._hass.async_add_executor_job(self._remove_files)
        await self._async_reload_themes()
        self.clear_issues()

    @callback
    def async_watch_theme_reloads(self) -> CALLBACK_TYPE:
        """Re-check the repair issues after every theme reload that works."""
        return self._hass.bus.async_listen(
            EVENT_THEMES_UPDATED, self._handle_themes_updated
        )

    @callback
    def clear_issues(self) -> None:
        """Remove the integration's repair issues."""
        self._delete_issue(ISSUE_THEMES_NOT_LOADED)
        self._delete_issue(ISSUE_THEMES_RELOAD_FAILED)

    @callback
    def _handle_themes_updated(self, _event: Event) -> None:
        """
        Update the repair issues if the event comes from a reload.

        Changing the default theme fires the same event, but only a reload replaces the
        themes the frontend holds.
        """
        if self._hass.data.get(DATA_THEMES) is not self._checked_themes:
            self._update_issues(None)

    def _remove_files(self) -> None:
        """Delete the installed theme directory, if present."""
        if self.target_directory.exists():
            shutil.rmtree(self.target_directory, onexc=self._log_removal_failure)

    @staticmethod
    def _log_removal_failure(
        _function: Callable[..., object], path: str, error: BaseException
    ) -> None:
        """Report a file that could not be deleted instead of failing."""
        LOGGER.warning("Could not remove %s: %s", path, error)

    def _synchronize_files(self) -> bool:
        """
        Mirror the packaged theme files and return whether any file changed.

        Nothing is deleted before the new files are in place, so a failed write leaves
        the themes that were there.
        """
        files_changed = False
        self.target_directory.mkdir(parents=True, exist_ok=True)
        packaged = {source.name: source for source in PACKAGED_THEMES.glob("*.yaml")}
        for name, source in sorted(packaged.items()):
            content = source.read_bytes()
            target = self.target_directory / name
            if not target.is_file() or target.read_bytes() != content:
                write_utf8_file_atomic(str(target), content, mode="wb")
                files_changed = True
        for stale in self.target_directory.glob("*.yaml"):
            if stale.name not in packaged:
                stale.unlink()
                files_changed = True
                LOGGER.info(
                    "Removed %s: %s is managed by %s and only keeps its themes",
                    stale,
                    self.target_directory,
                    DOMAIN,
                )
        return self._remove_previous_installation() or files_changed

    def _remove_previous_installation(self) -> bool:
        """Delete the themes installed before the rename and return whether any went."""
        previous = self.previous_target_directory
        if not previous.is_dir():
            return False
        themes = set(previous.rglob("*.yaml"))
        shutil.rmtree(previous, onexc=self._log_removal_failure)
        if not previous.exists():
            LOGGER.info(
                "Removed %s: its themes are now installed into %s",
                previous,
                self.target_directory,
            )
        return set(previous.rglob("*.yaml")) != themes

    @staticmethod
    def _read_packaged_theme_names() -> tuple[str, ...]:
        """Return the names of the themes the packaged files define."""
        return tuple(
            str(theme)
            for source in sorted(PACKAGED_THEMES.glob("*.yaml"))
            for theme in load_yaml_dict(source)
        )

    async def _async_reload_themes(self) -> str | None:
        """Ask the frontend to re-read the themes and return the error, if any."""
        try:
            await self._hass.services.async_call(
                FRONTEND_DOMAIN, RELOAD_THEMES_SERVICE, blocking=True
            )
        except HomeAssistantError as error:
            reason = str(error)
        except OSError as error:
            reason = f"Failed to reload themes: {error}"
        else:
            return None
        LOGGER.warning("%s", reason)
        return reason

    def _update_issues(self, reload_error: str | None) -> None:
        """Raise the repair issue that explains why the themes are not loaded."""
        self._checked_themes = self._hass.data.get(DATA_THEMES)
        if reload_error is not None:
            self._create_issue(ISSUE_THEMES_RELOAD_FAILED, {"error": reload_error})
            return
        self._delete_issue(ISSUE_THEMES_RELOAD_FAILED)
        if self._are_themes_loaded:
            self._delete_issue(ISSUE_THEMES_NOT_LOADED)
            return
        self._create_issue(
            ISSUE_THEMES_NOT_LOADED,
            {
                "directory": f"{THEMES_DIRECTORY}/{DOMAIN}",
                "configuration": (
                    "frontend:\n  themes: !include_dir_merge_named themes"
                ),
            },
        )

    def _create_issue(self, issue_id: str, placeholders: dict[str, str]) -> None:
        """Create or update one of the integration's repair issues."""
        issue_registry.async_create_issue(
            self._hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=issue_registry.IssueSeverity.WARNING,
            translation_key=issue_id,
            translation_placeholders=placeholders,
        )

    def _delete_issue(self, issue_id: str) -> None:
        """Remove one of the integration's repair issues, if present."""
        issue_registry.async_delete_issue(self._hass, DOMAIN, issue_id)
