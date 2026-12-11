# Midpoint IOC vs marketable IOC: research plan

**Pilot only.** All work stays under `experiments/midpoint/`. This does not alter the existing essay, submission package, main `src/` scripts, or committed results.

## Research question

What is the observable trade-off between midpoint-or-better IOC execution and immediate marketable IOC execution, and how does it vary with liquidity?

## Regulatory definitions (verified)

Sources: 17 CFR 242.600; Rule 605 NMS Plan Exhibit A (Release 34-103939); Staff FAQs (1 April 2026); project `docs/data_dictionary.md` and `docs/data_audit.md`.

| Code | Category | Definition |
|---|---|---|
| `LNYYN` | Midpoint-or-better limit, IOC | Non-marketable buy (sell) with limit at or above (below) the NBBO midpoint at categorization time, with immediate-or-cancel. Rule 600(b) midpoint-or-better + IOC. |
| `LYNYN` | Marketable limit, IOC | Buy (sell) with limit at or above the NBO (at or below the NBB) at categorization time, with immediate-or-cancel. |

Both are immediate-or-cancel. Covered shares that do not execute cancel. The within-month residual is essentially zero, so **executed shares / covered shares is a completed conditional execution rate for the covered population**, not an unconditional submission-to-completion probability. Orders that never enter the covered population remain unobserved.

### Applicable fields

| Object | Fields | Notes |
|---|---|---|
| Disposition | `CvrdOrderQty`, `CvrdOrderExctdQty`, `CvrdOrderExctdAwayQty`, `CvrdOrderCnclQty` | Residual ≈ 0 for both IOC types. |
| Any-fill (midpoint only) | `FilledOrderCnt` / `CvrdOrderCnt` | Required for midpoint-or-better; empty by design for marketable. |
| Effective / quoted | `AvgEffctvSprdPct`, `ExctdOrderAvgQuotSprd`, `ExctdOrderMidPtAvg`, `AvgEFQPct` | Required for both categories. Midpoint clock: first executability. Marketable clock: order receipt. |
| Realized spreads | `AvgRealSprdPct{50ms,1s,15s,1min,5min}` | Conditional on execution. Positive = cost to the reported order. |

**Do not** call realized spread adverse selection. **Do not** call Rule 605 spreads implementation shortfall. **Do not** invent lifetime fill probabilities or waiting-cost expected-cost comparisons.

## Sample

- Venues: IEX, NYSE, NYSE Arca
- Months: August and September 2026 revised 55-field detailed reports only
- Lot flag: round lots (main); odd lots as a robustness slice if volume warrants
- Order types: `LNYYN` vs `LYNYN`
- Liquidity: symbol-month quintiles of share-weighted percentage quoted spread on executed marketable orders (`LYNNN`, `LYNYN`, `MXXNN`)
- Matching: stock × month × venue × `OrderSize` cells with covered interest in both types; execution-quality matches further require positive executed shares and non-missing spreads

## Two economic dimensions (kept separate)

1. **Conditional execution quality after a fill** — percentage effective spreads, effective/quoted ratios, five-horizon realized-spread profiles, on the shares that executed.
2. **Observed disposition of covered order interest** — executed / covered (and cancelled / covered). This is the IOC conditional execution rate for covered shares. It is **not** an investor’s original submission-to-completion fill probability.

## What would make this interesting

Confirming that midpoint fills have lower effective spreads than marketable fills is largely mechanical (midpoint pricing). The pilot asks whether that price advantage is accompanied by:

- a substantial covered-share execution-rate gap (execution friction),
- less favorable post-trade realized-spread dynamics on the fills that occur,
- meaningful heterogeneity across liquidity quintiles or notional size,
- cross-venue differences that are not just IEX-specific,
- a price gap that remains nontrivial after quoted-spread normalization and price filters (mid ≥ $1 and mid ≥ $5).

## Empirical tables and figures (targets)

1. Venue-level disposition and conditional spreads (pooled Aug–Sep)
2. Matched-cell Δ effective spread and Δ execution rate
3. Realized-spread profiles by order type (and matched ΔRS)
4. Heterogeneity by liquidity quintile and notional size
5. Price-filter and EFQ / spread-normalized robustness
6. Cross-venue comparison of the same objects

## Decision rule for pivot

**PIVOT** only if the evidence shows a nontrivial, non-mechanical trade-off (execution friction and/or post-trade dynamics and/or liquidity heterogeneity) that could support a stronger Rindi course report beyond “midpoint fills are cheaper.”

**DO NOT PIVOT** if the only robust finding is the mechanical price gap, or if filters/matching wipe out the interesting margins.
