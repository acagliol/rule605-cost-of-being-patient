# IEX Rule 605 data audit

Audit date: 27 November 2026. Files were downloaded from IEX's public page, `https://www.iex.io/resources/regulation/605`. The detailed-file URLs are on Google Cloud Storage at `https://storage.googleapis.com/iex/regulation/605/reports/IEXG_YYYYMM.zip`.

## What is usable

| Posted label | Zip bytes | Contents | Schema | Use |
|---|---:|---|---|---|
| July 2026 | 3,240,455 | `V_202607.dat` | Legacy 26 fields, no header, month code `202607` | Format benchmark only |
| August 2026 | 28,378,545 | `IEXG202608.txt`, plus an 18-column summary CSV and a PDF | Revised 55 fields, with header | Primary sample |
| September 2026 | 29,595,176 | Outer zip contains `IEXG202609.zip`, which contains `IEXG202609.txt`, plus a summary CSV and a PDF | Revised 55 fields, with header | Primary sample |
| October 2026 | 3,266,101 | `home/prod-kdb-ro/apps/605_MONTHLY/V_202603.dat` | Legacy 26 fields, month code `202603` | Do not use |

The October link is labeled October 2026 on the IEX page and the URL ends in `IEXG_202610.zip`. The file inside is a March 2026 report in the pre-amendment layout, including an internal production path. It is a misposted artifact. October 2026 reports are due by 30 November 2026 under Rule 605(a)(6), so a valid revised October file may appear later. Re-download it before treating October as part of the sample.

August and September have no duplicate rows on `(Symbol, LotSizeFlag, OrderSize, OrderType)`. Every data row has 55 fields. August has 32 rows with a blank symbol and September has 24. Those rows should be dropped.

## Revised-file dimensions

| Month | Data rows | Symbols | Order types present | Lot flags | Notional buckets |
|---|---:|---:|---|---|---|
| 2026-08 | 396,821 | 12,235 | 7 | `ODD`, `ROUND` | all 8 |
| 2026-09 | 430,282 | 13,311 | 7 | `ODD`, `ROUND` | all 8 |

There is no `FRACT` lot flag in either month. The three stop-order categories in the Rule 605 plan are absent. The reporter is designated participant `V` and reporting entity `IEXG`.

Order-type codes in the file, matched to the categories in Rule 600 and to which statistics are actually filled:

| Code | Category | Effective and quoted spread | Fill count and regular-way benchmark |
|---|---|---|---|
| `MXXNN` | Market | Filled when the row has executions | Empty by design |
| `LYNNN` | Marketable limit, excluding IOC | Filled when the row has executions | Empty by design |
| `LYNYN` | Marketable immediate-or-cancel | Filled when the row has executions | Empty by design |
| `LNYNN` | Midpoint-or-better limit, excluding IOC | Filled when the row has executions | Filled |
| `LNYYN` | Midpoint-or-better immediate-or-cancel | Filled when the row has executions | Filled |
| `LNNNN` | Executable non-marketable limit | Empty for every row | Filled |
| `LNNYN` | Executable non-marketable immediate-or-cancel | Empty for every row | Filled |

Realized spreads at 50 milliseconds, 1 second, 15 seconds, 1 minute, and 5 minutes are present for every order type, and they are empty exactly on rows with no executions. That empty-cell pattern matches the plan: spreads are execution statistics, and effective and quoted spreads are not required for ordinary executable non-marketable limit orders.

Notional size codes in the file are `0, 250, 1000, 5000, 10000, 20000, 50000, 200000`, matching the eight buckets in Exhibit A (from below $250 through $200,000 and above).

## Share accounting

For each row, covered shares, executed shares at IEX, executed shares away, and cancelled shares were compared. The median gap is zero. A large share of resting-order size is nevertheless in neither the executed nor the cancelled field.

August 2026, round lots, share-weighted. "Terminal" means executed plus cancelled. "Residual" means covered minus terminal. The any-fill rate is `FilledOrderCnt / CvrdOrderCnt` and exists only for the four passive categories.

| Order type | Orders | Any-fill rate | Executed / covered | Executed / terminal | Residual / covered |
|---|---:|---:|---:|---:|---:|
| Market `MXXNN` | 413 | — | 0.071 | 0.071 | 0.000 |
| Marketable limit `LYNNN` | 5,967,589 | — | 0.066 | 0.613 | 0.893 |
| Marketable IOC `LYNYN` | 107,786,504 | — | 0.081 | 0.081 | 0.000 |
| Midpoint `LNYNN` | 33,690,255 | 0.042 | 0.028 | 0.725 | 0.962 |
| Midpoint IOC `LNYYN` | 476,791,580 | 0.032 | 0.004 | 0.004 | 0.000 |
| Executable NMLO `LNNNN` | 897,225,054 | 0.006 | 0.003 | 0.070 | 0.952 |
| Executable NMLO IOC `LNNYN` | 500,980,252 | 0.001 | 0.0004 | 0.0004 | 0.009 |

September round-lot ratios are close to these August ratios. Odd-lot market orders are different: 942 odd-lot market orders in August, with 0.907 of shares executed. Odd-lot marketable IOC shares execute at 0.302. The round-lot market-order cell is too small to be an immediate-execution benchmark.

Two definitions follow from the accounting identity.

- Immediate-or-cancel categories have essentially no residual. Executed shares over covered shares is the conditional execution rate for that reporting population.
- Resting categories leave about 95 percent of covered shares neither executed nor cancelled inside the month. Executed over covered is then a within-month disposition share, not the probability that a covered order eventually executes.

`RegExctdOrderQty / CvrdOrderQty` for August round-lot executable non-marketable orders is 0.870, against an own-execution share of 0.003. That field counts regular-way prints, capped at order size, at prices that could have filled the order while it was in force. It is a market-wide opportunity measure during the executable window. It is not IEX's execution rate, and it is not the probability that the original order became executable.

## Legacy files

July 2026 and the misposted October zip use the pre-amendment layout: 26 pipe-delimited fields, no header, order types `11` through `15`, and share-size codes `21` through `24`. July has 142,591 rows and 13,134 symbols. The misposted March file has 139,812 rows and 12,477 symbols. These files use a different order-type taxonomy. Execution rates from July cannot be pooled with August.

## Summary reports

The summary CSV has 18 columns and 36 or 37 rows. It is aggregated by S&P 500 membership, order size, and a collapsed order-type code. It has no symbol. It cannot answer the liquidity-heterogeneity question. The detailed text file is the analysis dataset.

## Implications for the design

The approved comparison can be built from August and September. Marketable and executable non-marketable categories exist in the same security-month file. Realized spreads exist for the passive categories at all five horizons. Effective spreads exist for marketable orders and for midpoint-or-better orders, and they are structurally absent for ordinary non-marketable limit orders.

The execution probability in the decision model has to be defined from these fields rather than read off as executed shares over covered shares. The missing pre-executability population remains unobserved, and the within-month open residual means that even the conditional execution rate of a resting order is only partly observed.
