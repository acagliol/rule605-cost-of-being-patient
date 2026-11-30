# Preliminary data dictionary

Sources checked on 27 November 2026:

- Rule 605 NMS Plan Exhibit A, SEC Release No. 34-103939, appendix.
- Current eCFR text of 17 CFR 242.600, retrieved the same day. Paragraph numbers below follow that rendering and should be rechecked against the official CFR before they are cited in the essay.
- IEX detailed files `IEXG202608.txt` and `IEXG202609.txt`. The header row matches the 55 Exhibit A field names in order.

Units: counts and share quantities allow up to six decimal places. Percentage fields are decimals (`0.0345` means 3.45 percent). Dollar spreads may be negative. Empty fields mean the statistic is undefined or not required for that order type. Times are in milliseconds, with up to six decimal places.

## Keys

| Field | Meaning in the IEX file |
|---|---|
| `DsgntParticipant` | `V` for IEX |
| `RprtEntityCd` | `IEXG` |
| `RptDate` | `YYYYMM` |
| `Symbol` | NMS symbol. A few dozen rows are blank and should be dropped. |
| `LotSizeFlag` | `ODD` or `ROUND`. `FRACT` does not appear in August or September. |
| `OrderSize` | Lower bound of the notional bucket: `0, 250, 1000, 5000, 10000, 20000, 50000, 200000` |
| `OrderType` | Five-character code. See the audit for the seven codes IEX reports. |

One row is one symbol, lot flag, notional bucket, and order type in one month. The maximum grid is 10 order types times 24 size cells, so 240 rows per symbol. IEX uses 7 types and 16 size cells (2 lot flags times 8 notional buckets).

## Population and disposition

| Field | Definition used here |
|---|---|
| `CvrdOrderCnt` | Covered orders in the cell. For a non-marketable limit order, the order enters this count when it becomes executable, not when it is submitted. |
| `CvrdOrderSize` | Cumulative notional value of covered orders. |
| `CvrdOrderQty` | Cumulative covered shares. |
| `CvrdOrderCnclQty` | Covered shares cancelled before execution. Cancellations before the order becomes executable are outside the report. |
| `CvrdOrderExctdQty` | Shares executed at IEX, excluding riskless-principal executions. |
| `CvrdOrderExctdAwayQty` | Shares executed at another venue. |
| `FilledOrderCnt` | Covered orders with a complete or partial fill. Required for midpoint-or-better and executable non-marketable categories. Empty for market and marketable categories. |
| `RegExctdOrderQty` | Shares printed regular-way, while the order was in force, at prices that could have filled it, capped at the order size and then summed. Same category scope as `FilledOrderCnt`. |
| `RegExctdOrderOnXchngQty` | The exchange-only part of that benchmark. |
| `FilledOrderWghtdAvgTime` | Share-weighted milliseconds from the time the order becomes executable to execution. |

For a non-marketable buy order, excluding stop orders, executable means the limit price is at or above the national best bid during regular hours, after the primary listing market has opened the security with a firm uncrossed quote. For a non-marketable sell order, the limit price is at or below the national best offer. Executable is a quote-touch condition. It is not the same event as the order becoming marketable.

## Speed buckets

`CvrdOrderQtyto100microsec` through `CvrdOrderQtyOthr` partition executed shares by time since receipt for marketable orders, and by time since the order became executable for non-marketable and stop orders. The clock does not include waiting time before the order became executable.

## Spreads

Rule 600 defines these as share-weighted averages over executions.

| Field | Clock and scope |
|---|---|
| `AvgRealSprd50millisec`, `AvgRealSprd1sec`, `AvgRealSprd15sec`, `AvgRealSprd1min`, `AvgRealSprd5min` | Dollar realized spread at the five horizons. For a buy, twice execution price minus the later NBBO midpoint. For a sell, twice the later midpoint minus the execution price. |
| `AvgRealSprdPct*` | The same statistics as a fraction of the reference price. |
| `ExctdOrderMidPtAvg` | Share-weighted NBBO midpoint. For non-marketable, midpoint-or-better, and stop orders, the midpoint is taken when the order becomes executable rather than at receipt. |
| `ExctdOrderAvgQuotSprd` | Share-weighted NBBO width. At receipt for marketable orders. When the order first becomes executable for midpoint-or-better orders. Empty for ordinary executable non-marketable orders. |
| `AvgEffctvSprd`, `AvgEffctvSprdPct` | Share-weighted effective spread. Same category scope as quoted spread. Empty for `LNNNN` and `LNNYN`. |
| `AvgEFQPct` | Average effective spread divided by average quoted spread. |

The course quoted spread in Set 5 is duration-weighted over intraday observations. The Rule 605 quoted spread is share-weighted at receipt or at first executability, and only over executions in the categories above. The two objects should be labeled separately. Percentage spreads are the ones that can be compared across stocks.

The course effective spread is share-weighted `2 D (P - M)`. The course realized spread uses the same expression with the midpoint five minutes later. Rule 605's sign convention matches that definition. The identity "effective spread minus realized spread" is available only for categories that report both, and the two midpoints are not taken at the same decision time when execution is delayed. It will not be described as a pure adverse-selection measure.

## Measures the model can and cannot take from this file

| Object | Status in the IEX detailed file |
|---|---|
| Conditional executed-share fraction for IOC categories | Observed. Residual shares are about zero, so executed / covered is the rate. |
| Conditional executed-share fraction for resting orders | Partly observed. Most covered shares are neither executed nor cancelled in the month. |
| Order-level any-fill rate for passive categories | Observed as `FilledOrderCnt / CvrdOrderCnt`. A partial fill counts as filled. |
| Unconditional execution probability, including orders that never become executable | Unobserved. Those orders are outside the file. |
| Waiting time before an order becomes executable | Unobserved. |
| Queue position | Unobserved. |
| Investor implementation shortfall from the decision time | Unobserved. A reported spread is not that shortfall. |
| Non-execution opportunity cost | Unobserved. Scenarios can be stated; the file does not identify the cost. |
| Post-execution midpoint movement at five horizons | Observed, conditional on execution, as the realized-spread profile. |
| Liquidity ranking | Can be built from percentage quoted or effective spreads of marketable orders in the same file. That ranking is share-weighted, execution-conditioned, and venue-specific. |
