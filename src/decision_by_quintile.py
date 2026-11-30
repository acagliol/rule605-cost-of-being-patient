"""Break-even execution probabilities by predetermined liquidity quintile.

September 2026 round lots are grouped by the August quoted-spread quintile.
Cm is the share-weighted marketable-IOC effective spread.
Cf is the share-weighted one-minute realized spread on executable non-marketable fills.
Both are in basis points. Cn is a stated non-execution cost, not an estimate.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.execution_model import (
    breakeven_against_uncertain_immediate,
    breakeven_execution_probability,
    executability_threshold,
)

PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
TABLES = Path("results/tables")
FIGURES = Path("results/figures")
COST_SCENARIOS = (20, 30, 50, 100)


def _bps(frame: pd.DataFrame, column: str) -> float:
    use = frame.loc[frame[column].notna() & frame["executed_qty"].gt(0)]
    weight = use["executed_qty"].sum()
    if weight == 0:
        return float("nan")
    return float((use[column] * use["executed_qty"]).sum() / weight * 1e4)


def september_by_august(panel: pd.DataFrame) -> pd.DataFrame:
    august = (
        panel.loc[panel["RptDate"].eq(202608), ["Symbol", "liquidity_quintile"]]
        .dropna()
        .drop_duplicates("Symbol")
    )
    september = panel.loc[panel["RptDate"].eq(202609) & panel["LotSizeFlag"].eq("ROUND")]
    return september.merge(august, on="Symbol", how="inner", suffixes=("", "_august"))


def thresholds(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for quintile, group in frame.groupby("liquidity_quintile_august", observed=True):
        marketable = group.loc[group["OrderType"].eq("LYNYN")]
        passive = group.loc[group["OrderType"].eq("LNNNN")]
        covered = passive["CvrdOrderQty"].sum()
        executed = passive["executed_qty"].sum()
        residual = passive["residual_qty"].clip(lower=0).sum()
        cm = _bps(marketable, "AvgEffctvSprdPct")
        cf = _bps(passive, "AvgRealSprdPct1min")
        f_low = executed / covered
        f_high = min((executed + residual) / covered, 1)
        immediate_fill = marketable["executed_qty"].sum() / marketable["CvrdOrderQty"].sum()
        row = {
            "august_quintile": int(quintile),
            "cm_bps": cm,
            "cf_bps": cf,
            "f_low": f_low,
            "f_high": f_high,
            "marketable_ioc_fill": immediate_fill,
        }
        for cn in COST_SCENARIOS:
            key = f"cn{cn}"
            if cf < cm < cn:
                p_star = breakeven_execution_probability(cm, cf, cn)
                row[f"pstar_{key}"] = p_star
                row[f"qstar_optimistic_{key}"] = executability_threshold(p_star, f_high)
                row[f"passive_rejected_if_open_shares_never_fill_{key}"] = executability_threshold(p_star, f_low) > 1
                p_star_iex = breakeven_against_uncertain_immediate(cm, cf, cn, immediate_fill)
                row[f"pstar_iex_{key}"] = p_star_iex
                row[f"qstar_optimistic_iex_{key}"] = executability_threshold(p_star_iex, f_high)
            else:
                row[f"pstar_{key}"] = float("nan")
                row[f"qstar_optimistic_{key}"] = float("nan")
                row[f"passive_rejected_if_open_shares_never_fill_{key}"] = True
                row[f"pstar_iex_{key}"] = float("nan")
                row[f"qstar_optimistic_iex_{key}"] = float("nan")
        rows.append(row)
    return pd.DataFrame(rows).sort_values("august_quintile")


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
    ax.set_title("September orders, sorted on August liquidity")
    ax.legend(frameon=False, ncol=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    table = thresholds(september_by_august(pd.read_parquet(PANEL)))
    table.to_csv(TABLES / "decision_by_quintile.csv", index=False)
    plot(table, FIGURES / "breakeven_by_quintile.png")
    columns = ["august_quintile", "cm_bps", "cf_bps", "f_low", "f_high", "pstar_cn20", "pstar_cn50", "qstar_optimistic_cn50"]
    print(table[columns].to_string(index=False))


if __name__ == "__main__":
    main()
