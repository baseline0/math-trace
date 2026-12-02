"""HTTP and rendering contracts for the formula dashboard."""

import pytest
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from math_trace.server import create_app


@pytest.mark.parametrize("path", ["/", "/health"])
def test_dashboard_routes_serve_the_formula_editor(path: str) -> None:
    response = TestClient(create_app()).get(path, follow_redirects=False)

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    document = BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")
    title = document.title
    assert title is not None and title.get_text() == "math-trace: Formula Extractor"
    assert document.select_one("input#arxiv-url") is not None
    assert document.select_one('button#fetch-btn[onclick="fetchPaper()"]') is not None
    assert document.select_one("#preview-container") is not None
    assert document.select_one('script[src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"]') is not None

    style = document.select_one("style")
    assert style is not None and ".formula-preview {" in style.get_text()
    script = document.select_one("script:not([src])")
    assert script is not None
    assert "fetch('/api/fetch-paper?url=" in script.get_text()
    assert "fetch('/api/formulas?paper_id=" in script.get_text()
    assert r"\[${formula.latex}\]" in script.get_text()


def test_dashboard_health_alias_returns_identical_html() -> None:
    client = TestClient(create_app())

    assert client.get("/health").content == client.get("/").content
