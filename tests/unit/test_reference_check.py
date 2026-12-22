"""The reviewer path must fail loudly and say why. These tests cover each failure, and the pure verdict logic.

The full build is not run here (it takes seconds and writes into the example). The end-to-end run is the recipe
`just reference-check`, and its report is the evidence.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from math_trace import reference_check as rc
from math_trace.reference_check import report as report_module


def _passing_report(**overrides: object) -> rc.Report:
    base: dict[str, object] = {
        "reference": "ref",
        "source_revision": "abc",
        "tag": None,
        "dirty": False,
        "python": "3.13",
        "outputs_run_1": {"out.json": "h"},
        "outputs_run_2": {"out.json": "h"},
        "steps": [rc.StepResult(argv=("uv", "run"), returncode=0, seconds=0.1)],
        "tests_returncode": 0,
        "deterministic": True,
    }
    base.update(overrides)
    return rc.Report(**base)  # type: ignore[arg-type]


def test_a_report_where_every_check_holds_passes() -> None:
    report = _passing_report()

    assert rc.verdict(report) == []
    assert report.result == "pass"


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"missing_required": ["src/model.py"]}, "required files missing: src/model.py"),
        ({"steps": [rc.StepResult(argv=("uv", "run", "x"), returncode=1, seconds=0.1)]}, "build step exited 1"),
        ({"tests_returncode": 1}, "contract tests exited 1"),
        ({"outputs_run_1": {}, "outputs_run_2": {}, "deterministic": False}, "produced no outputs"),
        ({"deterministic": False}, "two builds from the same checkout produced different outputs"),
    ],
)
def test_each_failed_check_is_named_in_the_report(overrides: dict[str, object], reason: str) -> None:
    report = _passing_report(**overrides)

    reasons = rc.verdict(report)

    assert any(reason in r for r in reasons), reasons
    report.failures = reasons
    assert report.result == "fail"


def test_verdict_names_only_the_missing_file_when_the_build_cannot_run() -> None:
    """A missing required file stops the check before the build; nothing build-derived is named."""
    report = _passing_report(
        missing_required=["src/model.py"],
        tests_returncode=None,
        outputs_run_1={},
        outputs_run_2={},
        deterministic=False,
        uv_lock_sha256="lock",
        expected=_expected(),
    )

    assert rc.verdict(report) == ["required files missing: src/model.py"]


def test_python_version_mismatch_is_reported_with_reason() -> None:
    """When expected Python version differs, verdict names the version delta clearly."""
    expected = rc.ExpectedHashes(
        python="3.13.15",
        uv_lock_sha256="abc123def456",
        outputs={"out.json": "h1"},
    )
    report = _passing_report(
        python="3.13.1",
        uv_lock_sha256="abc123def456",  # Keep lock the same to isolate version mismatch
        expected=expected,
    )

    reasons = rc.expected_reasons(report, expected)

    assert len(reasons) == 1
    assert "python version changed" in reasons[0]
    assert "3.13.15" in reasons[0]
    assert "3.13.1" in reasons[0]
    assert "re-record" in reasons[0]


def test_missing_required_lists_only_the_absent_files(tmp_path: Path) -> None:
    (tmp_path / "ex").mkdir()
    (tmp_path / "ex" / "present.py").write_text("x = 1\n")
    reference = rc.Reference(
        directory="ex", build=(), required=("present.py", "absent.py"), outputs=(), contract_tests=()
    )

    assert rc.missing_required(reference, tmp_path) == ["absent.py"]


def test_hashes_are_sorted_and_change_when_content_changes(tmp_path: Path) -> None:
    (tmp_path / "b.txt").write_text("one")
    (tmp_path / "a.txt").write_text("two")
    first = rc.hash_files(tmp_path, ("*.txt",))

    (tmp_path / "b.txt").write_text("changed")
    second = rc.hash_files(tmp_path, ("*.txt",))

    assert list(first) == ["a.txt", "b.txt"]
    assert first["a.txt"] == second["a.txt"]
    assert first["b.txt"] != second["b.txt"]


def test_provenance_outside_a_git_repository_is_explicitly_unknown(tmp_path: Path) -> None:
    revision, tag, dirty = rc.provenance(tmp_path)

    assert (revision, tag, dirty) == ("unknown", None, False)


def test_an_unknown_reference_is_refused_with_the_known_names(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        rc.app,
        [
            "--reference",
            "no-such-reference",
            "--repo",
            str(tmp_path),
            "--report",
            str(tmp_path / "r.json"),
            "--record-expected",
            "false",
        ],
    )

    assert result.exit_code == 2
    assert "known: epidemiology-sir, sidorenko-turan" in result.output
    assert not (tmp_path / "r.json").exists()


def test_the_epidemiology_reference_is_registered_with_its_contract_tests() -> None:
    reference = rc.REFERENCES["epidemiology-sir"]

    assert reference.build and reference.contract_tests
    assert "generated/sir_equations.json" in reference.outputs


def test_the_sidorenko_turan_reference_is_registered_with_its_contract_tests() -> None:
    reference = rc.REFERENCES["sidorenko-turan"]

    assert reference.build and reference.contract_tests
    assert "generated/gap_table.json" in reference.outputs
    assert reference.expected == "expected-hashes.json"


def _expected(**overrides: object) -> rc.ExpectedHashes:
    base: dict[str, object] = {"python": "3.13", "uv_lock_sha256": "lock", "outputs": {"out.json": "h"}}
    base.update(overrides)
    return rc.ExpectedHashes(**base)  # type: ignore[arg-type]


def test_outputs_and_uv_lock_matching_the_recorded_hashes_pass() -> None:
    report = _passing_report(uv_lock_sha256="lock", expected=_expected())

    assert rc.verdict(report) == []


def test_a_changed_output_is_named_in_the_reason() -> None:
    report = _passing_report(
        uv_lock_sha256="lock",
        outputs_run_1={"out.json": "changed"},
        outputs_run_2={"out.json": "changed"},
        expected=_expected(),
    )

    assert rc.verdict(report) == ["output differs from the recorded hash: out.json"]


def test_a_changed_uv_lock_hash_is_named_in_the_reason() -> None:
    report = _passing_report(uv_lock_sha256="other", expected=_expected())

    reasons = rc.verdict(report)

    assert len(reasons) == 1
    assert reasons[0].startswith("uv.lock changed: recorded sha256 lock, now other")


def test_a_python_change_is_named_and_not_reported_as_output_drift() -> None:
    report = _passing_report(
        python="3.12",
        uv_lock_sha256="lock",
        outputs_run_1={"out.json": "changed"},
        outputs_run_2={"out.json": "changed"},
        expected=_expected(),
    )

    reasons = rc.verdict(report)

    assert len(reasons) == 1
    assert reasons[0].startswith("python version changed: recorded 3.13, running 3.12")


def test_epidemiology_sir_without_an_expected_file_is_unchanged() -> None:
    assert rc.REFERENCES["epidemiology-sir"].expected is None

    report = _passing_report(uv_lock_sha256="anything")

    assert rc.verdict(report) == []


def test_dirty_report_does_not_fail_verdict() -> None:
    report = _passing_report(dirty=True)

    assert rc.verdict(report) == []
    assert report.result == "pass"


def test_python_and_uv_lock_changes_are_both_reported() -> None:
    expected = _expected(python="3.13.15", uv_lock_sha256="old-lock")
    report = _passing_report(
        python="3.13.1",
        uv_lock_sha256="new-lock",
        outputs_run_1={"out.json": "changed"},
        outputs_run_2={"out.json": "changed"},
        expected=expected,
    )

    reasons = rc.expected_reasons(report, expected)

    assert any("python version changed" in r for r in reasons)
    assert any(r.startswith("uv.lock changed: recorded sha256 old-lock, now new-lock") for r in reasons)
    assert not any("output differs from the recorded hash" in r for r in reasons)


def test_expected_problem_is_reported_as_failure() -> None:
    report = _passing_report(expected_problem="expected hashes file missing: examples/x/expected-hashes.json")

    reasons = rc.verdict(report)

    assert reasons == ["expected hashes file missing: examples/x/expected-hashes.json"]
    report.failures = reasons
    assert report.result == "fail"


def test_read_expected_reports_missing_and_unreadable(tmp_path: Path) -> None:
    ref = rc.Reference(
        directory="ex", build=(), required=(), outputs=(), contract_tests=(), expected="expected-hashes.json"
    )
    missing = tmp_path / "missing.json"
    expected, problem = rc.read_expected(missing, ref)
    assert expected is None
    assert problem == "expected hashes file missing: ex/expected-hashes.json"

    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    expected, problem = rc.read_expected(bad, ref)
    assert expected is None
    assert problem is not None
    assert problem.startswith("expected hashes file unreadable: ex/expected-hashes.json (")


def test_read_expected_reports_an_unreadable_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ref = rc.Reference(
        directory="ex", build=(), required=(), outputs=(), contract_tests=(), expected="expected-hashes.json"
    )
    path = tmp_path / "expected-hashes.json"
    path.write_text("{}", encoding="utf-8")

    def deny_read(self: Path, *args: object, **kwargs: object) -> str:
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "read_text", deny_read)

    expected, problem = rc.read_expected(path, ref)

    assert expected is None
    assert problem is not None
    assert problem.startswith("expected hashes file unreadable: ex/expected-hashes.json (")


def test_expected_payload_records_first_run_outputs() -> None:
    report = _passing_report(python="3.13.2", uv_lock_sha256="locksha", outputs_run_1={"b.json": "2", "a.json": "1"})

    assert rc.expected_payload(report) == {
        "python": "3.13.2",
        "uv_lock_sha256": "locksha",
        "outputs": {"b.json": "2", "a.json": "1"},
    }


def test_check_threads_the_injected_runner_through_build_and_contract_tests(tmp_path: Path) -> None:
    base = tmp_path / "ex"
    base.mkdir()
    (base / "model.py").write_text("x = 1\n")
    (base / "out.json").write_text("{}")
    reference = rc.Reference(
        directory="ex",
        build=(("uv", "run", "python", "model.py"),),
        required=("model.py",),
        outputs=("*.json",),
        contract_tests=("tests/test_contract.py",),
    )
    calls: list[tuple[list[str], Path]] = []

    def fake_runner(argv, **kwargs):
        calls.append((list(argv), Path(kwargs["cwd"])))
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    report = report_module.check("ref", tmp_path, {"ref": reference}, runner=fake_runner)

    assert report.result == "pass"
    assert [argv[:3] for argv, _ in calls] == [
        ["uv", "run", "python"],
        ["uv", "run", "python"],
        ["uv", "run", "pytest"],
    ]
    assert [cwd for _, cwd in calls] == [base, base, tmp_path]


def test_record_expected_true_without_expected_file_is_refused(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        rc.app,
        [
            "--reference",
            "epidemiology-sir",
            "--repo",
            str(tmp_path),
            "--report",
            str(tmp_path / "r.json"),
            "--record-expected",
            "true",
        ],
    )

    assert result.exit_code == 2
    assert "has no expected-hashes file to record" in result.output
    assert not (tmp_path / "r.json").exists()


def test_cli_writes_report_and_exits_1_on_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    failing = _passing_report(missing_required=["src/model.py"])
    failing.failures = rc.verdict(failing)

    monkeypatch.setattr(rc, "check", lambda *args, **kwargs: failing)
    report_path = tmp_path / "r.json"
    result = CliRunner().invoke(
        rc.app,
        [
            "--reference",
            "epidemiology-sir",
            "--repo",
            str(tmp_path),
            "--report",
            str(report_path),
            "--record-expected",
            "false",
        ],
    )

    assert result.exit_code == 1
    assert report_path.is_file()
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["result"] == "fail"
    assert "required files missing: src/model.py" in payload["failures"]


def test_cli_records_expected_hashes_on_passing_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    passing = _passing_report(
        reference="sidorenko-turan",
        python="3.13.2",
        uv_lock_sha256="locksha",
        outputs_run_1={"generated/gap_table.json": "abc"},
        outputs_run_2={"generated/gap_table.json": "abc"},
    )
    passing.failures = []

    monkeypatch.setattr(rc, "check", lambda *args, **kwargs: passing)
    repo = tmp_path
    (repo / "examples" / "sidorenko-turan").mkdir(parents=True)
    report_path = repo / "r.json"
    result = CliRunner().invoke(
        rc.app,
        [
            "--reference",
            "sidorenko-turan",
            "--repo",
            str(repo),
            "--report",
            str(report_path),
            "--record-expected",
            "true",
        ],
    )

    assert result.exit_code == 0, result.output
    expected_path = repo / "examples" / "sidorenko-turan" / "expected-hashes.json"
    assert expected_path.is_file()
    payload = json.loads(expected_path.read_text(encoding="utf-8"))
    assert payload == {
        "outputs": {"generated/gap_table.json": "abc"},
        "python": "3.13.2",
        "uv_lock_sha256": "locksha",
    }
