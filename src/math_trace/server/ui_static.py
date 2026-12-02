"""Read packaged styles and scripts for the server dashboards."""

from importlib.resources import files

_STATIC = files(__package__).joinpath("static")


def read_static(name: str) -> str:
    """Read a bundled UTF-8 asset by its internal filename."""
    return _STATIC.joinpath(name).read_text(encoding="utf-8")
