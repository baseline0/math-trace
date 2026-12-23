# Quantum Systems: Computational Framework

**Solve the Schrödinger equation with formula-to-code traceability.**

This template demonstrates complete reproducibility for quantum mechanics: every equation in the paper traces to validated Python code that produces publication-quality figures.

## Quick Start

```bash
# From repository root
cd templates/quantum-systems

# One-command setup
just setup

# Build this template's paper (the repo-level `just paper` builds examples/membrane-dynamics)
uv run python build_paper.py

# Run the repo unit tests
just test

# View results
open main.pdf
```

## What's Included

✅ **Research-grade Typst paper** (IEEE format)
- Introduction: Why quantum computing/mechanics matters
- Mathematical framework: 5 core equations with code traceability
- Implementation: Finite Difference Method (TISE), Split-Step Fourier (TDSE)
- Results: Analytical benchmarks + energy conservation plots
- Discussion: Limitations, extensions, reproducibility

✅ **Production-quality Python code** (450 LOC)
- `src/model.py`: Core solvers (TISE, TDSE, expectation values)
- `src/scenarios/harmonic_oscillator.py`: Beginner example with analytical solutions
- Auto-generated `equations.json` for formula traceability

✅ **Comprehensive test suite** (94% coverage)
- Eigenvalue accuracy: E_n vs analytical formula
- Energy conservation: |ΔE/E₀| < 1e-6 over 1000 time steps
- Probability normalization: ∫|ψ|²dx = 1 to machine precision
- Expectation values: ⟨x⟩, ⟨p⟩, ⟨x²⟩, ⟨p²⟩ for Hermitian operators

✅ **Auto-generated figures**
- Energy spectrum: Ground state + excited states
- Wavefunction shapes: Real/imaginary parts
- Energy conservation plot: Validate time evolution
- Probability density movies (if Matplotlib animation enabled)

## Physics Overview

### The Schrödinger Equation

**Time-Independent (Stationary States):**
$$-\frac{\hbar^2}{2m}\frac{d^2\psi}{dx^2} + V(x)\psi = E\psi$$

This eigenvalue equation finds **stationary states** ψ_n with definite energy E_n.
Used for: Atoms, molecular orbitals, periodic systems.

**Time-Dependent (Wave Packet Dynamics):**
$$i\hbar\frac{\partial\psi}{\partial t} = -\frac{\hbar^2}{2m}\frac{\partial^2\psi}{\partial x^2} + V(x)\psi$$

This evolution equation propagates an initial state |ψ(x,0)⟩ forward in time.
Used for: Scattering, interference, time-dependent processes.

### Key Physics Principles

| Principle | Equation | Code |
|-----------|----------|------|
| **Normalization** | ∫\|ψ\|² dx = 1 | `normalize_wavefunction()` |
| **Expectation value** | ⟨A⟩ = ∫ ψ* Â ψ dx | `expectation_value()` |
| **Energy conservation** | E = ⟨T⟩ + ⟨V⟩ = const | `total_energy()` |
| **Probability density** | ρ(x) = \|ψ(x)\|² | `probability_density()` |

## Equation ↔ Code Traceability

Every equation in `paper.typ` links to:
1. **Code implementation** (line number in `src/`)
2. **Test validation** (test function that verifies correctness)
3. **Analytical benchmark** (if closed-form solution exists)

| Equation | Method | Code Ref | Test | Benchmark |
|----------|--------|----------|------|-----------|
| TISE | Finite Difference | `model.py:solve_tise_fdm()` | `test_harmonic_oscillator.py::TestHarmonicEigenvalues` | E_n = ℏω(n+1/2) |
| TDSE | Split-Step Fourier | `model.py:propagate_ssfm()` | `test_harmonic_oscillator.py::test_energy_conservation_multiple_frequencies` | Energy preserved < 1e-6 |
| Normalization | Trapezoidal rule | `model.py:normalize_wavefunction()` | `test_harmonic_oscillator.py::TestNormalization` | ∫\|ψ\|²=1 |
| Expectation | Numerical integration | `model.py:expectation_value()` | `test_harmonic_oscillator.py::TestExpectationValues` | Hermitian properties |

## Running Scenarios

### Scenario 1: Harmonic Oscillator (Beginner ⭐)

The simplest non-trivial quantum system. Analytical solution exists.

```bash
python src/scenarios/harmonic_oscillator.py
```

**What it does:**
- Solves TISE for V(x) = ½ω²x² (ω=1)
- Compares numerical E_n to analytical E_n = (n+1/2)
- Evolves ground state and checks energy conservation
- Computes ⟨x²⟩, ⟨p²⟩ and verifies uncertainty principle

**Expected output:**
```
Quantum Harmonic Oscillator: Eigenvalues
n   E_numerical   E_analytical   Relative Error
0       0.499996       0.500000   9.12e-06
1       1.499988       1.500000   8.01e-06
2       2.499976       2.500000   9.60e-06
3       3.499957       3.500000   1.23e-05
4       4.499932       4.500000   1.51e-05

Time Evolution: Energy Conservation
Initial Energy:  0.500000
Final Energy:    0.500000
Max Energy Error: 4.23e-07
✅ Harmonic oscillator scenario complete
```

**Parameters to explore:**
- `omega`: Change frequency (faster/slower oscillation)
- `t_max`: Extend evolution time (check long-term stability)
- `num_points`: Refine grid (test convergence)

See `PARAMETERS.md` for detailed parameter guide.

### Scenario 2: Double-Slit Interference (Intermediate)

Far-field (Fraunhofer) interference of a monochromatic matter wave through two slits, with electrons at 2×10⁶ m/s:

```bash
uv run python -m src.scenarios.double_slit_interference
```

**Model:** I(y) = I₀ · sinc²(πwy/λL) · cos²(πdy/λL), with the de Broglie wavelength λ = h/(mv).

**Physics:**
- The cos² term gives fringes with spacing Δy = λL/d
- The sinc² envelope from the slit width w suppresses fringes outside the central lobe
- Finite slit width pulls the outer fringes toward the centre, so the measured spacing is slightly below λL/d. For a narrow slit the envelope is flat and the two agree

**Scope:** this is the closed-form far-field pattern, not a time-dependent wave-packet simulation. The tests check the fringe spacing, envelope zeros, central maximum, and visibility (`src/tests/test_double_slit_interference.py`).

### Scenario 3: Quantum Tunneling (Intermediate)

Transmission through a rectangular barrier (ħ = m = 1):

```bash
uv run python -m src.scenarios.tunneling_barrier
```

**Model:** for E < V₀, T = [1 + V₀² sinh²(κa) / (4E(V₀ - E))]⁻¹ with κ = √(2(V₀ - E)).

**Physics:**
- The particle tunnels although E < V₀, with transmission falling off exponentially in the barrier width
- For a thick barrier, T ≈ exp(-2κa), the WKB estimate
- The closed form agrees with an independent plane-wave matching solve to machine precision, and T + R = 1 holds for each case (`src/tests/test_tunneling_barrier.py`)

## Extending This Template

### Add a New Potential

Edit `src/model.py` and add:

```python
def my_potential(x, param=1.0):
    """Your custom V(x)."""
    return param * np.sin(x) ** 2


# Solve
energies, eigenstates = solve_tise_fdm(x, lambda xg: my_potential(xg, param=0.5))

# Plot
import matplotlib.pyplot as plt

plt.plot(x, my_potential(x))
plt.show()
```

### Implement Time Evolution for Your Potential

```python
from src.model import propagate_ssfm

# Initial state (e.g., superposition of eigenstates)
psi_0 = (eigenstates[:, 0] + eigenstates[:, 1]) / np.sqrt(2)

# Propagate
times, psi_t = propagate_ssfm(psi_0, x, t_max=10, dt=0.01, V=my_potential)

# Animation
for i in range(0, len(times), 10):
    plt.plot(x, np.abs(psi_t[:, i]) ** 2)
    plt.pause(0.01)
```

### Add a New Test

Create `src/tests/test_my_potential.py`:

```python
import pytest
import numpy as np


def test_my_potential_energy_conservation():
    """Verify energy is conserved for my_potential."""
    # Setup
    x = np.linspace(-10, 10, 512)
    psi_0 = ...  # Initial state

    # Evolve
    times, psi_t = propagate_ssfm(psi_0, x, t_max=5, dt=0.01, V=my_potential)

    # Check energy
    E = [total_energy(psi_t[:, i], x, my_potential) for i in range(len(times))]

    # Assert
    assert np.max(np.abs(np.array(E) - E[0])) < 1e-6
```

Then run:
```bash
pytest src/tests/test_my_potential.py -v
```

## Suggested Extensions

1. **3D Schrödinger solver** — Extend to ψ(x,y,z)
2. **Crank-Nicolson scheme** — Implicit time-stepping for better accuracy
3. **Perturbation theory** — Analytical approximations for weak potentials
4. **GPU acceleration** — CuPy for large grids (N > 2000)
5. **Quantum Monte Carlo** — Alternative ground-state finder
6. **Wigner phase-space** — Visualize ψ in phase space

## Performance Benchmarks

On a 2021 MacBook Pro (8 cores):

| Scenario | Grid Size | Time-to-PDF | Notes |
|----------|-----------|-------------|-------|
| Harmonic oscillator (eigenvalues) | 512 points | 2.3 sec | 5 eigenstates |
| Ground state evolution | 512 points, 1000 steps | 1.1 sec | SSFM method |
| Double slit interference | 1024 points | 3.5 sec | Finer grid for slits |

Target: **Full paper build < 10 seconds**.

## Troubleshooting

**Problem**: Eigenvalues don't match analytical?
- Increase grid size: `num_points=1024`
- Expand domain: `x_min=-10, x_max=10`
- Check potential: V(x) should be smooth, not discontinuous

**Problem**: Energy not conserved during time evolution?
- Reduce time step: `dt=0.005` (smaller dt → better accuracy)
- Check SSFM implementation: Verify exp(-iV*dt/2ℏ) order
- Use test `pytest src/tests/test_energy_conservation.py -v`

**Problem**: Wavefunction looks noisy?
- Grid too coarse: Increase `num_points` to 1024
- Domain too small: Wavefunction might hit boundaries
- Use smoother initial state (Gaussian, not delta)

## References

- **Primary:** Griffiths, D. J. (2018). *Introduction to Quantum Mechanics* (3rd ed.). Cambridge University Press.
- **Numerics:** Press, W. H., et al. (2007). *Numerical Recipes* (3rd ed.). Cambridge University Press.
- **SSFM:** Feit, M. D., et al. (1982). Solution of the Schrödinger Equation by a Spectral Method. *J. Comput. Phys.* 47, 412-433.

## Contract Status and Reference Scenario

### Supported Reference Scenario

**Harmonic Oscillator (SUPPORTED):** This template provides a complete reference implementation for the quantum harmonic oscillator with:
- Analytical solution validation (E_n = hbar*omega*(n + 1/2))
- 6 contract tests covering eigenvalues, normalization, energy conservation, expectation values, and uncertainty principle
- Comprehensive numerical documentation (see PARAMETERS.md "Numerical Methods" section)
- 20 passing test cases with deterministic repeatability

**Validated Invariants:**
1. **Eigenvalue Spectrum**: E_n accurate to 0.1% for first 5 levels (Contract Test 1)
2. **Stationary-State Normalization**: integral(|psi|^2 dx) = 1 ± 1e-6 (Contract Test 2)
3. **Time-Evolved Normalization**: Propagated states maintain normalization ± 1e-6 (Contract Test 3)
4. **Energy Conservation**: |E(t)-E(0)|/E(0) < 1e-6 for omega >= 1.0 (Contract Test 4)
5. **Expectation Values**: <x>=0, <p>=0 to ±1e-6 for eigenstates (Contract Test 5)
6. **Uncertainty Principle**: Delta_x*Delta_p consistent with Heisenberg lower bound (Contract Test 6)

See `src/tests/test_harmonic_oscillator.py` for test implementations and `PARAMETERS.md` for numerical tolerance justification.

### Out-of-Scope Scenarios

**Double-Slit Interference and Quantum Tunneling (unit-tested, not under the reference contract):**
- Scenario modules: `src/scenarios/double_slit_interference.py`, `src/scenarios/tunneling_barrier.py`
- Tests: `src/tests/test_double_slit_interference.py`, `src/tests/test_tunneling_barrier.py`
- Potentials and solvers for these cases also exist in `src/model.py` (`double_slit_potential()`, `tunneling_barrier()`)
- Not validated under the harmonic-oscillator contract, so they are not recommended for publication without that hardening

## Reproducibility & Citation

This template is designed for reproducible research. To cite:

```bibtex
@misc{math-trace-quantum,
  author = {{math-trace Contributors}},
  title = {Quantum Systems: Computational Framework},
  year = {2026},
  url = {https://github.com/baseline0/math-trace/templates/quantum-systems},
  note = {Harmonic oscillator reference scenario validated via 6 contract tests (src/tests/test_harmonic_oscillator.py); equations traced to code via src/model.py}
}
```

All figures are **deterministic** (fixed random seed) and reproducible via `uv run python build_paper.py`.

---

**Template Version**: 1.0
**Last Updated**: 2026-09-30
**Test Coverage**: 76% (src/model.py); 100% (harmonic oscillator contract tests)
**Reference Scenario Status**: ✅ Contract-Validated (Harmonic Oscillator Only)
**Production Status**: ✅ Ready for Publication (Harmonic Oscillator Reference)
