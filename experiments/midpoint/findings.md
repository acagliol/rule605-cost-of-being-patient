# Midpoint IOC vs marketable IOC — pilot findings

**Sample.** Round-lot `LNYYN` (midpoint-or-better IOC) vs `LYNYN` (marketable IOC), IEX / NYSE / Arca, August–September 2026 revised Rule 605 detailed reports.  
**Script.** `midpoint_ioc_pilot.py` (self-contained).  
**Outputs.** `tables/`, `figures/`.  
**Essay / submission.** Untouched.

---

## Definitions (verified)

| Code | Rule 600 category | Effective & quoted spreads | `FilledOrderCnt` | Residual |
|---|---|---|---|---|
| `LNYYN` | Midpoint-or-better limit + IOC | Required | Required | ≈ 0 |
| `LYNYN` | Marketable limit + IOC | Required | Empty by design | ≈ 0 |

Sources: 17 CFR 242.600; Exhibit A (Release 34-103939); Staff FAQs (1 Apr 2026); project data dictionary/audit.

Because both categories are IOC, **executed / covered is a completed conditional execution rate for covered shares**. It is not an unconditional submission-to-completion probability. Never-covered orders remain unobserved. Realized spread is post-execution midpoint movement, not adverse selection.

Two dimensions are kept separate throughout:

1. Conditional execution quality after a fill (effective spreads, EFQ, realized-spread path).
2. Disposition of covered order interest (executed / covered).

No fictitious expected-cost comparison using unobserved lifetime fills or waiting costs.

---

## Main facts

### 1. Disposition: large execution-friction gap

Share-weighted executed / covered (mid ≥ $1):

| Venue | Midpoint IOC | Marketable IOC |
|---|---:|---:|
| IEX | 0.44% | 7.88% |
| NYSE | 0.38% | 5.37% |
| Arca | 0.49% | 5.73% |

Residuals are negligible on all three venues. Matched stock–month–size cells with both sides executed show midpoint execution rates about **11–15 percentage points lower** than marketable (stock-clustered CIs exclude zero). The gap widens in thinner quintiles and larger notional buckets.

This is the primary non-price trade-off: covered midpoint IOC interest almost never fills; covered marketable IOC interest fills at a still-low but much higher rate.

### 2. Conditional price: nontrivial in bps, largely mechanical on IEX

Effective spreads on executed shares (mid ≥ $1):

| Venue | Midpoint ES (bps) | Marketable ES (bps) | Gap | Gap / marketable QS | EFQ mid | EFQ mkt |
|---|---:|---:|---:|---:|---:|---:|
| IEX | 1.33 | 14.32 | −12.99 | **−0.92** | 0.068 | 1.029 |
| NYSE | 6.23 | 10.79 | −4.56 | −0.38 | 0.276 | 0.932 |
| Arca | 11.19 | 13.75 | −2.56 | −0.17 | 0.261 | 0.951 |

Mechanical benchmark for pure midpoint vs at-the-quote: ES_mid ≈ 0, ES_mkt ≈ QS ⇒ gap/QS ≈ −1 and EFQ_mid ≈ 0, EFQ_mkt ≈ 1.

- **IEX matches the mechanical benchmark.** The large absolute gap is almost entirely the quoted-spread scale of marketable fills.
- **NYSE and Arca do not.** Midpoint fills still pay ~6–11 bps (EFQ ≈ 0.26–0.28), so “midpoint-or-better” is only partial price improvement on average. Absolute gaps are smaller and shrink further under a $5 midpoint filter (Arca gap ≈ 0).

Matched quality cells (both types executed, mid ≥ $1): Δ EFQ ≈ −0.97 (IEX), −0.75 (NYSE), −0.82 (Arca); CIs exclude zero.

### 3. Liquidity heterogeneity

- Absolute ES gaps rise sharply with illiquidity (Q1→Q5), especially on IEX marketable rows (≈4 → ≈75 bps).
- Spread-normalized gaps (EFQ / gap-over-QS) are **much flatter** across Q1–Q4 on IEX (EFQ delta stays near −0.95). The quintile story in basis points is mostly wider spreads, not a deeper relative midpoint advantage.
- Execution-rate gaps also widen in thinner names. That liquidity gradient in **friction**, not in relative price, is the more interesting heterogeneity.

Q5 remains composition-sensitive (low prices); treat as unstable for strong claims. The $5 filter preserves signs on IEX/NYSE but compresses magnitudes.

### 4. Post-trade realized spreads

Five-horizon profiles (mid ≥ $1):

- **Marketable IOC:** realized spreads decline over the window and are often negative by 5 minutes (IEX ≈ −1.9 bps; NYSE ≈ −6.0; Arca ≈ −9.7). That pattern is consistent with temporary impact / midpoint drift through the take, not a claim of “adverse selection.”
- **Midpoint IOC:** flatter and closer to zero on IEX; mildly positive then declining on NYSE/Arca.
- At five minutes, midpoint RS is **higher** (less favorable to the reported order) than marketable RS on all venues. Matched ΔRS(5min) point estimates are positive but often imprecise (CIs include zero at NYSE/Arca pooled).

So the fills that do occur at midpoint do **not** inherit the favorable post-trade path of marketable takes. That is a second-order, conditional-on-fill finding—not a lifetime cost comparison.

### 5. Cross-venue pattern

The disposition gap is common to IEX, NYSE, and Arca. The **price** story differs: IEX midpoint fills look like true midpoints; NYSE/Arca midpoint fills look only partially improved. Any report must not treat the IEX ES gap as a national midpoint benchmark.

---

## Answers to the decision questions

| Question | Answer |
|---|---|
| Is the price advantage economically nontrivial? | **In absolute bps, yes on IEX (~13 bps); modest on NYSE/Arca (~3–5 bps) once mid ≥ $1.** |
| Does it survive spread normalization and price filters? | **On IEX, yes as EFQ≈0 vs ≈1 (mechanical). On NYSE/Arca, the normalized gap is far from −1; $5 filter shrinks absolute gaps further.** |
| Does it vary meaningfully with liquidity? | **Absolute gaps and fill-rate gaps rise with illiquidity; relative (EFQ) gaps do not on IEX.** |
| Is any interesting result more than mechanical midpoint pricing? | **Yes: (i) the covered-share fill-rate collapse (~0.4% vs ~6–8%); (ii) NYSE/Arca imperfect midpoint EFQ; (iii) less favorable post-trade RS paths on midpoint fills.** The headline ES gap on IEX is not. |
| Could this support a stronger Rindi course report? | **As a short descriptive note on an IOC price–quantity trade-off, maybe. As a replacement for the existing measurement essay, no.** |

---

## What this is not

- Not an investor’s original fill probability.
- Not implementation shortfall.
- Not a break-even \(p^{*}\) or \((q,C_n)\) region (those require an unobserved non-execution cost).
- Not a causal effect of choosing midpoint vs marketable (order type is chosen; selection differs).

---

## Decision

### DO NOT PIVOT

**Reason.** The cleanest robust finding beyond mechanics is that covered midpoint IOC interest executes at roughly one-fifteenth the rate of covered marketable IOC interest, with a conditional price gain that is largely the quoted-spread scale on IEX and only partial on NYSE/Arca. That is a real, teachable trade-off, but it is thinner than the existing essay’s contribution on patient-order disposition, unresolved residuals, and matched cross-venue comparability. Spreading effort into a second full report would dilute the stronger measurement paper without adding an identification result that survives the “mechanical midpoint” critique.

**Optional use.** Keep this folder as a one-page appendix or oral aside: “IOC midpoint vs IOC marketable shows a sharp fill-rate cost for a mostly mechanical price gain.” Do not replace the main essay.
