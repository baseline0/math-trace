"""Unit tests for the lean-hardness dashboard routes."""

from __future__ import annotations

import json
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from math_trace.server import app


def _make_probe_root(tmp_path: Path) -> Path:
    root = tmp_path / "probe"
    reports = root / "reports"
    attempts = reports / "attempts"
    attempts.mkdir(parents=True)
    summary = {
        "alpha": {
            "leanFiles": 1,
            "stubs": 0,
            "targets": ["toy"],
            "meanElapsedMs": 1.0,
            "maxBranches": 0,
            "maxBacktracks": 0,
            "meanProofSteps": 1.0,
            "meanTacticHits": 1.0,
            "frictions": {},
            "attempts": {},
            "attemptFrictions": {},
        }
    }
    (reports / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return root


def test_hardness_summary_endpoint_returns_case_data(tmp_path: Path) -> None:
    root = _make_probe_root(tmp_path)
    client = TestClient(app)

    response = client.get("/api/hardness/summary", params={"root": str(root)})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["totalStubs"] == 0
    assert body["cases"][0]["case_id"] == "alpha"


def test_hardness_case_endpoint_returns_404_for_unknown_case(tmp_path: Path) -> None:
    root = _make_probe_root(tmp_path)
    client = TestClient(app)

    response = client.get("/api/hardness/cases/missing", params={"root": str(root)})

    assert response.status_code == 404


def test_hardness_dashboard_renders(tmp_path: Path) -> None:
    root = _make_probe_root(tmp_path)
    client = TestClient(app)

    response = client.get("/hardness", params={"root": str(root)})

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    document = BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")
    heading = document.select_one("h1")
    assert heading is not None and heading.get_text() == "Lean hardness probe dashboard"
    assert document.select_one("div#cards.cards") is not None
    assert document.select_one("tbody#cases") is not None
    assert document.select_one("tbody#attempts") is not None
    style = document.select_one("style")
    assert style is not None and ".status-error {" in style.get_text()
    script = document.select_one("script:not([src])")
    assert script is not None and 'fetch("/api/hardness/summary")' in script.get_text()


def test_hardness_dashboard_returns_json_404_for_missing_report(tmp_path: Path) -> None:
    response = TestClient(app).get("/hardness", params={"root": str(tmp_path)})

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"detail": f"hardness summary not found: {tmp_path / 'reports' / 'summary.json'}"}
