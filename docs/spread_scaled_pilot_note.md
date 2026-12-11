# Spread-scaled post-trade gap pilot

Date: 5 December 2026  
Script: `src/rs_spread_scaled_pilot.py`  
Outputs: `results/spread_scaled_pilot/`

## Question

Does the matched passive-minus-marketable change in realized spread,
\(\Delta\Delta RS=\Delta RS_{\mathrm{NMLO}}-\Delta RS_{\mathrm{IOC}}\),
still rise with illiquidity after dividing by a common quoted-spread
benchmark?

## Construction

- Matched cells: venue, month, symbol, order size; both order types have
  executions and RS at 50 ms and 5 min.
- Common denominator: share-weighted
  `ExctdOrderAvgQuotSprd / ExctdOrderMidPtAvg` from the **marketable IOC**
  side of the match (ordinary NMLO cells do not report that quoted field).
- Cell-level \(G=\Delta\Delta RS / \text{quoted spread in bps}\).
- Aggregation: executed-share pair weights; stock-clustered bootstrap CIs.
- Preferred estimator: weighted average of cell-level \(G\) (not the ratio of
  weighted averages). Tiny denominators with quoted spread \(\le 0.5\) bps
  are dropped.

## Main IEX result (mid \(\ge \$1\), Aug–Sep)

| Q | Raw \(\Delta\Delta RS\) (bps) | Quoted bps | \(G\) | 95\% CI |
|---|---:|---:|---:|---|
| 1 | 1.8 | 3.8 | 0.42 | [0.24, 0.62] |
| 2 | 8.7 | 10.4 | 0.83 | [0.53, 1.07] |
| 3 | 18.2 | 20.7 | 0.80 | [0.23, 1.26] |
| 4 | 33.1 | 40.2 | 0.77 | [0.46, 1.00] |
| 5 | 26.7 | 79.4 | 0.33 | [−0.19, 0.85] |

## Answers

- **A.** The steep Q1–Q4 *basis-point* gradient does **not** survive as a
  steep gradient in \(G\). Q2–Q4 are roughly flat near 0.8; Q1 is lower.
- **B.** August and September separately keep positive \(G\) in Q1–Q4;
  August Q5 includes zero.
- **C.** Under mid \(\ge \$5\), \(G\) remains positive but flatter still
  (Q3–Q5 near 0.4).
- **D.** NYSE \(G\) is positive and smaller, without a rising Q1–Q4 slope.
- **E.** Yes for interpretation: absolute bps gaps largely scale with quoted
  spreads. Relative to the spread, the passive–marketable contrast is more
  stable than the raw liquidity ranking suggested.

## Recommendation

**Include as a limitation / interpretive note**, not as a new main finding.
One short paragraph in the robustness discussion is enough.
