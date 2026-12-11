"""Pilot: matched post-trade realized-spread paths (NMLO vs marketable IOC).

Does not modify paper/essay.tex or existing empirical result files.
Writes only under results/pilot/.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
NYSE_DIR = Path("data/raw/rule605/nyse")
OUT_TABLES = Path("results/pilot/tables")
OUT_FIGURES = Path("results/pilot/figures")

NMLO = "LNNNN"
IOC = "LYNYN"
HORIZONS = [
    ("50ms", "AvgRealSprdPct50millisec"),
    ("1s", "AvgRealSprdPct1sec"),
    ("15s", "AvgRealSprdPct15sec"),
    ("1min", "AvgRealSprdPct1min"),
    ("5min", "AvgRealSprdPct5min"),
]
MATCH_KEYS = ["venue", "month", "Symbol", "OrderSize"]
BOOTSTRAPS = 400
SEED = 6052026
NYSE_USECOLS = [
    "RptDate",
    "Symbol",
    "LotSizeFlag",
    "OrderSize",
    "OrderType",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
    "AvgRealSprdPct50millisec",
    "AvgRealSprdPct1sec",
    "AvgRealSprdPct15sec",
    "AvgRealSprdPct1min",
    "AvgRealSprdPct5min",
    "ExctdOrderMidPtAvg",
    "ExctdOrderAvgQuotSprd",
    "AvgEffctvSprdPct",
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


def _weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not mask.any():
        return float("nan")
    return float(np.average(values[mask], weights=weights[mask]))


def stock_cluster_ci(values: np.ndarray, weights: np.ndarray, symbols: np.ndarray) -> tuple[float, float, float]:
    """Share-weighted mean and stock-clustered bootstrap 95% CI."""
    point = _weighted_mean(values, weights)
    codes, uniques = pd.factorize(symbols)
    if len(uniques) < 2 or not np.isfinite(point):
        return point, float("nan"), float("nan")
    row_lists = [np.flatnonzero(codes == i) for i in range(len(uniques))]
    rng = np.random.default_rng(SEED)
    boots = np.empty(BOOTSTRAPS, dtype=float)
    for b in range(BOOTSTRAPS):
        draw = rng.integers(0, len(uniques), size=len(uniques))
        idx = np.concatenate([row_lists[i] for i in draw])
        boots[b] = _weighted_mean(values[idx], weights[idx])
    lo, hi = np.nanquantile(boots, [0.025, 0.975])
    return point, float(lo), float(hi)


def assign_liquidity_quintiles(frame: pd.DataFrame) -> pd.DataFrame:
    marketable = frame.loc[
        frame["OrderType"].isin(["LYNNN", "LYNYN", "MXXNN"])
        & frame["ExctdOrderMidPtAvg"].notna()
        & frame["ExctdOrderAvgQuotSprd"].notna()
        & frame["executed_qty"].gt(0)
    ].copy()
    marketable["quoted_pct"] = marketable["ExctdOrderAvgQuotSprd"] / marketable["ExctdOrderMidPtAvg"]
    marketable["w_qs"] = marketable["quoted_pct"] * marketable["executed_qty"]
    ranks = marketable.groupby(["month", "Symbol"], as_index=False).agg(
        w_qs=("w_qs", "sum"),
        executed_qty=("executed_qty", "sum"),
    )
    ranks["marketable_quoted_spread_pct"] = ranks["w_qs"] / ranks["executed_qty"]
    ranks["liquidity_quintile"] = ranks.groupby("month")["marketable_quoted_spread_pct"].transform(
        lambda s: pd.qcut(s, 5, labels=[1, 2, 3, 4, 5], duplicates="drop")
    )
    ranks["liquidity_quintile"] = ranks["liquidity_quintile"].astype(float)
    return ranks[["month", "Symbol", "liquidity_quintile", "marketable_quoted_spread_pct"]]


def symbol_month_mid(frame: pd.DataFrame) -> pd.DataFrame:
    use = frame.loc[frame["ExctdOrderMidPtAvg"].notna() & frame["executed_qty"].gt(0)].copy()
    use["w_mid"] = use["ExctdOrderMidPtAvg"] * use["executed_qty"]
    out = use.groupby(["month", "Symbol"], as_index=False).agg(
        w_mid=("w_mid", "sum"),
        executed_qty=("executed_qty", "sum"),
    )
    out["symbol_mid"] = out["w_mid"] / out["executed_qty"]
    return out[["month", "Symbol", "symbol_mid"]]


def load_iex() -> pd.DataFrame:
    frame = pd.read_parquet(PANEL)
    frame = frame.loc[frame["LotSizeFlag"].eq("ROUND")].copy()
    frame["venue"] = "IEX"
    frame["month"] = frame["RptDate"].astype(int)
    frame["Symbol"] = frame["Symbol"].astype(str).str.strip().str.upper()
    return frame


def load_nyse() -> pd.DataFrame:
    pieces = []
    for month in (202608, 202609):
        path = NYSE_DIR / f"XNYS{month}.zip"
        raw = pd.read_csv(BytesIO(_text_bytes(path)), sep="|", usecols=NYSE_USECOLS)
        raw["Symbol"] = raw["Symbol"].fillna("").astype(str).str.strip().str.upper()
        raw = raw.loc[raw["Symbol"].ne("") & raw["LotSizeFlag"].eq("ROUND")].copy()
        for column in NYSE_USECOLS:
            if column in {"RptDate", "Symbol", "LotSizeFlag", "OrderType"}:
                continue
            raw[column] = pd.to_numeric(raw[column], errors="coerce")
        raw["venue"] = "NYSE"
        raw["month"] = int(month)
        raw["executed_qty"] = raw["CvrdOrderExctdQty"].fillna(0) + raw["CvrdOrderExctdAwayQty"].fillna(0)
        pieces.append(raw)
    frame = pd.concat(pieces, ignore_index=True)
    ranks = assign_liquidity_quintiles(frame)
    mids = symbol_month_mid(frame)
    frame = frame.merge(ranks, on=["month", "Symbol"], how="left")
    frame = frame.merge(mids, on=["month", "Symbol"], how="left")
    return frame


def order_type_cells(frame: pd.DataFrame, order_type: str) -> pd.DataFrame:
    use = frame.loc[frame["OrderType"].eq(order_type) & frame["executed_qty"].gt(0)].copy()
    keep = MATCH_KEYS + ["liquidity_quintile", "executed_qty", "ExctdOrderMidPtAvg", "AvgEffctvSprdPct"]
    keep += [col for _, col in HORIZONS]
    use = use[keep]
    # Collapse rare duplicate cells by executed-share weights.
    agg = {col: "sum" for col in ["executed_qty"]}
    for _, col in HORIZONS:
        use[f"w_{col}"] = use[col] * use["executed_qty"]
        agg[f"w_{col}"] = "sum"
    use["w_mid"] = use["ExctdOrderMidPtAvg"] * use["executed_qty"]
    use["w_eff"] = use["AvgEffctvSprdPct"] * use["executed_qty"]
    agg["w_mid"] = "sum"
    agg["w_eff"] = "sum"
    agg["liquidity_quintile"] = "first"
    g = use.groupby(MATCH_KEYS, as_index=False).agg(agg)
    g["cell_mid"] = g["w_mid"] / g["executed_qty"]
    g["effective_bps"] = g["w_eff"] / g["executed_qty"] * 1e4
    for label, col in HORIZONS:
        g[f"rs_{label}_bps"] = g[f"w_{col}"] / g["executed_qty"] * 1e4
    g["delta_rs_bps"] = g["rs_5min_bps"] - g["rs_50ms_bps"]
    g["order_type"] = order_type
    return g[
        MATCH_KEYS
        + [
            "order_type",
            "liquidity_quintile",
            "executed_qty",
            "cell_mid",
            "effective_bps",
            "delta_rs_bps",
            *[f"rs_{label}_bps" for label, _ in HORIZONS],
        ]
    ]


def build_matched(frame: pd.DataFrame) -> pd.DataFrame:
    if "symbol_mid" not in frame.columns:
        mids = symbol_month_mid(frame)
        frame = frame.merge(mids, on=["month", "Symbol"], how="left")
    nmlo = order_type_cells(frame, NMLO)
    ioc = order_type_cells(frame, IOC)
    paired = nmlo.merge(ioc, on=MATCH_KEYS, suffixes=("_nmlo", "_ioc"))
    # Require both horizons for the primary outcome.
    paired = paired.loc[
        paired["rs_50ms_bps_nmlo"].notna()
        & paired["rs_5min_bps_nmlo"].notna()
        & paired["rs_50ms_bps_ioc"].notna()
        & paired["rs_5min_bps_ioc"].notna()
    ].copy()
    if "liquidity_quintile_nmlo" in paired.columns:
        paired["liquidity_quintile"] = paired["liquidity_quintile_nmlo"].fillna(paired["liquidity_quintile_ioc"])
    mid_map = frame.groupby(["venue", "month", "Symbol"], as_index=False)["symbol_mid"].first()
    paired = paired.merge(mid_map, on=["venue", "month", "Symbol"], how="left")
    paired["delta_rs_nmlo"] = paired["delta_rs_bps_nmlo"]
    paired["delta_rs_ioc"] = paired["delta_rs_bps_ioc"]
    paired["ddelta_rs"] = paired["delta_rs_nmlo"] - paired["delta_rs_ioc"]
    paired["pair_weight"] = paired["executed_qty_nmlo"] + paired["executed_qty_ioc"]
    paired["nmlo_weight"] = paired["executed_qty_nmlo"]
    return paired


def apply_price_filter(paired: pd.DataFrame, minimum: float) -> pd.DataFrame:
    if minimum <= 0:
        return paired.copy()
    return paired.loc[paired["symbol_mid"].ge(minimum)].copy()


def summarize_delta(paired: pd.DataFrame, slice_name: str, group_cols: list[str]) -> pd.DataFrame:
    rows = []
    if paired.empty:
        return pd.DataFrame()
    groups = paired.groupby(group_cols, dropna=False) if group_cols else [(tuple(), paired)]
    for key, group in groups:
        if not isinstance(key, tuple):
            key = (key,)
        meta = dict(zip(group_cols, key))
        for weight_name, weight_col in (("pair_exec", "pair_weight"), ("nmlo_exec", "nmlo_weight")):
            vw_nmlo, lo_n, hi_n = stock_cluster_ci(
                group["delta_rs_nmlo"].to_numpy(float),
                group[weight_col].to_numpy(float),
                group["Symbol"].to_numpy(),
            )
            vw_ioc, lo_i, hi_i = stock_cluster_ci(
                group["delta_rs_ioc"].to_numpy(float),
                group[weight_col].to_numpy(float),
                group["Symbol"].to_numpy(),
            )
            vw_dd, lo_d, hi_d = stock_cluster_ci(
                group["ddelta_rs"].to_numpy(float),
                group[weight_col].to_numpy(float),
                group["Symbol"].to_numpy(),
            )
            rows.append(
                {
                    "slice": slice_name,
                    **meta,
                    "weight": weight_name,
                    "n_pairs": len(group),
                    "n_symbols": int(group["Symbol"].nunique()),
                    "exec_nmlo": float(group["executed_qty_nmlo"].sum()),
                    "exec_ioc": float(group["executed_qty_ioc"].sum()),
                    "vw_delta_rs_nmlo": vw_nmlo,
                    "ci_nmlo_lo": lo_n,
                    "ci_nmlo_hi": hi_n,
                    "vw_delta_rs_ioc": vw_ioc,
                    "ci_ioc_lo": lo_i,
                    "ci_ioc_hi": hi_i,
                    "vw_ddelta_rs": vw_dd,
                    "ci_ddelta_lo": lo_d,
                    "ci_ddelta_hi": hi_d,
                    "frac_ddelta_positive": float((group["ddelta_rs"] > 0).mean()),
                    "median_ddelta_rs": float(group["ddelta_rs"].median()),
                }
            )
    return pd.DataFrame(rows)


def summarize_profiles(paired: pd.DataFrame, slice_name: str) -> pd.DataFrame:
    rows = []
    if paired.empty:
        return pd.DataFrame()
    for quintile, group in paired.groupby("liquidity_quintile", dropna=False):
        for side, suffix, wcol in (
            ("NMLO", "_nmlo", "executed_qty_nmlo"),
            ("IOC", "_ioc", "executed_qty_ioc"),
        ):
            for label, _ in HORIZONS:
                col = f"rs_{label}_bps{suffix}"
                vw = _weighted_mean(group[col].to_numpy(float), group[wcol].to_numpy(float))
                rows.append(
                    {
                        "slice": slice_name,
                        "liquidity_quintile": quintile,
                        "order_type": side,
                        "horizon": label,
                        "realized_bps": vw,
                        "executed_shares": float(group[wcol].sum()),
                        "n_pairs": len(group),
                        "n_symbols": int(group["Symbol"].nunique()),
                    }
                )
    return pd.DataFrame(rows)


def unmatched_profiles(frame: pd.DataFrame, slice_name: str, minimum: float) -> pd.DataFrame:
    """Aggregate order-type averages without matching (diagnostic contrast)."""
    work = frame.copy()
    if "symbol_mid" not in work.columns:
        work = work.merge(symbol_month_mid(work), on=["month", "Symbol"], how="left")
    if minimum > 0:
        work = work.loc[work["symbol_mid"].ge(minimum)]
    rows = []
    for order_type in (NMLO, IOC):
        subset = work.loc[work["OrderType"].eq(order_type) & work["executed_qty"].gt(0)]
        for quintile, group in subset.groupby("liquidity_quintile", dropna=False):
            for label, col in HORIZONS:
                use = group.loc[group[col].notna()]
                vw = _weighted_mean(use[col].to_numpy(float) * 1e4, use["executed_qty"].to_numpy(float))
                rows.append(
                    {
                        "slice": slice_name,
                        "matched": False,
                        "liquidity_quintile": quintile,
                        "order_type": "NMLO" if order_type == NMLO else "IOC",
                        "horizon": label,
                        "realized_bps": vw,
                        "executed_shares": float(use["executed_qty"].sum()),
                        "n_symbols": int(use["Symbol"].nunique()),
                    }
                )
    return pd.DataFrame(rows)


def sign_convention_check(paired: pd.DataFrame) -> pd.DataFrame:
    """Document Rule 605 sign and the share of positive realized spreads."""
    rows = []
    for side, suffix, wcol in (("NMLO", "_nmlo", "executed_qty_nmlo"), ("IOC", "_ioc", "executed_qty_ioc")):
        for label, _ in HORIZONS:
            col = f"rs_{label}_bps{suffix}"
            vals = paired[col]
            w = paired[wcol]
            rows.append(
                {
                    "order_type": side,
                    "horizon": label,
                    "definition": "Buy: 2(P - M_later); Sell: 2(M_later - P); positive = cost to reported order",
                    "share_positive_pairs": float((vals > 0).mean()),
                    "vw_realized_bps": _weighted_mean(vals.to_numpy(float), w.to_numpy(float)),
                    "n_pairs": int(vals.notna().sum()),
                }
            )
    rows.append(
        {
            "order_type": "NOTE",
            "horizon": "delta",
            "definition": "DeltaRS = RS_5min - RS_50ms; positive means later midpoint moved against the reported order relative to 50ms",
            "share_positive_pairs": float((paired["delta_rs_nmlo"] > 0).mean()),
            "vw_realized_bps": float("nan"),
            "n_pairs": len(paired),
        }
    )
    return pd.DataFrame(rows)


def selection_diagnostics(paired: pd.DataFrame, frame: pd.DataFrame, slice_name: str) -> pd.DataFrame:
    """Compare matched cells to all executed cells of each order type."""
    rows = []
    work = frame.copy()
    if "symbol_mid" not in work.columns:
        work = work.merge(symbol_month_mid(work), on=["month", "Symbol"], how="left")
    # Recover the mid floor from slice names like "IEX|all_months|mid>=1".
    minimum = 0.0
    if "mid>=" in slice_name:
        minimum = float(slice_name.split("mid>=")[-1])
    if minimum > 0:
        work = work.loc[work["symbol_mid"].ge(minimum)].copy()
    for order_type, label in ((NMLO, "NMLO"), (IOC, "IOC")):
        all_cells = order_type_cells(work, order_type)
        all_cells = all_cells.loc[
            all_cells["rs_50ms_bps"].notna() & all_cells["rs_5min_bps"].notna()
        ]
        matched_keys = paired[MATCH_KEYS].drop_duplicates()
        matched_cells = all_cells.merge(matched_keys, on=MATCH_KEYS, how="inner")
        for tag, cells in (("all_executed", all_cells), ("matched", matched_cells)):
            rows.append(
                {
                    "slice": slice_name,
                    "order_type": label,
                    "sample": tag,
                    "n_cells": len(cells),
                    "n_symbols": int(cells["Symbol"].nunique()),
                    "executed_shares": float(cells["executed_qty"].sum()),
                    "vw_delta_rs": _weighted_mean(
                        cells["delta_rs_bps"].to_numpy(float), cells["executed_qty"].to_numpy(float)
                    ),
                    "vw_mid": _weighted_mean(cells["cell_mid"].to_numpy(float), cells["executed_qty"].to_numpy(float)),
                    "mean_log_exec": float(np.log(cells["executed_qty"].clip(lower=1)).mean()) if len(cells) else float("nan"),
                }
            )
    return pd.DataFrame(rows)


def plot_delta_by_quintile(summary: pd.DataFrame, path: Path, title: str) -> None:
    use = summary.loc[
        summary["weight"].eq("pair_exec")
        & summary["liquidity_quintile"].notna()
        & ~summary["slice"].str.contains("month=", na=False)
    ].copy()
    if use.empty:
        return
    use["liquidity_quintile"] = use["liquidity_quintile"].astype(float)
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), sharey=True)
    for ax, venue in zip(axes, ("IEX", "NYSE")):
        sub = use.loc[use["venue"].eq(venue) & use["slice"].str.contains("mid>=1")]
        if sub.empty:
            sub = use.loc[use["venue"].eq(venue)]
        # Prefer the pooled mid>=1 slice if present.
        preferred = sub.loc[sub["slice"].eq(f"{venue}|all_months|mid>=1")]
        if preferred.empty:
            preferred = sub
        preferred = preferred.sort_values("liquidity_quintile")
        x = preferred["liquidity_quintile"].to_numpy()
        ax.plot(x, preferred["vw_delta_rs_nmlo"], marker="o", label="NMLO ΔRS")
        ax.plot(x, preferred["vw_delta_rs_ioc"], marker="s", label="IOC ΔRS")
        ax.fill_between(x, preferred["ci_ddelta_lo"], preferred["ci_ddelta_hi"], alpha=0.15, label="ΔΔRS 95% CI")
        ax.plot(x, preferred["vw_ddelta_rs"], marker="D", linestyle="--", color="black", label="ΔΔRS")
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.set_title(venue)
        ax.set_xlabel("Liquidity quintile (1=most liquid)")
        ax.set_xticks([1, 2, 3, 4, 5])
    axes[0].set_ylabel("Share-weighted basis points")
    axes[1].legend(fontsize=8, loc="best")
    fig.suptitle(title)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_matched_profiles(profiles: pd.DataFrame, path: Path, title: str) -> None:
    use = profiles.loc[profiles["slice"].str.contains("IEX\\|all_months\\|mid>=1", regex=True)].copy()
    if use.empty:
        return
    order = [label for label, _ in HORIZONS]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), sharey=False)
    for ax, side in zip(axes, ("NMLO", "IOC")):
        sub = use.loc[use["order_type"].eq(side)]
        for quintile in sorted(sub["liquidity_quintile"].dropna().unique()):
            g = sub.loc[sub["liquidity_quintile"].eq(quintile)].set_index("horizon").loc[order]
            ax.plot(order, g["realized_bps"], marker="o", label=f"Q{int(quintile)}")
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.set_title(side)
        ax.set_xlabel("Post-execution horizon")
    axes[0].set_ylabel("Share-weighted realized spread (bps)")
    axes[1].legend(fontsize=8, ncol=1, loc="best")
    fig.suptitle(title)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run_venue(frame: pd.DataFrame, venue: str) -> dict[str, pd.DataFrame]:
    frame = frame.loc[frame["venue"].eq(venue)].copy()
    if "symbol_mid" not in frame.columns:
        frame = frame.merge(symbol_month_mid(frame), on=["month", "Symbol"], how="left")
    paired_all = build_matched(frame)
    delta_rows = []
    profile_rows = []
    unmatched_rows = []
    selection_rows = []
    for minimum in (0.0, 1.0, 5.0):
        for month_label, months in (("all_months", (202608, 202609)), ("month=202608", (202608,)), ("month=202609", (202609,))):
            paired = apply_price_filter(paired_all.loc[paired_all["month"].isin(months)], minimum)
            slice_name = f"{venue}|{month_label}|mid>={int(minimum) if minimum >= 1 else 0}"
            delta_rows.append(summarize_delta(paired, slice_name, ["venue", "liquidity_quintile"]))
            # Pooled across quintiles for venue-level readout.
            delta_rows.append(summarize_delta(paired.assign(liquidity_quintile=np.nan), slice_name, ["venue", "liquidity_quintile"]))
            profile_rows.append(summarize_profiles(paired, slice_name))
            if month_label == "all_months":
                unmatched_rows.append(unmatched_profiles(frame.loc[frame["month"].isin(months)], slice_name, minimum))
                selection_rows.append(selection_diagnostics(paired, frame.loc[frame["month"].isin(months)], slice_name))
    return {
        "delta": pd.concat(delta_rows, ignore_index=True) if delta_rows else pd.DataFrame(),
        "profiles": pd.concat(profile_rows, ignore_index=True) if profile_rows else pd.DataFrame(),
        "unmatched": pd.concat(unmatched_rows, ignore_index=True) if unmatched_rows else pd.DataFrame(),
        "selection": pd.concat(selection_rows, ignore_index=True) if selection_rows else pd.DataFrame(),
        "paired_mid1": apply_price_filter(paired_all, 1.0),
        "paired_all": paired_all,
    }


def main() -> None:
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_FIGURES.mkdir(parents=True, exist_ok=True)

    iex = load_iex()
    # Ensure IEX has symbol_mid from panel midpoints.
    iex = iex.merge(symbol_month_mid(iex), on=["month", "Symbol"], how="left")
    nyse = load_nyse()

    iex_out = run_venue(iex, "IEX")
    nyse_out = run_venue(nyse, "NYSE")

    delta = pd.concat([iex_out["delta"], nyse_out["delta"]], ignore_index=True)
    profiles = pd.concat([iex_out["profiles"], nyse_out["profiles"]], ignore_index=True)
    unmatched = pd.concat([iex_out["unmatched"], nyse_out["unmatched"]], ignore_index=True)
    selection = pd.concat([iex_out["selection"], nyse_out["selection"]], ignore_index=True)

    # Primary matched pair file for audit (IEX mid>=1, all months).
    iex_pairs = iex_out["paired_mid1"].copy()
    iex_pairs.to_csv(OUT_TABLES / "matched_pairs_iex_mid1.csv", index=False)

    sign = sign_convention_check(iex_out["paired_mid1"] if len(iex_out["paired_mid1"]) else iex_out["paired_all"])
    sign.to_csv(OUT_TABLES / "sign_convention_check.csv", index=False)

    # Keep concise main tables: pair-exec weights only in the headline file.
    headline = delta.loc[delta["weight"].eq("pair_exec")].copy()
    headline.to_csv(OUT_TABLES / "matched_delta_rs_by_quintile.csv", index=False)
    delta.to_csv(OUT_TABLES / "matched_delta_rs_by_quintile_all_weights.csv", index=False)
    profiles.to_csv(OUT_TABLES / "matched_rs_profiles.csv", index=False)
    unmatched.to_csv(OUT_TABLES / "unmatched_rs_profiles.csv", index=False)
    selection.to_csv(OUT_TABLES / "selection_diagnostics.csv", index=False)

    # Compact decision table: IEX vs NYSE, mid filters, Q1-Q4 and Q5, all months.
    decision = headline.loc[
        headline["slice"].str.contains("all_months")
        & headline["liquidity_quintile"].notna()
    ].copy()
    decision.to_csv(OUT_TABLES / "pilot_decision_grid.csv", index=False)

    plot_delta_by_quintile(
        headline,
        OUT_FIGURES / "matched_delta_rs_by_quintile.png",
        "Matched ΔRS = RS(5min) − RS(50ms), share-weighted (mid ≥ $1)",
    )
    plot_matched_profiles(
        profiles,
        OUT_FIGURES / "matched_rs_profiles_iex.png",
        "IEX matched realized-spread profiles by liquidity quintile (mid ≥ $1)",
    )

    # Print a short console summary for the session assessment.
    focus = headline.loc[
        headline["slice"].isin(
            [
                "IEX|all_months|mid>=0",
                "IEX|all_months|mid>=1",
                "IEX|all_months|mid>=5",
                "NYSE|all_months|mid>=1",
            ]
        )
        & headline["liquidity_quintile"].notna()
        & headline["weight"].eq("pair_exec")
    ]
    cols = [
        "slice",
        "liquidity_quintile",
        "n_pairs",
        "n_symbols",
        "vw_delta_rs_nmlo",
        "vw_delta_rs_ioc",
        "vw_ddelta_rs",
        "ci_ddelta_lo",
        "ci_ddelta_hi",
    ]
    print(focus[cols].sort_values(["slice", "liquidity_quintile"]).to_string(index=False))
    print(f"wrote tables under {OUT_TABLES}")
    print(f"wrote figures under {OUT_FIGURES}")


if __name__ == "__main__":
    main()
