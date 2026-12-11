# Odd-lot pilot: do lot categories reorder IEX / NYSE / Arca?

**Independent research pilot** for Bocconi course 21048 (Professor Barbara Rindi).  
**Does not modify** the frozen realized-spread / matched-disposition essay under `paper/` or `submission/`.

## Question

Does including odd-lot executions change the relative execution-quality rankings of IEX, NYSE, and NYSE Arca under the revised SEC Rule 605?

## Why this is worth a short pilot

The amended Rule 605 reports separate `LotSizeFlag` cells (`ODD` vs `ROUND`) and eight notional `OrderSize` buckets. Odd-lot marketable flow is a large and growing share of U.S. equity activity; if venues look systematically better or worse on odd lots than on round lots, a round-lot-only ranking would mis-state relative execution quality. The pilot asks whether that reordering is real, common, and economically meaningful—or mostly a descriptive order-size composition story.

## Sample and scope

| Item | Choice |
|---|---|
| Months | August and September 2026 revised detailed reports only |
| Venues | IEX (`IEXG`), NYSE (`XNYS`), NYSE Arca (`ARCX`) |
| Order type | Marketable IOC `LYNYN` (immediate-or-cancel; disposition residual ≈ 0) |
| Lot flags | `ODD` and `ROUND` (`FRACT` absent in these files) |
| Notional buckets | Exhibit A codes `0, 250, 1000, 5000, 10000, 20000, 50000, 200000` |
| Excluded | July legacy layout; misposted October legacy March file |

Raw inputs are read from existing `data/raw/rule605/{iex,nyse,nyse_group}/`. No writes outside `experiments/odd_lot/`.

## Field verification (against Exhibit A / Rule 600)

| Object | Fields used | Notes |
|---|---|---|
| Lot category | `LotSizeFlag` | `ODD` = fewer than one round lot; `ROUND` = one or more round lots |
| Notional size | `OrderSize` | Lower bound of covered-order notional bucket |
| Effective spread % | `AvgEffctvSprdPct` | Share-weighted; populated for marketable categories |
| Effective / quoted | `AvgEFQPct` | Unitless ratio; near-universal fill for executed `LYNYN` |
| Quoted width / mid | `ExctdOrderAvgQuotSprd`, `ExctdOrderMidPtAvg` | Receipt NBBO for marketable orders |
| Price improvement | `ExctdPIOrdersQty`, `ExctdPIOrdWghtdAvgAmtPerShare` | PI quantity and \$/share among improved shares |
| Realized spread % | `AvgRealSprdPct1min` | Post-trade midpoint movement; **not** labeled adverse selection |
| Best-available / relative-best fields | `ExctdPIOrderRltvBestPr*`, `ExctdOrderAtBestPrQty`, `ExctdOrderOutBestPr*` | **Empty in this sample** — not used |

## Empirical design

1. **Pooled descriptive table** by venue × lot flag × month: share-weighted effective spread (bps), EFQ, PI share of executed shares, PI amount as % of mid (where PI amount is present), one-minute realized spread (bps), executed volume, and fill rate.
2. **Common-support gate.** Flag notional buckets with thin odd-lot executed volume (especially `$50k+`). Do not force odd–round matches in unsupported buckets.
3. **Matched ranking sample.** Keep stock–month–`OrderSize` cells where the same key has genuine executed volume for a given lot flag on at least two venues. Compute venue ranks **separately** for odd-lot and round-lot matched cells on effective spread (and, as secondary, EFQ / realized).
4. **Reversal test.** Count how often the pairwise venue order on effective spread flips between the odd-lot ranking and the round-lot ranking, on the intersection of keys that support both lot flags. Report mean absolute bps gaps alongside flip rates.
5. **Descriptive controls.** Stratify matched gaps by midpoint price, quoted-spread tercile, and `OrderSize`. Report August and September separately; require a minimum executed-share floor per cell and per aggregate.
6. **Figures (≤2).** (i) Venue effective-spread bars by lot flag; (ii) matched odd-minus-round venue gap distribution or ranking heatmap—whichever the data support without overclaiming.

## What this will not claim

- Causal venue superiority from selected executions.
- That odd-lot rankings “fix” round-lot rankings without common support.
- That realized spread is adverse selection, or that Rule 605 spreads are parent-order implementation shortfall.
- Use of unpopulated best-available-displayed-price fields.

## Deliverables

| Path | Role |
|---|---|
| `pilot.py` | Reproducible analysis |
| `results/` | Two main CSV tables (+ small diagnostics if needed) |
| `figures/` | At most two PNGs |
| `findings.md` | Economic intuition, results, selection problems, verdict |

## Verdict criteria (skeptical)

The question is **stronger than the existing essay** only if: (a) rankings reverse on a well-supported matched sample; (b) the flip is economically large in bps; and (c) the result is not reducible to “odd lots live in different size/price cells.” Otherwise it remains a **descriptive order-size / lot-composition comparison**, useful as a footnote, not as a replacement research question.
