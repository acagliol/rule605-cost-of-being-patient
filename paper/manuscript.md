# Working notes (not the submission)

**Hand in `paper/essay.pdf` only.** These notes may lag the PDF (IEX / NYSE / Arca; FAQ 30 reading; CRSP robustness). Prefer the PDF and `docs/research_log.md`.

Bocconi 21048 — Professor Barbara Rindi — deadline 16 December 2026.

## Abstract

The revised Rule 605 reports record a non-marketable limit order only after it becomes executable, and they omit cancellations before that moment. This draft asks whether the resulting statistics are enough to judge the trade-off between an immediate fill and a passive order. Using IEX and NYSE detailed files for August and September 2026, the cost of a completed marketable immediate-or-cancel execution is about 15 basis points at IEX and 12 at NYSE, and the one-minute realized spread on non-marketable fills is about 6 and 5 basis points. On NYSE, 2.7 percent of covered non-marketable shares execute and almost none remain open. That rate lies below the break-even execution probability once the stated cost of missing the trade exceeds about 12 basis points, so patience loses even if every submitted share becomes executable. On IEX, 96 percent of the same covered shares have no terminal state inside the month, so the conditional fill lies between 0.3 and 96 percent and the decision stays ambiguous. Neither file reports the share of submitted orders that never become executable.

## Introduction

A trader who can take liquidity at once or rest a limit order exchanges a price available now for a chance of a better price. Foucault, Kadan, and Kandel, in the working paper *Limit Order Book as a Market for Liquidity* (31 October 2001), describe a market order as immediate execution at the best price on arrival and a limit order as possible price improvement whose execution is neither immediate nor certain. For a small trade the cost of immediacy is the inside spread. The patient trader bears an opportunity cost of delay, which can be read as non-execution risk: it rises with the expected wait, and the execution probability is strictly below one when that wait exceeds one period. In that model the trader completes the trade, so the cost of staying out enters only under that reading. Riccó, Rindi, and Seppi, in *Optimal Fee Pricing* (23 May 2024), study the same choice when make fees, take fees, and the tick change its cost. Neither paper is evidence on revised Rule 605.

The revised reports separate order types and add realized spreads after a fill, but a non-marketable limit order is recorded only once it is executable, and a cancellation before that moment is omitted. Resting shares may also end the month unresolved, so executed over covered is a within-month disposition for those orders and the conditional execution rate for immediate-or-cancel orders. Realized spread is post-execution price movement. Effective spread is empty, by rule, for ordinary executable non-marketable orders.

This draft asks to what extent the revised SEC Rule 605 disclosures capture the trade-off between transaction costs, post-execution price movement, and non-execution risk when choosing between immediate and passive orders across stocks with different liquidity. The evidence is the IEX detailed file for August and September 2026, read against the restated NYSE files for the same months.

## Regulatory background

The Commission adopted the amendments on 6 March 2024, Exchange Act Release No. 34-99679, 89 FR 26428 (15 April 2024). They were effective on 14 June 2024. Release No. 34-104147 extended compliance from 14 December 2025 to 1 August 2026; the extension was effective on 2 October 2025. Collection of the amended statistics begins on 1 August 2026. Rule 605(a)(6) allows one month after month-end to publish, so the August 2026 report was due by the end of September 2026 and the October 2026 report is due by 30 November 2026. Release No. 34-103939 sets the 55-field detailed file, with a row only for a covered symbol, order type, and size cell. IEX’s summary CSV has no symbol.

Rule 600 defines executable, for a non-marketable buy that is not a stop, as a limit at or above the national best bid during regular hours after the primary open, and for a non-marketable sell as a limit at or below the national best offer. The timestamp is in milliseconds or finer. Staff FAQ 27, dated 1 April 2026 and effective with the compliance date, states that a non-marketable limit order is categorized when it becomes executable and that a cancellation before that time is omitted. A partial cancellation before executability changes the size used to categorize what remains. Staff FAQs are staff views, not a Commission rule.

Realized spreads are reported at 50 milliseconds, 1 second, 15 seconds, 1 minute, and 5 minutes after execution, and time-to-execution starts at the executable timestamp. Effective and quoted spreads are required for market, marketable limit, marketable immediate-or-cancel, and midpoint-or-better orders, including the stop-marketable categories. They are empty for executable non-marketable limit orders, and every IEX `LNNNN` and `LNNYN` row matches that split. The covered population has already become executable, and resting orders can still finish the month without a terminal state.

## Data

The sample is the IEX detailed report for August and September 2026, round lots, together with the restated NYSE reports, all read on 27 November 2026. The August zip is 28,378,545 bytes and the September zip is 29,595,176 bytes. August has 396,821 rows and 12,235 symbols; September has 430,282 rows and 13,311 symbols. Both use 55 fields, seven order types, odd and round lots, and all eight notional buckets, with no fractional-lot flag and no stop category. Blank-symbol rows, 32 in August and 24 in September, should be dropped.

July 2026, 3,240,455 bytes, month code `202607`, 142,591 rows and 13,134 symbols, is a legacy 26-field file and a format benchmark only. The October link is labeled October and ends in `IEXG_202610.zip`, but the archive of 3,266,101 bytes contains a March 2026 legacy file, month code `202603`, with 139,812 rows and 12,477 symbols. It is a misposted artifact. Under Rule 605(a)(6) a valid October report is due by 30 November 2026, and this draft excludes the posted zip.

The restated NYSE files use the same 55-field layout. August was corrected after quotes wider than one dollar plus 5 percent of the midpoint had been omitted, and the comparison uses the 27 November 2026 posting. WRDS has no 2026 TAQ and no 2026 CRSP. Current CRSP daily data end on 31 December 2025, legacy CRSP on 31 December 2024, and TAQ on the account is sample days in January 2008, February 2009, and October 2021. Intraday indicators and Rule 605 are absent, and MIDAS ends on 31 December 2025. Quintiles use the file’s marketable-order percentage quoted spreads, and the missed-trade cost is stated. Orders that never become executable are absent from TAQ as well.

Set 5 duration-weights quotes and teaches a five-minute realized spread. These results use Rule 605’s one-minute realized spread, the post-execution midpoint move. Effective spread is empty for ordinary non-marketable orders. Immediate-or-cancel orders leave essentially no residual, so executed over covered is their conditional execution rate. Resting orders leave about 95 percent of August round-lot covered shares unresolved, so the same ratio is a within-month disposition. On August executable non-marketable round lots, regular-way quantity over covered quantity is 0.870, a count of market-wide prints during the executable window, beside an own-execution share of 0.003. The immediate benchmark is the marketable immediate-or-cancel effective spread: the two months contain only 1,366 round-lot market orders. In August, 942 odd-lot market orders execute 0.907 of shares, and odd-lot marketable immediate-or-cancel shares execute at 0.302.

## Execution-decision framework

This section is an accounting identity for the choice, not an equilibrium model. The course’s Set 5 spreads measure a completed trade. The object here is the probability that must be attached to a passive attempt before that attempt has the lower expected cost.

Let \(C_m\) be the cost of a completed immediate execution, \(C_f\) the cost of a completed passive execution, and \(C_n\) the cost of failing to trade. All three are in the same units. The maintained ordering is \(C_f < C_m < C_n\). In the calculations, \(C_m\) is the share-weighted percentage effective spread on executed marketable immediate-or-cancel orders, and \(C_f\) is the share-weighted one-minute percentage realized spread on executed non-marketable orders. \(C_n\) is stated. It is not estimated from the file, and it is not a TAQ waiting-cost distribution.

If a fraction \(p\) of submitted size executes and the rest does not, the expected cost of the passive attempt is

\[
E[C_p] = p\, C_f + (1-p)\, C_n.
\]

A certain immediate execution costs \(C_m\). Setting \(E[C_p] = C_m\) and solving for \(p\) gives

\[
p^{*} = \frac{C_n - C_m}{C_n - C_f}.
\]

The passive attempt has the lower expected cost when \(p > p^{*}\). The denominator is positive under the maintained ordering, and \(p^{*}\) lies between zero and one.

The reports do not contain \(p\). A non-marketable order enters the file only when it becomes executable. Write \(q\) for the unobserved share of submitted size that reaches that state, and \(f\) for the share of that covered size which executes. Then \(p = q f\), with \(0 < q \le 1\). Passive execution beats a certain immediate fill only if

\[
q > q^{*} = \frac{p^{*}}{f}.
\]

If \(q^{*} > 1\), even \(q = 1\) leaves \(p\) short of \(p^{*}\). The disclosures then reject patience under the stated costs, without a number for the orders that never become executable.

Two readings of \(f\) are available for resting orders. The pessimistic reading sets \(f\) equal to executed shares over covered shares, which treats still-open shares as never filled. The optimistic reading adds the still-open shares to the numerator and caps the ratio at one. Immediate-or-cancel rows have essentially no open residual, so the two readings coincide. On IEX resting non-marketable orders they do not: about 96 percent of covered round-lot shares have no terminal state. On NYSE they nearly do.

One further case drops the assumption that the immediate attempt fills with certainty. If that attempt executes a share \(f_m\) and otherwise costs \(C_n\) as well, the passive probability required to match its expected cost is \(f_m\, p^{*}\). That scaling is the right comparison for two IEX order types that both often fail. It is not the cost of demanding liquidity at a venue that fills marketable orders.

The code is `src/execution_model.py`. The numerical example with costs of 8, 2, and 20 basis points gives \(p^{*} = 2/3\). It is an illustration of the algebra. The estimates below replace \(C_m\) and \(C_f\) with the spreads in the files and leave \(C_n\) as a scenario.

## Results

### Disposition of covered shares

Table 1 pools share-weighted IEX round lots for August and September. Any-fill is filled orders over covered orders.

**Table 1. IEX round lots, August–September 2026, share of covered shares**

| Order type | Executed | Cancelled | No terminal state | Any-fill rate |
|---|---:|---:|---:|---:|
| Market | 0.080 | 0.920 | 0.000 | — |
| Marketable limit | 0.097 | 0.063 | 0.840 | — |
| Marketable immediate-or-cancel | 0.079 | 0.921 | 0.000 | — |
| Midpoint | 0.027 | 0.011 | 0.962 | 0.040 |
| Midpoint immediate-or-cancel | 0.004 | 0.996 | 0.000 | 0.030 |
| Executable non-marketable limit | 0.003 | 0.039 | 0.958 | 0.006 |
| Executable non-marketable immediate-or-cancel | 0.0004 | 0.992 | 0.008 | 0.001 |

Marketable immediate-or-cancel orders close inside the month, so 0.079 is their conditional execution rate. Equal-weighted across symbol-months the same share is 0.163. Large orders pull the share-weighted figure down: execution falls from about 0.20 below $1,000 to 0.031 at $200,000 and above. The non-marketable residual stays above 0.92 in every notional bucket. Executable non-marketable limit orders execute 0.003, cancel 0.039, and leave 0.958 open.

### Liquidity pattern

Quintile 1 is the tightest marketable-order percentage quoted spread. Share-weighted effective spreads on executed marketable immediate-or-cancel orders are 3.9, 10.6, 21.0, 40.7, and 91.3 basis points, and 15.1 overall. One-minute realized spreads on executable non-marketable fills are 1.6, 4.4, 10.6, 29.0, and −12.9 basis points, and 5.8 overall. Quintiles 1 through 4 rise with illiquidity. Quintile 5 changes sign. In quintiles 1 through 4 the marketable immediate-or-cancel realized spread is negative: the taker pays a positive effective spread, and the later midpoint has moved through the execution price. The non-marketable realized spread is positive, the usual sign for a liquidity supplier. Both magnitudes are post-execution price movement.

Sorted by the August quintile, September effective spreads are 3.9, 10.7, 22.3, 39.0, and 70.4 basis points, and non-marketable realized spreads are 1.5, 4.8, 8.5, 12.9, and 29.8, positive throughout. Dropping symbol-months with an execution midpoint below one dollar moves contemporaneous quintile 5 from −12.9 to 3.9 basis points; the sign flip sits in sub-dollar names. A five-dollar floor leaves 6.7 million executed quintile 5 shares and the sign turns negative again. The maintained pattern, in quintiles 1 through 4 and in the lagged sort, is wider marketable effective spreads and larger positive non-marketable realized spreads in less liquid stocks.

### Break-even region

Let \(C_m\) be the marketable immediate-or-cancel effective spread, \(C_f\) the one-minute non-marketable realized spread, and \(C_n\) a stated cost of missing the trade. A completed take costs \(C_m\); a passive order costs \(C_f\) if it fills and \(C_n\) if it does not. Under the ordering above, \(p^{*}\) equates the expected costs, and the passive order is cheaper when execution is more probable than \(p^{*}\).

At the pooled anchors, \(C_m = 15.1\) and \(C_f = 5.8\) basis points. With \(C_n = 20\), \(p^{*}\) from the share-weighted averages is 0.342; dividing the one-decimal spreads would move the third digit. Because 0.921 of marketable immediate-or-cancel shares are cancelled, \(C_m\) prices the completed executions.

For resting non-marketable shares the pessimistic conditional fill is the within-month executed share, 0.0034, and the optimistic fill, if every open share later executes, is 0.961. The share \(q\) of submitted size that becomes executable is unobserved and cannot exceed one. Under the pessimistic fill, the \(q\) required to reach 0.342 is far above one: passive execution loses even if every submitted share becomes executable. Under the optimistic fill, \(0.342 / 0.961 = 0.36\), so passive execution wins only if at least 36 percent of submitted size becomes executable and the open residual later fills. The file contains both readings.

September round lots sorted by the August quintile use each group’s own spreads. Certain immediate execution and a 20 basis-point cost require a passive probability of 0.87 in quintile 1 and 0.61 in quintile 2. In quintiles 3 through 5 the effective spread already exceeds 20 basis points, so \(C_m < C_n\) does not hold. At 50 basis points the required probabilities are 0.95, 0.87, 0.67, and 0.30 in quintiles 1 through 4. Quintile 5, at 70.4 basis points, enters only at 100 basis points, with required probability 0.42. The threshold falls as the measured cost of immediacy rises.

Within-month non-marketable execution shares are 0.004, 0.004, 0.003, 0.002, and 0.003, each below 0.5 percent. If open shares never fill, required executability exceeds one in every quintile at each stated cost above, and that reading rejects patience. If they eventually fill, the 50 basis-point bar is about 0.96, 0.90, 0.68, and 0.33 in quintiles 1 through 4.

Those thresholds assume a completed immediate execution. IEX marketable immediate-or-cancel orders fill only 0.062, 0.087, 0.116, 0.104, and 0.081 of covered shares in the five groups, about 6 to 12 percent. Scaled by that fill rate, optimistic executability falls below 0.10. The scaling describes an attempt at IEX. A take that does execute is judged at the certain-execution threshold.

### NYSE contrast

Table 2 pools both months. Marketable immediate-or-cancel execution is sparse on both venues; the unresolved passive residual is IEX’s.

**Table 2. Round lots, August–September 2026**

| Venue | Order | Executed | Cancelled | Still open | Effective spread | One-minute realized spread |
|---|---|---:|---:|---:|---:|---:|
| IEX | Marketable immediate-or-cancel | 0.079 | 0.921 | 0.000 | 15.1 bps | −1.6 bps |
| NYSE | Marketable immediate-or-cancel | 0.054 | 0.946 | 0.000 | 11.9 bps | −5.9 bps |
| IEX | Executable non-marketable | 0.003 | 0.039 | 0.958 | — | 5.8 bps |
| NYSE | Executable non-marketable | 0.027 | 0.972 | 0.001 | — | 5.2 bps |

NYSE cancels 0.972 of executable non-marketable shares and leaves 0.001 open, so the conditional fill is the observed 0.027. With the NYSE spreads that rate is below the break-even once the stated cost of a missed trade exceeds about 12 basis points, and required executability is then above one: passive execution loses even if every submitted share becomes executable. The same conclusion holds inside August liquidity groups. September conditional fills are 0.017, 0.041, 0.051, 0.039, and 0.047, and the still-open share is only a few tenths of a percent, so the optimistic and pessimistic readings nearly agree. By notional size the IEX residual stays between 0.92 and 0.99 in every bucket, while the NYSE residual stays under 0.002. IEX’s residual of 0.958 leaves the conditional fill between 0.003 and 0.961, so that claim is out of reach on IEX. Effective spread is empty for the non-marketable rows on both venues.

## Limitations

Order type is endogenous. Each cell contains orders traders chose to send, so the spreads describe that flow. The effect of assigning the same interest to another order type, stock, or venue lies outside the report.

The files are monthly aggregates, one row per symbol, lot flag, notional bucket, and order type. They carry no submission clock, no quote path, and no link from a cancelled marketable attempt to a later resting order. Size composition already shifts the marketable immediate-or-cancel execution share from 0.163 equal-weighted to 0.079 share-weighted.

The executability share \(q\) is unobserved, because categorization waits until the order is executable and earlier cancellations are omitted. The August regular-way ratio of 0.870 counts prints in that window and leaves \(q\) unidentified.

IEX’s open residual leaves the conditional fill itself as an interval, from 0.0034 if open shares never fill to 0.961 if they all eventually execute. The disclosures identify that region.

The NYSE August file is a restatement. Quotes wider than one dollar plus 5 percent of the midpoint had been left out and were later restored. These figures use the files posted on 27 November 2026.

The revised window is August and September 2026. July is a legacy layout, and the October IEX zip is a misposted March 2026 file, so persistence of IEX’s 0.958 residual or of NYSE’s within-month cancellation is outside this sample. Cboe EDGA has removed its August, September, and October 2026 reports because of an accuracy problem, and the August and September URLs returned access denied on 27 November 2026, so a third venue is not in this draft.

\(C_n\) is stated. The scenarios of 20, 50, and 100 basis points stand in for waiting-cost distributions, which would require 2026 TAQ. Lagged CRSP ends on 31 December 2025. A higher stated cost changes \(p^{*}\) and, where the marketable spread is already wide, decides whether an interior break-even exists. Under the pessimistic reading, IEX’s within-month fill still leaves required executability above one. The optimistic reading asks for high executability where spreads are tight and for less where taking liquidity is expensive.

## What the disclosures identify

The reports are built to describe execution after an order is in the covered population. They do that. Effective spreads on marketable immediate-or-cancel fills, and realized spreads at five horizons on the fills that occur, are observed and line up with liquidity in the way Set 5 would lead one to expect: less liquid names have wider costs of immediacy and, once the sub-dollar names are set aside, larger post-execution moves against the passive fill.

They are not built to describe the order from the moment it is submitted. Two gaps follow from the rule rather than from a damaged file. The first is \(q\), the share of submitted size that becomes executable. The second, on IEX, is the terminal state of covered resting size. A disclosure of orders that never become executable, or of the time from submission until the executable timestamp, would speak to the first gap. A disclosure that separated still-open covered shares from cancelled ones at month-end would close the second. Both would have a cost. The first reaches into orders a venue may never have been in a position to fill. The second is a reporting choice IEX and NYSE already implement differently, which is why the same rule produces an ambiguous decision on one venue and a rejection on the other. The case for either addition is that the current statistics answer a conditional question. It is not that the missing fields would be free, or that they would recover a trader’s original intent.

## Conclusion

The revised disclosures capture the cost of a completed immediate execution and the post-execution price path of a completed passive execution. They capture non-execution risk only in part, and the part depends on the venue.

On NYSE the conditional fill of an executable non-marketable order is observed, because covered shares are executed or cancelled inside the month. At 2.7 percent overall, and between 1.7 and 5.1 percent across August liquidity groups, that fill is below the break-even probability whenever the stated cost of missing the trade is above about 12 basis points, and above each group’s own effective spread. Under those costs the disclosures are enough to reject patience even if every submitted share becomes executable. The orders that never become executable remain unseen, and they would make the passive probability smaller still.

On IEX the same rejection is available only under the reading that still-open shares never fill. If those shares eventually fill, passive execution can have the lower expected cost, and the required executability falls as the stock becomes less liquid, because the cost of immediacy rises faster than the realized spread on the passive fill. The file contains both readings. It does not choose between them.

The answer to the question is therefore venue-specific. Where the month assigns every covered share a terminal state, the new reports are sufficient to reject passive execution for the stated costs used here. Where most covered resting size is unresolved, they identify a region and leave the economic choice open. In both cases they are silent on the share of submitted orders that never become executable. The derivations are in `paper/appendix_derivations.md`.
