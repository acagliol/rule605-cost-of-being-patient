# Empirical results, first pass

IEX detailed Rule 605 reports, August and September 2026, round lots. These are descriptive calculations from `src/empirical.py`. They are not causal estimates, and they are not national-market facts.

The cleaned panel is `data/processed/iex_rule605_202608_202609.parquet`.

## Disposition of covered shares

| Order type | Executed | Cancelled | No terminal state | Any-fill rate |
|---|---:|---:|---:|---:|
| Market | 0.080 | 0.920 | 0.000 | — |
| Marketable limit | 0.097 | 0.063 | 0.840 | — |
| Marketable IOC | 0.079 | 0.921 | 0.000 | — |
| Midpoint | 0.027 | 0.011 | 0.962 | 0.040 |
| Midpoint IOC | 0.004 | 0.996 | 0.000 | 0.030 |
| Executable NMLO | 0.003 | 0.039 | 0.958 | 0.006 |
| NMLO IOC | 0.0004 | 0.992 | 0.008 | 0.001 |

Immediate-or-cancel categories close within the month, so executed over covered is their conditional execution rate. Resting non-marketable orders do not. Equal-weighted across symbol-months, the marketable IOC execution share is 0.163, against 0.079 share-weighted. Large orders pull the share-weighted rate down. The same pattern appears in the notional buckets: marketable IOC execution falls from about 0.20 below $1,000 to 0.031 at $200,000 and above. The NMLO residual stays above 0.92 in every notional bucket.

There are only 1,366 round-lot market orders. That cell is too small to be the immediate-execution benchmark. The benchmark used below is the marketable IOC effective spread, reported next to that category's 7.9 percent execution share.

## Spreads by liquidity quintile

Quintile 1 is the tightest marketable-order percentage quoted spread. Effective spread is empty for ordinary non-marketable orders, as the rule requires.

Share-weighted percentage effective spread of executed marketable IOC orders, in basis points: 3.9, 10.6, 21.0, 40.7, and 91.3 from Q1 to Q5. The overall share-weighted figure is 15.1 basis points.

Share-weighted one-minute realized spread on executable NMLO fills, in basis points: 1.6, 4.4, 10.6, 29.0, and −12.9. The overall figure is 5.8 basis points. Quintiles 1 through 4 rise with illiquidity. Quintile 5 changes sign in the contemporaneous sort. That sign flip does not survive the two checks below.

Marketable IOC realized spreads are negative in Q1–Q4. The taker pays a positive effective spread, and the later midpoint has moved through the execution price. NMLO realized spreads are positive in those same quintiles. That sign pattern is the usual one for a liquidity supplier, but the magnitude is not a pure adverse-selection measure.

## Decision region

Using the overall anchors Cm = 15.1 basis points and Cf = 5.8 basis points, and a stated non-execution cost of 20 basis points, the break-even execution probability is

p* = (20 − 15.1) / (20 − 5.8) = 0.342.

For resting NMLO shares, the pessimistic conditional fill is the within-month executed share, 0.0034. The optimistic conditional fill, if every share that is still open eventually executes, is 0.961. Because q cannot exceed 1:

- The pessimistic reading gives q* far above 1. Passive execution loses even if every submitted share becomes executable.
- The optimistic reading gives q* = 0.342 / 0.961 = 0.36. Passive execution wins only if at least 36 percent of submitted size becomes executable and the open residual later fills.

The disclosures do not choose between those two readings. The figure is `results/figures/nmlo_decision_region.png`. The 8, 2, and 20 basis-point example in the proposal is not this calculation.

Cm is the cost of the marketable shares that did execute. It is not the cost of attempting a marketable IOC at IEX, because 92 percent of those shares are cancelled.

## Robustness

September outcomes grouped by the August quoted-spread quintile keep the same ordering. Marketable IOC effective spreads are 3.9, 10.7, 22.3, 39.0, and 70.4 basis points. One-minute NMLO realized spreads are 1.5, 4.8, 8.5, 12.9, and 29.8 basis points, positive in every quintile.

Inside the contemporaneous quintiles, dropping symbol-months with an execution midpoint below $1 turns the Q5 NMLO realized spread from −12.9 to +3.9 basis points. The sign flip was concentrated in sub-dollar names. A $5 floor leaves only 6.7 million executed Q5 shares and the sign turns negative again, so that thinner cell is not informative. The maintained pattern is the one in quintiles 1 through 4 and in the August-lagged September sort: less liquid stocks have wider marketable effective spreads and larger positive NMLO realized spreads.

## Break-even probability by liquidity group

September round lots are sorted by the August quoted-spread quintile. Cm and Cf are that group's own marketable-IOC effective spread and one-minute NMLO realized spread. The non-execution cost is stated, not estimated. The figure is `results/figures/breakeven_by_quintile.png`.

If an immediate execution were certain, a 20 basis-point non-execution cost requires a passive execution probability of 0.87 in Q1 and 0.61 in Q2. In Q3 through Q5 the marketable effective spread is already above 20 basis points, so that scenario does not satisfy Cm < Cn. At 50 basis points the required probabilities are 0.95, 0.87, 0.67, and 0.30 in Q1 through Q4. Q5, where the effective spread is 70 basis points, enters only at the 100 basis-point scenario, with a required probability of 0.42.

In every group the within-month NMLO execution share is below 0.5 percent. If the open residual never fills, the required executability q is above 1 in every quintile and at every cost above. The disclosures then reject patience. If the open residual eventually fills, q needs to clear a lower bar: at 50 basis points, about 0.96, 0.90, 0.68, and 0.33 in Q1 through Q4. The file does not say which reading is right.

Those thresholds treat the alternative as a completed immediate execution. A marketable IOC at IEX itself fills only 6 to 12 percent of covered shares in these groups. Against that attempt, the required passive probability is the certain-execution threshold scaled by the marketable fill rate, and the optimistic q falls below 0.10. That comparison is IEX-specific. It is not the cost of demanding liquidity at a venue that fills marketable orders.

## NYSE comparison

The restated NYSE detailed files for August and September 2026 are the same 55-field layout. NYSE's own page says the August file was corrected after NBBO quotes wider than $1 plus 5 percent of the midpoint had been left out. The comparison uses the files posted on 27 November 2026. Round lots, both months pooled:

| Venue | Order | Executed | Cancelled | Still open | Effective spread | 1-minute realized spread |
|---|---|---:|---:|---:|---:|---:|
| IEX | Marketable IOC | 0.079 | 0.921 | 0.000 | 15.1 bps | −1.6 bps |
| NYSE | Marketable IOC | 0.054 | 0.946 | 0.000 | 11.9 bps | −5.9 bps |
| IEX | Executable NMLO | 0.003 | 0.039 | 0.958 | — | 5.8 bps |
| NYSE | Executable NMLO | 0.027 | 0.972 | 0.001 | — | 5.2 bps |

The same NYSE files, with September sorted on the August quoted-spread quintile, are in `docs/nyse_quintiles.md`. Conditional NMLO fills are 1.7, 4.1, 5.1, 3.9, and 4.7 percent from the most liquid group to the least liquid. The still-open share is only a few tenths of a percent, so the optimistic and pessimistic readings nearly agree. Wherever the stated missing-trade cost is above the group's effective spread, the required executability is above 1. Passive execution loses even if every submitted share becomes executable. The chart is `results/figures/nyse_breakeven_by_quintile.png`.

By notional size, the IEX non-marketable residual stays between 92 and 99 percent in every bucket. The NYSE residual stays under 0.2 percent except above $200,000, where it is 0.2 percent. Marketable IOC execution peaks at 23 percent in IEX's $250 bucket and then falls to 3 percent above $200,000. On NYSE it stays near 13 to 15 percent through the $10,000 bucket and falls to 0.9 percent above $200,000. The size table is `results/tables/iex_nyse_by_order_size.csv`.

Cboe EDGA is not a third venue in this sample. Its page says the August, September, and October 2026 reports were removed because of an accuracy problem, and the August and September file URLs returned access denied on 27 November 2026. The record is `docs/edga_audit.md`.

Low execution of marketable IOC orders is not an IEX-only fact. The open-share problem is. On NYSE, executable non-marketable shares are almost all cancelled within the month, so the conditional fill rate is observed and equals 2.7 percent. With the NYSE spreads, that rate is below the break-even probability whenever the stated cost of missing the trade exceeds about 12 basis points. Under those costs, q* is above 1: passive execution loses even if every submitted share becomes executable. IEX cannot support that statement, because 96 percent of its covered NMLO shares have no terminal state.
