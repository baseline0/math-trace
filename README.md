# math-trace

[![Tests](https://github.com/baseline0/math-trace/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/baseline0/math-trace/actions)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://docs.astral.sh/ruff/)

**math-trace makes mathematical references reproducible: each reference connects its equations, assumptions, implementation, tests, and generated results in one inspectable workflow.**

Its flagship reference, `sidorenko-turan`, reproduces one result: a Turán-density bound for r-uniform hypergraphs with r ≥ 3. The paper proves that bound. It is not a proof of Sidorenko's conjecture. The reviewer command `just reference-check` rebuilds the reference from one checkout, checks it, and writes a JSON report.

**Status: pre-release.** The version is 0.1.0. v1.0.0 is not tagged, and the external reproducibility review has not started.

## Community registry

See docs/community-registry.md for available references.

## Quickstart

You need `git`, [`uv`](https://docs.astral.sh/uv/), and [`just`](https://just.systems). `uv` fetches Python 3.13 from `.python-version` and installs the locked dependencies.

```bash
git clone https://github.com/baseline0/math-trace.git
cd math-trace
uv sync --frozen        # Python 3.13 and the dependencies pinned in uv.lock
just reference-check    # rebuilds sidorenko-turan twice, then runs its contract tests
echo $?                 # 0 = pass, 1 = fail
just init-reference --name my-ref   # scaffold a new reference from sidorenko-turan
```

On success the command's last line is `sidorenko-turan: pass (report: .../examples/sidorenko-turan/generated/reference-report.json)`. On failure it prints one line per failed check, for example `contract tests exited 1`, and exits 1. The report is written in both cases, so the failure can be read there.

To check the other registered reference, `epidemiology-sir` (a secondary example), run `just reference-check epidemiology-sir`. An unknown name exits 2 and lists the known names.

## Worked example: the flagship reference

`sidorenko-turan` lives in `examples/sidorenko-turan/`. It states, for every r-uniform forbidden hypergraph F with r ≥ 3 and m ≥ 1 edges:

> turanDensity F ≤ 1 − c_r / m^((r−1)/r),

with c_r given explicitly. The constant is `paperConstant` and the gap is `paperGap` in `lean_statement.lean`, transcribed from the upstream Lean project `xliu2022/improved-sidorenko-lean` at commit `ba6f109` (the file notes one compile-only change: `import Mathlib` and `noncomputable`).

What the reference contains:

- `build_table.py` evaluates the displayed constant and gap exactly (with sympy) for r in {3, 4, 5} and m in 1..10, and writes `generated/gap_table.json`. For example, at r = 3, m = 1 the gap is (1/81)·3^(1/3) ≈ 0.0178055502507, so the bound is about 0.9821944497.
- `formalization.json` records the status of each check, with its evidence.

What is checked, and by what:

| Claim | Status | Evidence |
| --- | --- | --- |
| The upstream Lean project builds and its three main theorems depend only on the standard axioms | Passed, recorded | `formalization.json` (`build`, `axioms`) |
| The Lean statement matches the target statement (`statement_match`) | Passed, recorded, with a caveat | The author's Comparator judge printed "Your solution is okay!" on `ba6f109`. It ran **with network access**, so it is not offline (Phase B) evidence. |
| The displayed constant and gap are computed correctly | Checked by `just reference-check` | `build_table.py` plus `tests/integration/test_sidorenko_turan_contract.py`, which compares each row with an independent float evaluation to 1e-12 and checks that the gap is positive and decreases in m |

`just reference-check` does not rebuild the Lean project and does not re-run the Comparator. Those results are recorded, not reproduced by this command.

## What "reproducible" means operationally

For a registered reference, `just reference-check` establishes the following, all from one checkout:

1. The required files exist (the list is in the registry).
2. The build runs, then runs again. After each run, every output file is hashed with SHA-256. The two runs must produce identical hashes, and the outputs must not be empty.
3. The reference's contract tests pass (`uv run pytest`).
4. Provenance is written to the report: the source revision (HEAD), the exact tag if HEAD has one, whether the tree has uncommitted changes, the Python version, and the SHA-256 of each required input.

The check passes only if all of these hold. A dirty tree is recorded in the report but does not cause a failure, so review a clean checkout (`git status` empty) when you need the report as evidence.

The check does **not** establish:

- that another checkout, machine, or platform produces the same hashes. `examples/sidorenko-turan/expected-hashes.json` records the output hashes, the exact Python version (3.13.15), and the `uv.lock` hash, and the check fails with a named reason when any of them differ. Other Python patch versions and other platforms have not been tested, so a mismatch there means re-recording, not assuming drift.
- that the Lean build or the Comparator result holds today. Those are recorded in `formalization.json` (see the table above).
- anything about the scientific content of the paper. The check confirms the transcription and arithmetic, not the mathematics.

## Add or review a reference

**To review a reference:** run `just reference-check <name>`, then read `examples/<name>/generated/reference-report.json`. Its `result` field is `pass` or `fail`, and `failures` lists each reason. The reasons are: missing required files, a build step that exited non-zero, failing contract tests, no outputs, outputs that differ between two builds, an expected-hashes file that is missing or unreadable, outputs that differ from the recorded hashes, a changed Python version, and a changed `uv.lock` hash.

**To add a reference:**

1. Add a `Reference` entry to `REFERENCES` in `src/math_trace/reference_check/registry.py`. It names the directory, the build commands (run inside that directory), the required files, the output glob patterns, and the contract test files (relative to the repo root).
2. Write the contract tests. Put them under `tests/integration/` or `tests/unit/`, and list them in the entry.
3. Run `just reference-check <name>` until it passes. Add a test to `tests/unit/test_reference_check.py` that the new entry is registered, following `test_the_epidemiology_reference_is_registered_with_its_contract_tests`.

The registry is code, so a new reference is a reviewed change, not a configuration file.

## Limitations

- **Not released.** The version is 0.1.0. v1.0.0 is not tagged, and the external reproducibility review has not started.
- **Two registered references.** `sidorenko-turan` is the flagship. `epidemiology-sir` is a secondary example.
- **Lean is recorded, not rebuilt here.** This repository holds two verbatim Lean definitions and the recorded evidence, not the full Lean project. Its build and axiom checks come from the upstream commit.
- **The Comparator run used network access.** The offline (Phase B) configuration has not been shown to reproduce it.
- **The companion table checks arithmetic only.** Matching the Lean statement to the paper is the Comparator's job, not `build_table.py`'s.
- **Determinism is checked within one checkout, and recorded hashes are checked against the pinned Python and `uv.lock`.** Other Python patch versions and platforms are not covered.
- **Deferred, not in v1:** Lean formalization of the other templates, PDF export, multi-paper comparison, LaTeX-to-SymPy conversion, interactive visualisations, and Palomar registry integration.

---

## Lean hardness probe validation

`just serve` exposes `/hardness`, a read-only dashboard for a `lean-hardness-probe`
checkout. Set `LEAN_HARDNESS_PROBE_ROOT` to point at another checkout. The
endpoint contract is in the `src/math_trace/server/routes_hardness.py` docstring.

## For contributors

The sections below cover the architecture, the membrane-dynamics example, and the developer workflow. They are kept for contributors and are not part of the reviewer path.

Formula-to-code traceability for researchers who want reproducible mathematics. SymPy → Typst → PDF, with Lean formalization as a path for theorem-style references. Palomar registry integration is deferred.

### What math-trace Guarantees

Every formula in your paper is **traced to source code** (SymPy model → paper, with `source_line` captured from the `Formula(` call site), **tested** (`tests/unit/test_guarantees.py`), **reproducible** (same equation, same output), and **publication-ready** (`just paper` needs Typst on PATH; `just view-paper` opens the PDF). The guarantees are pinned by that test file, not by this list.

⚠️ **What this does NOT mean**: a ✅ "verified" badge means "equation transcribed correctly" — not scientific validity, empirical adequacy, numerical stability of external libraries, or parameter estimation. Those remain peer review's and your job.

### What Is math-trace?

Every formula in your paper should link to the code that uses it. Every theorem should have a proof. Every proof should be verified.

math-trace connects:
- **SymPy formulas** (Python) → source of truth
- **Typst paper** (typesetting) → equations in your PDF
- **Simulations** (matplotlib/numpy) → figures validated against formulas
- **Lean proofs** (optional) → formal verification
- **Palomar registry** (optional) → publication registration

One edit to `src/model.py` updates your paper automatically.

### Requirements

**Core**:
- Python 3.13 (`requires-python` is `>=3.13` in `pyproject.toml`)
- `uv sync --frozen` from a clone (not on PyPI yet), or `just setup` for one-command installation

**Optional**:
- Typst (required for PDF generation; `just install-typst` to set up)
- Lean 4 (required only for optional formal proofs)

**Supported Platforms**:
- **Linux**: the only platform CI runs on (`ubuntu-latest`)
- **Windows**: `scripts/check-env.sh` recommends WSL2; not tested natively
- **macOS**: not tested by CI; `scripts/check-env.sh` has a macOS branch, which nothing here verifies

### Example: Stochastic P Systems

The included example demonstrates end-to-end formula traceability:

#### Step 1: Define Formulas in Python

`examples/membrane-dynamics/src/model.py` (source of truth):

```python
import sympy as sp

k = sp.Symbol("k", positive=True, real=True)
n_a = sp.Symbol("n_a", positive=True, integer=True)
rate_expr = k * sp.binomial(n_a, 2)  # Rate law: r = k * n_a * (n_a - 1) / 2
```

#### Step 2: Use Formulas in Paper

`main.typ` imports and displays:

```typst
#import "generated/formulas.typ": rate

#figure(
  align(center, rate),
  caption: [Rate law (from src/model.py)]
)
```

#### Step 3: Validate with Simulation

`examples/membrane-dynamics/src/simulate.py` uses the same formula:

```python
# This MUST match examples/membrane-dynamics/src/model.py exactly
rate = k_val * na * (na - 1) / 2
```

Tests verify code ↔ formula equivalence.

#### Step 4: Formalize (Optional)

`examples/membrane-dynamics/lean/Challenge.lean` states the theorem:

```lean
def rate (k : ℝ) (n : ℕ) : ℝ := k * (n : ℝ) * ((n : ℝ) - 1) / 2
```

#### The Traceability Chain

```
src/model.py (SymPy: source of truth)
    ↓
generated/formulas.typ (automatic LaTeX → Typst)
    ↓
main.typ (your paper)
    ↓
main.pdf (compiled PDF)
    ↓
src/simulate.py (validation: formulas match code)
    ↓
tests/ (proof: simulations match equations)
    ↓
lean/ (optional: formal proof)
    ↓
Palomar Registry (optional: publish formalization)
```

**Key principle**: Edit formulas once in `src/model.py`. Everything updates automatically.

### Getting Started (5 Minutes)

- **Users**: see the [Getting Started Guide](docs/guides/getting-started-external.md) — install, run the example, adapt to your domain.
- **Contributors — fork a template**: **[simple-physics](templates/simple-physics/)** (harmonic oscillator) or **[biochemistry](templates/biochemistry/)** (Michaelis-Menten kinetics); copy one, then edit `src/model.py`, `src/simulate.py`, and `main.typ` with your research. See [templates/TEMPLATE-USAGE.md](templates/TEMPLATE-USAGE.md) for the adaptation guide, multi-domain examples, and publishing workflows.
- **Contributors — add your domain**: see the [Contributing Guide](CONTRIBUTING.md).

#### Full Workflow

1. Clone the repo and stay at its root: the `just` recipes run inside `examples/membrane-dynamics/` themselves.
2. Edit `examples/membrane-dynamics/src/model.py` with your formulas (SymPy is the source of truth), e.g. `your_formula = k * sp.binomial(n, 2)`.
3. Update `examples/membrane-dynamics/main.typ` to use your formulas and adapt `examples/membrane-dynamics/src/simulate.py` to compute your results.
4. `just paper` to build `main.pdf`; optionally formalize in `examples/membrane-dynamics/lean/Challenge.lean` (see `examples/membrane-dynamics/lean/` for structure).

Lean recipes: `just lean-health` checks an existing Lean/Mathlib install (read-only), `just lean-verify` builds the Lean project, `just lean-audit` rejects `sorryAx`, and `just lean-gauntlet` adds a forbidden-token scan.

### Project Structure

```
math-trace/
├── justfile                    # Build recipes (just paper, just test, just help)
├── pyproject.toml              # Dependencies and package config
├── README.md                   # This file
│
├── src/math_trace/             # Reusable library
│   ├── generators/             # SymPy → LaTeX/Typst converters
│   ├── services/               # High-level API (downloader, extractor, presentation builder)
│   ├── reference_check/        # Reviewer path: rebuild a reference and report what was checked
│   └── server/                 # FastAPI formula browser and hardness dashboard
│
├── examples/
│   ├── membrane-dynamics/      # Complete end-to-end example (clone & just paper)
│   ├── epidemiology-sir/       # SIR model, a secondary registered reference
│   └── sidorenko-turan/        # Flagship registered reference (just reference-check)
│
├── templates/                  # Fork-friendly domain templates
│   ├── simple-physics/         # Classical mechanics template
│   ├── biochemistry/           # Enzyme kinetics template
│   ├── control-systems/        # Control theory template
│   ├── epidemiology/           # Compartmental-model template
│   ├── gnns/                   # Graph neural network template
│   ├── quantum-systems/        # Quantum mechanics template
│   └── thermodynamics/         # Thermodynamics template
│
├── tests/                      # Test suite (pytest)
│   ├── unit/                   # Unit tests (just test)
│   ├── integration/            # Integration tests (just test-integration)
│   ├── contract/               # Sibling-repo schema contracts
│   └── e2e/                    # End-to-end arXiv pipeline (just e2e-test)
│
├── docs/                       # Documentation (index in docs/README.md)
│   ├── adr/                    # Architecture decisions
│   ├── guides/                 # How-to guides
│   ├── research/               # Research notes
│   ├── reviews/                # Recorded external reviews
│   └── archived/               # Historical documents
│
└── LICENSE                     # MIT license
```

### Standards & Philosophy

#### Code-as-Docs

This project follows the fleet-base code-as-docs philosophy:

- **Formulas are code** (SymPy objects in Python)
- **Tests are documentation** (examples of how to use the system)
- **Type hints communicate intent** (don't write comments if the code is clear)
- **ADRs for decisions** (why Typst? why Python-first?)

See [docs/adr/](docs/adr/) for architecture decisions.

#### Traceability

Every formula, theorem, and proof links to its source:

```python
# examples/membrane-dynamics/src/model.py
rate = Formula(
    name="rate",
    latex=sp.latex(rate_simplified),
    description="Transition rate for rule 2a → b under mass-action kinetics",
)
```

```typst
// main.typ
#figure(align(center, rate), caption: [Rate law (from src/model.py)])
```

```lean
-- Challenge.lean
/-- Derived from src/model.py -/
def rate (k : ℝ) (n : ℕ) : ℝ := ...
```

### Building & Testing

#### Build Commands

```bash
just model       # Export formulas from SymPy
just formulas    # Convert LaTeX → Typst
just simulate    # Run stochastic simulation
just figures     # Generate matplotlib figures
just paper       # Full pipeline (formulas → figures → pdf)
```

#### Testing

```bash
just test              # Run unit tests (tests/unit)
just test-formulas     # Test formula generation
just test-model        # Test model definitions
just typecheck         # Type check Python code
```

#### Pre-commit Hooks

This repository uses [pre-commit](https://pre-commit.com) to run fast checks before commits. The hook list, priorities and stages live in `.pre-commit-config.yaml`; that file is the source of truth and is not duplicated here.

**Install hooks** (one-time setup):
```bash
uv run pre-commit install --install-hooks
```

Only the `pre-commit` stage is installed (`default_install_hook_types`). There is no pre-push hook, so run `just test-unit` yourself before pushing.

**Manual control**:
```bash
uv run pre-commit run --all-files  # Run all hooks on all files
uv run pre-commit run --hook-stage pre-commit   # Run only commit-stage hooks
```

If a hook is wrong, raise it with the maintainers rather than bypassing it.

See `.pre-commit-config.yaml` for the full hook configuration.

#### Cleanup

```bash
just clean-generated   # Remove generated files
```

### How to Use

#### I just want to write a paper

1. Follow [Getting Started Guide](docs/guides/getting-started-external.md)
2. Clone the example, edit `src/model.py`, run `just paper`
3. Cite math-trace in your paper (see citation below)

#### I want to contribute a domain example

1. Follow [Contributing Guide](CONTRIBUTING.md)
2. Add your example to `examples/`
3. Include tests and Lean formalization (optional but encouraged)
4. Open a PR

#### I want to use math-trace as a library

```python
from math_trace import SymPyToTypst
import sympy as sp

converter = SymPyToTypst()
expr = sp.Symbol("x") ** 2 + 1
typst_code = converter.convert(expr)
print(typst_code)
```

See API docs in docstrings and examples in `tests/`.

#### I want to formalize my theorem

See `examples/membrane-dynamics/lean/` for the pattern. Optional: register with [Palomar](https://palomar-registry.org).

### Citation

If you use math-trace in your research, please cite:

```bibtex
@software{mathTrace2026,
  author = {Alexiuk, Mark},
  title = {math-trace: Formula-to-code traceability for research papers},
  year = {2026},
  url = {https://github.com/baseline0/math-trace},
}
```

### For Fleet Members

This repository is part of the mathematical research fleet.

### References

#### SymPy & Mathematics
- [SymPy Documentation](https://docs.sympy.org/)
- [SymPy Printing (LaTeX)](https://docs.sympy.org/latest/modules/printing/latex.html)

#### Typst
- [Typst Documentation](https://typst.app/docs/)
- [Typst Packages](https://typst.app/packages/)
- [Why Typst](docs/adr/ADR-301-typst-over-latex.md)

#### Lean & Formal Verification
- [Lean 4 Manual](https://lean-lang.org/lean4/doc/)
- [Mathlib Documentation](https://mathlib4.github.io/)

#### Registry & Publication
- [Palomar Formalization Registry](https://palomar-registry.org)
- [Traceability Design](docs/adr/ADR-303-code-linked-traceability.md)

### Contributing

Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for:
- How to add your domain example
- Code standards
- PR process
- Where to get help

### License

MIT — See [LICENSE](LICENSE) for details.

### Support

- **Questions?** Open a [GitHub Discussion](https://github.com/baseline0/math-trace/discussions)
- **Bug reports?** File an [issue](https://github.com/baseline0/math-trace/issues)
- **Want to contribute?** See [CONTRIBUTING.md](CONTRIBUTING.md)

---

**Why math-trace?**

Rigorous mathematics deserves rigorous traceability. Every equation should link to its proof, every theorem to its formalization, every formula to the code that uses it. With math-trace, one edit to `src/model.py` updates your entire paper—formulas, figures, proofs, and all.
