"""Core public-data replication for the essay's main tables and matched gap.

Run from the replication/ directory after placing Rule 605 zips under data/raw/.
Does not require WRDS/CRSP or a prebuilt parquet panel.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    missing = []
    needed = [
        ROOT / "data/raw/rule605/iex/IEXG_202608.zip",
        ROOT / "data/raw/rule605/iex/IEXG_202609.zip",
        ROOT / "data/raw/rule605/nyse/XNYS202608.zip",
        ROOT / "data/raw/rule605/nyse/XNYS202609.zip",
        ROOT / "data/raw/rule605/nyse_group/ARCX202608.zip",
        ROOT / "data/raw/rule605/nyse_group/ARCX202609.zip",
    ]
    for path in needed:
        if not path.exists():
            missing.append(str(path.relative_to(ROOT)))
    if missing:
        print("Missing raw zips (see data_sources.md):")
        for m in missing:
            print(" ", m)
        sys.exit(1)

    tables = ROOT / "results" / "tables"
    figures = ROOT / "results" / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    # Reconciliation only (avoids frac-logit / CRSP paths in v5_polish.main).
    sys.path.insert(0, str(ROOT))
    from src.v5_polish import field_reconciliation

    recon = field_reconciliation()
    recon.to_csv(tables / "field_reconciliation_nmlo.csv", index=False)
    print("Wrote", tables / "field_reconciliation_nmlo.csv")

    print("RUN python -m src.matched_venue_gap")
    subprocess.check_call([sys.executable, "-m", "src.matched_venue_gap"], cwd=ROOT)

    print("Done. Compare results/tables/ to results/main_tables/.")
    print("Optional: python -m src.raw_file_audit for an independent re-extract.")


if __name__ == "__main__":
    main()
