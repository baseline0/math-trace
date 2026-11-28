"""The committed reviewer evidence note stays dated, scoped and linked from the review guide."""

from __future__ import annotations

import re

import pytest

from math_trace.constants import REPO_ROOT

pytestmark = pytest.mark.unit

EVIDENCE_NOTE = REPO_ROOT / "docs" / "REFERENCE-CHECK-EVIDENCE.md"
REVIEW_GUIDE = REPO_ROOT / "docs" / "EXTERNAL-REVIEW-GUIDE.md"
LIVE_MODULE = "src/math_trace/reference_check/__init__.py"


def test_evidence_note_records_exact_commands() -> None:
    body = EVIDENCE_NOTE.read_text(encoding="utf-8")
    assert "just reference-check" in body
    assert "just test" in body
    assert "uv run python -m math_trace.reference_check" in body


def test_evidence_note_is_dated_and_scoped() -> None:
    body = EVIDENCE_NOTE.read_text(encoding="utf-8")
    assert re.search(r"Source revision: `[0-9a-f]{40}`", body)
    assert "## Observed output" in body
    assert "## What this does not establish" in body
    assert "gitignored derived artifact" in body


def test_review_guide_links_evidence_and_live_module() -> None:
    body = REVIEW_GUIDE.read_text(encoding="utf-8")
    assert "REFERENCE-CHECK-EVIDENCE.md" in body
    assert LIVE_MODULE in body
    assert (REPO_ROOT / LIVE_MODULE).is_file()
