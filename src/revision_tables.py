"""Tables that fix the assessment's methodology points.

1. Uncertain-IOC break-evens (fm * p*).
2. Sensitivity of p* to Cf, including negative Cf.
3. Decision audit when Cf < Cm < Cn fails.
4. Symbol-level descriptive regression for IEX NMLO fills.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.execution_model import (
    breakeven_against_uncertain_immediate,
    breakeven_execution_probability,
    executability_threshold,
)

TABLES = Path("results/tables")
PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
CN_GRID = (20.0, 30.0, 50.0, 100.0)


def classify(cm: float, cf: float, cn: float, f: float, fm: float | None = None) -> dict:
    """Return decision labels under both certain-take and uncertain-IOC benchmarks."""
    out = {
        "cm": cm,
        "cf": cf,
        "cn": cn,
        "f": f,
        "fm": fm,
        "ordering_holds": bool(cf < cm < cn),
    }
    if not (cf < cm < cn):
        # Outside the maintained ordering the break-even formula is not used.
        if cm >= cn and cf < cn:
            out["note"] = "completed take weakly dominated by non-execution at this Cn"
            out["reject_recorded_vs_certain_take"] = False
            out["reject_recorded_vs_uncertain_ioc"] = False
        elif cf >= cm:
            out["note"] = "passive fill weakly costlier than take; formula not applied"
            out["reject_recorded_vs_certain_take"] = True
            out["reject_recorded_vs_uncertain_ioc"] = True
        else:
            out["note"] = "ordering fails; no interior break-even"
            out["reject_recorded_vs_certain_take"] = None
            out["reject_recorded_vs_uncertain_ioc"] = None
        out["pstar_certain"] = np.nan
        out["pstar_uncertain"] = np.nan
        return out

    pstar = breakeven_execution_probability(cm, cf, cn)
    out["pstar_certain"] = pstar
    out["reject_recorded_vs_certain_take"] = f < pstar
    out["qstar_recorded"] = executability_threshold(pstar, f) if f > 0 else np.nan
    if fm is not None and 0 < fm <= 1:
        pstar_u = breakeven_against_uncertain_immediate(cm, cf, cn, fm)
        out["pstar_uncertain"] = pstar_u
        out["reject_recorded_vs_uncertain_ioc"] = f < pstar_u
        thr = (cm - f * cf) / (1 - f) if f < 1 else np.nan
        out["cn_reject_threshold_certain"] = thr
    else:
        out["pstar_uncertain"] = np.nan
        out["reject_recorded_vs_uncertain_ioc"] = None
    return out


def venue_table() -> pd.DataFrame:
    # Pooled anchors from existing comparison file + Arca CSV.
    arca = pd.read_csv(TABLES / "arca_breakeven.csv").iloc[0]
    rows = [
        ("IEX", 15.141360479125101, 5.809957288651192, 0.0034213916114085394, 0.07881317043762104),
        ("NYSE", 11.90128803995885, 5.249777894463654, 0.027154159980206222, 0.05381634632802033),
        ("Arca", float(arca["cm_bps"]), float(arca["cf_bps"]), float(arca["f_recorded"]), 0.063611),
    ]
    out = []
    for venue, cm, cf, f, fm in rows:
        for cn in CN_GRID:
            cell = classify(cm, cf, cn, f, fm)
            cell["venue"] = venue
            out.append(cell)
    return pd.DataFrame(out)


def cf_sensitivity() -> pd.DataFrame:
    """IEX and NYSE p* under alternative Cf readings at Cn=20."""
    anchors = [
        ("IEX", 15.141360479125101, 5.809957288651192, 0.0034213916114085394, 0.07881317043762104),
        ("NYSE", 11.90128803995885, 5.249777894463654, 0.027154159980206222, 0.05381634632802033),
    ]
    # Negative Cf: use marketable IOC realized as an extreme favorable passive path,
    # and also Cf=0 and the estimated NMLO realized.
    iex_ioc_rs = -1.5962591103917627
    rows = []
    for venue, cm, cf_hat, f, fm in anchors:
        candidates = {
            "estimated_nmlo_rs": cf_hat,
            "cf_zero": 0.0,
            "cf_minus_2": -2.0,
        }
        if venue == "IEX":
            candidates["ioc_realized_as_proxy"] = iex_ioc_rs
        for label, cf in candidates.items():
            cell = classify(cm, cf, 20.0, f, fm)
            cell["venue"] = venue
            cell["cf_scenario"] = label
            rows.append(cell)
    return pd.DataFrame(rows)


def crsp_audit() -> pd.DataFrame:
    size = pd.read_csv(TABLES / "decision_by_crsp_size.csv")
    spread = pd.read_csv(TABLES / "decision_by_crsp_closing_spread.csv")
    rows = []
    for table, name in ((size, "crsp_size"), (spread, "crsp_closing_spread")):
        for _, r in table.iterrows():
            cell = classify(float(r["cm_bps"]), float(r["cf_bps"]), 20.0, float(r["f_low"]), float(r["marketable_ioc_fill"]))
            cell["sort"] = name
            cell["group"] = int(r["group"])
            cell["old_reject_flag"] = bool(r.get("reject_recorded_cn20", True))
            rows.append(cell)
    return pd.DataFrame(rows)


def inference() -> pd.DataFrame:
    """Symbol-month OLS: NMLO executed share on liquidity quintile and log covered size."""
    panel = pd.read_parquet(PANEL)
    nmlo = panel.loc[panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].eq("LNNNN")].copy()
    nmlo["exec_share"] = nmlo["executed_qty"] / nmlo["CvrdOrderQty"]
    nmlo = nmlo.loc[nmlo["CvrdOrderQty"].gt(0) & nmlo["liquidity_quintile"].notna()].copy()
    # Aggregate to symbol-month
    g = (
        nmlo.groupby(["RptDate", "Symbol"], as_index=False)
        .agg(
            exec_share=("exec_share", "mean"),
            covered=("CvrdOrderQty", "sum"),
            executed=("executed_qty", "sum"),
            quintile=("liquidity_quintile", "first"),
        )
    )
    g["exec_share"] = g["executed"] / g["covered"]
    g["log_covered"] = np.log(g["covered"])
    g["q2"] = (g["quintile"] == 2).astype(float)
    g["q3"] = (g["quintile"] == 3).astype(float)
    g["q4"] = (g["quintile"] == 4).astype(float)
    g["q5"] = (g["quintile"] == 5).astype(float)
    g["sep"] = (g["RptDate"] == 202609).astype(float)

    y = g["exec_share"].to_numpy()
    x = np.column_stack(
        [
            np.ones(len(g)),
            g["q2"],
            g["q3"],
            g["q4"],
            g["q5"],
            g["log_covered"],
            g["sep"],
        ]
    )
    # OLS
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    # Stock-clustered HC: group by Symbol
    symbols = g["Symbol"].to_numpy()
    k = x.shape[1]
    meat = np.zeros((k, k))
    for sym in np.unique(symbols):
        idx = symbols == sym
        xi = x[idx]
        ui = resid[idx]
        score = xi.T @ ui
        meat += np.outer(score, score)
    bread = np.linalg.inv(x.T @ x)
    vcov = bread @ meat @ bread
    se = np.sqrt(np.diag(vcov))
    names = ["const", "Q2", "Q3", "Q4", "Q5", "log_covered", "September"]
    out = pd.DataFrame(
        {
            "term": names,
            "coef": beta,
            "se_cluster_symbol": se,
            "t": beta / se,
            "n": len(g),
            "n_symbols": g["Symbol"].nunique(),
            "mean_exec_share": g["exec_share"].mean(),
        }
    )
    return out


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    venues = venue_table()
    venues.to_csv(TABLES / "uncertain_ioc_breakeven.csv", index=False)
    sens = cf_sensitivity()
    sens.to_csv(TABLES / "cf_sensitivity.csv", index=False)
    audit = crsp_audit()
    audit.to_csv(TABLES / "decision_audit_crsp.csv", index=False)
    inf = inference()
    inf.to_csv(TABLES / "nmlo_fill_inference.csv", index=False)
    cols = [
        "venue",
        "cn",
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
    print("VENUES Cn=20")
    print(venues.loc[venues["cn"].eq(20), [c for c in cols if c in venues.columns]].to_string(index=False))
    print("\nCF SENSITIVITY")
    print(sens[[c for c in cols if c in sens.columns]].to_string(index=False))
    print("\nCRSP AUDIT (Cn=20)")
    print(audit[[c for c in ("sort", "group", "cm", "cf", "ordering_holds", "old_reject_flag", "reject_recorded_vs_certain_take", "note") if c in audit.columns]].to_string(index=False))
    print("\nINFERENCE")
    print(inf.to_string(index=False))


if __name__ == "__main__":
    main()
