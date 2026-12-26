# Shared commit recipe from fleet-base. Literal path: just does not interpolate variables into import paths.
import 'just/fleet-recipes.just'

set default-list := true

# Listen port for the local server; set FLEET_PORT to override (same variable the container reads).
port := env("FLEET_PORT", "8080")

# Lean/Mathlib health check for a project (default: the Palomar Sidorenko clone). Read-only: never downloads a toolchain. Exits 1 when a required check fails.
[group("build")]
lean-health project="~/.cache/math-trace/palomar-sidorenko" report="generated/lean-health.json":
    uv run python scripts/lean_health.py --project {{project}} --report {{report}} --elan "" --cache

# Install the latest elan (Lean toolchain manager) into ~/.elan after checking its SHA-256 against GitHub's digest.
[group("build")]
install-elan:
    uv run python scripts/install_elan.py --install-dir ~/.elan

# Fetch precompiled Mathlib olean cache to keep builds fast (<30s).
[group("setup")]
lean-setup:
    export PATH="${ELAN_HOME:-$HOME/.elan}/bin:$PATH"; cd lean && lake exe cache get

# Export benchmark metrics to JSON for compile-time Lean validation (Tier 2/3).
[group("build")]
export-benchmarks mode="fixture":
    uv run python scripts/export_benchmarks.py --output artifacts/benchmarks.json {{ if mode == "live" { "--live" } else { "--fixture" } }}
    rm -f lean/.lake/build/lib/lean/GraphPolicy/Validation.*

# Build Lean proofs and verify compile-time empirical JSON bounds.
[group("verify")]
lean-verify:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${ELAN_HOME:-$HOME/.elan}/bin:$PATH"
    if [ artifacts/benchmarks.json -nt lean/.lake/build/lib/lean/GraphPolicy/Validation.olean 2>/dev/null ]; then
        rm -f lean/.lake/build/lib/lean/GraphPolicy/Validation.*
    fi
    cd lean && lake build

# Audit axioms (no sorryAx) and enforce live benchmark provenance before publication.
[group("verify")]
lean-audit: lean-verify
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${ELAN_HOME:-$HOME/.elan}/bin:$PATH"
    cd lean
    if ! out=$(lake env lean GraphPolicy/Audit.lean 2>&1); then
        echo "$out" >&2
        exit 1
    fi
    echo "$out"
    if echo "$out" | grep -q "sorryAx"; then
        echo "ERROR: Unproven sorryAx detected in audit target." >&2
        exit 1
    fi

# Lean gauntlet: full compile (lean-audit) plus a forbidden-token scan (sorry/admit)
# over the GraphPolicy Lean sources. (native_decide and the word sorryAx in comments are
# excluded: math-trace uses native_decide deliberately in GraphPolicy/Audit.lean.)
[group("verify")]
lean-gauntlet: lean-audit
    #!/usr/bin/env bash
    set -euo pipefail
    cd lean
    out=$(grep -rEn "\b(sorry|admit)\b" --include="*.lean" GraphPolicy GraphPolicy.lean 2>/dev/null || true)
    if [ -n "$out" ]; then
        echo "ERROR: forbidden proof tokens found in Lean sources:" >&2
        echo "$out" >&2
        exit 1
    fi
    echo "✅ Lean gauntlet: lake build clean + no sorry/admit tokens in $(find GraphPolicy -name '*.lean' | wc -l) Lean files"

# Reviewer path: rebuild a registered reference twice, check it, and write its JSON report. Exits 1 on any failure.
[group("build")]
reference-check reference="sidorenko-turan":
    uv run python -m math_trace.reference_check --reference {{reference}} --repo {{justfile_directory()}} --report {{justfile_directory()}}/examples/{{reference}}/generated/reference-report.json --record-expected false

[group("scaffold")]
init-reference name out="examples":
    uv run python scripts/init_reference.py --name {{name}} --out {{out}}

[group("build")]
model:
    @echo "📐 Exporting formulas from Python model..."
    cd examples/membrane-dynamics && uv run python src/model.py

# Regenerate the additive equation provenance artifact consumed by equations-history and tool-rag.
[group("build")]
export-provenance:
    uv run python -m math_trace.equation_provenance

[group("build")]
formulas: model
    @echo "🔄 Converting LaTeX formulas to Typst..."
    cd examples/membrane-dynamics && uv run python build_paper.py formulas
    @if [ ! -f examples/membrane-dynamics/generated/formulas.typ ]; then \
        echo "⚠️  Manual formula generation..."; \
        cd examples/membrane-dynamics && mkdir -p generated && uv run python -c \
            "import json, re; \
            data = json.load(open('membrane_equations.json')); \
            lines = [f'#let {k} = \$ {v[\"latex\"]} \$' for k, v in data.items()]; \
            open('generated/formulas.typ', 'w').write('\\n\\n'.join(lines))"; \
    fi

[group("build")]
simulate: model
    @echo "📊 Running stochastic simulation..."
    cd examples/membrane-dynamics && uv run python src/simulate.py

[group("build")]
figures: simulate
    @echo "🎨 Generating figures..."
    cd examples/membrane-dynamics && PYTHONPATH=src uv run python -c \
        'from simulate import simulate; import matplotlib; matplotlib.use("Agg"); \
         import matplotlib.pyplot as plt; \
         ts, na = simulate(k_val=0.01, na0=50, steps=200, dt=0.1, seed=42); \
         plt.figure(figsize=(8, 5)); plt.plot(ts, na, linewidth=2, color="#1f77b4"); \
         plt.xlabel("Time", fontsize=12); plt.ylabel("n_a", fontsize=12); \
         plt.title("Stochastic trajectory: 2a → b", fontsize=14); \
         plt.grid(alpha=0.3, linestyle="--"); plt.tight_layout(); \
         import os; os.makedirs("generated/figures", exist_ok=True); \
         plt.savefig("generated/figures/simulation.png", dpi=300, bbox_inches="tight"); \
         print("✅ Generated simulation.png")'

[group("build")]
paper:
    @echo "📚 Building paper (formulas → figures → PDF)..."
    cd examples/membrane-dynamics && uv run python build_paper.py

[group("build")]
serve:
    @echo "🌐 Starting interactive slide editor..."
    @echo ""
    @echo "Dashboard: http://localhost:{{port}}"
    @echo "API: http://localhost:{{port}}/healthz"
    @echo ""
    @echo "Press Ctrl+C to stop"
    @echo ""
    uv run uvicorn math_trace.server:app --reload --host 127.0.0.1 --port {{port}}

[group("verify")]
fmt:
    @echo "🎨 Formatting with ruff..."
    uv run ruff format src tests examples templates
    uv run ruff check --fix src tests examples templates
    @echo "✅ Formatting complete"

[group("verify")]
check:
    @echo "🔍 Checking with ruff..."
    uv run ruff check src tests examples templates --output-format grouped

# Pyright ratchet: fails when a file gains errors (scripts in fleet-base; mode from pyproject.toml).
check-types:
    fleet ratchet --action check

# Unit tests only (what CI and the pre-push gate run). Self-contained: depends on no other recipe.
test-unit:
    #!/usr/bin/env bash
    set -euo pipefail
    if uv run pytest --version >/dev/null 2>&1; then
        uv run pytest -m unit --tb=short -v
        exit 0
    fi
    echo "error: test-unit cannot run in this repo: install pytest as a dev dependency (uv add --dev pytest)" >&2
    exit 1

[group("verify")]
test: test-unit

[group("verify")]
test-integration:
    @echo "🔗 Running integration tests (requires local setup)..."
    uv run pytest tests/integration -v --tb=short

[group("verify")]
test-all:
    @echo "🧪 Running all tests (unit + integration)..."
    uv run pytest tests/unit tests/integration -v --tb=short

[group("verify")]
test-formulas:
    @echo "🔍 Testing formula generation..."
    uv run pytest tests/unit/test_model_export.py -v

[group("verify")]
test-model:
    @echo "🔍 Testing model definitions..."
    cd examples/membrane-dynamics && uv run python src/model.py

[group("verify")]
e2e-test:
    @echo "🧪 Running end-to-end arXiv pipeline test..."
    @echo "   (downloads real paper, extracts equations, processes them)"
    @echo ""
    uv run pytest tests/e2e/test_arxiv_pipeline.py -v -s

# NOT A GATE: mypy is advisory and is not run in CI. It reports no errors today. `just check-types` (pyright ratchet) is the type gate.
[group("verify")]
typecheck:
    @echo "🔎 Type checking (mypy, advisory; not a gate: use just check-types)..."
    uv run mypy src/ tests/ --ignore-missing-imports

# Renamed from `clean`: removes generated example outputs (PDF, JSON, generated slides), which are not caches. The shared clean recipe wrapper removes caches only.
[group("clean")]
clean-generated:
    @echo "🗑️  Cleaning generated files..."
    rm -rf examples/membrane-dynamics/generated/*
    rm -f examples/membrane-dynamics/main.pdf
    rm -f examples/membrane-dynamics/membrane_equations.json
    @echo "✅ Cleaned generated files"

[group("docs")]
view-paper:
    @echo "📖 Opening PDF..."
    @if [ -f examples/membrane-dynamics/main.pdf ]; then \
        if command -v open &> /dev/null; then \
            open examples/membrane-dynamics/main.pdf; \
        elif command -v xdg-open &> /dev/null; then \
            xdg-open examples/membrane-dynamics/main.pdf; \
        else \
            echo "Cannot open PDF: no opener found"; \
        fi \
    else \
        echo "⚠️  main.pdf not found. Run: just paper"; \
    fi

[group("setup")]
setup:
    @echo "🚀 Setting up math-trace..."
    @echo ""
    @echo "Step 1: Checking environment..."
    bash scripts/check-env.sh || true
    @echo ""
    @echo "Step 2: Installing/updating Typst..."
    @just install-typst
    @echo ""
    @echo "Step 3: Syncing Python dependencies..."
    uv sync --frozen
    @echo ""
    @echo "✅ Setup complete! Ready to build your first paper:"
    @echo "   cd examples/membrane-dynamics"
    @echo "   just paper"

[group("docker")]
docker-up profile="" *args:
    @if [ -z "{{profile}}" ]; then \
        docker compose up -d {{args}}; \
        echo "✅ Started math-trace on http://localhost:${FLEET_PORT:-8080}"; \
    else \
        docker compose --profile {{profile}} up -d {{args}}; \
        echo "✅ Started with profile: {{profile}}"; \
    fi

[group("docker")]
docker-down:
    docker compose down
    @echo "✅ Services stopped"

[group("docker")]
docker-rebuild:
    uv run python -m fleet_base.cli.build_image --image math-trace-math-trace --no-cache
    @echo "✅ Images rebuilt"

[group("docker")]
docker-restart profile="":
    @just docker-down
    @just docker-rebuild
    @just docker-up {{profile}}
    @echo "✅ Full restart complete"

[group("docker")]
docker-logs service="math-trace":
    docker compose logs -f {{service}}

[group("docker")]
docker-exec service="math-trace" *cmd:
    docker compose exec {{service}} {{cmd}}

[group("docker")]
docker-status:
    docker compose ps

[group("docker")]
docker-clean:
    docker compose down -v
    @echo "✅ Cleaned (volumes removed)"

[group("docker")]
docker-prune:
    docker system prune -f
    @echo "✅ Pruned unused resources"

[group("docker")]
docker-dev-up:
    @just docker-up dev
    @echo "📡 Ollama available at http://localhost:11434"

[group("docker")]
docker-ollama-pull model="mistral":
    docker compose exec ollama ollama pull {{model}}

[group("setup")]
install-typst:
    @echo "📦 Installing Typst..."
    @if command -v typst &> /dev/null; then \
        echo "✅ Typst already installed:"; \
        typst --version; \
    else \
        echo "Trying official installer (typst-install)..."; \
        if command -v sh &> /dev/null; then \
            curl -fsSL https://install.typst.community/install.sh | sh && \
            echo "" && \
            echo "⚠️  Typst installed! Add to PATH in ~/.bashrc or ~/.zshrc:" && \
            echo "  export PATH=\"\$$HOME/.typst/bin:\$$PATH\"" && \
            echo "" && \
            echo "Then run: source ~/.bashrc (or ~/.zshrc)"; \
        elif command -v cargo &> /dev/null; then \
            echo "Falling back to Cargo..."; \
            cargo install typst-cli; \
        elif command -v brew &> /dev/null; then \
            echo "Using Homebrew..."; \
            brew install typst; \
        elif command -v apt-get &> /dev/null; then \
            echo "Using apt-get..."; \
            sudo apt-get update && sudo apt-get install -y typst; \
        else \
            echo "❌ Could not install Typst automatically."; \
            echo "   Manual install: https://github.com/typst/typst/releases"; \
            echo "   Or: https://install.typst.community/"; \
            exit 1; \
        fi; \
    fi

[group("release")]
prep-release VERSION:
    #!/usr/bin/env bash
    set -e

    # Verify working tree is clean
    if ! git diff --quiet; then
        echo "❌ Working tree has uncommitted changes. Commit first."
        exit 1
    fi

    # Verify tests pass
    echo "🧪 Running tests..."
    uv run pytest -q

    # Tag the release
    echo "📌 Tagging release v{{VERSION}}..."
    git tag -a "v{{VERSION}}" -m "Release v{{VERSION}}"

    # Push tag
    echo "🚀 Pushing tag..."
    git push origin main --tags

    echo "✅ Release v{{VERSION}} tagged and pushed"
    echo "   Next: just build-release"

[group("release")]
build-release:
    #!/usr/bin/env bash
    set -e

    echo "🔨 Building wheel and sdist..."
    uv build

    echo ""
    echo "✅ Build complete!"
    echo "📦 Artifacts in dist/:"
    ls -lh dist/ | tail -n +2

    echo ""
    echo "Next: Review artifacts, then publish:"
    echo "  just publish-release  # (requires PyPI credentials)"

[group("release")]
publish-release:
    #!/usr/bin/env bash
    set -e

    if [ ! -d "dist" ] || [ -z "$(ls -A dist/)" ]; then
        echo "❌ No built artifacts found in dist/"
        echo "   Run: just build-release"
        exit 1
    fi

    echo "📤 Publishing to PyPI..."
    echo "   (requires PyPI token in PYPI_TOKEN or ~/.pypirc)"

    uv publish

    echo "✅ Published to PyPI!"
    echo "   Install with: pip install math-trace"

    @echo "   git diff"

[group("maintain")]
validate-precommit:
    @echo "🔍 Validating pre-commit consistency across fleet..."
    bash scripts/validate-precommit-consistency.sh

[group("release")]
version-bump VERSION:
    #!/usr/bin/env bash
    set -e

    echo "🚀 Bumping version to {{VERSION}}..."

    # 1. Update pyproject.toml version
    sed -i 's/^version = "[^"]*"/version = "{{VERSION}}"/' pyproject.toml
    echo "   ✓ Updated pyproject.toml"

    # 2. Update __init__.py version
    sed -i 's/__version__ = "[^"]*"/__version__ = "{{VERSION}}"/' src/math_trace/__init__.py
    echo "   ✓ Updated src/math_trace/__init__.py"

    # 3. Generate changelog
    echo "   📝 Generating CHANGELOG..."
    uv run python scripts/generate-changelog.py --version {{VERSION}}

    # 4. Stage changes
    git add pyproject.toml src/math_trace/__init__.py CHANGELOG.md
    echo "   ✓ Staged version and changelog"

    # 5. Create commit (with optional MESSAGE env var, or use commitmate)
    echo "   💾 Creating commit..."
    MESSAGE="chore: bump version to {{VERSION}}" just commit || true

    # 6. Create tag
    echo "   📌 Creating git tag v{{VERSION}}..."
    git tag -a "v{{VERSION}}" -m "Release v{{VERSION}}"

    echo ""
    echo "✅ Version bumped to {{VERSION}}"
    echo "   Commit: $(git rev-parse --short HEAD)"
    echo "   Tag: v{{VERSION}}"
    echo ""
    echo "Next steps:"
    echo "  git push origin main --tags"
    echo "  just build-release"
    echo "  just publish-release"

[group("maintain")]
generate-changelog VERSION:
    @echo "📝 Generating CHANGELOG for v{{VERSION}}..."
    uv run python scripts/generate-changelog.py --version {{VERSION}}
    @echo "✅ CHANGELOG.md updated"

[group("help")]
help:
    @echo "🎓 math-trace: Formula-to-code traceability"
    @echo ""
    @echo "DOCKER (Quick Deploy):"
    @echo "  just docker-up              — Start FastAPI + formula browser (http://localhost:8080)"
    @echo "  just docker-dev-up          — Start with Ollama for batch processing"
    @echo "  just docker-logs            — View live logs"
    @echo "  just docker-restart         — Full restart (down → rebuild → up)"
    @echo "  just docker-down            — Stop services"
    @echo "  just docker-clean           — Stop and remove all data"
    @echo ""
    @echo "FIRST TIME (Local)?"
    @echo "  just setup — One-command installation (Python, uv, Typst)"
    @echo ""
    @echo "BUILD:"
    @echo "  just model     — Export formulas from SymPy (source of truth)"
    @echo "  just formulas  — Convert LaTeX formulas to Typst"
    @echo "  just simulate  — Run stochastic simulation"
    @echo "  just figures   — Generate matplotlib figures"
    @echo "  just pdf       — Compile Typst document to PDF"
    @echo "  just paper     — Full build (formulas + figures + pdf)"
    @echo "  just serve     — Start interactive slide editor (http://localhost:8080)"
    @echo ""
    @echo "VERIFY:"
    @echo "  just test              — Run unit tests (CI-safe)"
    @echo "  just test-integration  — Run integration tests (local only)"
    @echo "  just test-all          — Run all tests (unit + integration)"
    @echo "  just test-formulas     — Test formula generation"
    @echo "  just test-model        — Test model definitions"
    @echo "  just e2e-test          — End-to-end: download paper, extract, process"
    @echo "  just typecheck         — Type check code"
    @echo ""
    @echo "RELEASE:"
    @echo "  just version-bump VERSION    — Update version, generate changelog, commit & tag"
    @echo "  just build-release           — Build wheel and sdist for PyPI"
    @echo "  just publish-release         — Publish to PyPI (requires PYPI_TOKEN secret)"
    @echo ""
    @echo "  Example workflow:"
    @echo "    just version-bump 0.2.0       # Updates version, generates changelog"
    @echo "    git push origin main --tags   # Push tag to trigger CI publish"
    @echo "    just build-release            # Local build verification"
    @echo ""
    @echo "SETUP:"
    @echo "  just install-typst — Install Typst (required for PDF generation)"
    @echo ""
    @echo "UTILITIES:"
    @echo "  just clean-generated      — Remove generated files"
    @echo "  just view-paper — Open main.pdf in viewer"
    @echo "  just help       — Show this message"

# ============================================================================
# Shared fleet recipes, run by fleet-base's installed tool (run `just -f ~/projects/fleet-base/justfile install-fleet`; ADR-020).
# Each line calls `fleet recipe NAME`; define a recipe here instead to override it.
# ============================================================================
