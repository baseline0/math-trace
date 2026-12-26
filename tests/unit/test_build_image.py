"""The image build delegates to fleet_base.cli.build_image, refuses unpublished fleet-base commits, and pins the exported SHA."""

from __future__ import annotations

import io
import re
import subprocess
import tarfile
from pathlib import Path

import pytest
from fleet_base.cli import build_image as build_image_cli
from typer.testing import CliRunner

from math_trace.constants import REPO_ROOT

PINNED_SHA = "a" * 40


@pytest.fixture
def fake_repo(tmp_path: Path) -> tuple[Path, Path]:
    """Return scratch (repo, fleet_base) paths so snapshots never land in the real repo."""
    repo = tmp_path / "math-trace"
    repo.mkdir()
    fleet_base = tmp_path / "fleet-base"
    fleet_base.mkdir()
    return repo, fleet_base


def _stub_git(monkeypatch: pytest.MonkeyPatch, on_origin: bool) -> list[tuple[str, ...]]:
    """Stub `_git`: fetch and rev-parse succeed; merge-base reports whether the pinned SHA is on origin/main."""
    calls: list[tuple[str, ...]] = []

    def fake_git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        returncode = 0 if (args[0] != "merge-base" or on_origin) else 1
        stdout = PINNED_SHA if args[0] == "rev-parse" else ""
        return subprocess.CompletedProcess(args, returncode, stdout=stdout, stderr="")

    monkeypatch.setattr(build_image_cli, "_git", fake_git)
    return calls


def test_docker_rebuild_delegates_to_canonical_fleet_base_cli() -> None:
    """justfile docker-rebuild invokes fleet_base.cli.build_image rather than a local scripts/build_image.py copy."""
    assert not (REPO_ROOT / "scripts" / "build_image.py").exists()
    justfile = (REPO_ROOT / "justfile").read_text(encoding="utf-8")
    match = re.search(r"^docker-rebuild:\n((?:[ \t]+.*\n)+)", justfile, re.MULTILINE)
    assert match is not None, "docker-rebuild recipe not found in justfile"
    body = match.group(1)
    assert "fleet_base.cli.build_image" in body
    assert "--image math-trace-math-trace" in body
    assert "--no-cache" in body
    assert "scripts/build_image.py" not in body


def test_a_fleet_base_commit_not_on_origin_main_is_refused_before_any_build(
    fake_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A snapshot the registry cannot reproduce must never be built, so the refusal happens before export or docker."""
    repo, fleet_base = fake_repo
    _stub_git(monkeypatch, on_origin=False)
    ran: list[list[str]] = []
    monkeypatch.setattr(subprocess, "run", lambda argv, **kw: ran.append(argv))

    result = CliRunner().invoke(
        build_image_cli.app,
        ["--repo", str(repo), "--fleet-base", str(fleet_base), "--fleet-base-sha", PINNED_SHA],
    )

    assert result.exit_code == 1
    assert ran == [], "no archive export or docker build may run for an unpublished fleet-base commit"
    assert not (repo / ".sibling").exists()
    assert "not on origin/main" in result.output


def test_the_build_exports_and_pins_the_sha_it_checked(
    fake_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The snapshot exported and the docker build argument must be the same commit that passed the origin check."""
    repo, fleet_base = fake_repo
    _stub_git(monkeypatch, on_origin=True)
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as tar:
        payload = b"[project]\nname = 'fleet-base'\n"
        info = tarfile.TarInfo("pyproject.toml")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    ran: list[tuple[list[str], bool]] = []

    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        ran.append((argv, bool(kwargs.get("capture_output"))))
        stdout = archive.getvalue() if argv[:2] == ["git", "-C"] and "archive" in argv else b""
        return subprocess.CompletedProcess(argv, 0, stdout=stdout, stderr=b"")

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = CliRunner().invoke(
        build_image_cli.app,
        [
            "--repo",
            str(repo),
            "--fleet-base",
            str(fleet_base),
            "--fleet-base-sha",
            PINNED_SHA,
            "--image",
            "math-trace-math-trace",
            "--no-cache",
        ],
    )

    assert result.exit_code == 0, result.output
    docker = next(argv for argv, _ in ran if argv[:2] == ["docker", "build"])
    assert "--no-cache" in docker
    assert f"FLEET_BASE_SHA={PINNED_SHA}" in docker
    assert "math-trace-math-trace" in docker
    assert (repo / ".sibling" / "fleet-base" / "pyproject.toml").is_file()


def test_the_sibling_snapshot_is_ignored_by_git() -> None:
    """The exported fleet-base snapshot is a build input, never a tracked file, so its directory is git-ignored."""
    ignored = {line.strip() for line in (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}
    assert ".sibling/" in ignored


def test_the_image_label_records_the_pinned_fleet_base_sha() -> None:
    """The image must say which fleet-base commit it was built from, so the pin can be read back from the image."""
    dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert re.search(r"^ARG FLEET_BASE_SHA$", dockerfile, re.MULTILINE)
    assert re.search(r'^LABEL fleet\.sibling\.fleet-base="\$\{FLEET_BASE_SHA\}"$', dockerfile, re.MULTILINE)
    assert re.search(r"^COPY \.sibling/fleet-base /fleet-base$", dockerfile, re.MULTILINE)
