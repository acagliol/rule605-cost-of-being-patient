"""Spread-scaled matched DeltaDeltaRS pilot.

G = (DeltaRS_NMLO - DeltaRS_IOC) / quoted_spread_bps
Quoted spread benchmark comes from the matched marketable IOC cell
(ExctdOrderAvgQuotSprd / ExctdOrderMidPtAvg), because ordinary NMLO
cells do not report that quoted field.

Writes only under results/spread_scaled_pilot/. Does not overwrite
results/pilot/ or modify the essay.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src import rs_path_pilot as base

OUT = Path("results/spread_scaled_pilot")
OUT_TABLES = OUT / "tables"
OUT_FIGURES = OUT / "figures"
MIN_QUOTED_BPS = 0.5  # exclude tiny denominators
SEED = 6052026
BOOTSTRAPS = 400


def _ioc_cells_with_quoted(frame: pd.DataFrame) -> pd.DataFrame:
    """Round-lot marketable IOC cells with share-weighted quoted spread in bps."""
    use = frame.loc[
        frame["OrderType"].eq(base.IOC)
        & frame["executed_qty"].gt(0)
        & frame["ExctdOrderAvgQuotSprd"].notna()
        & frame["ExctdOrderMidPtAvg"].notna()
        & frame["ExctdOrderMidPtAvg"].gt(0)
    ].copy()
    use["quoted_pct"] = use["ExctdOrderAvgQuotSprd"] / use["ExctdOrderMidPtAvg"]
    use["w_qs"] = use["quoted_pct"] * use["executed_qty"]
    for _, col in base.HORIZONS:
        use[f"w_{col}"] = use[col] * use["executed_qty"]
    use["w_mid"] = use["ExctdOrderMidPtAvg"] * use["executed_qty"]
    agg = {
        "executed_qty": "sum",
        "w_qs": "sum",
        "w_mid": "sum",
        "liquidity_quintile": "first",
        **{f"w_{col}": "sum" for _, col in base.HORIZONS},
    }
    g = use.groupby(base.MATCH_KEYS, as_index=False).agg(agg)
    g["quoted_bps"] = g["w_qs"] / g["executed_qty"] * 1e4
    g["cell_mid"] = g["w_mid"] / g["executed_qty"]
    for label, col in base.HORIZONS:
        g[f"rs_{label}_bps"] = g[f"w_{col}"] / g["executed_qty"] * 1e4
    g["delta_rs_bps"] = g["rs_5min_bps"] - g["rs_50ms_bps"]
    return g


def _nmlo_cells(frame: pd.DataFrame) -> pd.DataFrame:
    return base.order_type_cells(frame, base.NMLO)


def build_scaled_pairs(frame: pd.DataFrame) -> pd.DataFrame:
    if "symbol_mid" not in frame.columns:
        frame = frame.merge(base.symbol_month_mid(frame), on=["month", "Symbol"], how="left")
    if "marketable_quoted_spread_pct" not in frame.columns:
        ranks = base.assign_liquidity_quintiles(frame)
        frame = frame.merge(ranks, on=["month", "Symbol"], how="left", suffixes=("", "_r"))
        if "liquidity_quintile_r" in frame.columns:
            frame["liquidity_quintile"] = frame["liquidity_quintile"].fillna(frame["liquidity_quintile_r"])
    nmlo = _nmlo_cells(frame)
    ioc = _ioc_cells_with_quoted(frame)
    paired = nmlo.merge(ioc, on=base.MATCH_KEYS, suffixes=("_nmlo", "_ioc"))
    paired = paired.loc[
        paired["rs_50ms_bps_nmlo"].notna()
        & paired["rs_5min_bps_nmlo"].notna()
        & paired["rs_50ms_bps_ioc"].notna()
        & paired["rs_5min_bps_ioc"].notna()
        & paired["quoted_bps"].notna()
        & paired["quoted_bps"].gt(MIN_QUOTED_BPS)
    ].copy()
    paired["liquidity_quintile"] = paired["liquidity_quintile_nmlo"].fillna(paired["liquidity_quintile_ioc"])
    mid_map = frame.groupby(["venue", "month", "Symbol"], as_index=False)["symbol_mid"].first()
    paired = paired.merge(mid_map, on=["venue", "month", "Symbol"], how="left")
    qs_map = frame.groupby(["venue", "month", "Symbol"], as_index=False)["marketable_quoted_spread_pct"].first()
    paired = paired.merge(qs_map, on=["venue", "month", "Symbol"], how="left")
    paired["delta_rs_nmlo"] = paired["delta_rs_bps_nmlo"]
    paired["delta_rs_ioc"] = paired["delta_rs_bps_ioc"]
    paired["ddelta_rs"] = paired["delta_rs_nmlo"] - paired["delta_rs_ioc"]
    paired["G"] = paired["ddelta_rs"] / paired["quoted_bps"]
    paired["pair_weight"] = paired["executed_qty_nmlo"] + paired["executed_qty_ioc"]
    return paired


def winsorize(series: pd.Series, lo: float = 0.01, hi: float = 0.99) -> pd.Series:
    a, b = series.quantile([lo, hi])
    return series.clip(a, b)


def summarize(paired: pd.DataFrame, slice_name: str, value_col: str = "G") -> pd.DataFrame:
    rows = []
    if paired.empty:
        return pd.DataFrame()
    for quintile, group in paired.groupby("liquidity_quintile", dropna=False):
        point, lo, hi = base.stock_cluster_ci(
            group[value_col].to_numpy(float),
            group["pair_weight"].to_numpy(float),
            group["Symbol"].to_numpy(),
        )
        # Ratio of weighted averages as a diagnostic (not the preferred estimator).
        vw_dd = base._weighted_mean(group["ddelta_rs"].to_numpy(float), group["pair_weight"].to_numpy(float))
        vw_qs = base._weighted_mean(group["quoted_bps"].to_numpy(float), group["pair_weight"].to_numpy(float))
        rows.append(
            {
                "slice": slice_name,
                "liquidity_quintile": quintile,
                "n_pairs": len(group),
                "n_symbols": int(group["Symbol"].nunique()),
                "vw_G": point,
                "ci_G_lo": lo,
                "ci_G_hi": hi,
                "median_G": float(group[value_col].median()),
                "vw_ddelta_rs": vw_dd,
                "vw_quoted_bps": vw_qs,
                "ratio_of_means": (vw_dd / vw_qs) if vw_qs else float("nan"),
                "frac_G_positive": float((group[value_col] > 0).mean()),
                "mean_log_quoted_bps": float(np.log(group["quoted_bps"]).mean()),
            }
        )
    return pd.DataFrame(rows)


def apply_aug_quintiles(paired: pd.DataFrame, august_ranks: pd.DataFrame) -> pd.DataFrame:
    """Replace September contemporaneous quintiles with August ranks."""
    use = paired.loc[paired["month"].eq(202609)].copy()
    use = use.drop(columns=["liquidity_quintile"], errors="ignore")
    use = use.merge(
        august_ranks.rename(columns={"liquidity_quintile": "liquidity_quintile"}),
        on="Symbol",
        how="inner",
    )
    return use


def run_venue(frame: pd.DataFrame, venue: str) -> dict[str, pd.DataFrame]:
    frame = frame.loc[frame["venue"].eq(venue)].copy()
    if "symbol_mid" not in frame.columns:
        frame = frame.merge(base.symbol_month_mid(frame), on=["month", "Symbol"], how="left")
    if venue == "IEX" and "liquidity_quintile" not in frame.columns:
        # Panel already has quintiles; ensure quoted pct exists for diagnostics.
        ranks = base.assign_liquidity_quintiles(frame)
        frame = frame.drop(columns=["liquidity_quintile", "marketable_quoted_spread_pct"], errors="ignore")
        frame = frame.merge(ranks, on=["month", "Symbol"], how="left")
    elif venue != "IEX":
        ranks = base.assign_liquidity_quintiles(frame)
        frame = frame.drop(columns=["liquidity_quintile", "marketable_quoted_spread_pct"], errors="ignore")
        frame = frame.merge(ranks, on=["month", "Symbol"], how="left")

    paired_all = build_scaled_pairs(frame)
    main_rows = []
    rob_rows = []
    exclusion_rows = []

    for minimum in (0.0, 1.0, 5.0):
        for month_label, months in (
            ("all_months", (202608, 202609)),
            ("month=202608", (202608,)),
            ("month=202609", (202609,)),
        ):
            base_pairs = paired_all.loc[paired_all["month"].isin(months)].copy()
            n_before = len(base_pairs)
            if minimum > 0:
                base_pairs = base_pairs.loc[base_pairs["symbol_mid"].ge(minimum)].copy()
            slice_name = f"{venue}|{month_label}|mid>={int(minimum) if minimum >= 1 else 0}"
            exclusion_rows.append(
                {
                    "slice": slice_name,
                    "n_before_mid_filter": n_before,
                    "n_after_mid_filter": len(base_pairs),
                    "min_quoted_bps": MIN_QUOTED_BPS,
                    "n_excluded_tiny_quoted": int(
                        (paired_all.loc[paired_all["month"].isin(months), "quoted_bps"] <= MIN_QUOTED_BPS).sum()
                    )
                    if n_before
                    else 0,
                }
            )
            main_rows.append(summarize(base_pairs, slice_name, "G"))
            # Winsorized outlier check.
            if not base_pairs.empty:
                w = base_pairs.copy()
                w["G_win"] = winsorize(w["G"])
                rob_rows.append(summarize(w, slice_name + "|winsor01_99", "G_win"))

    # August-ranked September sensitivity (IEX only primary).
    if venue == "IEX":
        aug_ranks = (
            frame.loc[frame["month"].eq(202608), ["Symbol", "liquidity_quintile"]]
            .dropna()
            .drop_duplicates("Symbol")
        )
        for minimum in (1.0, 5.0):
            sep = paired_all.loc[paired_all["month"].eq(202609)].copy()
            if minimum > 0:
                sep = sep.loc[sep["symbol_mid"].ge(minimum)]
            sep = apply_aug_quintiles(sep, aug_ranks)
            slice_name = f"{venue}|sep_by_aug_q|mid>={int(minimum)}"
            main_rows.append(summarize(sep, slice_name, "G"))

    return {
        "main": pd.concat(main_rows, ignore_index=True) if main_rows else pd.DataFrame(),
        "robust": pd.concat(rob_rows, ignore_index=True) if rob_rows else pd.DataFrame(),
        "exclusions": pd.DataFrame(exclusion_rows),
        "paired_mid1": base.apply_price_filter(paired_all, 1.0) if len(paired_all) else paired_all,
    }


def plot_raw_vs_scaled(raw_delta: pd.DataFrame, scaled: pd.DataFrame, path: Path) -> None:
    raw = raw_delta.loc[
        raw_delta["weight"].eq("pair_exec")
        & raw_delta["slice"].eq("IEX|all_months|mid>=1")
        & raw_delta["liquidity_quintile"].notna()
    ].sort_values("liquidity_quintile")
    sc = scaled.loc[
        scaled["slice"].eq("IEX|all_months|mid>=1") & scaled["liquidity_quintile"].notna()
    ].sort_values("liquidity_quintile")
    if raw.empty or sc.empty:
        return
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.9))
    x = raw["liquidity_quintile"].to_numpy()
    axes[0].plot(x, raw["vw_ddelta_rs"], "o-", color="#b2182b")
    axes[0].fill_between(x, raw["ci_ddelta_lo"], raw["ci_ddelta_hi"], alpha=0.15, color="#b2182b")
    axes[0].axhline(0, color="grey", lw=0.8)
    axes[0].set_xticks([1, 2, 3, 4, 5])
    axes[0].set_xlabel("Liquidity quintile")
    axes[0].set_ylabel("Matched ΔΔRS (bps)")
    axes[0].set_title("Raw basis-point gap")

    x2 = sc["liquidity_quintile"].to_numpy()
    axes[1].plot(x2, sc["vw_G"], "s-", color="#2166ac")
    axes[1].fill_between(x2, sc["ci_G_lo"], sc["ci_G_hi"], alpha=0.15, color="#2166ac")
    axes[1].axhline(0, color="grey", lw=0.8)
    axes[1].set_xticks([1, 2, 3, 4, 5])
    axes[1].set_xlabel("Liquidity quintile")
    axes[1].set_ylabel("G = ΔΔRS / quoted spread")
    axes[1].set_title("Spread-scaled gap")
    fig.suptitle("IEX matched passive-minus-marketable post-trade gap (mid ≥ $1)", fontsize=11)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main() -> None:
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_FIGURES.mkdir(parents=True, exist_ok=True)

    iex = base.load_iex()
    iex = iex.merge(base.symbol_month_mid(iex), on=["month", "Symbol"], how="left")
    # Ensure marketable quoted pct exists for IEX panel rows.
    if "marketable_quoted_spread_pct" not in iex.columns or iex["marketable_quoted_spread_pct"].isna().all():
        ranks = base.assign_liquidity_quintiles(iex)
        iex = iex.drop(columns=["liquidity_quintile", "marketable_quoted_spread_pct"], errors="ignore")
        iex = iex.merge(ranks, on=["month", "Symbol"], how="left")

    nyse = base.load_nyse()

    iex_out = run_venue(iex, "IEX")
    nyse_out = run_venue(nyse, "NYSE")

    main = pd.concat([iex_out["main"], nyse_out["main"]], ignore_index=True)
    robust = pd.concat([iex_out["robust"], nyse_out["robust"]], ignore_index=True)
    exclusions = pd.concat([iex_out["exclusions"], nyse_out["exclusions"]], ignore_index=True)

    # Compact primary table: IEX/NYSE mid>=1 all months.
    compact = main.loc[
        main["slice"].isin(["IEX|all_months|mid>=1", "NYSE|all_months|mid>=1"])
        & main["liquidity_quintile"].notna()
    ].copy()
    compact.to_csv(OUT_TABLES / "spread_scaled_main.csv", index=False)
    main.to_csv(OUT_TABLES / "spread_scaled_by_slice.csv", index=False)
    robust.to_csv(OUT_TABLES / "spread_scaled_robustness.csv", index=False)
    exclusions.to_csv(OUT_TABLES / "spread_scaled_exclusions.csv", index=False)

    raw_path = Path("results/pilot/tables/matched_delta_rs_by_quintile.csv")
    if raw_path.exists():
        raw = pd.read_csv(raw_path)
        plot_raw_vs_scaled(raw, main, OUT_FIGURES / "raw_vs_spread_scaled_iex.png")

    focus = compact.sort_values(["slice", "liquidity_quintile"])
    cols = [
        "slice",
        "liquidity_quintile",
        "n_pairs",
        "vw_G",
        "ci_G_lo",
        "ci_G_hi",
        "vw_ddelta_rs",
        "vw_quoted_bps",
        "ratio_of_means",
    ]
    print(focus[cols].to_string(index=False))
    print(f"wrote under {OUT}")


if __name__ == "__main__":
    main()
