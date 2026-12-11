# Research plan — Speed and price quality under revised Rule 605

**Pilot only.** All outputs stay under `experiments/speed_quality/`. The main essay, `submission/`, existing `src/`, and existing `results/` are not modified.

## Question

Are market centers with faster reported execution associated with better execution prices under the revised SEC Rule 605?

## Feasibility constraint (binding)

The detailed monthly file reports, in the same cell `(Symbol, LotSizeFlag, OrderSize, OrderType, month, venue)`:

- time-to-execution **quantity** buckets and related average-time fields, and
- cell-level share-weighted **effective**, effective-over-quoted, and **realized** spreads.

It does **not** report spreads conditional on the time-to-execution bucket. Speed and price are therefore co-reported only as **separate cell-level aggregates**. This pilot does **not** estimate the relationship between speed and price for individual executions. The estimand is restricted to **cell-level associations**.

## Sample

| Item | Choice |
|---|---|
| Months | August and September 2026 revised 55-field detailed reports |
| Venues | IEX (`IEXG`), NYSE (`XNYS`), NYSE Arca (`ARCX`) |
| Lot flag | Round lots |
| Order types | Primary: marketable IOC `LYNYN`. Robustness: marketable limit excl. IOC `LYNNN` |
| Match keys | `Symbol`, `RptDate`, `OrderType`, `OrderSize` with executions and non-missing effective spread on every venue in the comparison |

Marketable categories share the regulatory clock that starts at **order receipt**. Executable non-marketable clocks start at first executability and are not mixed into the main speed comparison.

October IEX remains excluded (legacy March file). Odd lots and midpoint / NMLO categories are out of the main sample.

## Measures

**Speed (cell-level)**

- Primary: share of executed shares in `<100 μs` (`CvrdOrderQtyto100microsec / executed`).
- Secondary: share in `<1 ms` (sum of first two buckets / executed).
- Diagnostic: approximate share-weighted average milliseconds using bucket midpoints (not an Exhibit A field; labeled as constructed).

`FilledOrderWghtdAvgTime` is empty for marketable categories by design. The summary CSV’s `WghtdAvgExctnTime` has no symbol and cannot support matched stock–month cells.

**Price quality (cell-level)**

- Percentage effective spread (`AvgEffctvSprdPct`), reported in basis points.
- Effective-over-quoted (`AvgEFQPct`).
- One-minute percentage realized spread (`AvgRealSprdPct1min`). Realized spread is post-execution midpoint movement; it is **not** labeled adverse selection.

**Liquidity**

Symbol–month liquidity quintiles from share-weighted percentage quoted spreads on executed marketable orders in the pooled three-venue file (contemporaneous; labeled as such).

## Empirical steps

1. Load venue files; build executed-share and speed metrics.
2. Form three-venue matched cells on stock, month, order type, and notional size.
3. Report share-weighted speed and quality by venue (full vs matched; by month).
4. Test cell-level associations: within matched triples, relate venue speed to venue spreads; report pairwise matched deltas; optional descriptive OLS of Δspread on Δspeed with symbol-clustered SE.
5. Slice by liquidity quintile and notional size; report months separately.
6. Robustness: drop thin cells, drop midpoints below $1, recompute equal-weight and leave-one-venue checks.

## What this will not claim

- Causality from speed to price.
- An individual-execution speed–price schedule.
- That faster venues are “better” once other design features differ (IEX speed bump, routing, maker-taker, etc.).
- Comparability of marketable receipt clocks with NMLO executability clocks without redefinition.

## Deliverables

| File | Role |
|---|---|
| `field_feasibility.md` | Phase 1 audit |
| `pilot.py` | Reproducible Phase 2 |
| `results/` | Two main tables (+ robustness CSVs as needed) |
| `figures/` | Two main figures |
| `findings.md` | Results, limitations, comparison to the existing essay |
