"""Errors the command line reports as a usage problem."""

from ha_theme_kit.exceptions.duplicate_theme_names_error import DuplicateThemeNamesError
from ha_theme_kit.exceptions.unknown_themes_error import UnknownThemesError

__all__ = ["DuplicateThemeNamesError", "UnknownThemesError"]
