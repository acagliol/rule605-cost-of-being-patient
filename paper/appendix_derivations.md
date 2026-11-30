# Appendix derivations (companion to `essay.tex`)

## Theoretical cost

\[
C = D\frac{P_{\mathrm{exec}}-M_{\mathrm{submit}}}{M_{\mathrm{submit}}}\times 10^{4}
\]

Rule 605 effective spread for ordinary marketable orders uses the NBBO midpoint at **order receipt** (factor of two), not investor submission and not execution time. Realized spreads use a post-execution midpoint. Sign-adjusted \(C_f=-RS/2\) is a scenario, not identified shortfall.

## Parlour reduced form

Buyer indifference (simplified): \(p^{*}=(v-A)/(v-B)\). Essay threshold \(p^{*}=(C_n-C_m)/(C_n-C_f)\) applies the same trade-off to incomplete 605 statistics; not a structural Parlour estimate.

## Partial identification

\[
p=qf,\quad q\in[0,1]\implies p\in[0,f]
\]

Conditional on \(C_f<C_n\) and calibration proxies,

\[
E[C_P]\in\bigl[f C_f+(1-f)C_n,\; C_n\bigr].
\]

## Break-evens / sign-adjusted

At \(C_n=20\), IEX rejects under \(C_f=-RS/2\). NYSE uncertain-IOC flips when \(C_f\le 0\) or \(C_f=-RS/2\). See `results/tables/sign_adjusted_cf_sensitivity.csv`.
