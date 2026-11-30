"""Expected-cost comparison of immediate and passive execution.

Costs are in the same units, for example basis points.
The maintained ordering is Cf < Cm < Cn.
"""


def breakeven_execution_probability(cm: float, cf: float, cn: float) -> float:
    """Share of submitted size that must execute for passive to have the lower expected cost.

    Immediate execution is treated as certain. That is the proposal's threshold,
    p* = (Cn - Cm) / (Cn - Cf).
    """
    if not cf < cm < cn:
        raise ValueError("requires Cf < Cm < Cn")
    return (cn - cm) / (cn - cf)


def breakeven_against_uncertain_immediate(cm: float, cf: float, cn: float, immediate_fill: float) -> float:
    """Passive execution probability required when the immediate attempt also may fail.

    Both strategies pay Cn when they do not execute. The immediate attempt executes
    with probability immediate_fill and then costs Cm. Passive is cheaper when its
    execution probability exceeds immediate_fill * (Cn - Cm) / (Cn - Cf).
    """
    if not 0 < immediate_fill <= 1:
        raise ValueError("immediate_fill must be in (0, 1]")
    return immediate_fill * breakeven_execution_probability(cm, cf, cn)


def executability_threshold(p_star: float, conditional_fill: float) -> float:
    """Smallest q such that q * f exceeds p*.

    q is the unobserved share of submitted size that becomes executable.
    A value above 1 means passive cannot win even if every submitted share becomes executable.
    """
    if not 0 < conditional_fill <= 1:
        raise ValueError("conditional_fill must be in (0, 1]")
    if not 0 <= p_star:
        raise ValueError("p_star must be non-negative")
    return p_star / conditional_fill
