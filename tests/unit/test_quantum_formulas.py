"""Each key quantum formula holds under sympy, and a wrong version of it is caught.

The positive cases check the formulas in math_trace.quantum_formulas. The negative cases build a deliberately wrong
residual for every formula and assert that the check fails, so a sign or angle error cannot pass silently. The citation
cases require a dated source with a chapter or section pinpoint.
"""

import re

import pytest
import sympy as sp

from math_trace.quantum_formulas import (
    CNOT,
    FORMULAS,
    HADAMARD,
    ID2,
    QuantumFormula,
    X,
    Y,
    Z,
    _bloch_state,
    _expectation,
    _qft,
    _rotation_z,
    by_name,
    phi,
    theta,
)

PINPOINT = re.compile(r"(?:ch\.|chapter|§|sec\.|section)\s*\d+", re.IGNORECASE)


@pytest.mark.parametrize("formula", FORMULAS, ids=lambda f: f.name)
def test_formula_holds_under_sympy(formula: QuantumFormula):
    assert formula.holds(), f"{formula.name} does not simplify to zero"


@pytest.mark.parametrize("formula", FORMULAS, ids=lambda f: f.name)
def test_every_formula_names_a_source_and_latex(formula: QuantumFormula):
    assert formula.source.strip()
    assert formula.latex.strip()


@pytest.mark.parametrize("formula", FORMULAS, ids=lambda f: f.name)
def test_every_formula_cites_a_dated_source_with_a_pinpoint(formula: QuantumFormula):
    assert re.search(r"\b(?:19|20)\d{2}\b", formula.source), f"{formula.name} has no dated source"
    assert PINPOINT.search(formula.source), f"{formula.name} has no chapter or section pinpoint"


def test_names_are_unique():
    names = [formula.name for formula in FORMULAS]
    assert len(names) == len(set(names))


def test_an_unknown_name_raises_rather_than_passing_silently():
    with pytest.raises(KeyError):
        by_name("no_such_formula")


def test_a_wrong_bloch_x_component_is_caught():
    wrong = QuantumFormula(
        name="bloch_x_wrong",
        latex="",
        source="test",
        residual=lambda: sp.cos(theta) * sp.cos(phi) - sp.sin(theta) * sp.cos(phi),
    )
    assert wrong.holds() is False


def test_a_wrong_hadamard_sign_is_caught():
    wrong = QuantumFormula(
        name="hadamard_wrong",
        latex="",
        source="test",
        residual=lambda: (
            sp.Matrix([[1, -1], [1, 1]]) / sp.sqrt(2) * sp.Matrix([[1, 1], [1, -1]]) / sp.sqrt(2) - sp.eye(2)
        ),
    )
    assert wrong.holds() is False


def test_a_wrong_grover_iteration_count_is_caught():
    # One iteration on N=4 succeeds with probability 1; zero iterations gives sin^2(theta) = 1/4, not 1.
    wrong = QuantumFormula(
        name="grover_zero_iterations",
        latex="",
        source="test",
        residual=lambda: sp.sin(1 * sp.asin(sp.Rational(1, 2))) ** 2 - 1,
    )
    assert wrong.holds() is False


def test_a_wrong_pauli_product_sign_is_caught():
    wrong = QuantumFormula(
        name="pauli_product_wrong",
        latex="",
        source="test",
        residual=lambda: (
            sp.Matrix([[0, 1], [1, 0]]) * sp.Matrix([[0, -sp.I], [sp.I, 0]]) + sp.I * sp.Matrix([[1, 0], [0, -1]])
        ),
    )
    assert wrong.holds() is False


# The four tests above cover the Bloch-x, Hadamard, Grover and Pauli-product families. These cover every other formula
# in FORMULAS, so a sign, angle, factor or iteration error in any entry is caught by a named negative case.
WRONG_VARIANTS = (
    QuantumFormula(
        name="state_normalisation",
        latex="",
        source="test",
        residual=lambda: sp.cos(theta / 2) ** 2 + sp.sin(theta / 2) ** 2 - sp.Rational(1, 2),
    ),
    QuantumFormula(
        name="bloch_vector_y",
        latex="",
        source="test",
        residual=lambda: _expectation(Y, _bloch_state()) - sp.sin(theta) * sp.cos(phi),
    ),
    QuantumFormula(
        name="bloch_vector_z",
        latex="",
        source="test",
        residual=lambda: _expectation(Z, _bloch_state()) - sp.sin(theta),
    ),
    QuantumFormula(
        name="born_rule_hadamard_plus",
        latex="",
        source="test",
        residual=lambda: sp.Abs((HADAMARD * sp.Matrix([1, 0]))[0]) ** 2 - 1,
    ),
    QuantumFormula(
        name="pauli_squares",
        latex="",
        source="test",
        residual=lambda: (X * X - ID2).col_join(Y * Y + ID2).col_join(Z * Z - ID2),
    ),
    QuantumFormula(
        name="rotation_z_unitary",
        latex="",
        source="test",
        residual=lambda: _rotation_z(theta).H * _rotation_z(theta) - sp.diag(-1, 1),
    ),
    QuantumFormula(
        name="bell_state_from_hadamard_and_cnot",
        latex="",
        source="test",
        residual=lambda: (
            CNOT * sp.kronecker_product(HADAMARD, ID2) * sp.Matrix([1, 0, 0, 0]) - sp.Matrix([1, 0, 0, -1]) / sp.sqrt(2)
        ),
    ),
    QuantumFormula(
        name="shor_factor_from_order",
        latex="",
        source="test",
        residual=lambda: sp.Integer(3 * 5 - 12),
    ),
    QuantumFormula(
        name="qft_unitary_n4",
        latex="",
        source="test",
        residual=lambda: _qft(4).H * _qft(4) - 2 * sp.eye(4),
    ),
)


@pytest.mark.parametrize("wrong", WRONG_VARIANTS, ids=lambda f: f.name)
def test_a_wrong_version_of_each_remaining_formula_is_caught(wrong: QuantumFormula):
    assert wrong.holds() is False, f"{wrong.name} was accepted with a deliberately wrong residual"
