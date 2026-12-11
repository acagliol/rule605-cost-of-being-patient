# Findings: odd-lot vs round-lot venue rankings

**Pilot only.** Does not replace or rewrite the frozen matched-disposition / realized-spread essay.

## Economic intuition

Revised Rule 605 splits every order-type cell by `LotSizeFlag` (`ODD` vs `ROUND`) and by notional `OrderSize`. Odd-lot marketable IOC flow is large enough to matter for reported execution quality: in August–September 2026 it is on the order of 3–4 billion executed shares across IEX, NYSE, and Arca, against roughly 80 billion round-lot executed shares. If one venue systematically improves (or worsens) relative to peers once odd lots are included, a round-lot-only ranking would mis-state relative quality for the amended population.

The mechanism is compositional, not structural. Odd lots concentrate in small notional buckets (`<$250` through roughly `$10–20k`). Round lots dominate `$20k+`, and the `$200k+` bucket has **no** odd-lot `LYNYN` executions in these files. Venues also differ in fill rates, price-improvement incidence, and the mix of names that trade odd lots. A ranking change can therefore be a reweighting of size and stock composition rather than evidence that “odd-lot execution technology” reorders exchanges.

## What was measured

- Sample: IEX, NYSE, Arca; August and September 2026 revised 55-field files; marketable IOC `LYNYN` only.
- Metrics: percentage effective spread (primary), `AvgEFQPct`, price-improvement share / PI as % of mid, one-minute realized spread %.
- Best-available / relative-best displayed-price fields (`ExctdPIOrderRltvBestPr*`, `ExctdOrderAtBestPrQty`, `ExctdOrderOutBestPr*`) are **empty** for executed `LYNYN` in this sample and were not used.
- Matching: stock–month–`OrderSize` keys with ≥100 executed shares and non-missing effective spread; multi-venue keys for rankings; both-lot intersection for pairwise flip rates.
- Unsupported by design: odd-lot `$50–200k` fails the three-venue executed-volume floor; odd-lot `$200k+` does not exist.

Outputs: `results/table1_venue_lot_month_quality.csv`, `results/table2_matched_ranks_and_reversals_ranks.csv`, `results/table2_matched_pairwise_flips.csv`, plus support/control diagnostics; figures `figures/fig1_eff_spread_by_venue_lot.png` and `figures/fig2_pairwise_ranking_flips.png`.

## Actual results

### 1. Unmatched share-weighted levels (Table 1)

Pooled across months, share-weighted effective spreads (bps):

| Lot | NYSE | IEX | Arca | Order |
|---|---:|---:|---:|---|
| Odd | 8.7 | 11.0 | 11.2 | NYSE ≺ IEX ≺ Arca |
| Round | 11.9 | 15.1 | 21.0 | NYSE ≺ IEX ≺ Arca |

**The headline three-venue order does not reverse when odd lots replace round lots.** NYSE remains tightest. Arca’s round-lot effective spread is much wider than its odd-lot print; that is largely a size-mix effect (round-lot volume sits in larger buckets), not a clean “Arca is worse at odd lots” claim.

Other descriptive facts (both months, all adequate on the volume floor):

- Odd-lot **price-improvement share** is higher than round-lot (roughly 16–26% vs 4–12% of executed shares).
- IEX round-lot **EFQ** sits slightly above 1; IEX odd-lot EFQ is below 1. That is interesting but still conditional on selected IOC executions.
- One-minute realized spreads are often negative for round lots (especially Arca). That is post-trade midpoint movement on executed flow, not an adverse-selection ranking.

August and September separately preserve the same unmatched order.

### 2. Matched multi-venue ranks (Table 2)

On keys present at ≥2 venues, share-weighted effective spreads **do** show a fragile IEX ↔ Arca swap in the **pooled odd-lot** matched sample (NYSE ≺ Arca ≺ IEX), versus NYSE ≺ IEX ≺ Arca for matched round lots. Magnitudes matter:

- Odd-lot matched IEX vs Arca gap is ~0.1 bps (11.02 vs 10.93) — economically negligible.
- Round-lot matched IEX vs Arca gap is ~5.3 bps (15.1 vs 20.5).
- Month split: August matched odd lots still have IEX slightly tighter than Arca; September flips them. The “reversal” is not stable across months.

Average within-key ranks (`mean_rank_eff`) tell a more sober story: **NYSE best, then Arca, then IEX** for both odd and round. Share-weighted venue means and equal-key ranks disagree for round-lot IEX vs Arca because Arca’s volume weights worse cells. That is composition again.

### 3. Pairwise flip rates

On keys that support both lot flags for a venue pair, the odd-lot vs round-lot **sign** of the effective-spread gap flips in about:

- 24% of IEX–NYSE keys,
- 25% of IEX–Arca keys,
- 35% of NYSE–Arca keys.

Mean absolute gaps are ~9–13 bps, so individual stock–month–size cells are noisy. Flip rates stay in a similar band by month. Stratification by price, quoted-spread tercile, and size (see `descriptive_controls_flips.csv`) shows higher flip rates in larger notional slices and in high-priced names, and near-zero mean gaps in the tight-spread tercile — i.e., the economically liquid core does not deliver a clean ranking revolution.

## Main selection problems

1. **Conditional on execution.** Rule 605 spreads are share-weighted over executed shares. IOC fill rates differ by venue and lot; non-execution is outside the ranking object used here.
2. **Lot × size common support is incomplete.** Odd lots barely exist above `$50k`; `$200k+` odd-lot cells are absent. Comparing “the odd-lot ranking” to “the round-lot ranking” compares different size mixtures unless matching is forced — and forced matching drops most round-lot large-size volume.
3. **Stock–venue selection.** Multi-venue matched keys over-weight names that trade the same notional bucket as marketable IOC on multiple exchanges. That is not the full covered population.
4. **Order type is chosen.** `LYNYN` is not a random order. Odd-lot IOC flow is not the same trader problem as round-lot IOC flow.
5. **No causal venue effect.** Nothing here identifies exchange quality net of routing, fees, or latent demand.
6. **Aggregator dependence.** Whether IEX and Arca “swap” depends on share-weighted means vs within-key average ranks vs unmatched aggregates.

## Verdict for Rindi

**Is this research question potentially stronger than the existing realized-spread / matched-disposition essay?**

**No. It is a useful descriptive order-size / lot-composition check, not a stronger essay question.**

Reasons, kept skeptical:

- The economically natural claim — “including odd lots reorders IEX, NYSE, and Arca” — **fails** on unmatched share-weighted effective spreads: the order stays NYSE, IEX, Arca.
- The only partial reordering (matched IEX vs Arca on odd lots) is **tiny in bps, month-fragile, and aggregator-dependent**.
- Pairwise flip rates look high in percentage terms, but they describe noisy cell-level sign changes under limited common support, not a stable exchange ranking rewrite.
- The existing essay’s distinctive object is the **matched unresolved-disposition gap** (and the partial-identification reading of patient execution). That remains a sharper Rule 605 measurement point than “odd lots look a bit different from round lots on marketable IOC spreads.”

**Recommendation:** keep the frozen essay. Archive this pilot under `experiments/odd_lot/` as an extension footnote: report that odd-lot marketable IOC rankings do not overturn the round-lot venue order on share-weighted effective spreads, note the unsupported large odd-lot buckets, and do not pivot the course paper to this question.
