"""Version-4 polish: sign-adjusted Cf scenarios + three-venue dual benchmarks."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.revision_tables import classify

TABLES = Path("results/tables")

VENUES = [
    ("IEX", 15.141360479125101, 5.809957288651192, 0.0034213916114085394, 0.07881317043762104),
    ("NYSE", 11.90128803995885, 5.249777894463654, 0.027154159980206222, 0.05381634632802033),
    ("Arca", 21.04331507388243, 16.734387649472065, 0.0159224049164834, 0.063611),
]


def sign_adjusted_sensitivity(cn: float = 20.0) -> pd.DataFrame:
    """Alternative passive-cost calibrations treating positive RS as LP compensation."""
    rows = []
    for venue, cm, rs, f, fm in VENUES:
        specs = [
            ("reported_rs_as_Cf", rs),
            ("half_rs_as_Cf", rs / 2),
            ("negative_half_rs", -rs / 2),
            ("negative_full_rs", -rs),
            ("cf_zero", 0.0),
        ]
        for label, cf in specs:
            cell = classify(cm, cf, cn, f, fm)
            cell["venue"] = venue
            cell["cf_scenario"] = label
            cell["reported_rs"] = rs
            rows.append(cell)
    return pd.DataFrame(rows)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    out = sign_adjusted_sensitivity()
    out.to_csv(TABLES / "sign_adjusted_cf_sensitivity.csv", index=False)
    cols = [
        "venue",
        "cf_scenario",
        "cm",
        "cf",
        "f",
        "fm",
        "pstar_certain",
        "pstar_uncertain",
        "reject_recorded_vs_certain_take",
        "reject_recorded_vs_uncertain_ioc",
        "ordering_holds",
        "note",
    ]
    print(out[[c for c in cols if c in out.columns]].to_string(index=False))


if __name__ == "__main__":
    main()
