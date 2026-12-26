class UnknownThemesError(Exception):
    def __init__(self, slugs: list[str], available: list[str]) -> None:
        super().__init__(
            f"unknown theme {', '.join(slugs)} (available: {', '.join(available) or 'none'})"
        )
