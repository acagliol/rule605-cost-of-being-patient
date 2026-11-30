"""Merge lagged CRSP onto IEX Rule 605 and recompute break-evens.

CRSP is as of 2025-12-31 (eight months before the sample). Sorts are
predetermined relative to August-September 2026 outcomes. Descriptive only.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.execution_model import breakeven_execution_probability, executability_threshold

PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
CRSP = Path("data/wrds/crsp_lagged_ticker_unique.parquet")
TABLES = Path("results/tables")
FIGURES = Path("results/figures")
DOCS = Path("docs")
COST_SCENARIOS = (20, 30, 50, 100)


def _bps(frame: pd.DataFrame, column: str) -> float:
    use = frame.loc[frame[column].notna() & frame["executed_qty"].gt(0)]
    weight = use["executed_qty"].sum()
    if weight <= 0:
        return float("nan")
    return float((use[column] * use["executed_qty"]).sum() / weight * 1e4)


def join_audit(panel: pd.DataFrame, crsp: pd.DataFrame) -> pd.DataFrame:
    symbols = panel.loc[panel["Symbol"].ne(""), ["Symbol"]].drop_duplicates()
    symbols["ticker"] = symbols["Symbol"].str.upper().str.strip()
    merged = symbols.merge(crsp, on="ticker", how="left", indicator=True)
    rates = (
        merged["_merge"]
        .value_counts(dropna=False)
        .rename_axis("merge")
        .reset_index(name="n_symbols")
    )
    rates["share"] = rates["n_symbols"] / rates["n_symbols"].sum()
    return rates


def attach(panel: pd.DataFrame, crsp: pd.DataFrame) -> pd.DataFrame:
    out = panel.copy()
    out["ticker"] = out["Symbol"].str.upper().str.strip()
    keep = crsp[
        [
            "ticker",
            "permno",
            "primaryexch",
            "dlyprc",
            "dlycap",
            "dlyvol",
            "dlybid",
            "dlyask",
            "closing_spread_pct",
        ]
    ].copy()
    return out.merge(keep, on="ticker", how="left")


def add_crsp_quintiles(frame: pd.DataFrame) -> pd.DataFrame:
    # One row per symbol for sorting, then map back.
    symbols = (
        frame.loc[frame["dlycap"].notna(), ["ticker", "dlycap", "closing_spread_pct"]]
        .drop_duplicates("ticker")
        .copy()
    )
    symbols["size_quintile"] = pd.qcut(symbols["dlycap"], 5, labels=False, duplicates="drop") + 1
    # Quintile 1 = tightest closing spread (most liquid by this coarse measure)
    ranked = symbols["closing_spread_pct"].rank(method="first")
    symbols["crsp_spread_quintile"] = pd.qcut(ranked, 5, labels=False, duplicates="drop") + 1
    return frame.merge(symbols[["ticker", "size_quintile", "crsp_spread_quintile"]], on="ticker", how="left")


def thresholds_by(frame: pd.DataFrame, group_col: str, label: str) -> pd.DataFrame:
    rows = []
    use = frame.loc[frame["LotSizeFlag"].eq("ROUND") & frame[group_col].notna()]
    for group, group_frame in use.groupby(group_col, observed=True):
        marketable = group_frame.loc[group_frame["OrderType"].eq("LYNYN")]
        passive = group_frame.loc[group_frame["OrderType"].eq("LNNNN")]
        covered = passive["CvrdOrderQty"].sum()
        if covered <= 0:
            continue
        executed = passive["executed_qty"].sum()
        residual = passive["residual_qty"].clip(lower=0).sum()
        cm = _bps(marketable, "AvgEffctvSprdPct")
        cf = _bps(passive, "AvgRealSprdPct1min")
        f_low = executed / covered
        f_high = min((executed + residual) / covered, 1.0)
        row = {
            "sort": label,
            "group": int(group),
            "n_symbols": group_frame["ticker"].nunique(),
            "cm_bps": cm,
            "cf_bps": cf,
            "f_low": f_low,
            "f_high": f_high,
            "marketable_ioc_fill": marketable["executed_qty"].sum() / marketable["CvrdOrderQty"].sum()
            if marketable["CvrdOrderQty"].sum()
            else float("nan"),
            "mean_dlycap_mm": group_frame.drop_duplicates("ticker")["dlycap"].mean() / 1e3,
            "mean_closing_spread_bps": group_frame.drop_duplicates("ticker")["closing_spread_pct"].mean() * 1e4,
        }
        for cn in COST_SCENARIOS:
            key = f"cn{cn}"
            if pd.notna(cf) and pd.notna(cm) and cf < cm < cn:
                p_star = breakeven_execution_probability(cm, cf, cn)
                row[f"pstar_{key}"] = p_star
                row[f"qstar_recorded_{key}"] = executability_threshold(p_star, f_low)
                row[f"qstar_optimistic_{key}"] = executability_threshold(p_star, f_high)
                row[f"reject_recorded_{key}"] = executability_threshold(p_star, f_low) > 1
            else:
                row[f"pstar_{key}"] = float("nan")
                row[f"qstar_recorded_{key}"] = float("nan")
                row[f"qstar_optimistic_{key}"] = float("nan")
                row[f"reject_recorded_{key}"] = True
        rows.append(row)
    return pd.DataFrame(rows).sort_values("group")


def plot_size(table: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(table["group"], table["f_low"], marker="o", label="Recorded NMLO fill")
    if "pstar_cn20" in table:
        ax.plot(table["group"], table["pstar_cn20"], marker="s", label=r"$p^{*}(C_n=20)$")
    ax.set_xlabel("CRSP lagged size quintile (1 = smallest)")
    ax.set_ylabel("Share of covered shares")
    ax.set_xticks(table["group"])
    ax.legend(frameon=False)
    ax.set_title("IEX Aug–Sep 2026: recorded fill vs break-even, by Dec-2025 size")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_doc(join_rates: pd.DataFrame, size_tbl: pd.DataFrame, spread_tbl: pd.DataFrame) -> None:
    lines = [
        "# Lagged CRSP robustness",
        "",
        "CRSP daily characteristics as of 31 December 2025, merged by ticker onto",
        "the IEX August–September 2026 Rule 605 panel. The join is eight months",
        "before the sample. It is a predetermined size / closing-spread control,",
        "not a 2026 liquidity measure and not a waiting-cost estimate.",
        "",
        "## Join",
        "",
        join_rates.to_string(index=False),
        "",
        "## Size quintiles (1 = smallest market cap)",
        "",
        size_tbl[
            [
                "group",
                "n_symbols",
                "cm_bps",
                "cf_bps",
                "f_low",
                "f_high",
                "pstar_cn20",
                "reject_recorded_cn20",
            ]
        ].to_string(index=False),
        "",
        "## Closing-spread quintiles (1 = tightest Dec-2025 close)",
        "",
        spread_tbl[
            [
                "group",
                "n_symbols",
                "cm_bps",
                "cf_bps",
                "f_low",
                "f_high",
                "pstar_cn20",
                "reject_recorded_cn20",
            ]
        ].to_string(index=False),
        "",
        "On the recorded same-day fill, every cell that has an interior break-even",
        "still rejects patience at a stated 20 basis-point missing-trade cost.",
        "Cells where the effective spread already exceeds 20 basis points have no",
        "interior break-even against a completed take at that stated cost.",
        "",
    ]
    (DOCS / "crsp_robustness.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    panel = pd.read_parquet(PANEL)
    crsp = pd.read_parquet(CRSP)
    join_rates = join_audit(panel, crsp)
    join_rates.to_csv(TABLES / "crsp_join_audit.csv", index=False)

    merged = add_crsp_quintiles(attach(panel, crsp))
    size_tbl = thresholds_by(merged, "size_quintile", "crsp_size")
    spread_tbl = thresholds_by(merged, "crsp_spread_quintile", "crsp_closing_spread")
    size_tbl.to_csv(TABLES / "decision_by_crsp_size.csv", index=False)
    spread_tbl.to_csv(TABLES / "decision_by_crsp_closing_spread.csv", index=False)
    plot_size(size_tbl, FIGURES / "breakeven_by_crsp_size.png")
    write_doc(join_rates, size_tbl, spread_tbl)

    print("JOIN")
    print(join_rates.to_string(index=False))
    print("\nSIZE")
    print(size_tbl.to_string(index=False))
    print("\nCLOSING SPREAD")
    print(spread_tbl.to_string(index=False))


if __name__ == "__main__":
    main()
