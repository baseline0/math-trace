"""Custom exception hierarchy for the *math‑trace* package.

All public‑facing errors inherit from :class:`MathTraceError` so that callers can
catch a single base class if they do not need fine‑grained handling.
"""

from __future__ import annotations


class MathTraceError(RuntimeError):
    """Base class for all *math‑trace* errors.

    Subclassing :class:`RuntimeError` preserves the usual exception semantics
    while providing a distinct type for library‑specific failures.
    """


class ConversionError(MathTraceError):
    """Raised when LaTeX cannot be converted to Typst.

    This is used by the conversion pipeline to signal unsupported or malformed
    LaTeX constructs.
    """


class DuplicateFormulaNameError(MathTraceError):
    """Raised when two formulas share the same ``name`` in an export operation.
    """


class CacheError(MathTraceError):
    """Raised for filesystem‑related cache errors.
    """
