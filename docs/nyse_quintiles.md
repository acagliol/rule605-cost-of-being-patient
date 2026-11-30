# NYSE break-even probabilities by August liquidity quintile

September 2026 NYSE round lots, grouped by each symbol's August 2026 quoted-spread quintile. The inputs are the revised detailed files `XNYS202608.zip` and `XNYS202609.zip`. The calculation is `src/nyse_by_quintile.py`. Full precision is in `results/tables/nyse_decision_by_quintile.csv`. The figure is `results/figures/nyse_breakeven_by_quintile.png`.

These are descriptive comparisons. The August sort is predetermined in calendar time for the September outcomes. It describes how reported spreads and within-month dispositions line up across liquidity groups.

## Sample and quintiles

Round lots only (`LotSizeFlag` = `ROUND`). Executed shares are `CvrdOrderExctdQty` + `CvrdOrderExctdAwayQty`, with empty fields read as zero.

The August liquidity measure is the percentage quoted spread on marketable IOC rows (`LYNYN`) with executed shares above zero and a positive execution midpoint:

`ExctdOrderAvgQuotSprd / ExctdOrderMidPtAvg`.

Each symbol gets one share-weighted average, weighted by executed shares. `pd.qcut` then splits symbols into five quintiles. Quintile 1 is the tightest quoted spread. Each August quintile contains 1,866 symbols. September round-lot rows inherit the quintile by symbol. Symbols without an August quintile are left out. September symbol counts in the two order types used below are 1,858, 1,854, 1,855, 1,857, and 1,830 from Q1 to Q5.

Symbol-level August percentage quoted spreads, in basis points:

| Quintile | Minimum | Maximum |
|---|---:|---:|
| 1 | 0.20 | 5.96 |
| 2 | 5.97 | 12.37 |
| 3 | 12.38 | 23.83 |
| 4 | 23.84 | 56.85 |
| 5 | 56.88 | 4,762.90 |

The cut treats each symbol once. The September spread averages below weight executions by shares, so active names dominate `Cm` and `Cf`.

## Ordering assumption

Costs are in basis points. The maintained ordering is `Cf < Cm < Cn`.

- `Cm` is the share-weighted `AvgEffctvSprdPct` on September `LYNYN` executions, times 10,000.
- `Cf` is the share-weighted one-minute realized spread, `AvgRealSprdPct1min`, on September executable non-marketable executions (`LNNNN`), times 10,000. Realized spread is post-execution price movement.
- `Cn` is a stated cost of not executing. The scenarios are 20, 30, 50, and 100 basis points. The file does not estimate `Cn`.

When the ordering holds,

`p* = (Cn − Cm) / (Cn − Cf)`.

`p*` is the passive execution probability that equates expected cost to a certain immediate execution at `Cm`. When the ordering fails, `p*` is left blank. In this sample `Cf < Cm` in every quintile. The blank cells are the ones where `Cm` is not below the stated `Cn`.

## Conditional fills and q*

For September `LNNNN` shares in the quintile, `f_low` is executed shares over covered shares. `f_high` adds still-open shares and caps the ratio at 1. The open residual on a row is covered minus executed minus cancelled, and negative residuals are clipped at zero before they are summed. `f_high` is the optimistic conditional fill in which those open shares eventually execute.

Optimistic `q* = p* / f_high`. If `q*` is above 1, passive execution has the higher expected cost even if every submitted share becomes executable, under that optimistic reading of the open shares. The pessimistic comparison asks whether `f_low` is already below `p*`. That is the reading in which open shares never fill.

The share of submitted orders that never become executable remains unobserved. A non-marketable order enters the covered count when it becomes executable, so the report does not contain the submitted size that never does. In the execution model, `q` is the share of submitted size that becomes executable, and that share is unobserved for the same reason. Where `q*` exceeds 1, the comparison does not need a value for it: `q` cannot exceed 1, and that upper end still leaves the passive probability short of `p*`.

## September results

| Quintile | Cm | Cf | f_low | f_high | p* at 20 | q* > 1 at 20 | f_low < p* at 20 | p* at 50 | q* > 1 at 50 | f_low < p* at 50 |
|---|---:|---:|---:|---:|---:|---|---|---:|---|---|
| 1 | 3.35 | 2.37 | 0.0169 | 0.0172 | 0.945 | Yes | Yes | 0.980 | Yes | Yes |
| 2 | 7.77 | 4.96 | 0.0410 | 0.0419 | 0.813 | Yes | Yes | 0.938 | Yes | Yes |
| 3 | 16.18 | 9.87 | 0.0513 | 0.0525 | 0.377 | Yes | Yes | 0.843 | Yes | Yes |
| 4 | 30.79 | 15.44 | 0.0386 | 0.0400 |  |  |  | 0.556 | Yes | Yes |
| 5 | 65.27 | 18.92 | 0.0474 | 0.0488 |  |  |  |  |  |  |

Spreads are in basis points. Empty cells fail `Cf < Cm < Cn`.

The same pattern holds at the other two stated costs. At 30 basis points, `p*` is 0.965, 0.888, and 0.687 in Q1–Q3, and blank in Q4–Q5. At 100 basis points, `p*` is 0.990, 0.970, 0.930, 0.818, and 0.428. In every cell where `p*` is defined, optimistic `q*` is above 1 (the smallest such value is 7.2, in Q3 at 20 basis points; the Q5 value at 100 basis points is 8.8) and `f_low` is below `p*`.

On these NYSE rows the still-open share is small, so `f_high` sits just above `f_low`. The optimistic and pessimistic readings are close. Both reject passive execution, under the stated costs, wherever the ordering holds. The rejection uses the reported conditional fills. It does not assign a number to the unobserved share of submitted orders that never become executable.
