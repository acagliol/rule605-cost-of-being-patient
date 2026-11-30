"""NYSE break-even execution probabilities by predetermined liquidity quintile.

September 2026 round lots are grouped by the August quoted-spread quintile.
The quintile uses marketable IOC executions only. Cm is the share-weighted
marketable-IOC effective spread. Cf is the share-weighted one-minute realized
spread on executable non-marketable fills. Both are in basis points.
Cn is a stated non-execution cost, not an estimate.
"""

from io import BytesIO
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.execution_model import breakeven_execution_probability, executability_threshold

NYSE = Path("data/raw/rule605/nyse")
TABLES = Path("results/tables")
FIGURES = Path("results/figures")
FILES = {202608: "XNYS202608.zip", 202609: "XNYS202609.zip"}
COST_SCENARIOS = (20, 30, 50, 100)
COLUMNS = [
    "RptDate",
    "Symbol",
    "LotSizeFlag",
    "OrderType",
    "CvrdOrderQty",
    "CvrdOrderCnclQty",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
    "ExctdOrderAvgQuotSprd",
    "ExctdOrderMidPtAvg",
    "AvgEffctvSprdPct",
    "AvgRealSprdPct1min",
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


def load_month(month: int) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_text_bytes(NYSE / FILES[month])), sep="|", usecols=COLUMNS)
    for column in COLUMNS:
        if column in {"Symbol", "LotSizeFlag", "OrderType"}:
            continue
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["Symbol"] = frame["Symbol"].fillna("").astype(str).str.strip()
    frame["LotSizeFlag"] = frame["LotSizeFlag"].fillna("").astype(str).str.strip()
    frame["OrderType"] = frame["OrderType"].fillna("").astype(str).str.strip()
    frame = frame.loc[frame["Symbol"].ne("") & frame["RptDate"].eq(month)].copy()
    frame["executed_qty"] = frame["CvrdOrderExctdQty"].fillna(0) + frame["CvrdOrderExctdAwayQty"].fillna(0)
    frame["cancelled_qty"] = frame["CvrdOrderCnclQty"].fillna(0)
    frame["residual_qty"] = frame["CvrdOrderQty"] - frame["executed_qty"] - frame["cancelled_qty"]
    return frame.loc[frame["LotSizeFlag"].eq("ROUND") & frame["OrderType"].isin(["LYNYN", "LNNNN"])].copy()


def _bps(frame: pd.DataFrame, column: str) -> float:
    use = frame.loc[frame[column].notna() & frame["executed_qty"].gt(0)]
    weight = use["executed_qty"].sum()
    if weight == 0:
        return float("nan")
    return float((use[column] * use["executed_qty"]).sum() / weight * 1e4)


def august_quintiles(august: pd.DataFrame) -> pd.DataFrame:
    """One quoted-spread quintile per symbol. Label 1 is the tightest spread."""
    use = august.loc[
        august["OrderType"].eq("LYNYN")
        & august["executed_qty"].gt(0)
        & august["ExctdOrderMidPtAvg"].gt(0)
        & august["ExctdOrderAvgQuotSprd"].notna()
    ].copy()
    use["quoted_spread_pct"] = use["ExctdOrderAvgQuotSprd"] / use["ExctdOrderMidPtAvg"]
    use = use.loc[np.isfinite(use["quoted_spread_pct"])]
    grouped = use.assign(weighted=use["quoted_spread_pct"] * use["executed_qty"]).groupby("Symbol", as_index=False).agg(
        quoted_spread_pct=("weighted", "sum"),
        executed_qty=("executed_qty", "sum"),
    )
    grouped = grouped.loc[grouped["executed_qty"].gt(0)].copy()
    grouped["quoted_spread_pct"] = grouped["quoted_spread_pct"] / grouped["executed_qty"]
    grouped["liquidity_quintile"] = pd.qcut(grouped["quoted_spread_pct"], 5, labels=[1, 2, 3, 4, 5]).astype(int)
    return grouped[["Symbol", "quoted_spread_pct", "liquidity_quintile"]]


def september_by_august(september: pd.DataFrame, quintiles: pd.DataFrame) -> pd.DataFrame:
    return september.merge(quintiles, on="Symbol", how="inner")


def thresholds(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for quintile, group in frame.groupby("liquidity_quintile", sort=True):
        marketable = group.loc[group["OrderType"].eq("LYNYN")]
        passive = group.loc[group["OrderType"].eq("LNNNN")]
        covered = float(passive["CvrdOrderQty"].sum())
        executed = float(passive["executed_qty"].sum())
        residual = float(passive["residual_qty"].clip(lower=0).sum())
        cm = _bps(marketable, "AvgEffctvSprdPct")
        cf = _bps(passive, "AvgRealSprdPct1min")
        f_low = executed / covered if covered else float("nan")
        f_high = min((executed + residual) / covered, 1.0) if covered else float("nan")
        row = {
            "august_quintile": int(quintile),
            "symbols": int(group["Symbol"].nunique()),
            "cm_bps": cm,
            "cf_bps": cf,
            "f_low": f_low,
            "f_high": f_high,
        }
        for cn in COST_SCENARIOS:
            key = f"cn{cn}"
            ordering = pd.notna(cf) and pd.notna(cm) and cf < cm < cn
            if ordering:
                p_star = breakeven_execution_probability(cm, cf, cn)
                row[f"pstar_{key}"] = p_star
                if pd.notna(f_high) and 0 < f_high <= 1:
                    q_star = executability_threshold(p_star, f_high)
                    row[f"qstar_optimistic_{key}"] = q_star
                    row[f"qstar_exceeds_one_{key}"] = bool(q_star > 1)
                else:
                    row[f"qstar_optimistic_{key}"] = float("nan")
                    row[f"qstar_exceeds_one_{key}"] = pd.NA
                row[f"f_low_below_pstar_{key}"] = bool(f_low < p_star) if pd.notna(f_low) else pd.NA
            else:
                row[f"pstar_{key}"] = float("nan")
                row[f"qstar_optimistic_{key}"] = float("nan")
                row[f"qstar_exceeds_one_{key}"] = pd.NA
                row[f"f_low_below_pstar_{key}"] = pd.NA
        rows.append(row)
    table = pd.DataFrame(rows).sort_values("august_quintile")
    for column in table.columns:
        if column.startswith("qstar_exceeds_one_") or column.startswith("f_low_below_pstar_"):
            table[column] = table[column].astype("boolean")
    return table


def plot(table: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for _, row in table.iterrows():
        xs = []
        ys = []
        for cn in COST_SCENARIOS:
            value = row[f"pstar_cn{cn}"]
            if pd.notna(value):
                xs.append(cn)
                ys.append(value)
        if xs:
            ax.plot(xs, ys, marker="o", label=f"Q{int(row['august_quintile'])}")
    ax.set_xlabel("Stated non-execution cost (bps)")
    ax.set_ylabel("Break-even execution probability")
    ax.set_ylim(0, 1)
    ax.set_title("NYSE September round lots, sorted on August liquidity")
    ax.legend(frameon=False, ncol=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    august = load_month(202608)
    september = load_month(202609)
    quintiles = august_quintiles(august)
    table = thresholds(september_by_august(september, quintiles))
    table.to_csv(TABLES / "nyse_decision_by_quintile.csv", index=False)
    plot(table, FIGURES / "nyse_breakeven_by_quintile.png")
    edges = quintiles.groupby("liquidity_quintile")["quoted_spread_pct"].agg(["min", "max", "count"])
    print(edges.to_string())
    columns = [
        "august_quintile",
        "cm_bps",
        "cf_bps",
        "f_low",
        "f_high",
        "pstar_cn20",
        "qstar_optimistic_cn20",
        "qstar_exceeds_one_cn20",
        "f_low_below_pstar_cn20",
        "pstar_cn50",
        "qstar_optimistic_cn50",
        "qstar_exceeds_one_cn50",
        "f_low_below_pstar_cn50",
    ]
    print(table[columns].to_string(index=False))


if __name__ == "__main__":
    main()
