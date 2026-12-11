# Replication materials (public Rule 605)

These materials reproduce the essay’s **central** empirical results from publicly available revised Rule 605 detailed reports (August–September 2026).

## Requirements

- Python 3.10+ recommended (developed on 3.14)
- `pip install -r requirements.txt` (pandas, numpy, requests, matplotlib; `wrds` is unused for the core public-data path)

## Data (not redistributed)

Place zip files under `data/raw/rule605/` as documented in `data_sources.md`, then run commands from **this** `replication/` directory (so relative paths `data/` and `results/` resolve here).

```text
data/raw/rule605/iex/IEXG_202608.zip
data/raw/rule605/iex/IEXG_202609.zip
data/raw/rule605/nyse/XNYS202608.zip
data/raw/rule605/nyse/XNYS202609.zip
data/raw/rule605/nyse_group/ARCX202608.zip
data/raw/rule605/nyse_group/ARCX202609.zip
```

## Core entry point

```bash
cd replication
python run_core.py
```

This runs, in order:

1. Field reconciliation (`v5_polish.field_reconciliation` path via `python -m src.v5_polish` subset is heavy; `run_core.py` calls the matched gap and a light recon)
2. Matched stock–month / order-size gaps (`python -m src.matched_venue_gap`)
3. Optional independent raw audit (`python -m src.raw_file_audit`) if audit downloads are desired

Committed reference outputs are under `results/main_tables/` and `results/figures/`. Fresh runs write to `results/tables/` and `results/figures/` (created as needed).

## Mapping to the essay

| Essay object | File |
|---|---|
| Exact \(C,X,K,U\) | `results/main_tables/field_reconciliation_nmlo.csv` |
| Aggregate IEX/NYSE dispositions | `results/main_tables/iex_nyse_round_lot_comparison.csv` |
| Matched \(\Delta u\) table | `results/main_tables/matched_unresolved_gap.csv` |
| Three-venue bar chart | `results/figures/three_venue_nmlo_disposition.png` |
| Matched-gap histogram | `results/figures/matched_unresolved_gap_hist.png` |
| Independent audit totals | `results/main_tables/raw_audit_lnnnn_totals.csv` |

## Restricted / optional

CRSP robustness in the development repository requires a WRDS extract and is **not** required to reproduce the central matched-venue finding. Credentials and CRSP files are not included.
