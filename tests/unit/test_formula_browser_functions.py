"""Characterization tests for formula_browser public functions.

Tests: arxiv_papers, local_models, arxiv_equations, local_model_formulas
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest import mock

import pytest
import typer

from math_trace.formula_browser import (
    arxiv_equations,
    arxiv_papers,
    local_model_formulas,
    local_models,
)


class TestArxivPapers:
    """Test arxiv_papers function for listing cached papers."""

    def test_returns_empty_list_when_cache_dir_missing(self) -> None:
        """When cache directory doesn't exist, returns empty list."""
        with mock.patch("math_trace.formula_browser.CACHE_DIR", Path("/nonexistent/path")):
            result = arxiv_papers(limit=10)
            assert result == []

    def test_returns_papers_with_metadata(self) -> None:
        """Returns list of papers with paper_id, title, authors, equation counts."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir)
            papers_dir = cache_dir / "papers"
            papers_dir.mkdir(parents=True)

            paper_dir = papers_dir / "2301.13848"
            paper_dir.mkdir()

            metadata = {
                "paper_id": "2301.13848",
                "title": "Test Paper Title",
                "authors": "Author One, Author Two",
                "arxiv_url": "https://arxiv.org/abs/2301.13848",
                "extraction_timestamp": "2024-01-01T00:00:00",
                "total_equations": 5,
            }
            (paper_dir / "metadata.json").write_text(json.dumps(metadata))

            equations = [
                {"index": 0, "latex": "x=1", "context": "ctx", "sympy_expr": None, "conversion_status": "pending"},
                {"index": 1, "latex": "y=2", "context": "ctx", "sympy_expr": None, "conversion_status": "converted"},
                {"index": 2, "latex": "z=3", "context": "ctx", "sympy_expr": None, "conversion_status": "converted"},
            ]
            (paper_dir / "equations.jsonl").write_text("\n".join(json.dumps(e) for e in equations))

            with mock.patch("math_trace.formula_browser.CACHE_DIR", cache_dir):
                result = arxiv_papers(limit=10)

                assert len(result) == 1
                assert result[0]["paper_id"] == "2301.13848"
                assert result[0]["title"] == "Test Paper Title"
                assert result[0]["authors"] == "Author One, Author Two"
                assert result[0]["total_equations"] == 3
                assert result[0]["converted_equations"] == 2

    def test_html_escapes_metadata_fields(self) -> None:
        """Title and authors are HTML-escaped for safe output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir)
            papers_dir = cache_dir / "papers"
            papers_dir.mkdir()

            paper_dir = papers_dir / "2301.13848"
            paper_dir.mkdir()

            metadata = {
                "paper_id": "2301.13848",
                "title": "<script>alert('xss')</script>",
                "authors": '<img src=x onerror="alert(1)">',
            }
            (paper_dir / "metadata.json").write_text(json.dumps(metadata))
            (paper_dir / "equations.jsonl").write_text('{"index": 0, "latex": "x=1"}')

            with mock.patch("math_trace.formula_browser.CACHE_DIR", cache_dir):
                result = arxiv_papers(limit=10)

                assert "&lt;script&gt;" in result[0]["title"]
                assert "&lt;img" in result[0]["authors"]
                assert "<script>" not in result[0]["title"]

    def test_skips_papers_with_invalid_metadata(self) -> None:
        """Skips papers with non-dict or missing paper_id metadata."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir)
            papers_dir = cache_dir / "papers"
            papers_dir.mkdir()

            valid_dir = papers_dir / "valid"
            valid_dir.mkdir()
            (valid_dir / "metadata.json").write_text(json.dumps({"paper_id": "valid", "title": "Valid"}))
            (valid_dir / "equations.jsonl").write_text("")

            invalid_dir = papers_dir / "invalid"
            invalid_dir.mkdir()
            (invalid_dir / "metadata.json").write_text(json.dumps(["not", "a", "dict"]))

            missing_dir = papers_dir / "missing"
            missing_dir.mkdir()
            (missing_dir / "metadata.json").write_text(json.dumps({"title": "Missing ID"}))

            with mock.patch("math_trace.formula_browser.CACHE_DIR", cache_dir):
                result = arxiv_papers(limit=10)

                assert len(result) == 1
                assert result[0]["paper_id"] == "valid"

    def test_respects_limit_parameter(self) -> None:
        """Limits number of returned papers."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir)
            papers_dir = cache_dir / "papers"
            papers_dir.mkdir()

            for i in range(5):
                paper_dir = papers_dir / f"paper{i}"
                paper_dir.mkdir()
                (paper_dir / "metadata.json").write_text(json.dumps({"paper_id": f"paper{i}", "title": f"Paper {i}"}))
                (paper_dir / "equations.jsonl").write_text("")

            with mock.patch("math_trace.formula_browser.CACHE_DIR", cache_dir):
                result = arxiv_papers(limit=3)
                assert len(result) == 3


class TestLocalModels:
    """Test local_models function for finding model files."""

    def test_returns_empty_list_for_no_matches(self) -> None:
        """Returns empty list when no matching files exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = local_models(pattern="*/src/model.py", root=tmpdir)
            assert result == []

    def test_finds_model_py_files(self) -> None:
        """Finds model.py files matching the pattern."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            model_dir = root / "project" / "src"
            model_dir.mkdir(parents=True)
            (model_dir / "model.py").write_text("class Formula: pass\nFORMULAS = {'test': Formula('x')}")

            result = local_models(pattern="*/src/model.py", root=tmpdir)

            assert len(result) == 1
            assert result[0]["path"].endswith("project/src/model.py")
            assert result[0]["formula_count"] == 1

    def test_extracts_formula_names_via_regex(self) -> None:
        """Extracts formula names from FORMULAS dict using regex."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            model_dir = root / "project" / "src"
            model_dir.mkdir(parents=True)
            content = """
class Formula: pass
FORMULAS = {
    'formula_one': Formula('x'),
    "formula_two": Formula('y'),
}
"""
            (model_dir / "model.py").write_text(content)

            result = local_models(pattern="*/src/model.py", root=tmpdir)

            assert len(result) == 1
            assert result[0]["formula_count"] == 2
            names = {f["name"] for f in result[0]["formulas"]}
            assert names == {"formula_one", "formula_two"}

    def test_rejects_unsafe_patterns(self) -> None:
        """Rejects glob patterns not in SAFE_PATTERNS whitelist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = local_models(pattern="**/*.py", root=tmpdir)
            assert result == []

    def test_limits_results_to_prevent_dos(self) -> None:
        """Limits number of model files returned."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            for i in range(1001):
                model_dir = root / f"model{i}" / "src"
                model_dir.mkdir(parents=True)
                (model_dir / "model.py").write_text("FORMULAS = {'f': 'x'}")

            result = local_models(pattern="*/src/model.py", root=tmpdir)

            assert len(result) <= 1000


class TestArxivEquations:
    """Test arxiv_equations function for retrieving equations from a paper."""

    def test_returns_paper_with_equations(self) -> None:
        """Returns paper metadata and equations list."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_base = Path(tmpdir) / ".math-trace" / "arxiv-cache" / "papers"
            cache_base.mkdir(parents=True)

            paper_dir = cache_base / "2301.13848"
            paper_dir.mkdir()

            metadata = {
                "paper_id": "2301.13848",
                "title": "Test Title",
                "authors": "Test Author",
            }
            (paper_dir / "metadata.json").write_text(json.dumps(metadata))

            equations = [
                {"index": 0, "latex": "x=1", "context": "ctx", "sympy_expr": None, "conversion_status": "pending"},
                {"index": 1, "latex": "y=2", "context": "ctx", "sympy_expr": "y-2", "conversion_status": "converted"},
            ]
            (paper_dir / "equations.jsonl").write_text("\n".join(json.dumps(e) for e in equations))

            with mock.patch("math_trace.formula_browser.Path.home", return_value=Path(tmpdir)):
                result = arxiv_equations(paper_id="2301.13848")

                assert result["paper_id"] == "2301.13848"
                assert result["title"] == "Test Title"
                assert result["authors"] == "Test Author"
                assert result["total_equations"] == 2
                assert len(result["equations"]) == 2

    def test_exits_with_error_for_missing_paper(self) -> None:
        """Raises typer.Exit(1) when paper not found."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_base = Path(tmpdir) / ".math-trace" / "arxiv-cache" / "papers"
            cache_base.mkdir(parents=True)

            with mock.patch("math_trace.formula_browser.Path.home", return_value=Path(tmpdir)):
                with pytest.raises(typer.Exit) as exc_info:
                    arxiv_equations(paper_id="nonexistent")
                assert exc_info.value.exit_code == 1

    @pytest.mark.parametrize("paper_id", ["../secret", "..", "."])
    def test_rejects_a_paper_id_that_is_not_one_path_component(self, paper_id: str) -> None:
        """A paper id never resolves outside the papers cache, even when the target exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_base = Path(tmpdir) / ".math-trace" / "arxiv-cache" / "papers"
            cache_base.mkdir(parents=True)
            secret = cache_base.parent / "secret"
            secret.mkdir()
            (secret / "metadata.json").write_text(json.dumps({"title": "secret"}))

            with mock.patch("math_trace.formula_browser.Path.home", return_value=Path(tmpdir)):
                with pytest.raises(typer.Exit) as exc_info:
                    arxiv_equations(paper_id=paper_id)
                assert exc_info.value.exit_code == 1


class TestLocalModelFormulas:
    """Test local_model_formulas function for extracting formulas from model.py."""

    def test_exits_with_error_for_missing_file(self) -> None:
        """Raises typer.Exit(1) when file doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            missing_path = Path(tmpdir) / "missing.py"
            with pytest.raises(typer.Exit) as exc_info:
                local_model_formulas(path=str(missing_path))
            assert exc_info.value.exit_code == 1

    def test_returns_error_for_missing_formulas_dict(self) -> None:
        """Returns error when FORMULAS dict not found in file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = Path(tmpdir) / "model.py"
            model_path.write_text("# No FORMULAS here")

            result = local_model_formulas(path=str(model_path))

            assert "error" in result
            assert result["formulas"] == []

    def test_validates_latex_size_limit(self) -> None:
        """Skips formulas with LaTeX exceeding MAX_LATEX_SIZE."""
        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = Path(tmpdir) / "model.py"
            huge_latex = "x" * 15000
            model_path.write_text(f"""
class MockFormula:
    def to_latex(self):
        return "{huge_latex}"

FORMULAS = {{'huge': MockFormula()}}
""")

            result = local_model_formulas(path=str(model_path))

            assert result["formulas"] == [] or (
                len(result["formulas"]) == 1 and "Error" in result["formulas"][0]["latex"]
            )

    def test_handles_import_errors_gracefully(self) -> None:
        """Handles syntax/import errors in model file gracefully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = Path(tmpdir) / "model.py"
            model_path.write_text("invalid python syntax {{")

            result = local_model_formulas(path=str(model_path))

            assert "error" in result
            assert result["formulas"] == []
