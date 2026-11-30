"""Descriptive Rule 605 results and the partial-identification grid.

All figures and tables are for IEX, August and September 2026.
Executed / covered is a within-month disposition share. It is a completed
conditional execution rate only where the residual share is about zero.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.execution_model import breakeven_execution_probability

PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
TABLES = Path("results/tables")
FIGURES = Path("results/figures")

LABELS = {
    "MXXNN": "Market",
    "LYNNN": "Marketable limit",
    "LYNYN": "Marketable IOC",
    "LNYNN": "Midpoint",
    "LNYYN": "Midpoint IOC",
    "LNNNN": "Executable NMLO",
    "LNNYN": "NMLO IOC",
}
ORDER = list(LABELS)
HORIZONS = [
    ("50 ms", "AvgRealSprdPct50millisec"),
    ("1 s", "AvgRealSprdPct1sec"),
    ("15 s", "AvgRealSprdPct15sec"),
    ("1 min", "AvgRealSprdPct1min"),
    ("5 min", "AvgRealSprdPct5min"),
]
IOC = {"MXXNN", "LYNYN", "LNYYN", "LNNYN"}


def _weighted_rate(frame: pd.DataFrame, value: str, weight: str) -> float:
    weights = frame[weight]
    total = weights.sum()
    if total == 0:
        return np.nan
    return float((frame[value] * weights).sum() / total)


def disposition(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for order_type, group in frame.groupby("OrderType"):
        covered = group["CvrdOrderQty"].sum()
        executed = group["executed_qty"].sum()
        cancelled = group["cancelled_qty"].sum()
        residual = group["residual_qty"].sum()
        orders = group["CvrdOrderCnt"].sum()
        fills = group["FilledOrderCnt"].sum(min_count=1)
        symbol_rates = group.groupby(["RptDate", "Symbol"]).apply(
            lambda g: g["executed_qty"].sum() / g["CvrdOrderQty"].sum() if g["CvrdOrderQty"].sum() else np.nan,
            include_groups=False,
        )
        rows.append(
            {
                "order_type": order_type,
                "label": LABELS[order_type],
                "orders": orders,
                "covered_shares": covered,
                "executed_share": executed / covered,
                "cancelled_share": cancelled / covered,
                "residual_share": residual / covered,
                "any_fill_rate": (fills / orders) if pd.notna(fills) else np.nan,
                "equal_weighted_executed_share": symbol_rates.mean(),
                "symbols": group.groupby(["RptDate", "Symbol"]).ngroups,
            }
        )
    out = pd.DataFrame(rows)
    return out.set_index("order_type").loc[ORDER].reset_index()


def spreads_by_quintile(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    keep = frame.loc[frame["liquidity_quintile"].notna() & frame["executed_qty"].gt(0)]
    for (quintile, order_type), group in keep.groupby(["liquidity_quintile", "OrderType"], observed=True):
        row = {
            "liquidity_quintile": int(quintile),
            "order_type": order_type,
            "executed_shares": group["executed_qty"].sum(),
        }
        effective = group.loc[group["AvgEffctvSprdPct"].notna()]
        row["effective_spread_bps"] = _weighted_rate(effective, "AvgEffctvSprdPct", "executed_qty") * 1e4 if len(effective) else np.nan
        for name, column in HORIZONS:
            realized = group.loc[group[column].notna()]
            row[f"realized_{name}_bps"] = _weighted_rate(realized, column, "executed_qty") * 1e4 if len(realized) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def symbol_level_realized(frame: pd.DataFrame, order_type: str) -> pd.DataFrame:
    group = frame.loc[(frame["OrderType"] == order_type) & frame["liquidity_quintile"].notna() & frame["executed_qty"].gt(0)]
    pieces = []
    for name, column in HORIZONS:
        use = group.loc[group[column].notna(), ["RptDate", "Symbol", "liquidity_quintile", "executed_qty", column]]
        use = use.rename(columns={column: "spread"})
        use["horizon"] = name
        pieces.append(use)
    long = pd.concat(pieces, ignore_index=True)
    long["weighted"] = long["spread"] * long["executed_qty"]
    out = long.groupby(["liquidity_quintile", "horizon"], observed=True).apply(
        lambda g: pd.Series(
            {
                "realized_bps": g["weighted"].sum() / g["executed_qty"].sum() * 1e4,
                "executed_shares": g["executed_qty"].sum(),
            }
        ),
        include_groups=False,
    )
    return out.reset_index()


def plot_disposition(table: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    x = np.arange(len(table))
    executed = table["executed_share"].to_numpy()
    cancelled = table["cancelled_share"].to_numpy()
    residual = table["residual_share"].clip(lower=0).to_numpy()
    ax.bar(x, executed, color="#1f4e79", label="Executed")
    ax.bar(x, cancelled, bottom=executed, color="#9dc3e6", label="Cancelled")
    ax.bar(x, residual, bottom=executed + cancelled, color="#d9d9d9", label="No terminal state")
    ax.set_xticks(x)
    ax.set_xticklabels(table["label"], rotation=30, ha="right")
    ax.set_ylabel("Share of covered shares")
    ax.set_ylim(0, 1)
    ax.set_title("IEX round lots, August–September 2026")
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.18))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_realized(profile: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    horizons = [name for name, _ in HORIZONS]
    for quintile, group in profile.groupby("liquidity_quintile"):
        ordered = group.set_index("horizon").loc[horizons]
        ax.plot(horizons, ordered["realized_bps"], marker="o", label=f"Q{int(quintile)}")
    ax.axhline(0, color="black", linewidth=0.6)
    ax.set_ylabel("Share-weighted realized spread (bps)")
    ax.set_title("Executable non-marketable limit orders")
    ax.legend(frameon=False, title="Liquidity", ncol=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_region(cm: float, cf: float, f_low: float, f_high: float, path: Path) -> None:
    """Region of (q, Cn) in which the optimistic and pessimistic readings disagree."""
    q_grid = np.linspace(0.01, 1, 100)
    cn_grid = np.linspace(cm + 0.5, 40, 80)
    optimistic = np.full((len(cn_grid), len(q_grid)), np.nan)
    for i, cn in enumerate(cn_grid):
        p_star = breakeven_execution_probability(cm, cf, cn)
        for j, q in enumerate(q_grid):
            p_low = q * f_low
            p_high = q * f_high
            if p_low >= p_star:
                optimistic[i, j] = 1  # passive wins even in the pessimistic reading
            elif p_high < p_star:
                optimistic[i, j] = -1  # passive loses even in the optimistic reading
            else:
                optimistic[i, j] = 0
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    image = ax.imshow(
        optimistic,
        origin="lower",
        aspect="auto",
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        extent=[q_grid[0], q_grid[-1], cn_grid[0], cn_grid[-1]],
    )
    ax.set_xlabel("Unobserved executability q")
    ax.set_ylabel("Non-execution cost Cn (bps)")
    ax.set_title(f"Resting NMLO, Cm={cm:.2f} bps, Cf={cf:.2f} bps")
    colorbar = fig.colorbar(image, ax=ax, ticks=[-1, 0, 1])
    colorbar.ax.set_yticklabels(
        ["Patience loses (even if remainder fills)", "Ambiguous", "Recorded fill wins"]
    )
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(PANEL)
    round_lots = panel.loc[panel["LotSizeFlag"].eq("ROUND")].copy()

    disposition_table = disposition(round_lots)
    disposition_table.to_csv(TABLES / "disposition_round_lots.csv", index=False)

    by_quintile = spreads_by_quintile(round_lots)
    by_quintile.to_csv(TABLES / "spreads_by_liquidity_quintile.csv", index=False)

    nmlo_profile = symbol_level_realized(round_lots, "LNNNN")
    nmlo_profile.to_csv(TABLES / "nmlo_realized_spread_profile.csv", index=False)
    marketable_profile = symbol_level_realized(round_lots, "LYNYN")
    marketable_profile.to_csv(TABLES / "marketable_ioc_realized_spread_profile.csv", index=False)

    plot_disposition(disposition_table, FIGURES / "disposition_round_lots.png")
    plot_realized(nmlo_profile, FIGURES / "nmlo_realized_spread_profile.png")

    marketable = round_lots.loc[
        round_lots["OrderType"].eq("LYNYN") & round_lots["AvgEffctvSprdPct"].notna() & round_lots["executed_qty"].gt(0)
    ]
    cm = _weighted_rate(marketable, "AvgEffctvSprdPct", "executed_qty") * 1e4
    # Order-signed 1-minute realized spread on executable NMLO fills.
    # A negative value is a gain relative to the later midpoint, so it can stand in for Cf
    # only when it is below the marketable effective spread.
    nmlo = round_lots.loc[
        round_lots["OrderType"].eq("LNNNN") & round_lots["AvgRealSprdPct1min"].notna() & round_lots["executed_qty"].gt(0)
    ]
    realized_1min = _weighted_rate(nmlo, "AvgRealSprdPct1min", "executed_qty") * 1e4
    cf = realized_1min if realized_1min < cm else np.nan
    nmlo_row = disposition_table.loc[disposition_table["order_type"].eq("LNNNN")].iloc[0]
    f_low = float(nmlo_row["executed_share"])
    f_high = float(nmlo_row["executed_share"] + max(nmlo_row["residual_share"], 0))
    if np.isfinite(cf) and cf < cm:
        plot_region(cm, cf, f_low, min(f_high, 1.0), FIGURES / "nmlo_decision_region.png")

    parameters = pd.DataFrame(
        [
            {"parameter": "Cm_marketable_ioc_effective_spread_bps", "value": cm},
            {"parameter": "nmlo_realized_spread_1min_bps", "value": realized_1min},
            {"parameter": "Cf_used_in_region_bps", "value": cf},
            {"parameter": "f_low_executed_over_covered", "value": f_low},
            {"parameter": "f_high_if_residual_eventually_executes", "value": f_high},
            {
                "parameter": "illustrative_pstar_cn20",
                "value": breakeven_execution_probability(cm, cf, 20) if np.isfinite(cf) and cf < cm < 20 else np.nan,
            },
        ]
    )
    parameters.to_csv(TABLES / "execution_model_parameters.csv", index=False)

    size_rows = []
    for order_type in ("LYNYN", "LNNNN"):
        subset = round_lots.loc[round_lots["OrderType"].eq(order_type)]
        for order_size, group in subset.groupby("OrderSize"):
            covered = group["CvrdOrderQty"].sum()
            size_rows.append(
                {
                    "order_type": order_type,
                    "order_size": int(order_size),
                    "covered_shares": covered,
                    "executed_share": group["executed_qty"].sum() / covered,
                    "cancelled_share": group["cancelled_qty"].sum() / covered,
                    "residual_share": group["residual_qty"].sum() / covered,
                }
            )
    pd.DataFrame(size_rows).sort_values(["order_type", "order_size"]).to_csv(
        TABLES / "disposition_by_order_size.csv", index=False
    )
    print(disposition_table.to_string(index=False))
    print(parameters.to_string(index=False))


if __name__ == "__main__":
    main()
