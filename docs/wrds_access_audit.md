# WRDS access audit

Checked on 27 November 2026 and re-checked on 29 November 2026 with the Python `wrds` library. A local PostgreSQL password file authenticates to `wrds-pgdata.wharton.upenn.edu`. No credential is stored in this repository. The account can see 275 libraries. The subscription does not include every WRDS product, and it does not include the 2026 dates this project needs for intraday data. Re-check: zero libraries with `2026` in the name; full `taqm_*` / Intraday Indicators absent; CRSP and MIDAS still have zero rows on or after 2026-01-01. Lagged CRSP as of 2025-12-31 was extracted to `data/wrds/` (gitignored).

Browser check of WRDS **Subscribed products** (29 November 2026): Bocconi has `taqsamp_all` / `taqmsamp_all`, `doe_all` (SEC Rule 605 on WRDS), and `wrdssec_midas`, but **not** `taqm_2026`, earlier `taqm_*`, monthly TAQ, `taqm_common`, or `wrdsapps_link_crsp_taqm`. Intraday Indicators appears on the dashboard but the millisecond form says no institutional access and requires `taqm_common`. Request email: `docs/library_email_draft.md` → `infobiblio@unibocconi.it`, CC `barbara.rindi@unibocconi.it`.

## What the account contains

| Product | Library or table actually present | Coverage found | Use for this project |
|---|---|---|---|
| CRSP daily stock, legacy | `crsp.dsf`, `crsp.msf` | Through 2024-12-31 | No 2026 overlap |
| CRSP daily stock, current | `crsp.stkdlysecuritydata` | Through 2025-12-31. Columns include `dlyprc`, `dlycap`, `dlyvol`, `dlyret`, `dlybid`, `dlyask` | Lagged size and closing-quote controls only |
| CRSP security names | `crsp.stksecurityinfohist` | Ticker and exchange history by `permno` | Needed for any lagged merge. Join not yet validated. |
| NYSE TAQ | `taqsamp`, `taqmsamp` | Sample days in January 2008, February 2009, and October 2021 | Cannot measure 2026 NBBO, spreads, or waiting-cost distributions |
| TAQ–CRSP link | `wrdsapps_link_crsp_taq.tclink` | 1993-01-31 through 2014-12-31 | Stale. There is no current link table on this account. |
| WRDS Intraday Indicators | No library with this name, and no `taqm` schema | Not subscribed | Unavailable |
| SEC Rule 605 on WRDS | No table whose name matches Rule 605 or execution-quality statistics | Not present | Public exchange files are the source |
| SEC MIDAS | `wrdssec_midas.security` and `midas.security` | 2012-01-03 through 2025-12-31. Includes cancel-to-trade, odd-lot, and hidden-volume fields. | Ends before the sample. Optional historical context only. |

`crsp.stkdlysecuritydata` is the only WRDS table that materially improves the paper, and only as a predetermined characteristic. A closing bid-ask on 31 December 2025 is eight months before the Rule 605 window. It can support a size or coarse liquidity control. It is not a substitute for the course's duration-weighted intraday quoted spread, and it cannot calibrate August 2026 waiting costs.

The query template is `queries/crsp_lagged_characteristics.sql`. Any extracted CRSP file stays out of the public repository.

## What this does to the design

Liquidity groups in the main analysis will be formed from percentage quoted spreads, or percentage effective spreads, on marketable orders inside the Rule 605 file. Those are share-weighted execution-time NBBO widths for IEX's executed marketable flow.

TAQ-informed distributions of one-second through five-minute midpoint moves are not available on this account. The sensitivity analysis will therefore use stated cost scenarios, with realized-spread profiles from Rule 605 as the observed post-execution evidence. If the business school can add TAQ or a later CRSP vintage before the draft, the lagged controls and the waiting-cost scenarios can be updated. The paper does not depend on that access. The unidentified object, the share of submitted passive orders that never become executable, is not in TAQ either.
