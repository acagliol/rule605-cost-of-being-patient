# Research plan

**The Cost of Being Patient: Execution Quality and Non-Execution Risk under the Revised SEC Rule 605**

Course 21048, Bocconi University, Professor Barbara Rindi. Essay deadline 16 December 2026. This plan records the design that the 27 November 2026 data audit can actually support. The approved question is unchanged.

## Question

To what extent do the revised SEC Rule 605 disclosures capture the trade-off between transaction costs, adverse selection, and non-execution risk when choosing between market and passive limit orders across stocks with different liquidity?

## What the audit changed in the measurement

The question stands. Three measurement facts change how it will be answered.

1. **The validated sample is IEX, August and September 2026.** Both files are the revised 55-field detailed reports. The file posted as October 2026 is a legacy March 2026 report and is excluded. July 2026 is the legacy 26-field layout and will not be pooled with the new order types.

2. **The execution probability is not a column.** Orders that never become executable are absent, as the rule and the staff FAQ say. Among covered resting orders, about 95 percent of round-lot shares are neither executed nor cancelled inside the month. Executed shares over covered shares will be reported as a within-month disposition share. For immediate-or-cancel categories the residual is about zero, so that ratio is a completed conditional execution rate. The model will keep those two cases separate. `RegExctdOrderQty` is a capped print benchmark while the order was executable. It is a third object.

3. **WRDS cannot supply 2026 intraday data on this account.** There is no full TAQ subscription, no intraday-indicator library, no Rule 605 product, and no CRSP or MIDAS rows for 2026. CRSP's current daily stock file ends on 31 December 2025. Liquidity groups will be formed from percentage quoted spreads on marketable orders in the Rule 605 file. Lagged CRSP size and closing bid-ask spreads are a robustness control after the ticker join is checked. Waiting costs will be scenarios, read against the observed realized-spread profile. They will not be described as TAQ estimates.

IEX's own round-lot marketable immediate-or-cancel shares execute at about 8 percent. Odd-lot market orders execute at about 90 percent, and there are only a few hundred round-lot market orders. The immediate-execution benchmark will be the effective spread on executed marketable shares, reported together with the share disposition of the attempt. A second exchange is a robustness check so that an IEX fill rate is not described as a national-market fill rate. That check comes after the IEX measures exist.

## Empirical content

Unit of observation: symbol, month, order type, lot flag, and notional bucket, at IEX.

Comparisons, all descriptive:

- Share disposition by order type: executed, cancelled, residual.
- Any-fill rate for the passive categories that report `FilledOrderCnt`.
- Percentage effective spread for marketable and midpoint-or-better orders, by liquidity group and size bucket.
- Realized-spread profile at 50 milliseconds, 1 second, 15 seconds, 1 minute, and 5 minutes, including the executable non-marketable category.
- The same comparisons equal-weighted across symbols and share-weighted.

Liquidity groups: quintiles of the symbol's share-weighted percentage quoted spread on marketable orders. September can also be grouped by the August spread, which is predetermined relative to September. August has no revised prior month, so its main sort is contemporaneous and will be labeled that way.

A regression of a conditional outcome on the liquidity measure, order type, size, and a month effect is optional and descriptive. Order type is chosen. The coefficient is not a causal effect of patience. Stock-clustered standard errors if a regression is estimated. No saturated fixed-effect specification until the sample size and the collinearity are checked.

## Decision model

Keep the expected-cost comparison.

`E[C_p] = p C_f + (1 - p) C_n`, with break-even `p* = (C_n - C_m) / (C_n - C_f)` when `C_f < C_m < C_n`.

Map the symbols onto the file as follows.

- `C_m` is a scenario for the cost of immediate execution, anchored to percentage effective spreads of executed marketable orders. It is not implementation shortfall, and it is conditional on the shares that executed.
- `C_f` is a scenario for the cost of a passive execution, anchored to the realized-spread profile where that profile is the right object, and not double-counted as both a spread and an adverse-selection charge.
- `C_n` is an unobserved opportunity cost of failing to trade. It stays a scenario.
- For IOC passive orders, the file's executed-share fraction is a candidate for the conditional execution rate `f`.
- For resting orders, the file gives executed, cancelled, and residual shares. It does not give a completed `f`.
- In both cases, `p = q f` uses an unobserved `q`, the share of submitted size that becomes executable. The report starts at `q = 1` by construction.

The partial-identification result is the set of `(q, C_n)` for which passive execution has the lower expected cost, given the observed disposition and the stated execution costs. If even `q = 1` and the most favorable reading of the residual leave `p` below `p*`, the disclosures are enough to reject patience under those costs. Otherwise the decision stays ambiguous. That region is the result, computed by liquidity group and size bucket.

The numerical example in the proposal, with costs of 8, 2, and 20 basis points, remains an illustration. It will be replaced by spreads taken from the file wherever the definition matches, and left as a scenario where it does not.

## What this will not claim

- Causality from the observational gap between marketable and passive categories.
- That a conditional IEX rate is the probability a submitted passive order executes.
- That realized spread equals adverse selection, or that a Rule 605 spread equals parent-order implementation shortfall.
- A national-market conclusion from one exchange.
- A TAQ-based waiting-cost distribution.
- Originality beyond the overlap check in `references/literature_review.md`. Puri, Sun, and Ye and Boehmer already study execution quality with Rule 605. The remaining piece is the information the amended population still omits.

## Work plan

| Window | Task | Done when |
|---|---|---|
| 27–30 November | Audit, regulatory check, reading list, design | This note, plus the audits in `docs/` |
| 1–4 December | Clean August and September, liquidity quintiles, disposition table | Reproducible symbol-month panel and a disposition table |
| 5–8 December | Spreads by liquidity and size, five-horizon realized-spread profile | Two or three figures, one descriptive table |
| 9–11 December | Break-even regions and the `(q, C_n)` boundary | One decision figure and one sensitivity figure |
| 12–13 December | Essay draft | Full argument from question to the region |
| 14–15 December | Rerun, citation check, limitations | Submission file |
| 16 December | Submit | |

A second exchange, the lagged CRSP merge, and a fresh October download sit in the 1–8 December window only if the IEX panel already exists. Monte Carlo, MIDAS, and a large econometric specification stay off the plan.

## First reading

1. Foucault, Kadan, and Kandel, limit-order book as a market for liquidity.
2. Parlour (1998), which still has to be obtained.
3. Puri, Sun, and Ye, "Best Execution Puzzles."
4. Glosten and Milgrom (1985).
5. Kwan and Philip (2026), from the syllabus.

Then Boehmer on dimensions of execution quality under the original rule. Details and the citation gaps are in `references/literature_review.md`.
