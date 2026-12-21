<!-- agentic-id: MT_OBSERVED_REFERENCE_CHECK_EVIDENCE_2026_11_28 -->
<!-- doc-class: informational -->
<!-- lifecycle: verify -->
<!-- authority: canonical -->
# Observed reference-check evidence (2026-11-28)

This note records what `just reference-check` **actually did** in a clean checkout. It is a dated observation, not a
contract and not a claim that the gate passes. Re-run the commands before relying on it after any change to the repo,
the Lean toolchain, or `uv.lock`.

- Source revision: `e325958d3d726e2c89feade0a6f8ac6166906834` (tree clean; report `dirty: false`)
- Python: 3.13.15
- Run from the repository root; the fleet harness `VIRTUAL_ENV` was unset and `FLEET_ROOT` was set to the projects root.
- Observed on the base revision before this note was added; the change is documentation and tests only, so the gate behaviour recorded here is unchanged.

## Exact commands

```sh
just reference-check
just test
# underlying gate command, taken verbatim from justfile:
uv run python -m math_trace.reference_check --reference sidorenko-turan --repo <repo> --report <repo>/examples/sidorenko-turan/generated/reference-report.json --record-expected false
# the failing contract test, in isolation:
uv run pytest -q -p no:cacheprovider tests/integration/test_sidorenko_turan_contract.py
```

## Observed output

`just reference-check` exited **1**:

```text
sidorenko-turan: fail (report: .../examples/sidorenko-turan/generated/reference-report.json)
  - contract tests exited 1
  - uv.lock changed: recorded sha256 d7ca27807303b665f2614ee7843a155eb6169b155371616f9a75112ac3cb6424, now aed61370ba59b2366f9ba5989a74f0b68a300c4c6b47974525df43b800bb8107; the dependency pins moved, so re-record the expected hashes
```

The report also recorded these checks as holding:

| Field | Observed |
|---|---|
| `missing_required` | `[]` |
| Build steps | two `uv run python build_table.py` invocations, returncode `0` each |
| `outputs_run_1` / `outputs_run_2` | identical `generated/gap_table.json` SHA-256 `2a8ea44e4957a489bdab6d0b6990f1b6c3c72e8f2255b6c74cb5330b15175258` |
| `deterministic` | `true` |
| `python` | `3.13.15`, matching `expected.python` |
| `source_revision` | `e325958d3d726e2c89feade0a6f8ac6166906834` |

The contract-test failure, in isolation (`1 failed, 5 passed`):

```text
FAILED tests/integration/test_sidorenko_turan_contract.py::TestLeanTranscription::test_lean_statement_compiles
error: unknown module prefix 'Mathlib'
```

`just test` exited **0**:

```text
517 passed, 1 skipped, 164 deselected, 1 warning in 5.26s
```

## What the gate checks (authority: `report.verdict`)

[`report.verdict`](../src/math_trace/reference_check/report.py) is the single source of truth for the verdict. It
checks: required files exist; every declared build step exits 0; the contract tests exit 0; the declared output globs
produce at least one file; two builds from the same checkout produce identical output hashes; the expected-hashes file
is present and readable; and the recorded Python version, output hashes and `uv.lock` SHA-256 match the run.
Provenance (source revision, tag, dirty flag, Python version, input hashes) is written to the report; a dirty tree is
recorded but does not fail the verdict.

In this run, the required-file, build, output, determinism and Python-version checks held; the contract-test and
`uv.lock` checks failed.

## What this does not establish

- **That the gate currently passes.** It does not, for the two observed reasons above.
- **That the Lean transcription compiles.** The contract test that checks it fails here because `lake env lean` cannot
  find `Mathlib.olean` on its search path.
- **That dependency pins match the recorded hashes.** `uv.lock` hashes to `aed61370…`, not the recorded `d7ca2780…`.
- **Third-party reproducibility, peer sign-off, release stability, or v1.0.0 readiness.** Those are separate decisions;
  this note records one local run.
- **Anything about `epidemiology-sir`.** Only `sidorenko-turan` was run.

The generated `examples/sidorenko-turan/generated/reference-report.json` is a gitignored derived artifact. This note
is the committed evidence; the derived report is not itself proof of the step that produced it. See the
[external review guide](EXTERNAL-REVIEW-GUIDE.md) for the procedure.
