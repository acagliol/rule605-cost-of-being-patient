"""Version-5 polish: field reconciliation, critical Cn, frac-logit robustness, CRSP appendix table."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

TABLES = Path("results/tables")
PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")

SPECS = [
    ("IEX", Path("data/raw/rule605/iex/IEXG_202608.zip"), 202608),
    ("IEX", Path("data/raw/rule605/iex/IEXG_202609.zip"), 202609),
    ("NYSE", Path("data/raw/rule605/nyse/XNYS202608.zip"), 202608),
    ("NYSE", Path("data/raw/rule605/nyse/XNYS202609.zip"), 202609),
    ("Arca", Path("data/raw/rule605/nyse_group/ARCX202608.zip"), 202608),
    ("Arca", Path("data/raw/rule605/nyse_group/ARCX202609.zip"), 202609),
]


def _text_bytes(path: Path) -> bytes:
    with zipfile.ZipFile(path) as outer:
        name = next(item for item in outer.namelist() if item.lower().endswith((".txt", ".zip")))
        payload = outer.read(name)
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(BytesIO(payload)) as inner:
                inner_name = next(item for item in inner.namelist() if item.lower().endswith(".txt"))
                payload = inner.read(inner_name)
    return payload


def load_detailed(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_text_bytes(path)), sep="|")
    frame["Symbol"] = frame["Symbol"].fillna("").astype(str).str.strip()
    return frame.loc[frame["Symbol"].ne("")].copy()


def field_reconciliation() -> pd.DataFrame:
    """U = C - X_receiving - X_away - K for round-lot LNNNN."""
    rows = []
    for venue, path, month in SPECS:
        raw = load_detailed(path)
        nmlo = raw.loc[raw["LotSizeFlag"].eq("ROUND") & raw["OrderType"].eq("LNNNN")]
        c = float(nmlo["CvrdOrderQty"].fillna(0).sum())
        x_own = float(nmlo["CvrdOrderExctdQty"].fillna(0).sum())
        x_away = float(nmlo["CvrdOrderExctdAwayQty"].fillna(0).sum())
        k = float(nmlo["CvrdOrderCnclQty"].fillna(0).sum())
        u = c - x_own - x_away - k
        rows.append(
            {
                "venue": venue,
                "month": month,
                "field_C": "CvrdOrderQty",
                "field_X_receiving": "CvrdOrderExctdQty",
                "field_X_away": "CvrdOrderExctdAwayQty",
                "field_K": "CvrdOrderCnclQty",
                "C": c,
                "X_receiving": x_own,
                "X_away": x_away,
                "K": k,
                "U": u,
                "U_share": u / c if c else np.nan,
                "X_own_share": x_own / c if c else np.nan,
                "X_away_share": x_away / c if c else np.nan,
                "K_share": k / c if c else np.nan,
                "away_over_exec": x_away / (x_own + x_away) if (x_own + x_away) else np.nan,
            }
        )
    return pd.DataFrame(rows)


def critical_cn(cm: float, cf: float, f: float, fm: float) -> float:
    """Cn above which recorded f loses to uncertain IOC (both miss pay Cn)."""
    if fm <= f:
        return np.nan
    return (fm * cm - f * cf) / (fm - f)


def critical_cn_table() -> pd.DataFrame:
    venues = [
        ("IEX", 15.141360479125101, 5.809957288651192, 0.0034213916114085394, 0.07881317043762104),
        ("NYSE", 11.90128803995885, 5.249777894463654, 0.027154159980206222, 0.05381634632802033),
        ("Arca", 21.04331507388243, 16.734387649472065, 0.0159224049164834, 0.063611),
    ]
    rows = []
    for venue, cm, rs, f, fm in venues:
        scenarios = [
            ("reported_rs", cm, rs),
            ("half_effective_full_cf", cm / 2, rs),
            ("cf_zero", cm, 0.0),
            ("cf_neg_half_rs", cm, -rs / 2),
            ("cf_neg_full_rs", cm, -rs),
        ]
        for label, cm_use, cf_use in scenarios:
            cn_u = critical_cn(cm_use, cf_use, f, fm)
            cn_cert = (cm_use - f * cf_use) / (1 - f) if f < 1 else np.nan
            rows.append(
                {
                    "venue": venue,
                    "scenario": label,
                    "cm": cm_use,
                    "cf": cf_use,
                    "f": f,
                    "fm": fm,
                    "cn_crit_uncertain_ioc": cn_u,
                    "cn_crit_certain_take": cn_cert,
                    "reject_at_cn20_uncertain": bool(np.isfinite(cn_u) and 20 > cn_u),
                }
            )
    return pd.DataFrame(rows)


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-8, 1 - 1e-8)
    return np.log(p / (1 - p))


def fractional_logit(y: np.ndarray, x: np.ndarray, symbols: np.ndarray, names: list[str]) -> pd.DataFrame:
    """Bernoulli quasi-likelihood fractional logit via IRLS; symbol-clustered SE."""
    n, k = x.shape
    beta = np.zeros(k)
    for _ in range(80):
        eta = x @ beta
        mu = 1 / (1 + np.exp(-eta))
        mu = np.clip(mu, 1e-8, 1 - 1e-8)
        w = mu * (1 - mu)
        z = eta + (y - mu) / w
        sw = np.sqrt(w)
        beta_new, *_ = np.linalg.lstsq(x * sw[:, None], z * sw, rcond=None)
        if np.max(np.abs(beta_new - beta)) < 1e-8:
            beta = beta_new
            break
        beta = beta_new
    mu = 1 / (1 + np.exp(-(x @ beta)))
    mu = np.clip(mu, 1e-8, 1 - 1e-8)
    # score contribution per obs: x_i * (y_i - mu_i)
    meat = np.zeros((k, k))
    for sym in np.unique(symbols):
        idx = symbols == sym
        score = x[idx].T @ (y[idx] - mu[idx])
        meat += np.outer(score, score)
    # bread = (X' W X)^-1 with W=diag(mu(1-mu)) for Bernoulli QL
    w = mu * (1 - mu)
    xtwx = (x * w[:, None]).T @ x
    bread = np.linalg.inv(xtwx)
    vcov = bread @ meat @ bread
    se = np.sqrt(np.diag(vcov))
    # pseudo R2 on [0,1] scale
    ss_res = ((y - mu) ** 2).sum()
    ss_tot = ((y - y.mean()) ** 2).sum()
    r2 = 1 - ss_res / ss_tot
    return pd.DataFrame(
        {
            "term": names,
            "coef": beta,
            "se_cluster_symbol": se,
            "t": beta / se,
            "n": n,
            "n_symbols": len(np.unique(symbols)),
            "mean_exec_share": float(y.mean()),
            "r2_pseudo": r2,
            "spec": "fractional_logit",
        }
    )


def regression_robustness() -> tuple[pd.DataFrame, pd.DataFrame]:
    panel = pd.read_parquet(PANEL)
    nmlo = panel.loc[panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].eq("LNNNN")].copy()
    g = (
        nmlo.groupby(["RptDate", "Symbol"], as_index=False)
        .agg(
            executed=("executed_qty", "sum"),
            covered=("CvrdOrderQty", "sum"),
            quintile=("liquidity_quintile", "first"),
            mid=("ExctdOrderMidPtAvg", "mean"),
        )
    )
    g = g.loc[g["covered"].gt(0) & g["quintile"].notna()].copy()
    g["exec_share"] = g["executed"] / g["covered"]
    g["log_covered"] = np.log(g["covered"])
    g["log_mid"] = np.log(g["mid"].clip(lower=0.01))
    g["q2"] = (g["quintile"] == 2).astype(float)
    g["q3"] = (g["quintile"] == 3).astype(float)
    g["q4"] = (g["quintile"] == 4).astype(float)
    g["q5"] = (g["quintile"] == 5).astype(float)
    g["sep"] = (g["RptDate"] == 202609).astype(float)

    def pack(frame: pd.DataFrame, with_log_cov: bool, with_price: bool, label: str) -> pd.DataFrame:
        cols = [np.ones(len(frame)), frame["q2"], frame["q3"], frame["q4"], frame["q5"], frame["sep"]]
        names = ["const", "Q2", "Q3", "Q4", "Q5", "September"]
        if with_log_cov:
            cols.insert(-1, frame["log_covered"])
            names.insert(-1, "log_covered")
        if with_price:
            use = frame.loc[frame["mid"].notna()].copy()
            cols = [np.ones(len(use)), use["q2"], use["q3"], use["q4"], use["q5"], use["sep"]]
            names = ["const", "Q2", "Q3", "Q4", "Q5", "September"]
            if with_log_cov:
                cols.insert(-1, use["log_covered"])
                names.insert(-1, "log_covered")
            cols.insert(-1, use["log_mid"])
            names.insert(-1, "log_mid")
            x = np.column_stack(cols)
            out = fractional_logit(use["exec_share"].to_numpy(), x, use["Symbol"].to_numpy(), names)
            out["spec"] = label
            out["n"] = len(use)
            return out
        x = np.column_stack(cols)
        out = fractional_logit(frame["exec_share"].to_numpy(), x, frame["Symbol"].to_numpy(), names)
        out["spec"] = label
        return out

    with_mid = g.loc[g["mid"].notna()].copy()
    parts = [
        pack(g, True, False, "fraclogit_baseline"),
        pack(with_mid, True, False, "fraclogit_baseline_common_mid_sample"),
        pack(g, True, True, "fraclogit_plus_logmid"),
        pack(g.loc[g["mid"].isna() | (g["mid"] >= 1)].copy(), True, False, "fraclogit_excl_subdollar"),
    ]
    reg = pd.concat(parts, ignore_index=True)

    # CRSP compact for essay appendix
    size = pd.read_csv(TABLES / "decision_by_crsp_size.csv")
    spread = pd.read_csv(TABLES / "decision_by_crsp_closing_spread.csv")
    crsp_rows = []
    for table, name in ((size, "size"), (spread, "closing_spread")):
        for _, r in table.iterrows():
            cm, cf, f, fm = float(r["cm_bps"]), float(r["cf_bps"]), float(r["f_low"]), float(r["marketable_ioc_fill"])
            ordering = cf < cm < 20
            pstar = (20 - cm) / (20 - cf) if ordering else np.nan
            pstar_u = fm * pstar if ordering else np.nan
            crsp_rows.append(
                {
                    "sort": name,
                    "group": int(r["group"]),
                    "n_symbols": int(r["n_symbols"]),
                    "cm": cm,
                    "cf": cf,
                    "f": f,
                    "fm": fm,
                    "pstar_cert_cn20": pstar,
                    "pstar_unc_cn20": pstar_u,
                    "ordering_holds_cn20": ordering,
                    "reject_recorded_if_ordering": bool(ordering and f < pstar),
                }
            )
    crsp = pd.DataFrame(crsp_rows)
    return reg, crsp


def unrounded_anchors() -> pd.DataFrame:
    """Unrounded dual-benchmark inputs for independent checks of Cn^crit."""
    rows = []
    for venue, cm, cf, f, fm in [
        ("IEX", 15.141360479125101, 5.809957288651192, 0.0034213916114085394, 0.07881317043762104),
        ("NYSE", 11.90128803995885, 5.249777894463654, 0.027154159980206222, 0.05381634632802033),
        ("Arca", 21.04331507388243, 16.734387649472065, 0.0159224049164834, 0.063611),
    ]:
        rows.append(
            {
                "venue": venue,
                "cm": cm,
                "cf": cf,
                "f": f,
                "fm": fm,
                "cn_crit_uncertain_ioc": critical_cn(cm, cf, f, fm),
                "cn_crit_certain_take": (cm - f * cf) / (1 - f) if f < 1 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    recon = field_reconciliation()
    recon.to_csv(TABLES / "field_reconciliation_nmlo.csv", index=False)
    cn = critical_cn_table()
    cn.to_csv(TABLES / "critical_cn_thresholds.csv", index=False)
    anchors = unrounded_anchors()
    anchors.to_csv(TABLES / "unrounded_breakeven_inputs.csv", index=False)
    reg, crsp = regression_robustness()
    reg.to_csv(TABLES / "nmlo_fill_fraclogit_robustness.csv", index=False)
    crsp.to_csv(TABLES / "crsp_appendix_compact.csv", index=False)

    print("RECONCILIATION")
    print(
        recon[
            ["venue", "month", "C", "X_receiving", "X_away", "K", "U", "U_share", "away_over_exec"]
        ].to_string(index=False)
    )
    print("\nUNROUNDED ANCHORS")
    print(anchors.to_string(index=False))
    print("\nCRITICAL Cn")
    print(cn.to_string(index=False))
    print("\nFRAC LOGIT Q5")
    print(
        reg.loc[reg["term"].eq("Q5"), ["spec", "coef", "se_cluster_symbol", "t", "n", "r2_pseudo"]].to_string(
            index=False
        )
    )
    print("\nCRSP")
    print(crsp.to_string(index=False))


if __name__ == "__main__":
    main()
