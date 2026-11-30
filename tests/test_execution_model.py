import pytest

from src.execution_model import (
    breakeven_against_uncertain_immediate,
    breakeven_execution_probability,
    executability_threshold,
)


def test_zero_passive_cost_lowers_the_iex_threshold():
    cm = 15.141360479125101
    cf = 5.809957288651192
    estimated = breakeven_execution_probability(cm, cf, 20)
    zero_cf = breakeven_execution_probability(cm, 0, 20)
    assert estimated == pytest.approx(0.34239780807629927)
    assert zero_cf == pytest.approx((20 - cm) / 20)
    assert zero_cf < estimated


def test_illustrative_threshold():
    # p* = (20 - 8) / (20 - 2) = 2/3.
    assert breakeven_execution_probability(8, 2, 20) == pytest.approx(12 / 18)
    assert breakeven_execution_probability(8, 2, 20) == pytest.approx(2 / 3)


def test_uncertain_immediate_scales_the_threshold():
    certain = breakeven_execution_probability(8, 2, 20)
    assert breakeven_against_uncertain_immediate(8, 2, 20, 0.08) == pytest.approx(0.08 * certain)


def test_executability_above_one_rejects_patience():
    assert executability_threshold(0.5, 0.25) == pytest.approx(2.0)


def test_ordering_is_required():
    with pytest.raises(ValueError):
        breakeven_execution_probability(2, 8, 20)


def test_required_executability_exceeds_one():
    p_star = 0.55
    conditional_fill = 0.027
    q_star = executability_threshold(p_star, conditional_fill)
    assert q_star == pytest.approx(p_star / conditional_fill)
    assert q_star > 1


def test_cost_ordering_and_zero_fills_raise():
    with pytest.raises(ValueError):
        breakeven_execution_probability(8, 8, 20)
    with pytest.raises(ValueError):
        breakeven_execution_probability(8, 2, 8)
    with pytest.raises(ValueError):
        breakeven_against_uncertain_immediate(8, 2, 20, 0)
    with pytest.raises(ValueError):
        executability_threshold(2 / 3, 0)


def test_breakeven_crosses_fill_at_algebraic_nonexecution_cost():
    """Smallest Cn with p* above f is (Cm - f*Cf) / (1 - f).

    For Cm=11.901288, Cf=5.249778, and f=0.027154, that expression is about 12.09.
    The 12.09 figure is the algebra for these three inputs.
    """
    cm = 11.901288
    cf = 5.249778
    conditional_fill = 0.027154
    smallest_cn = (cm - conditional_fill * cf) / (1 - conditional_fill)
    assert smallest_cn == pytest.approx(12.09, abs=0.01)
    assert breakeven_execution_probability(cm, cf, 12.0) < conditional_fill
    assert breakeven_execution_probability(cm, cf, 12.2) > conditional_fill
