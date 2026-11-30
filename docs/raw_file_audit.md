# Independent raw-file audit (30 November 2026)

**Scope.** Re-download and re-extract IEX/NYSE August–September 2026 detailed Rule 605 files **without** importing `preprocess`, `empirical`, `matched_venue_gap`, or `v5_polish`. Script: `src/raw_file_audit.py`. Outputs under `results/tables/raw_audit_*`.

**Essay status.** No manuscript changes in this pass.

## 1. Independent extraction vs committed reconciliation

| Check | Result |
|---|---|
| Fresh IEX/NYSE zips in `data/raw/rule605/audit_independent/` | SHA-256 identical to the project’s working copies |
| 55 Exhibit A fields; `LNNNN` + `ROUND` filter | Matches SEC plan |
| IEX Aug/Sep `C,X,A,K,U` vs `field_reconciliation_nmlo.csv` | **Exact match (abs diff = 0)** after aligning pandas `NA` sentinel |
| Blank `CvrdOrderCnclQty` cells | **None** on round-lot `LNNNN` (IEX or NYSE); cancels are numeric, often zero |

**Pandas footnote.** Five August IEX round-lot `LNNNN` rows use ticker string `NA`. Default `pandas.read_csv` treats `NA` as missing; `preprocess` then drops them (~5.1M covered shares, ~0.0018% of August `C`). Independent streaming without that sentinel initially looked like a mismatch; it is not a Rule 605 arithmetic error. Including those rows does **not** change \(u\) at reported precision (`0.951859` vs `0.951858`).

## 2. Summary-file comparison

IEX zips contain `IEXGYYYYMM.csv` and `.pdf` alongside the detailed `.txt`.

The CSV is a **legacy-style summary** (S&P 500 flag × order size × coarse order-type labels `M`/`ML`/…; average spreads and improvement). It does **not** publish `CvrdOrderQty` / `CvrdOrderCnclQty` cell totals that can be reconciled to detailed `LNNNN` dispositions.

NYSE/Arca zips ship **detailed text only**—no parallel summary disposition file in the download.

**Conclusion:** detailed-file totals cannot be cross-checked against an official same-definition summary aggregate from these packages. The detailed file remains the source of record for \(U\).

## 3. Cancellation / expiration (FAQ 30 and TIF)

Staff FAQ 30 (1 April 2026): shares left **unexecuted and uncancelled** at the end of regular trading hours on the coverage day are still reported as received; the remainder is **not** written into cancelled quantity; each day starts clean. Relative-fill stats may still be computed for NMLOs.

IEX Rule 11.190(c) DAY orders expire at the end of the Regular Market Session. Whether that system expiration is coded as `CvrdOrderCnclQty` is a **venue reporting choice**, not resolved by FAQ 30.

**Evidence from the same independent extract:**

| Pattern | Observation |
|---|---|
| IEX non-IOC (`LNNNN`, `LNYNN`, `LYNNN`) | Unresolved share \(u \approx 0.84\)–\(0.96\) |
| IEX IOC (`LNNYN`, `LNYYN`, `LYNYN`, `MXXNN`) | \(u \approx 0\)–\(0.008\) |
| NYSE `LNNNN` | \(u \approx 0.00057\); almost all covered shares in `K` |

This is **not** a parser bug confined to `LNNNN`. It is consistent with persistent/DAY-style interest remaining uncancelled in IEX’s 605 coding through the regular-hours cutoff, while NYSE codes nearly all same-day resting NMLO shares as cancelled.

**Implication.** The cross-venue \(u\) gap can be a **mechanical reporting-convention difference** (and FAQ 30 allows uncancelled remainder). Matched-stock comparisons preserve any venue-level coding rule. The audit **does not** identify whether IEX’s coding is “wrong”; it shows the published detailed fields really do contain the residual.

## 4. Symbol samples (round-lot `LNNNN`)

| Venue | Month | Symbol | \(u\) | Notes |
|---|---|---|---|---|
| IEX | 202608 | AAPL | 0.996 | Example cell OrderSize 10000: \(C=9{,}097{,}319\), \(K=15{,}626\), \(X=361{,}949\) |
| IEX | 202608 | MSFT | 0.996 | |
| IEX | 202608 | SPY | 0.987 | |
| NYSE | 202608 | AAPL | 0.0013 | Same OrderSize 10000 example: \(C=5{,}649{,}464\), \(K=4{,}316{,}502\), \(X=1{,}331{,}819\) |
| NYSE | 202608 | MSFT | 0.0039 | |
| NYSE | 202608 | SPY | 0.00008 | |

Same names, same months, opposite disposition mix: IEX leaves almost all covered shares unresolved; NYSE cancels almost all.

## 5. Judgment for submission

| Claim | Audit verdict |
|---|---|
| Committed IEX/NYSE `LNNNN` arithmetic matches an independent raw extract | **Supported** |
| Gap is an artifact of blank cancel fields or a `LNNNN`-only parse bug | **Rejected** |
| Exchange summary files independently confirm disposition totals | **Not available** in these packages |
| Gap proves worse IEX passive execution quality | **Not established** |
| Gap may be DAY/expiration vs cancel coding under FAQ 30 | **Plausible; not yet identified as the unique cause** |
| Paper’s measurement-comparability framing | **Still the right claim**; do not harden to “confirmed economic discovery” without a venue coding confirmation |

**Recommended next step (outside the essay freeze):** ask IEX / read any Rule 605 methodology note whether Regular Market Session DAY expiration enters `CvrdOrderCnclQty`. Until that is answered, treat the 96% figure as a **reproducible reporting discrepancy**, not as proven non-execution.
