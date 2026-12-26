class DuplicateThemeNamesError(Exception):
    def __init__(self, sources_by_name: dict[str, list[str]]) -> None:
        clashes = "; ".join(
            f"{name!r} in {', '.join(sources)}" for name, sources in sources_by_name.items()
        )
        super().__init__(
            f"theme names must be unique across themes-src (change `name:`): {clashes}"
        )
