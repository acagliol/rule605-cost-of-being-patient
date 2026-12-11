# Research log

## 2026-11-27 — Feasibility audit

The project directory was empty. Course slides and the downloaded paper folder are in the parent directory and were read for the syllabus, Set 5, and the first pages of two local papers. Course PDFs were not copied into this repository.

Official sources checked: Release 34-99679, Release 34-104147, Release 34-103939 and its Exhibit A, the 1 April 2026 staff FAQs, and the current eCFR text of Rule 600.

IEX files for July, August, September, and the link labeled October were downloaded and parsed. August and September are valid revised reports. The October link contains a legacy March 2026 file. That file is excluded.

WRDS authentication succeeded. Full TAQ, intraday indicators, a current TAQ–CRSP link, a Rule 605 product, and any 2026 CRSP or MIDAS rows are not on this account. `crsp.stkdlysecuritydata` ends on 2025-12-31.

### Design decisions

1. The primary dataset is the IEX detailed report for August and September 2026. October is rechecked later and is not on the critical path.
2. Liquidity groups come from percentage quoted or effective spreads on marketable orders in that file. The course duration-weighted quoted spread is the conceptual benchmark and is not observed here.
3. Lagged CRSP characteristics as of 2025-12-31 are a robustness control, after the ticker join is validated. They are not the main liquidity sort.
4. The execution input to the decision model will be stated separately for IOC orders, where the share disposition is complete, and for resting orders, where most covered shares have no terminal state inside the month. Executed over covered will not be called an unconditional or a completed conditional execution probability.
5. `RegExctdOrderQty` will be described as a capped market-wide print benchmark during the executable window.
6. Effective-minus-realized will be computed only for categories that report both, and it will not be called adverse selection.
7. Results are for IEX. Round-lot marketable IOC shares at IEX execute at about 8 percent. Another exchange is a robustness check after the IEX measures are coded, because an IEX fill rate is not a national-market fill rate.
8. No causal interpretation of order-type differences.

These decisions keep the approved question. They change the measurement of the execution probability the question asks about, because the file does not contain the probability as first written.

## 2026-11-27 — Overnight computation started

Windows sleep and hibernate are already set to never. The cleaned August–September panel is `data/processed/iex_rule605_202608_202609.parquet`: 827,047 rows, 13,424 symbols, liquidity quintile matched on 96.2 percent of rows. Quintiles use the share-weighted percentage quoted spread of executed marketable orders. The overnight continuation is limited to the disposition table, the realized-spread profile, and the break-even region. The essay is not part of that run.

## 2026-11-27 — First empirical pass

`src/empirical.py` writes the round-lot disposition table, the liquidity-quintile spread table, the notional-size disposition table, the NMLO realized-spread profile, and the decision-region figure. A weighting bug in the first run summed spread ratios instead of share-weighting them. The corrected anchors are a 15.1 basis-point marketable IOC effective spread and a 5.8 basis-point one-minute NMLO realized spread. With a stated 20 basis-point non-execution cost, p* is 0.342. The pessimistic and optimistic readings of the open NMLO residual disagree, so the decision stays ambiguous. Q5's negative NMLO realized spread is flagged as unstable. Interpretation is in `docs/empirical_results.md`.

## 2026-11-27 — Robustness

`src/robustness.py` writes `results/tables/september_by_august_quintile.csv` and `results/tables/nmlo_realized_spread_price_filter.csv`. September sorted on August liquidity keeps a positive, increasing NMLO realized-spread profile, including Q5 at 29.8 basis points. The contemporaneous Q5 sign flip disappears once execution midpoints below $1 are dropped. The next computational piece is a decision region by liquidity quintile, using each quintile's own effective and realized spreads.

## 2026-11-27 — Quintile thresholds

`src/decision_by_quintile.py` writes `results/tables/decision_by_quintile.csv` and `results/figures/breakeven_by_quintile.png`. September is sorted on August liquidity. If open NMLO shares never fill, q* exceeds 1 in every quintile. If they eventually fill, the required q falls as the quoted-spread quintile widens, because the marketable effective spread rises faster than the passive realized spread. A 20 basis-point non-execution cost is below the marketable effective spread in Q3–Q5. The IEX marketable fill rate is reported separately and is not used as a national immediate-execution probability.

## 2026-11-27 — October recheck

Re-downloaded `IEXG_202610.zip` at 22:08. The archive is still 3,266,101 bytes and still contains `home/prod-kdb-ro/apps/605_MONTHLY/V_202603.dat`, a legacy 26-field March 2026 file. October stays out of the sample. The scheduled continuation stops here.

## 2026-11-27 — NYSE comparison, no further timer

Timers are stopped. The user asked for continuous work in the chat. `src/cross_exchange.py` downloads the posted NYSE detailed files `XNYS202608.zip` and `XNYS202609.zip` and writes `results/tables/iex_nyse_round_lot_comparison.csv`. Both months are revised 55-field reports. NYSE says August was restated because wide NBBO quotes had been excluded. Marketable IOC execution is low on both venues. The large open-share residual is an IEX fact. On NYSE the NMLO conditional fill is 2.7 percent and, given the NYSE spreads, q* exceeds 1 once the missing-trade cost is above about 12 basis points. The disposition figure is `results/figures/iex_nyse_disposition.png`. Three parallel notes are in progress: NYSE quintile thresholds, theory notes from the local PDFs, and the Set 5 spread definitions. No timer was armed.

## 2026-11-27 — Overnight continuation

The user asked for overnight work. A mathematical section was added to `paper/manuscript.md` distinguishing the course’s completed-trade spreads from \(p^{*}\), \(q^{*}\), and the two readings of \(f\). A Cboe EDGA audit and additional tests of the break-even algebra were started in parallel. One wake is armed so the next unfinished piece continues; it stops once EDGA is either measured or documented as unavailable and the manuscript’s model section is still in place.

## 2026-11-28 — Submission copy

`paper/essay.pdf` is the copy to hand in. The title page carries the course, the professor, and the date. The closing paragraph now matches the staff FAQs: on the recorded same-day fill, both venues reject patience when the cost ordering holds, and the IEX remainder is uncoded rather than a second recorded fill. Bibliography entries were added for the 1 April 2026 FAQs and Release 34-105136.

## 2026-11-28 — Staff FAQs against the open residual

The 1 April 2026 staff FAQs, read on the SEC site, match FAQ 27: a non-marketable order is categorized when it becomes executable, and a cancellation before that time is omitted. FAQ 24 quotes the adopting release. The Commission started coverage at the executable timestamp so that a venue would be compared on how it handles an order once the order touches the NBBO, not on quote moves outside its control. FAQ 30 stops the disposition at the close of regular hours on the day the order is in scope, and the next day starts clean. FAQ 31 counts a good-till-cancelled order again on a later day. The IEX remainder is therefore an uncoded end-of-day share, not a recorded later fill, and adding it to today's executions can double-count. Release 34-105136 is a broker-dealer and special-situation exemption. It does not restore never-executable orders to the exchange files. The Parlour (1998) abstract was read online. The article was not. The NYSE page still describes the August wide-quote restatement and, separately, the legacy short-sale error through July 2026.

## 2026-11-28 — Spread clocks

The essay now says that \(C_m\) and \(C_f\) share the Rule 605 sign and do not share a midpoint. \(C_m\) is the effective spread on a marketable immediate-or-cancel execution. \(C_f\) is the one-minute realized spread on an executable non-marketable execution. At the pooled IEX anchors and a stated 20 basis-point missing-trade cost, \(p^{*}\) is 0.342 with the estimated \(C_f\) and 0.243 if \(C_f\) is set to zero. The positive realized spread is the reading that makes patience harder to justify. Parlour (1998) remains unread.

## 2026-11-28 — Goettler, Parlour, and Rajan draft

The file named `Foucault_Kadan_Kandel_2005.pdf` is the 31 October 2001 working paper, so the essay still does not cite a 2005 journal version. Parlour (1998) is not in the Papers folder. The file named `Goettler_Parlour_Rajan_2005.pdf` is the 20 May 2003 draft of *Equilibrium in a Dynamic Limit Order Market*. The essay uses that draft's Proposition 1: the effective spread equals the true cost of a market order only when the midpoint equals the consensus value. The syllabus's 2005 *Journal of Finance* version was not compared with the draft. The quintile break-even numbers are now tables in `paper/essay.pdf`.

## 2026-11-29 — WRDS re-login

Python `wrds.Connection` succeeded via the local pgpass file (Duo approved / session remembered). Confirmed again: no full TAQ, no Intraday Indicators, no library name containing 2026, CRSP daily max still 2025-12-31 with zero 2026 rows, MIDAS max still 2025-12-31 with zero 2026 rows. Pulled lagged CRSP characteristics for 2025-12-31 into `data/wrds/crsp_lagged_20251231.parquet` (10,686 rows, gitignored). Waiting-cost \(C_n\) still cannot be estimated from this account.

## 2026-11-30 — Assessment-driven methodology revision

Addressed the critical review: (1) \(C_m\)/\(C_f\) framed as calibration proxies with \(C_f\) sensitivity including zero and negative values; (2) dual benchmark \(p^{*}_{\mathrm{unc}}=f_m p^{*}_{\mathrm{cert}}\) is now central—NYSE at \(C_n=20\) is 2.7% fill vs 3.0% uncertain threshold (flips if \(C_f\le 0\)); IEX still rejects under both; (3) CRSP/Arca labels audited—no “reject” when \(C_m\ge C_n\); (4) decision-region caption aligned with coolwarm legend; (5) symbol-month OLS with symbol-clustered SE on IEX NMLO fills; (6) softened originality claim. Tables: `uncertain_ioc_breakeven.csv`, `cf_sensitivity.csv`, `decision_audit_crsp.csv`, `nmlo_fill_inference.csv`.

## 2026-11-30 — Round-2 polish toward 29–30/30 path

`src/final_polish.py` rebuilt: `venue_sample_summary.csv` (IEX/NYSE/Arca × Aug/Sep raw rows, symbols, NMLO covered/executed/cancelled/uncoded, IOC fills); three-venue disposition figure; discrete three-category decision-region figure; regression table with \(R^{2}=0.082\). IEX uncoded share is 0.952 (Aug) and 0.964 (Sep) with absolute uncoded covered shares \(\approx 2.68\times 10^{11}\) and \(2.75\times 10^{11}\). Essay rewritten: theoretical \(C\) vs 605 proxies; boxed \(p\in[0,f]\) and \(E[C_P]\) identified set; robust rejection / ambiguity / robust preference; full regression table and OLS/[0,1]/denominator caveats; three-venue sample table; lit expanded with theory→finding links without inventing unread Parlour body or unread Puri–Sun–Ye; softer print-benchmark language; stronger regulatory conclusion. `paper/essay.pdf` recompiled (10 pp).

## 2026-11-30 — Version-3 assessment polish

Addressed remaining critique without inventing unread literature: (1) PI wording now says Rule 605 identifies \(p\in[0,f]\); cost interval is conditional on maintained proxies/\(C_n\); (2) half-spread sensitivity (`half_spread_sensitivity.csv`)—IEX still rejects under all scenarios at \(C_n=20\); (3) two-panel decision figure (same-day \(f\) vs uncoded later-fill scenario); (4) restored quintile dual benchmarks (`quintile_dual_breakeven.csv`) and CRSP appendix; (5) Q5 regression investigated—equal-weight fill rises with illiquidity but share-weighted falls; Q5 has tiny covered size, low midpoints, 17.6% sub-dollar; no-log-covered robustness enlarges Q5 coef; (6) Foucault model vs empirical IOC uncertainty clarified; (7) field audit identity holds (`field_audit_iex_panel.csv`). Script: `src/v3_polish.py`. Parlour body and Puri–Sun–Ye still unread.

## 2026-11-30 — Version-4 literature and measurement polish

Downloaded full Parlour (1998) into `reading/01_must_read/`. Essay now links her market-vs-limit payoff comparison to \(p^{*}=(C_n-C_m)/(C_n-C_f)\) as reduced form, not structural estimation. Puri–Sun–Ye cited from NSD abstract; Malinova (2026) EFA discussion cited separately (amended 605 as future work; selective execution / non-execution caveats). Corrected effective-spread midpoint to Rule 600 order-receipt NBBO (not execution). Sign-adjusted Cf scenarios including \(C_f=-RS/2\): IEX still rejects; NYSE uncertain-IOC flips (`sign_adjusted_cf_sensitivity.csv`). IEX Rule 11.190(c) DAY/GTX/SYS/GTT + FAQ 30 regular-hours clock as partial remainder channel; de-emphasized GTC. Data-audit note: `docs/data_audit_v4.md`. Rindi email draft for full PSY WP: `docs/rindi_email_puri_sun_ye.md`. Script: `src/v4_polish.py`.

## 2026-11-30 — Version-5 field audit and conditional conclusions

Field-level reconciliation \(U=C-X_{\mathrm{rcv}}-X_{\mathrm{away}}-K\) for round-lot LNNNN all venues/months (`field_reconciliation_nmlo.csv`): IEX away share of executions <0.04%; U/C still 0.952/0.964. Critical \(C_n\) for uncertain-IOC (`critical_cn_thresholds.csv`): IEX 15.56 bps (full), 7.65 (half Cm), 16.09 (\(C_f=-RS\)). RS interpretation corrected to reported-order buy/sell direction (positive RS = cost to that customer). Fractional logit: Q5 flips negative with log mid or excl. subdollar. CRSP compact table in appendix. Pegged-order extended-hours filing (July 2026) not implemented in Aug–Sep sample. Abstract/conclusion reorganized: measurement primary; ranking secondary/conditional. Script: `src/v5_polish.py`.

## 2026-11-30 — Version-6 final polish

Fixed FAQ 24 mis-cite (now Rule 600(b), FAQ 27, FAQ 30; FAQs 29–31 for recount/modify). \(p=qf\) framed as maintained same-day share-weighted cohort assumption, not lifetime fill. Exact integer recon appendix. Fractional-logit table in main text; Q5 language softened to “consistent with composition.” CRSP ticker-match: matched symbols = 91.8% of NMLO covered shares (`crsp_match_covered_volume.csv`); PERMNO crosswalk unavailable. README reproduce path updated with v3–v5 polish.

## 2026-11-30 — Version-7 polish

Sections 7–8 no longer say Rule 605 “identifies” \(p\in[0,f]\); cohort-assumption wording only. Common-sample frac-logit: baseline on mid-nonmissing \(N=19663\) gives Q5 \(\approx 0\) (\(t=-0.02\)); plus log mid \(\to -1.33\). Unrounded anchors CSV. Contribution language: large reproducible disposition gap, not IEX-design causality.

## 2026-11-30 — Version-8 final polish

Added Anand, Samadi, Sokobin & Venkataraman (2026, RoF) to lit: OATS retail lifecycle vs Rule 605 aggregates. Midpoint missing diagnostic (`midpoint_missing_diagnostic.csv`): 2,625 dropped rows all have zero executions (0.54% of covered shares). Reproducibility commit prepared.

## 2026-11-30 — Pre-submit wording + layout (9 pp)

Softened conclusion: matched disposition differences ≠ established reporting-convention differences or execution-quality ranking. Removed near-blank final page (9 pp). Synced `submission/essay.pdf`. Stop editing.

## 2026-11-30 — Final academic revision (10 pp) + submission package

Rewrote `paper/essay.tex` to the focused structure: lit+framework merged; matched dispositions as main results; patient-execution / \(p=qf\) secondary; frac-logit/quintile/CRSP tables removed from main text; cost sensitivities to appendix. Anand pages corrected to 459–488. Compiled `paper/essay.pdf` (10 pp). Created `submission/` with `essay.pdf` and minimal `replication/` (public-data path only). **Not pushed** pending user instruction.

## 2026-11-30 — Final wording safeguard before submit

Venue disposition table caption (and related FAQ 30 sentences): “Unresolved” = neither reported executed nor cancelled by the regular-hours cutoff — not “operationally outstanding.” Essay otherwise frozen; no new analysis. Audit commit `b0c300e` is on the private GitHub remote.

## 2026-11-30 — Post-audit stance (submit without causal claim)

Assessment after audit: 96% IEX unresolved is a **reproducible reporting discrepancy**; DAY-expiration / cancel coding is plausible but unconfirmed; worse IEX execution quality and Rule 605 violation are **not** established. Essay stays frozen. Central claim kept as matched, robust cross-venue disparity in reported dispositions—not a proven mechanism. Optional clarification email drafted: `docs/iex_email_rule605_methodology.md` → `regulation@iextrading.com`. Reply not required for submission. Audit commit `b0c300e` pushed to private GitHub for independent inspection.

## 2026-11-30 — Independent raw-file audit (pre-submission)

Paused essay edits. `src/raw_file_audit.py` re-downloaded IEX/NYSE Aug–Sep into `audit_independent/` (SHA match), streamed 55-field text without preprocess imports. Committed `field_reconciliation_nmlo.csv` **exact match** after dropping pandas `NA`-sentinel ticker rows (literal symbol `NA`; ~0.002% of Aug C; does not change \(u\)). IEX summary CSV cannot reconcile disposition totals. Non-IOC residuals high / IOC near zero on IEX; NYSE `LNNNN` almost all cancelled. AAPL/MSFT/SPY cells show the same pattern. FAQ 30 allows uncancelled EOD remainder—DAY-expiration coding remains the leading interpretive risk. Write-up: `docs/raw_file_audit.md`. **No essay changes.**

## 2026-11-30 — Version 9 frozen (submission)

Freeze at `48777a6`. Provisional 92/100 assessment; no further research/revisions. Full reproduce pipeline + pytest (8 passed) verified against that commit. Submission PDF: `paper/essay.pdf` (17 pp). Private GitHub backup only.

## 2026-11-30 — Version-9 polish (assessment fixes)

Abstract distinguishes stock–month 99.8% vs +OrderSize 98.9%. Title: *Measuring Patient Execution*. Midpoint frac-logit columns framed as conditional-on-observed-execution. VW Δu uses \(C_{\mathrm{IEX}}+C_{\mathrm{peer}}\); 400 stock-clustered bootstrap draws documented in text/table. `\FloatBarrier` before App.~C. Figure: matched IEX–NYSE Δu histogram.

## 2026-11-30 — Matched-stock comparability pivot

Strategic emphasis: cross-venue Rule 605 comparability, not “patience loses.” `src/matched_venue_gap.py`: same stock–month (and +OrderSize) IEX vs NYSE/Arca; median Δu ≈ 0.99, IEX higher in ≈99.8% of pairs; VW Δu ≈ 0.96 with bootstrap CI excluding 0; top-10 symbols only 4.1% of IEX U; u–rel_fill corr 0.34. Essay reorganized: matched table as main result; unresolved wording; regulatory vs investor estimands; break-evens as secondary illustration.

## 2026-11-29 — Journal-style rewrite and project organize

`paper/essay.tex` rewritten toward article structure: contribution-led abstract/intro, related literature, regulatory design, data (IEX/NYSE/Arca), framework, results, identification, conclusion. Keywords added; course-slide voice reduced; ARCA in venue table; limitations cleaned. `README.md` points to the submission PDF and reproduce commands. No new estimates; no TAQ/Alpaca \(C_n\).

## 2026-11-29 — Bocconi has no 2026 TAQ (browser confirm)

WRDS Subscribed Products: no `taqm_2026` / `taqm_common`; samples only. Intraday Indicators unusable without TAQ. `doe_all` (Rule 605 on WRDS) and MIDAS are subscribed; MIDAS still cannot give \(C_n\). Draft library email saved as `docs/library_email_draft.md` (To: infobiblio@unibocconi.it, CC Rindi). Not sent from this project.

## 2026-11-29 — ARCA third venue

Detailed zips are at `https://public.s3.com/rule605/nyse/ARCX202608.zip` (and 202609), same folder as XNYS. Round-lot NMLO: exec 0.016, cancel 0.984, residual ≈ 0. Cm = 21.0 bp, Cf = 16.7 bp, print benchmark 0.038. No interior p* at Cn=20 because Cm > 20; recorded fill rejects once Cn > Cm. TAQ / Intraday Indicators still unavailable without a Bocconi subscription change.

## 2026-11-29 — Essay update: size, equal weight, rechecks

October IEX re-download is still 3,266,101 bytes and still contains `V_202603.dat`. EDGA Aug–Oct still HTTP 403. Other NYSE Group S3 paths were not found from simple URL guesses; primary XNYS remains the second venue. Equal-weight symbol averages on IEX give Cm ≈ 78 bp and a negative Cf (thin names dominate); share-weight stays primary. Notional size buckets with an interior break-even at Cn=20 all reject on the recorded fill (IEX and NYSE from the \$1,000 bucket up). Essay dated 29 November 2026; abstract, size/equal-weight subsection, limitations, and conclusion updated. Tables: `equal_weight_breakeven.csv`, `breakeven_by_order_size.csv`.

## 2026-11-29 — WRDS pull and CRSP robustness

Pulled everything useful on the account into gitignored `data/wrds/`: CRSP lag (10,686 rows; 10,668 unique tickers), MIDAS December 2025 (185,830 day-rows; 8,469 tickers on 31 Dec), and sample-TAQ table inventories. Ticker join to the IEX panel: 10,056 of 13,424 symbols (75%). Break-evens by Dec-2025 size and closing-spread quintiles are in `results/tables/decision_by_crsp_size.csv` and `decision_by_crsp_closing_spread.csv`. On the recorded fill, every interior cell still rejects patience at \(C_n=20\). Large-cap break-even is \(p^{*}=0.74\) against a 0.46% fill; tightest closing-spread group needs 0.89 against 0.44%. Essay section and figure added. MIDAS is stored for documentation only and is not used in estimates (ends before the sample).

## 2026-11-28 — What the low fill is not

The criticism that “waiting loses” is already known is right about the logic and wrong about the measurement. The essay now says so on the first page. Round-lot executable non-marketable orders, August and September 2026: IEX’s capped regular-way print benchmark is 0.871 of covered shares and the venue’s own executions are 0.0034. NYSE’s benchmark is 0.063 against an own-execution share of 0.027. Share-weighted realized spreads at 50 ms, 1 s, 15 s, 1 min, and 5 min give \(p^{*}(20)\) of 0.24, 0.26, 0.32, 0.34, and 0.33 at IEX, and 0.48, 0.50, 0.54, 0.55, and 0.56 at NYSE. The recorded fill is below \(p^{*}\) at every horizon. The pooled IEX 50 ms spread is slightly negative because of the sub-dollar cell already set aside. A recorded fill above those break-evens, about a third of shares at IEX and about half at NYSE, would reverse the comparison. No waiting cost was estimated.

## 2026-11-28 — Abstract, implications, conclusion

`paper/manuscript.md` now answers the question in a conclusion. NYSE’s observed conditional fill rejects patience when the stated missing-trade cost exceeds about 12 basis points. IEX’s open residual leaves the same decision as a region. The regulatory section states what an added field would identify and what it would not recover. EDGA remains unavailable. No new estimates were computed.

## 2026-12-04 — Realized-spread path pilot (no essay rewrite)

Question tested: do matched patient (LNNNN) and marketable IOC (LYNYN) executions show different post-trade realized-spread paths, and does that gap vary with liquidity?

Design (script `src/rs_path_pilot.py`; outputs only under `results/pilot/`):
- Match round-lot cells on venue, month, Symbol, OrderSize where both order types have executions and non-missing RS at 50 ms and 5 min.
- Primary outcome \(\Delta RS = RS_{5min}-RS_{50ms}\); also full five-horizon profiles.
- Price filters: full sample, symbol-month mid \(\ge \$1\), mid \(\ge \$5\).
- IEX primary (processed panel quintiles); NYSE independent (quintiles rebuilt from marketable quoted %).
- August and September separate and pooled.
- Share-weighted means with stock-clustered bootstrap CIs (400 draws, seed 6052026). Pair weight = NMLO executed + IOC executed.
- Sign convention recorded in `results/pilot/tables/sign_convention_check.csv`: positive RS is a cost to the reported order (Rule 600 buy/sell definition). Positive \(\Delta RS\) means the later midpoint moved against that order relative to the 50 ms mark.
- Essay (`paper/essay.tex` / submission PDF) not modified; existing `results/tables` empirical outputs not overwritten.

Main matched results (IEX, all months, mid \(\ge \$1\), pair weights):
- Q1–Q4: NMLO \(\Delta RS\) positive and rising with illiquidity; IOC \(\Delta RS\) negative and more negative with illiquidity; \(\Delta\Delta RS=\Delta RS_{NMLO}-\Delta RS_{IOC}\) positive with CIs excluding 0.
- Magnitudes (bps): Q1 1.7 [1.0, 2.6]; Q2 8.7 [5.4, 11.2]; Q3 18.2 [3.6, 30.1]; Q4 33.1 [17.7, 45.6]; Q5 26.7 [−7.7, 60.4] (CI includes 0).
- Same qualitative Q1–Q4 pattern in August and September separately. IEX Q5 flips across months (Aug NMLO \(\Delta RS\) −16.7; Sep +20.9).
- NYSE mid \(\ge \$1\): same sign pattern, smaller magnitudes, Q1–Q5 CIs exclude 0 (Q4 \(\Delta\Delta RS\) ≈ 7.3 bps).
- \$5 filter: Q1–Q2 stable; IEX Q3 NMLO \(\Delta RS\) collapses toward 0; Q4–Q5 magnitudes move. Pattern is directionally alive but composition-sensitive in thinner names.
- Selection: matching retains nearly all NMLO executed shares under the mid\(\ge\$1\) filter; matched vs all-executed \(\Delta RS\) levels are almost identical. Matching does not create the pattern. Matched IOC cells are larger on average (higher mean log executed size).
- Profile levels matter for interpretation: IOC \(\Delta RS<0\) is largely decay from a high positive 50 ms RS toward a smaller (often negative) 5 min RS. IEX NMLO Q5’s large positive \(\Delta RS\) is partly a climb out of a deeply negative 50 ms RS, not a simple “picked-off” level story.

Limitations kept explicit:
- Conditional on execution; order type is chosen; not causal.
- Realized spread \(\neq\) pure adverse selection (inventory, temporary impact, fees, volatility).
- \(\Delta RS\) is a change in a post-trade midpoint benchmark path, not an execution-cost level.
- Venue and price-filter magnitudes differ; IEX illiquid cells remain noisy.

Pilot verdict for the research-question choice: **do not pivot the submission essay.** The opposite-path pattern is real for Q1–Q4 after matching, but the economic narrative is weaker than hoped once levels, IOC mean-reversion, Q5 instability, and NYSE compression are faced. The frozen matched-disposition essay remains the more distinctive, defensible submission; this pilot is archived as a possible extension, not a replacement.

## 2026-12-04 — Integrate RS-path pilot as Section 5.1 (no question change)

Kept the research question and matched-disposition primary result. Expanded Section 5 into (5.1) matched \(\Delta RS\) post-trade evidence and (5.2) partial identification / break-evens. Added one IEX mid\(\ge\$1\) five-row table (Q1--Q5 with CIs); no new main-text figures. Abstract, roadmap, and conclusion updated to the joint reading: reports informative after execution, incomplete before. Date set to 4 December 2026. Compiled `paper/essay.pdf` to **11 pages**; synced `submission/essay.pdf`. Pilot outputs remain under `results/pilot/` and `src/rs_path_pilot.py`. Not pushed.

## 2026-12-04 — Three pre-submit wording/layout fixes

(1) Softened intro: reported disposition differences raise interpretation questions (no claim that comparable objects ``fail''). (2) Conclusion: contrast ``partly driven by declining marketable IOC realized spreads'' (no identified mean reversion). (3) Merged appendix sections, trimmed end matter, slightly smaller figures; compiled to **10 pages**. Synced `submission/essay.pdf`. Not pushed.

## 2026-12-05 — Restyle as course report

Rewrote `paper/essay.tex` as a report rather than a journal article: full name Alejo Francisco Cagliolo; removed exchange-student line; plainer voice; dropped FAQ-number stacking, course-slide citations, python/file asides, and the bottom appendix; folded cost thresholds into the patient-execution section; slimmed references to five items actually used. Synced `submission/essay.pdf` (8 pages). Not pushed.

## 2026-12-05 — Stronger framing + clearer matched-gap figure

Replaced the near-spike histogram with matched medians plus share of pairs by gap size. Rewrote report prose to present the disposition gap as a venue-level same-day reporting difference (leading reading: end-of-day resting / DAY-style treatment) rather than a repeated ``unknown mechanism'' limitation. References checked (Anand et al. RoF 2026, 459-488). Compiled 8-page PDF; synced submission.

## 2026-12-05 — Structural rewrite: RS main, disposition as caveat

Retitled to *Patient Execution and Post-Trade Price Dynamics under the Revised SEC Rule 605*. Main question is matched post-trade \(\Delta RS\) by liquidity; Table of matched \(\Delta RS\) and five-horizon profiles are the centerpiece; month/NYSE/\$5 robustness condensed; break-evens removed; 96% disposition gap reduced to a short measurement caution. New figures: `matched_delta_rs_main.png`, `matched_rs_profiles_main.png`. Compiled and synced submission PDF.

## 2026-12-05 — Four pre-submit fixes on RS-centered report

(1) Explicit Q4 \$5-filter magnitude drop 33.1 to 14.7 bps; direction more robust than size. (2) Matching does not equate execution times, side, or unobserved conditions. (3) Fees removed from midpoint-movement list; informed trading / temporary impact / inventory / market moves. (4) Added SEC FAQs (1 Apr 2026) and Release 34-103939; footnote on adjusted RS observation times. Synced submission PDF.

## 2026-12-05 — Spread-scaled pilot + interpretive essay update

Phase 1 audit: RS sign/fees/halt footnote already sound; matching selection caveats present; Q4 \$5 sensitivity already stated. Phase 2: `src/rs_spread_scaled_pilot.py` builds cell-level \(G=\Delta\Delta RS/\text{IOC quoted bps}\). IEX mid\(\ge\$1\): G ≈ 0.42, 0.83, 0.80, 0.77, 0.33 (Q1–Q5); steep raw bps gradient flattens after scale. Recommendation: include as limitation. Essay robustness/conclusion updated; synced PDF.

## 2026-12-05 — Two final wording fixes

(1) Spread-scaled \(G\): cell-level ratio then weighted average; framed as scale-adjusted descriptive check, not independent liquidity test. (2) Close/halt footnote: adjusted observation times may apply; monthly aggregates cannot isolate those cases (no unsupported robustness claim). Synced submission PDF.

## 2026-12-05 — Interpretation polish; keep RS essay

Decision after odd-lot / midpoint / speed-quality pilots: retain realized-spread report as sole submission content; archive those three experiments as independent exercises (do not fold into the essay). Strengthened (1) economic intuition for opposite RS paths, (2) matching/selection, mid-$5, and G as average-of-ratios scale check, (3) disposition as measurement caution only, not IEX quality. Synced submission PDF.

## 2026-12-05 — Adversarial review follow-ups

Fixed Aug Q1 CI rounding ([0.05, 2.19]); clarified mid≥$5 Q1 identical because all Q1 clear $5; named LNNNN/LYNYN and empty ES/quoted for NMLO; stated within-month quintile cuts. Core RS algebra/signs/weights/G already clean.

## 2026-12-05 — Rule 605 data inventory recheck

Local usable revised detailed files remain IEX and NYSE/Arca **August–September 2026** only.

Live recheck of IEX `IEXG_202610.zip`: still 3,266,101 bytes, still contains legacy `V_202603.dat` (26 fields, month code 202603). IEX `202611`/`202612` return HTTP 403 (not posted). IEX page lists through October 2026; no November file yet (due by end of December under 605(a)(6)).

NYSE Group S3 now has real October 2026 detailed zips (`XNYS202610.zip`, `ARCX202610.zip`, posted 2026-11-30). Downloaded for archive. Cannot yet extend the **primary** IEX matched sample with October without a valid IEX revised file; using NYSE-only October would be a robustness add-on, not a sample expansion of the main design.

## 2026-12-05 — Sign-correct economic interpretation

Replaced temporary-impact-unwinding story with reported-order sign convention: declining marketable RS = midpoint continuation favoring liquidity demand; rising passive RS = midpoint move against the resting side. Abstract leads with opposite-path + G findings; limitations consolidated; bibliography without bullets. Numbers unchanged. Synced submission PDF.

## 2026-12-05 — Final two presentation fixes

(1) Bibliography/float spacing tightened; figures slightly narrower; document now 6 pages (no empty last page; body font unchanged). (2) Section 2: NMLO coverage begins at executability, not a blanket Rule 605 claim. Submission PDF synced. Stop editing.

## 2026-12-05 — Sign-asymmetry and weight robustness

Diagnostic `sign_side_and_weight_robustness.csv`: matched IEX mid≥$1, Σ(ΔRS_NMLO+ΔRS_IOC) is about -0.5 bps (Q1) and -9.7 (Q4), so |IOC| > |NMLO| (not a pure opposite-side mirror). Equal-weight ΔΔRS ≈ 1.0 / 8.6 in Q1/Q4; min-exec ≈ 1.6 / 27.5. Essay updated: mechanical sign alternative stated, asymmetry as contribution, Rindi (2008) informed LP caveat, balanced weights. Synced PDF.

## 2026-12-05 — Soften mirror-test identification claim

Removed language that the opposite-side mirror is ruled out. Unequal magnitudes framed as descriptive asymmetry across distinct executed populations; may still reflect signing/timing/selection. Weight robustness: direction vs magnitude distinguished; equal/min-exec Q1–Q4 CIs added (all exclude 0). Synced PDF.
