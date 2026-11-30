# Appendix: derivation of the break-even probability

This note derives the expressions in `src/execution_model.py`. The 8, 2, and 20 basis-point case is algebra. The 15.1 and 5.8 basis-point figures are the IEX share-weighted estimates for August–September 2026 round lots.

## Setup

Three costs are measured in the same units:

- \(C_m\): cost of a completed immediate execution.
- \(C_f\): cost of a completed passive execution.
- \(C_n\): cost of not trading.

The ordering used below is \(C_f < C_m < C_n\). A passive attempt executes a fraction \(p\) of submitted size and misses the rest. Its expected cost is

\[
E[C_p] = p\, C_f + (1-p)\, C_n.
\]

A certain immediate execution costs \(C_m\).

## Break-even execution probability

Set the two expected costs equal:

\[
p\, C_f + (1-p)\, C_n = C_m.
\]

Collect terms in \(p\):

\begin{align*}
p\, C_f + C_n - p\, C_n &= C_m \\
p\, (C_f - C_n) &= C_m - C_n \\
p\, (C_n - C_f) &= C_n - C_m \\
p^{*} &= \frac{C_n - C_m}{C_n - C_f}.
\end{align*}

The sign flips in the third line because both \(C_f - C_n\) and \(C_m - C_n\) are negative. The denominator \(C_n - C_f\) is positive under the ordering, and the numerator is smaller than the denominator, so \(0 < p^{*} < 1\).

If the actual execution probability exceeds \(p^{*}\), then \(E[C_p] < C_m\), because a higher \(p\) puts more weight on the smaller cost \(C_f\).

## Illustration

Let \(C_m = 8\), \(C_f = 2\), and \(C_n = 20\), in basis points. These three numbers are not estimates.

\[
p^{*} = \frac{20 - 8}{20 - 2} = \frac{12}{18} = \frac{2}{3}.
\]

The passive attempt has the lower expected cost only if more than two-thirds of submitted size executes.

## Executability threshold

Rule 605 records a non-marketable order only after it becomes executable. Let \(q\) be the share of submitted size that reaches that state, and let \(f\) be the share of that covered size which then executes. The execution probability of the original submission is

\[
p = q f, \qquad 0 < q \le 1.
\]

The inequality \(p > p^{*}\) becomes \(q f > p^{*}\), or

\[
q > q^{*} = \frac{p^{*}}{f},
\]

provided \(f > 0\). If \(q^{*} > 1\), the inequality cannot hold for any admissible \(q\). Passive execution then has the higher expected cost even if every submitted share becomes executable.

## Two readings of \(f\)

For an immediate-or-cancel category the month closes the position: executed shares plus cancelled shares account for covered shares. Then \(f\) is executed shares over covered shares.

For a resting order the same sum can fall short of covered shares. The shares with no terminal state can be treated in two ways.

- Pessimistic: they never execute, so \(f\) is executed over covered.
- Optimistic: they eventually execute, so \(f\) is executed plus the nonnegative open residual, divided by covered, and capped at 1.

On the IEX round-lot pool the anchors are \(C_m = 15.141\) basis points and \(C_f = 5.810\) basis points. With a stated \(C_n = 20\),

\[
p^{*} = \frac{20 - 15.141}{20 - 5.810} = 0.342.
\]

The one-decimal ratio \((20 - 15.1)/(20 - 5.8) = 0.345\). Setting \(C_f = 0\) gives \((20 - 15.141)/20 = 0.243\). Differentiating \(p^{*}\) with respect to \(C_f\) gives \((C_n - C_m)/(C_n - C_f)^2\), which is positive when \(C_n > C_m\). A larger passive cost raises the execution probability patience needs. The pessimistic \(f\) is 0.0034, so \(q^{*} = 0.342 / 0.0034\) is far above 1. The optimistic \(f\) is 0.961, so \(q^{*} = 0.342 / 0.961 = 0.36\).

## Uncertain immediate execution

If the immediate attempt itself executes only a fraction \(f_m\) and otherwise costs \(C_n\), its expected cost is \(f_m C_m + (1 - f_m) C_n\). Setting the passive expected cost equal to that expression and repeating the same algebra multiplies the certain-execution threshold by \(f_m\):

\[
p^{*}(f_m) = f_m \cdot \frac{C_n - C_m}{C_n - C_f}.
\]

This is the comparison between two order types that can both fail. It is not the comparison with an immediate execution that is known to complete.

## When the NYSE fill rate is already too small

Let \(f\) be an observed conditional fill, and ask for the smallest \(C_n\) such that \(p^{*} > f\). Substitute the formula for \(p^{*}\):

\[
\frac{C_n - C_m}{C_n - C_f} > f.
\]

Because \(C_n > C_f\), the denominator is positive, and

\begin{align*}
C_n - C_m &> f(C_n - C_f) \\
C_n - f C_n &> C_m - f C_f \\
C_n &> \frac{C_m - f C_f}{1 - f}.
\end{align*}

For the pooled NYSE round-lot inputs \(C_m = 11.901288\), \(C_f = 5.249778\), and \(f = 0.027154\), the right-hand side is about 12.09 basis points. That figure is the algebra for these three inputs. Above it, \(q^{*} > 1\).
