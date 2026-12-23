"""Characterization tests for formula routes (API + browser fragments)."""

from __future__ import annotations

import asyncio
import json

import pytest
import typer
from fastapi import HTTPException

from math_trace.server import routes_formulas_api, routes_formulas_browser


def test_get_formulas_returns_mapped_equations(monkeypatch):
    monkeypatch.setattr(
        routes_formulas_api,
        "_load_extracted_paper",
        lambda paper_id: {
            "equations": [
                {"latex": "E=mc^2", "context": "Energy mass equivalence"},
                {"latex": "a^2+b^2=c^2", "context": "Pythagorean theorem"},
            ]
        },
    )

    body = asyncio.run(routes_formulas_api.get_formulas("2609.21904"))

    assert body["status"] == "success"
    assert body["formulas"][0] == {
        "id": "eq0",
        "name": "Energy mass equivalence",
        "latex": "E=mc^2",
        "description": "Energy mass equivalence",
        "source_line": 0,
        "source_file": "arxiv",
    }
    assert body["formulas"][1]["id"] == "eq1"


def test_get_formulas_missing_paper_raises_404(monkeypatch):
    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", lambda paper_id: None)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_formulas("missing"))

    assert exc.value.status_code == 404
    assert exc.value.detail == "No formulas found for missing"


def test_get_formulas_empty_equations_returns_success(monkeypatch):
    """A cached paper with zero equations is still a successful load, not a 404."""
    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", lambda paper_id: {"equations": []})

    body = asyncio.run(routes_formulas_api.get_formulas("2609.21904"))

    assert body == {"status": "success", "formulas": []}


def test_get_formulas_file_not_found_maps_to_404(monkeypatch):
    def _missing(_paper_id):
        raise FileNotFoundError("missing")

    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", _missing)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_formulas("missing"))

    assert exc.value.status_code == 404
    assert exc.value.detail == "Formulas not found for missing"


def test_get_preview_returns_latex(monkeypatch):
    monkeypatch.setattr(
        routes_formulas_api,
        "_load_extracted_paper",
        lambda paper_id: {"equations": [{"latex": "x+y"}, {"latex": "a=b"}]},
    )

    body = asyncio.run(routes_formulas_api.get_preview("2609.21904", "eq1"))

    assert body == {"status": "success", "latex": "a=b"}


@pytest.mark.parametrize("formula_id", ["bad", "eq", "eqx"])
def test_get_preview_invalid_id_returns_400(monkeypatch, formula_id):
    monkeypatch.setattr(
        routes_formulas_api,
        "_load_extracted_paper",
        lambda paper_id: {"equations": [{"latex": "x+y"}]},
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("2609.21904", formula_id))

    assert exc.value.status_code == 400
    assert exc.value.detail == "Invalid formula ID"


def test_get_preview_numeric_id_returns_latex(monkeypatch):
    monkeypatch.setattr(
        routes_formulas_api,
        "_load_extracted_paper",
        lambda paper_id: {"equations": [{"latex": "x+y"}, {"latex": "a=b"}]},
    )

    body = asyncio.run(routes_formulas_api.get_preview("2609.21904", "1"))

    assert body == {"status": "success", "latex": "a=b"}


def test_get_preview_empty_equations_returns_404(monkeypatch):
    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", lambda paper_id: {"equations": []})

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("2609.21904", "eq0"))

    assert exc.value.status_code == 404
    assert exc.value.detail == "Formula eq0 not found"


def test_get_preview_out_of_range_returns_404(monkeypatch):
    monkeypatch.setattr(
        routes_formulas_api,
        "_load_extracted_paper",
        lambda paper_id: {"equations": [{"latex": "x+y"}]},
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("2609.21904", "eq2"))

    assert exc.value.status_code == 404
    assert exc.value.detail == "Formula eq2 not found"


@pytest.mark.parametrize("formula_id", ["eq-1", "-1"])
def test_get_preview_negative_index_returns_404(monkeypatch, formula_id):
    """A negative index must not wrap around to the last equation with a 200."""
    monkeypatch.setattr(
        routes_formulas_api,
        "_load_extracted_paper",
        lambda paper_id: {"equations": [{"latex": "first"}, {"latex": "last"}]},
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("2609.21904", formula_id))

    assert exc.value.status_code == 404
    assert exc.value.detail == f"Formula {formula_id} not found"


def test_browse_arxiv_papers_renders_fragment(monkeypatch):
    monkeypatch.setattr(
        "math_trace.formula_browser.arxiv_papers",
        lambda limit=20: [
            {
                "paper_id": "2609.21904",
                "title": "A <Test> Paper",
                "total_equations": 3,
                "converted_equations": 2,
            }
        ],
    )

    resp = asyncio.run(routes_formulas_browser.browse_arxiv_papers())

    assert resp.status_code == 200
    assert "A &lt;Test&gt; Paper" in bytes(resp.body).decode()
    assert "/api/formulas/arxiv/2609.21904/equations" in bytes(resp.body).decode()


def test_browse_arxiv_papers_empty(monkeypatch):
    monkeypatch.setattr("math_trace.formula_browser.arxiv_papers", lambda limit=20: [])

    resp = asyncio.run(routes_formulas_browser.browse_arxiv_papers())

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == (
        '<p style="color: #999;">No cached papers found. Use POST /api/arxiv/extract to download one.</p>'
    )


def test_browse_local_models_renders_fragment(monkeypatch):
    monkeypatch.setattr(
        "math_trace.formula_browser.local_models",
        lambda pattern="*/src/model.py", root=".": [{"path": "examples/sir/src/model.py", "formula_count": 2}],
    )

    resp = asyncio.run(routes_formulas_browser.browse_local_models())

    assert resp.status_code == 200
    body = bytes(resp.body).decode()
    assert "examples/sir/src/model.py" in body
    assert "2 formulas" in body


def test_get_arxiv_equations_renders_buttons(monkeypatch):
    monkeypatch.setattr(
        "math_trace.formula_browser.arxiv_equations",
        lambda paper_id: {
            "title": "Paper",
            "authors": "Author",
            "equations": [{"name": "eq1", "latex": "x+y", "sympy_expr": "x+y"}],
        },
    )

    resp = asyncio.run(routes_formulas_browser.get_arxiv_equations("2609.21904"))

    assert resp.status_code == 200
    body = bytes(resp.body).decode()
    assert "window.insertFormula" in body
    assert "x+y" in body


def test_get_local_model_formulas_error_renders_message(monkeypatch):
    monkeypatch.setattr(
        "math_trace.formula_browser.local_model_formulas",
        lambda path: {"error": "bad file", "formulas": []},
    )

    resp = asyncio.run(routes_formulas_browser.get_local_model_formulas("bad.py"))

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #d32f2f;">Unable to load formulas from this file.</p>'


def test_get_local_model_formulas_renders_formulas(monkeypatch):
    monkeypatch.setattr(
        "math_trace.formula_browser.local_model_formulas",
        lambda path: {"error": None, "formulas": [{"name": "f1", "latex": "E=mc^2"}]},
    )

    resp = asyncio.run(routes_formulas_browser.get_local_model_formulas("model.py"))

    assert resp.status_code == 200
    body = bytes(resp.body).decode()
    assert "f1" in body
    assert "E=mc^2" in body


def test_get_formulas_unexpected_error_maps_to_500(monkeypatch):
    def _boom(_paper_id):
        raise RuntimeError("boom")

    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", _boom)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_formulas("x"))

    assert exc.value.status_code == 500
    assert exc.value.detail == "boom"


def test_get_preview_unexpected_error_maps_to_500(monkeypatch):
    def _boom(_paper_id):
        raise RuntimeError("boom")

    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", _boom)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("x", "eq0"))

    assert exc.value.status_code == 500
    assert exc.value.detail == "boom"


def test_get_preview_loader_value_error_maps_to_500(monkeypatch):
    """A ValueError from the loader is a server fault, not an invalid formula ID."""

    def _corrupt(_paper_id):
        raise json.JSONDecodeError("Expecting value", "{", 0)

    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", _corrupt)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("x", "eq0"))

    assert exc.value.status_code == 500
    assert exc.value.detail.startswith("Expecting value")


def test_browse_arxiv_papers_error_renders_fragment(monkeypatch):
    def _boom(limit=20):
        raise RuntimeError("boom")

    monkeypatch.setattr("math_trace.formula_browser.arxiv_papers", _boom)

    resp = asyncio.run(routes_formulas_browser.browse_arxiv_papers())

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #999;">Unable to load papers. Please try again.</p>'


def test_browse_arxiv_papers_rendering_error_returns_fragment(monkeypatch):
    """A malformed paper entry renders the error fragment instead of escaping as HTTP 500."""
    monkeypatch.setattr("math_trace.formula_browser.arxiv_papers", lambda limit=20: [{"paper_id": "x"}])

    resp = asyncio.run(routes_formulas_browser.browse_arxiv_papers())

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #999;">Unable to load papers. Please try again.</p>'


def test_browse_local_models_empty_renders_message(monkeypatch):
    monkeypatch.setattr("math_trace.formula_browser.local_models", lambda pattern="*/src/model.py", root=".": [])

    resp = asyncio.run(routes_formulas_browser.browse_local_models())

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == (
        '<p style="color: #999;">No model.py files found matching pattern. Try exploring examples/*/src/model.py</p>'
    )


def test_browse_local_models_error_renders_fragment(monkeypatch):
    def _boom(pattern="*/src/model.py", root="."):
        raise RuntimeError("boom")

    monkeypatch.setattr("math_trace.formula_browser.local_models", _boom)

    resp = asyncio.run(routes_formulas_browser.browse_local_models())

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #999;">Unable to load models. Please try again.</p>'


def test_browse_local_models_rendering_error_returns_fragment(monkeypatch):
    """A malformed model entry renders the error fragment instead of escaping as HTTP 500."""
    monkeypatch.setattr(
        "math_trace.formula_browser.local_models", lambda pattern="*/src/model.py", root=".": [{"path": "x"}]
    )

    resp = asyncio.run(routes_formulas_browser.browse_local_models())

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #999;">Unable to load models. Please try again.</p>'


def test_get_arxiv_equations_error_renders_fragment(monkeypatch):
    def _boom(paper_id):
        raise RuntimeError("boom")

    monkeypatch.setattr("math_trace.formula_browser.arxiv_equations", _boom)

    resp = asyncio.run(routes_formulas_browser.get_arxiv_equations("x"))

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #d32f2f;">Unable to load equations. Please try again.</p>'


def test_get_arxiv_equations_cli_exit_returns_fragment(monkeypatch):
    """A missing paper raises typer.Exit in the CLI helper; the HTMX route still returns HTML."""

    def _exit(paper_id):
        raise typer.Exit(1)

    monkeypatch.setattr("math_trace.formula_browser.arxiv_equations", _exit)

    resp = asyncio.run(routes_formulas_browser.get_arxiv_equations("missing"))

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #d32f2f;">Unable to load equations. Please try again.</p>'


def test_get_arxiv_equations_rendering_error_returns_fragment(monkeypatch):
    """A malformed equation renders the error fragment instead of a traceback."""
    monkeypatch.setattr(
        "math_trace.formula_browser.arxiv_equations",
        lambda paper_id: {"title": "Paper", "authors": "Author", "equations": [{"name": "eq1"}]},
    )

    resp = asyncio.run(routes_formulas_browser.get_arxiv_equations("2609.21904"))

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #d32f2f;">Unable to load equations. Please try again.</p>'


def test_get_local_model_formulas_exception_renders_fragment(monkeypatch):
    def _boom(path):
        raise RuntimeError("boom")

    monkeypatch.setattr("math_trace.formula_browser.local_model_formulas", _boom)

    resp = asyncio.run(routes_formulas_browser.get_local_model_formulas("bad.py"))

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #d32f2f;">Unable to load formulas from this file.</p>'


def test_get_local_model_formulas_cli_exit_returns_fragment(monkeypatch):
    """A missing file raises typer.Exit in the CLI helper; the HTMX route still returns HTML."""

    def _exit(path):
        raise typer.Exit(1)

    monkeypatch.setattr("math_trace.formula_browser.local_model_formulas", _exit)

    resp = asyncio.run(routes_formulas_browser.get_local_model_formulas("missing.py"))

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #d32f2f;">Unable to load formulas from this file.</p>'


def test_get_local_model_formulas_rendering_error_returns_fragment(monkeypatch):
    """A malformed formula entry renders the error fragment instead of a traceback."""
    monkeypatch.setattr(
        "math_trace.formula_browser.local_model_formulas",
        lambda path: {"formulas": [{"name": "f1"}]},
    )

    resp = asyncio.run(routes_formulas_browser.get_local_model_formulas("model.py"))

    assert resp.status_code == 200
    assert bytes(resp.body).decode() == '<p style="color: #d32f2f;">Unable to load formulas from this file.</p>'


def test_get_formulas_http_exception_from_loader_propagates(monkeypatch):
    def _raise_http(_paper_id):
        raise HTTPException(status_code=418, detail="teapot")

    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", _raise_http)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_formulas("x"))

    assert exc.value.status_code == 418
    assert exc.value.detail == "teapot"


def test_get_preview_missing_paper_raises_404(monkeypatch):
    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", lambda paper_id: None)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("missing", "eq0"))

    assert exc.value.status_code == 404
    assert exc.value.detail == "Paper missing not found"


def test_get_preview_file_not_found_maps_to_404(monkeypatch):
    def _missing(_paper_id):
        raise FileNotFoundError("missing")

    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", _missing)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("missing", "eq0"))

    assert exc.value.status_code == 404
    assert exc.value.detail == "Paper missing not found"


def test_get_preview_http_exception_from_loader_propagates(monkeypatch):
    def _raise_http(_paper_id):
        raise HTTPException(status_code=418, detail="teapot")

    monkeypatch.setattr(routes_formulas_api, "_load_extracted_paper", _raise_http)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_formulas_api.get_preview("x", "eq0"))

    assert exc.value.status_code == 418
    assert exc.value.detail == "teapot"
