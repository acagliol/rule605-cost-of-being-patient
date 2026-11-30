"""Final polish tables: venue sample dims, IEX remainder by month, regression table."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.execution_model import breakeven_execution_probability
from src.revision_tables import inference

TABLES = Path("results/tables")
FIGURES = Path("results/figures")
PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
IEX_RAW = Path("data/raw/rule605/iex")
NYSE_RAW = Path("data/raw/rule605/nyse")
ARCA_RAW = Path("data/raw/rule605/nyse_group")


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
    frame = frame.loc[frame["Symbol"].ne("")].copy()
    frame["executed_qty"] = frame["CvrdOrderExctdQty"].fillna(0) + frame["CvrdOrderExctdAwayQty"].fillna(0)
    frame["cancelled_qty"] = frame["CvrdOrderCnclQty"].fillna(0)
    frame["residual_qty"] = frame["CvrdOrderQty"].fillna(0) - frame["executed_qty"] - frame["cancelled_qty"]
    return frame


def venue_sample_summary() -> pd.DataFrame:
    rows = []
    specs = [
        ("IEX", IEX_RAW / "IEXG_202608.zip", 202608),
        ("IEX", IEX_RAW / "IEXG_202609.zip", 202609),
        ("NYSE", NYSE_RAW / "XNYS202608.zip", 202608),
        ("NYSE", NYSE_RAW / "XNYS202609.zip", 202609),
        ("Arca", ARCA_RAW / "ARCX202608.zip", 202608),
        ("Arca", ARCA_RAW / "ARCX202609.zip", 202609),
    ]
    for venue, path, month in specs:
        raw = load_detailed(path)
        round_lots = raw.loc[raw["LotSizeFlag"].eq("ROUND")]
        nmlo = round_lots.loc[round_lots["OrderType"].eq("LNNNN")]
        ioc = round_lots.loc[round_lots["OrderType"].eq("LYNYN")]
        covered = float(nmlo["CvrdOrderQty"].sum())
        executed = float(nmlo["executed_qty"].sum())
        cancelled = float(nmlo["cancelled_qty"].sum())
        residual = float(nmlo["residual_qty"].clip(lower=0).sum())
        rows.append(
            {
                "venue": venue,
                "month": month,
                "raw_rows": len(raw),
                "round_lot_rows": len(round_lots),
                "symbols": raw["Symbol"].nunique(),
                "nmlo_covered_shares": covered,
                "nmlo_executed_shares": executed,
                "nmlo_cancelled_shares": cancelled,
                "nmlo_uncoded_shares": residual,
                "nmlo_exec_share": executed / covered if covered else np.nan,
                "nmlo_cancel_share": cancelled / covered if covered else np.nan,
                "nmlo_uncoded_share": residual / covered if covered else np.nan,
                "ioc_covered_shares": float(ioc["CvrdOrderQty"].sum()),
                "ioc_exec_share": float(ioc["executed_qty"].sum() / ioc["CvrdOrderQty"].sum())
                if ioc["CvrdOrderQty"].sum()
                else np.nan,
            }
        )
    return pd.DataFrame(rows)


def three_venue_disposition_plot(summary: pd.DataFrame) -> None:
    pooled = (
        summary.groupby("venue", as_index=False)
        .agg(
            executed=("nmlo_executed_shares", "sum"),
            cancelled=("nmlo_cancelled_shares", "sum"),
            uncoded=("nmlo_uncoded_shares", "sum"),
            covered=("nmlo_covered_shares", "sum"),
        )
    )
    pooled["exec"] = pooled["executed"] / pooled["covered"]
    pooled["cancel"] = pooled["cancelled"] / pooled["covered"]
    pooled["uncoded_share"] = pooled["uncoded"] / pooled["covered"]
    order = ["IEX", "NYSE", "Arca"]
    pooled = pooled.set_index("venue").loc[order].reset_index()

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    x = np.arange(len(order))
    w = 0.55
    ax.bar(x, pooled["exec"], w, label="Executed", color="#2c7bb6")
    ax.bar(x, pooled["cancel"], w, bottom=pooled["exec"], label="Cancelled", color="#fdae61")
    ax.bar(
        x,
        pooled["uncoded_share"],
        w,
        bottom=pooled["exec"] + pooled["cancel"],
        label="Unresolved at regular-hours cutoff",
        color="#d7191c",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(order)
    ax.set_ylabel("Share of covered executable NMLO shares")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("Executable non-marketable disposition, Aug–Sep 2026")
    fig.tight_layout()
    fig.savefig(FIGURES / "three_venue_nmlo_disposition.png", dpi=160)
    plt.close(fig)


def discrete_region_plot() -> None:
    cm, cf = 15.141360479125101, 5.809957288651192
    f_low, f_high = 0.0034213916114085394, 0.9612207004188223
    q_grid = np.linspace(0.01, 1, 120)
    cn_grid = np.linspace(cm + 0.5, 40, 100)
    from matplotlib.colors import ListedColormap, BoundaryNorm

    Z = np.full((len(cn_grid), len(q_grid)), np.nan)
    for i, cn in enumerate(cn_grid):
        p_star = breakeven_execution_probability(cm, cf, cn)
        for j, q in enumerate(q_grid):
            if q * f_low >= p_star:
                Z[i, j] = 2  # recorded wins
            elif q * f_high < p_star:
                Z[i, j] = 0  # robust reject
            else:
                Z[i, j] = 1  # ambiguous
    cmap = ListedColormap(["#2c7bb6", "#ffffbf", "#d7191c"])
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], cmap.N)
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    im = ax.imshow(
        Z,
        origin="lower",
        aspect="auto",
        cmap=cmap,
        norm=norm,
        extent=[q_grid[0], q_grid[-1], cn_grid[0], cn_grid[-1]],
    )
    ax.set_xlabel("Unobserved executability q")
    ax.set_ylabel("Stated missing-trade cost Cn (bps)")
    ax.set_title(f"IEX completed-take region (Cm={cm:.1f}, Cf={cf:.1f})")
    cb = fig.colorbar(im, ax=ax, ticks=[0, 1, 2])
    cb.ax.set_yticklabels(["Robust rejection", "Ambiguous", "Recorded fill preferred"])
    fig.tight_layout()
    fig.savefig(FIGURES / "nmlo_decision_region.png", dpi=160)
    plt.close(fig)


def regression_table() -> pd.DataFrame:
    inf = inference()
    # Recompute R^2
    panel = pd.read_parquet(PANEL)
    nmlo = panel.loc[panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].eq("LNNNN")].copy()
    g = (
        nmlo.groupby(["RptDate", "Symbol"], as_index=False)
        .agg(executed=("executed_qty", "sum"), covered=("CvrdOrderQty", "sum"), quintile=("liquidity_quintile", "first"))
    )
    g = g.loc[g["covered"].gt(0) & g["quintile"].notna()].copy()
    g["exec_share"] = g["executed"] / g["covered"]
    g["log_covered"] = np.log(g["covered"])
    g["q2"] = (g["quintile"] == 2).astype(float)
    g["q3"] = (g["quintile"] == 3).astype(float)
    g["q4"] = (g["quintile"] == 4).astype(float)
    g["q5"] = (g["quintile"] == 5).astype(float)
    g["sep"] = (g["RptDate"] == 202609).astype(float)
    y = g["exec_share"].to_numpy()
    x = np.column_stack([np.ones(len(g)), g["q2"], g["q3"], g["q4"], g["q5"], g["log_covered"], g["sep"]])
    beta = inf["coef"].to_numpy()
    yhat = x @ beta
    ss_res = ((y - yhat) ** 2).sum()
    ss_tot = ((y - y.mean()) ** 2).sum()
    r2 = 1 - ss_res / ss_tot
    inf = inf.copy()
    inf["r2"] = r2
    inf["depvar"] = "symbol_month NMLO executed/covered"
    inf["clustering"] = "Symbol"
    return inf


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    summary = venue_sample_summary()
    summary.to_csv(TABLES / "venue_sample_summary.csv", index=False)
    three_venue_disposition_plot(summary)
    discrete_region_plot()
    reg = regression_table()
    reg.to_csv(TABLES / "nmlo_fill_inference.csv", index=False)
    print(summary.to_string(index=False))
    print(reg.to_string(index=False))


if __name__ == "__main__":
    main()
