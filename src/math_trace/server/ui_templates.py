"""Render dashboard HTML with its bundled styles and scripts inlined."""

from importlib.resources import files
from string import Template

from .ui_static import read_static

_TEMPLATES = files(__package__).joinpath("templates")


def _render(page: str) -> str:
    template = Template(_TEMPLATES.joinpath(f"{page}.html").read_text(encoding="utf-8"))
    return template.substitute(stylesheet=read_static(f"{page}.css"), script=read_static(f"{page}.js"))


DASHBOARD_HTML = _render("dashboard")
HARDNESS_HTML = _render("hardness")
