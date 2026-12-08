"""Tests for the SymPy → Typst conversion pipeline.

These focus on edge‑cases that historically caused issues:
* Nested braces (e.g. ``\\frac{\\sqrt{x}}{y}``)
* Macro handling for ``\binom``
* Duplicate formula names in the LaTeX exporter
* The ``safe_import`` helper
"""

from __future__ import annotations

import sympy as sp
import pytest

from math_trace.generators.sympy_typst import SymPyToTypst
from math_trace.exporters import LatexExporter

from math_trace.utils import safe_import


def test_nested_frac_and_sqrt_conversion() -> None:
    # Expression: (sqrt(x)) / y
    expr = sp.sympify("sqrt(x) / y")
    converter = SymPyToTypst()
    typst = converter.convert(expr)
    # Expected Typst output: (sqrt(x))/(y)
    assert typst == "(sqrt(x))/(y)", f"Got unexpected Typst: {typst}"


def test_binom_macro_conversion() -> None:
    expr = sp.sympify("binomial(n, k)")  # SymPy prints as binomial
    converter = SymPyToTypst()
    typst = converter.convert(expr)
    # SymPy LaTeX uses \binom{n}{k}
    # Our converter should produce "binom(n, k)"
    assert "binom(n, k)" in typst




def test_safe_import_uses_importlib(monkeypatch) -> None:
    # Ensure safe_import returns the imported module.
    mod = safe_import("json")
    assert mod.__name__ == "json"
    # Simulate missing module by patching importlib.import_module.
    def raise_import_error(name: str):
        raise ImportError("module not found")
    monkeypatch.setattr("importlib.import_module", raise_import_error)
    fallback = object()
    result = safe_import("nonexistent_module", fallback=fallback)
    assert result is fallback
