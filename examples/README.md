# Examples Directory

This directory contains complete, working examples of papers built with math-trace.

Each example is a **reference pattern** — validated by CI/CD to compile correctly and demonstrate best practices.

---

## membrane-dynamics/

**What it is:** A minimal stochastic P-system paper using generated formulas and Lean formalization.

**Key features:**
- SymPy model → Typst formulas (automatic)
- Stochastic simulation with matplotlib
- Typst paper with citations and formal verification
- Lean proof tied to Palomar registry

**Files:**
- `src/model.py` — SymPy formulas (source of truth)
- `src/simulate.py` — Gillespie algorithm simulation
- `build_paper.py` — Build pipeline (formulas → figures → PDF)
- `main.typ` — Publication template
- `lean/` — Lean formalization (optional)

**Referenced in docs:**
- `docs/guides/typst-troubleshooting.md` — Debug guide
- `docs/guides/typst-linting.md` — Code quality checklist

**How to use:**
1. See it build: from the repo root, `just paper` (the recipe builds `examples/membrane-dynamics`)
2. Copy its structure: start your own `src/model.py`, `main.typ`
3. Adapt for your domain: change formulas, simulation, narrative

---

## Using examples as templates

### Step 1: Choose an example

```bash
cd examples/membrane-dynamics
```

### Step 2: Review the files

- `src/model.py` — How formulas are defined
- `src/simulate.py` — How to run simulations
- `main.typ` — How to structure a paper
- `build_paper.py` — How the build pipeline works

### Step 3: Copy and adapt

```bash
# Copy the example to a new example directory
cp -r examples/membrane-dynamics examples/my-research-paper
cd examples/my-research-paper

# Edit for your domain
vim src/model.py     # Change formulas
vim src/simulate.py  # Change simulation
vim main.typ         # Change narrative
```

### Step 4: Build

```bash
uv run python build_paper.py
```

---

## Example structure

The pipeline examples (`membrane-dynamics`, `epidemiology-sir`) follow this pattern:

```
example-name/
├── src/                        # Python source code
│   ├── __init__.py             # Package marker
│   ├── model.py                # SymPy formulas (SOURCE OF TRUTH)
│   └── simulate.py             # Simulation code
├── build_paper.py              # Build orchestration
├── main.typ                    # Typst paper template
├── lean/                       # Lean formalization (optional)
│   ├── Challenge.lean          # Theorem statement
│   ├── Solution.lean           # Proof
│   └── formalization.yaml      # Metadata + Palomar
├── generated/                  # Auto-generated (not in git)
│   ├── formulas.typ
│   └── figures/
└── [model-name]_equations.json # Auto-generated
```

`sidorenko-turan` is a registered reference of a different shape: it has no
`src/` pipeline, only `build_table.py`, `lean_statement.lean`,
`formalization.json`, and `expected-hashes.json`. See the root README.

---

## CI/CD validation

- `.github/workflows/lint-typst.yml` runs `scripts/check_typst.py` over the `.typ` files.
- `.github/workflows/test-templates.yml` builds each complete template (`src/model.py`, `build_paper.py`).
- The examples' pipelines are covered by the integration tests, such as
  `tests/integration/test_membrane_end_to_end.py` and `tests/integration/test_epidemiology_sir_contract.py`.

**If one of these fails**, it's a regression and must be fixed immediately.

---

## Adding a new example

To add another example to this directory:

1. **Create the directory:**
   ```bash
   mkdir example-new-domain
   cd example-new-domain
   ```

2. **Copy from an existing example:**
   ```bash
   cp -r ../membrane-dynamics/{src,build_paper.py,main.typ} .
   ```

3. **Adapt for your domain:**
   - Edit `src/model.py`: change formulas
   - Edit `src/simulate.py`: change simulation
   - Edit `main.typ`: change narrative
   - Update docstrings and comments

4. **Test locally:**
   ```bash
   uv run python src/model.py
   uv run python src/simulate.py
   uv run python build_paper.py
   ```

5. **Commit:**
   ```bash
   git add example-new-domain/
   git commit -m "examples: Add example-new-domain"
   ```

6. **CI validates it** — If it passes, it becomes a reference pattern.

---

## See also

- **Templates:** `templates/` — Fork-friendly starting points
- **Documentation:** `docs/` — See `docs/README.md` for structure
- **Getting started:** `docs/guides/getting-started-external.md` — For new users
- **Troubleshooting:** `docs/guides/typst-troubleshooting.md` — Common issues

---

**Questions?** Open an issue: https://github.com/baseline0/math-trace/issues
