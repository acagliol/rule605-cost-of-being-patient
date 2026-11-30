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
