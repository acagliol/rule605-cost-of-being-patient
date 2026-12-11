# Findings — Cell-level speed and price quality (pilot)

**Question (restricted):** Are market centers with faster *reported cell-level* execution associated with better *reported cell-level* execution prices under revised Rule 605?

**Sample:** Round-lot marketable IOC (`LYNYN`), IEX / NYSE / Arca, August–September 2026. Matched on `Symbol`, month, `OrderType`, `OrderSize` with ≥100 executed shares and non-missing effective spread on all three venues → **71,717** matched cells per venue.

**Hard limit:** Speed buckets and spreads are separate cell aggregates. This pilot does **not** estimate prices conditional on an execution’s time-to-execution bucket.

## Main results (two tables, two figures)

### Table 1 — Matched venue profiles (`results/table1_matched_venue_profiles.csv`)

| Venue | Share `<100 μs` | Share `<1 ms` | Approx. avg ms* | Eff. spread (bps) | Eff/Quoted | RS 1 min (bps) |
|---|---:|---:|---:|---:|---:|---:|
| IEX | 0.13% | 97.3% | 1.91 | 14.9 | 1.03 | −1.6 |
| NYSE | 97.7% | 99.9% | 0.08 | 11.7 | 0.93 | −5.9 |
| Arca | 98.6% | 99.9% | 0.12 | 19.5 | 0.96 | −15.9 |

\*Constructed from bucket midpoints; not an Exhibit A field.

Almost all marketable IOC volume clears inside 1 ms at every venue. The economically visible speed margin is the **sub-100 μs** share: NYSE and Arca are essentially ultra-fast; IEX is not.

Price quality does **not** inherit that ranking. NYSE is both fast and cheapest on effective spread. Arca is as fast as NYSE but has the **widest** share-weighted effective spread. IEX is slowest on the ultra-fast margin yet sits between the two on effective spreads.

Figure 1 (`figures/fig1_matched_speed_and_effective_spread.png`) shows that dissociation.

### Table 2 — Matched pairwise associations (`results/table2_matched_associations.csv`)

| Pair | N | SW Δ(share `<100 μs`) | SW Δ(eff bps) | Share where faster venue has lower eff | OLS slope Δeff on Δspeed (symbol-clustered *t*) |
|---|---:|---:|---:|---:|---:|
| IEX − NYSE | 72,477 | −0.979 | +2.23 | 0.72 | −12.1 (−1.89) |
| IEX − Arca | 85,195 | −0.985 | +2.60 | 0.67 | −1.5 (−0.42) |
| NYSE − Arca | 79,007 | −0.001 | +0.17 | 0.55 | −3.4 (−0.76) |
| IEX − NYSE, `LYNNN` | 20,840 | −0.203 | +3.01 | 0.62 | +1.87 (+2.01) |

IEX is almost always the slower venue versus NYSE/Arca on `<100 μs`. In about two-thirds to three-quarters of IEX–peer cells the faster venue also reports a lower effective spread — largely the IEX–NYSE comparison. NYSE versus Arca have nearly identical speed; the “faster has better price” rate is near a coin flip (0.55).

Figure 2 (`figures/fig2_iex_nyse_speed_eff_gaps.png`) bins IEX−NYSE speed gaps against effective-spread gaps. The cloud is wide: a large, stable speed disadvantage for IEX coexists with a modest average effective-spread disadvantage, not a tight speed–price schedule.

Within matched triples, the fastest venue’s effective spread is lower than the slowest venue’s in ~70% of cells (August 0.70, September 0.72), with a share-weighted gap of about −2 bps. That is a cell-level association, not a causal speed effect.

## Heterogeneity and robustness

- **By month:** Same qualitative pattern in August and September (`matched_profiles_by_month.csv`).
- **By liquidity:** Speed ranks are stable across quintiles. Effective-spread ranks are not: in Q5, share-weighted effective spreads are Arca 91 / IEX 82 / NYSE 104 bps — NYSE is no longer cheapest.
- **By size:** Small notional buckets dominate the high effective spreads; large buckets compress venue gaps.
- **Thin cells:** Raising the minimum executed shares to 1,000 or 10,000 barely changes venue speed profiles; the IEX−NYSE effective gap stays near +2.1–2.2 bps; the OLS *t* becomes more negative.
- **Price filter (`mid ≥ $1`):** Arca’s share-weighted effective spread falls to **13.0 bps**, below IEX (14.1) and still above NYSE (10.6). Low-priced names help drive Arca’s pooled effective-spread disadvantage.
- **Equal-weight cells:** All venues look much wider (IEX 34 / NYSE 28 / Arca 30 bps); thin names dominate. Share-weighting remains the primary reading.
- **Marketable limit excl. IOC (`LYNNN`):** IEX’s ultra-fast deficit shrinks (SW Δspeed ≈ −0.20) but the effective-spread gap versus NYSE remains positive (~3 bps). The OLS slope of Δeff on Δspeed **flips sign** (*t* ≈ 2.0), reinforcing that “faster cell ⇒ better price” is not a stable law across order types.

## Interpretation

1. Revised Rule 605 makes a **cross-venue speed margin** visible for marketable IOC — almost entirely at the sub-100 μs boundary.
2. That margin is **not a sufficient statistic** for reported price quality. Venue design, fee schedules, and stock composition sit between speed and spreads.
3. Because the file never joins speed buckets to spreads inside a cell, the pilot cannot say whether the *same* order would pay more if it executed more slowly. It can only say that cells (and matched venue cells) that look faster do not uniformly look cheaper.

No causal claim is warranted.

---

## Critical assessment vs the existing realized-spread / patience essay

| Dimension | This speed–price pilot | Existing essay (patient execution / disposition) |
|---|---|---|
| **Economic interpretation** | Weaker. Documents a descriptive dissociation between ultra-fast share and effective spreads. Does not identify an investor decision margin or a partial-identification set for \(p\). Realized spreads here are secondary diagnostics, not a patience cost. | Stronger for the course question. Maps disclosures into a market-vs-passive expected-cost comparison and states what remains unidentified (\(q\), \(C_n\), open residuals). |
| **Originality** | Lower. Cross-venue Rule 605 comparisons of speed and spreads follow the classic Boehmer “dimensions of execution quality” agenda; the revised buckets refine the clock but the design is familiar. The honest “cell-only” caveat is necessary, not novel science. | Higher relative originality in *this* repository’s framing: matched unresolved-share gaps and the executable-population limits of amended 605 are less standard than “faster vs cheaper.” |
| **Relevance to Rindi’s course** | Relevant but thinner. Speed, spreads, and venue comparison sit in market-microstructure lectures; they do not engage limit-order patience, non-execution, or information models as directly. | Closer to the course spine (limit vs market, adverse selection vs waiting, what public disclosures identify). |
| **Identification honesty** | Correctly stops at cell-level association. That is a virtue, but it also caps the claim. | Also careful (no causality; unresolved ≠ later fill), and the limitation *is* the contribution. |

**Verdict:** This pilot is a useful **robustness / companion note**, not a stronger replacement for the existing essay. It shows that even the cleanest revised-605 speed statistics fail to rank venues the same way effective spreads do — which supports reading Rule 605 as a multi-dimensional report rather than a single quality score. For Bocconi Course 21048, the patience / non-execution measurement essay remains the better primary paper: clearer link to theory, tighter use of what the amendment still omits, and a more distinctive empirical object than “NYSE is fast and Arca is fast but wider.”

If anything from this pilot were folded into a footnote of the main essay, it would be one sentence: *matched marketable-IOC cells show that sub-100 μs execution shares and effective spreads do not produce the same venue ranking.* The essay itself should not be rewritten around this question.
