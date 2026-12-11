"""Cell-level speed vs price-quality pilot under revised Rule 605.

Writes only under experiments/speed_quality/. Does not touch paper/, submission/,
existing src/, or existing results/.

Feasibility bound: spreads and time-to-execution buckets are co-reported as
separate cell aggregates. This script never claims bucket-conditional prices
for individual executions.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RESULTS = OUT / "results"
FIGURES = OUT / "figures"

VENUE_SPECS = [
    ("IEX", ROOT / "data/raw/rule605/iex/IEXG_202608.zip"),
    ("IEX", ROOT / "data/raw/rule605/iex/IEXG_202609.zip"),
    ("NYSE", ROOT / "data/raw/rule605/nyse/XNYS202608.zip"),
    ("NYSE", ROOT / "data/raw/rule605/nyse/XNYS202609.zip"),
    ("Arca", ROOT / "data/raw/rule605/nyse_group/ARCX202608.zip"),
    ("Arca", ROOT / "data/raw/rule605/nyse_group/ARCX202609.zip"),
]

BUCKETS = [
    "CvrdOrderQtyto100microsec",
    "CvrdOrderQtyto1millisec",
    "CvrdOrderQtyto10millisec",
    "CvrdOrderQtyto1sec",
    "CvrdOrderQtyto10sec",
    "CvrdOrderQtyto30sec",
    "CvrdOrderQtyto5min",
    "CvrdOrderQtyOthr",
]
# Midpoints (ms) for a constructed diagnostic average only.
BUCKET_MID_MS = np.array([0.05, 0.55, 5.5, 505.0, 5500.0, 20000.0, 165000.0, 600000.0])

USECOLS = [
    "RptDate",
    "Symbol",
    "LotSizeFlag",
    "OrderSize",
    "OrderType",
    "CvrdOrderQty",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
    *BUCKETS,
    "AvgEffctvSprdPct",
    "AvgEFQPct",
    "AvgRealSprdPct1min",
    "ExctdOrderMidPtAvg",
    "ExctdOrderAvgQuotSprd",
    "FilledOrderWghtdAvgTime",
]

PRIMARY_ORDER = "LYNYN"
ROBUST_ORDER = "LYNNN"
MATCH_KEYS = ["Symbol", "RptDate", "OrderType", "OrderSize"]
VENUE_ORDER = ["IEX", "NYSE", "Arca"]
MIN_CELL_EXEC = 100.0
SIZE_LABELS = {
    0: "<$250",
    250: "$250–1k",
    1000: "$1–5k",
    5000: "$5–10k",
    10000: "$10–20k",
    20000: "$20–50k",
    50000: "$50–200k",
    200000: "$200k+",
}


def _text_bytes(path: Path) -> bytes:
    with zipfile.ZipFile(path) as outer:
        name = next(item for item in outer.namelist() if item.lower().endswith((".txt", ".zip")))
        payload = outer.read(name)
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(BytesIO(payload)) as inner:
                inner_name = next(item for item in inner.namelist() if item.lower().endswith(".txt"))
                payload = inner.read(inner_name)
    return payload


def load_venue(path: Path, venue: str) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_text_bytes(path)), sep="|", usecols=USECOLS)
    for column in USECOLS:
        if column in {"RptDate", "Symbol", "LotSizeFlag", "OrderType"}:
            continue
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["Symbol"] = frame["Symbol"].fillna("").astype(str).str.strip()
    frame = frame.loc[
        frame["Symbol"].ne("")
        & frame["LotSizeFlag"].eq("ROUND")
        & frame["OrderType"].isin([PRIMARY_ORDER, ROBUST_ORDER])
    ].copy()
    frame["venue"] = venue
    frame["executed_qty"] = frame["CvrdOrderExctdQty"].fillna(0) + frame["CvrdOrderExctdAwayQty"].fillna(0)
    for bucket in BUCKETS:
        frame[bucket] = frame[bucket].fillna(0.0)
    executed = frame["executed_qty"]
    with np.errstate(divide="ignore", invalid="ignore"):
        frame["share_lt_100us"] = np.where(executed.gt(0), frame[BUCKETS[0]] / executed, np.nan)
        frame["share_lt_1ms"] = np.where(
            executed.gt(0),
            (frame[BUCKETS[0]] + frame[BUCKETS[1]]) / executed,
            np.nan,
        )
        qty = frame[BUCKETS].to_numpy(dtype=float)
        approx = (qty * BUCKET_MID_MS).sum(axis=1)
        frame["approx_avg_ms"] = np.where(executed.gt(0), approx / executed, np.nan)
    frame["quoted_spread_pct"] = frame["ExctdOrderAvgQuotSprd"] / frame["ExctdOrderMidPtAvg"]
    frame["eff_bps"] = frame["AvgEffctvSprdPct"] * 1e4
    frame["rs_1min_bps"] = frame["AvgRealSprdPct1min"] * 1e4
    return frame


def share_weighted(frame: pd.DataFrame, column: str, weight: str = "executed_qty") -> float:
    use = frame.loc[frame[column].notna() & frame[weight].gt(0)]
    if use.empty:
        return float("nan")
    total = use[weight].sum()
    if total <= 0:
        return float("nan")
    return float((use[column] * use[weight]).sum() / total)


def attach_liquidity_quintiles(panel: pd.DataFrame) -> pd.DataFrame:
    marketable = panel.loc[
        panel["OrderType"].isin([PRIMARY_ORDER, ROBUST_ORDER])
        & panel["quoted_spread_pct"].notna()
        & panel["executed_qty"].gt(0)
    ]
    weights = marketable["executed_qty"]
    grouped = (
        marketable.assign(weighted=marketable["quoted_spread_pct"] * weights)
        .groupby(["RptDate", "Symbol"], as_index=False)
        .agg(quoted_spread_pct=("weighted", "sum"), executed_qty=("executed_qty", "sum"))
    )
    grouped["quoted_spread_pct"] = grouped["quoted_spread_pct"] / grouped["executed_qty"]
    grouped["liquidity_quintile"] = grouped.groupby("RptDate")["quoted_spread_pct"].transform(
        lambda series: pd.qcut(series, 5, labels=[1, 2, 3, 4, 5], duplicates="drop")
    )
    ranks = grouped[["RptDate", "Symbol", "liquidity_quintile", "quoted_spread_pct"]].rename(
        columns={"quoted_spread_pct": "symbol_quoted_spread_pct"}
    )
    return panel.merge(ranks, on=["RptDate", "Symbol"], how="left")


def eligible_cells(frame: pd.DataFrame, order_type: str, min_exec: float = MIN_CELL_EXEC) -> pd.DataFrame:
    return frame.loc[
        frame["OrderType"].eq(order_type)
        & frame["executed_qty"].ge(min_exec)
        & frame["AvgEffctvSprdPct"].notna()
        & frame["share_lt_100us"].notna()
    ].copy()


def three_venue_match(frame: pd.DataFrame, order_type: str, min_exec: float = MIN_CELL_EXEC) -> pd.DataFrame:
    use = eligible_cells(frame, order_type, min_exec)
    counts = use.groupby(MATCH_KEYS)["venue"].nunique()
    keys = counts.loc[counts.eq(3)].reset_index()[MATCH_KEYS]
    matched = use.merge(keys, on=MATCH_KEYS, how="inner")
    return matched


def pairwise_match(frame: pd.DataFrame, order_type: str, left: str, right: str, min_exec: float = MIN_CELL_EXEC) -> pd.DataFrame:
    use = eligible_cells(frame, order_type, min_exec)
    a = use.loc[use["venue"].eq(left)].set_index(MATCH_KEYS)
    b = use.loc[use["venue"].eq(right)].set_index(MATCH_KEYS)
    common = a.index.intersection(b.index)
    left_df = a.loc[common].reset_index()
    right_df = b.loc[common].reset_index()
    out = left_df[MATCH_KEYS].copy()
    out["venue_a"] = left
    out["venue_b"] = right
    out["exec_a"] = left_df["executed_qty"].to_numpy()
    out["exec_b"] = right_df["executed_qty"].to_numpy()
    out["pair_weight"] = out["exec_a"] + out["exec_b"]
    for col, name in [
        ("share_lt_100us", "speed"),
        ("share_lt_1ms", "speed_1ms"),
        ("approx_avg_ms", "avg_ms"),
        ("eff_bps", "eff"),
        ("AvgEFQPct", "efq"),
        ("rs_1min_bps", "rs"),
        ("ExctdOrderMidPtAvg", "mid"),
    ]:
        out[f"{name}_a"] = left_df[col].to_numpy()
        out[f"{name}_b"] = right_df[col].to_numpy()
        out[f"d_{name}"] = out[f"{name}_a"] - out[f"{name}_b"]
    out["faster_is_a"] = out["speed_a"] > out["speed_b"]
    out["faster_lower_eff"] = np.where(
        out["speed_a"] == out["speed_b"],
        np.nan,
        np.where(out["faster_is_a"], out["eff_a"] < out["eff_b"], out["eff_b"] < out["eff_a"]),
    )
    return out


def venue_summary(frame: pd.DataFrame, label: str) -> pd.DataFrame:
    rows = []
    for (venue, month, order_type), group in frame.groupby(["venue", "RptDate", "OrderType"], sort=False):
        rows.append(
            {
                "sample": label,
                "venue": venue,
                "month": int(month),
                "order_type": order_type,
                "cells": len(group),
                "executed_shares": float(group["executed_qty"].sum()),
                "share_lt_100us": share_weighted(group, "share_lt_100us"),
                "share_lt_1ms": share_weighted(group, "share_lt_1ms"),
                "approx_avg_ms": share_weighted(group, "approx_avg_ms"),
                "eff_bps": share_weighted(group, "eff_bps"),
                "efq": share_weighted(group, "AvgEFQPct"),
                "rs_1min_bps": share_weighted(group, "rs_1min_bps"),
                "filled_time_nonnull_share": float(group["FilledOrderWghtdAvgTime"].notna().mean()),
            }
        )
    # Pool months
    for (venue, order_type), group in frame.groupby(["venue", "OrderType"], sort=False):
        rows.append(
            {
                "sample": label,
                "venue": venue,
                "month": "pooled",
                "order_type": order_type,
                "cells": len(group),
                "executed_shares": float(group["executed_qty"].sum()),
                "share_lt_100us": share_weighted(group, "share_lt_100us"),
                "share_lt_1ms": share_weighted(group, "share_lt_1ms"),
                "approx_avg_ms": share_weighted(group, "approx_avg_ms"),
                "eff_bps": share_weighted(group, "eff_bps"),
                "efq": share_weighted(group, "AvgEFQPct"),
                "rs_1min_bps": share_weighted(group, "rs_1min_bps"),
                "filled_time_nonnull_share": float(group["FilledOrderWghtdAvgTime"].notna().mean()),
            }
        )
    return pd.DataFrame(rows)


def association_table(matched: pd.DataFrame, pairs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    # Within matched triple: venue means (already in venue_summary); add speed-rank test
    for month, group in matched.groupby("RptDate"):
        wide = group.pivot_table(
            index=MATCH_KEYS,
            columns="venue",
            values=["share_lt_100us", "eff_bps", "executed_qty"],
            aggfunc="first",
        )
        # Drop incomplete (should be none)
        wide = wide.dropna()
        if wide.empty:
            continue
        speed = wide["share_lt_100us"]
        eff = wide["eff_bps"]
        w = wide["executed_qty"].sum(axis=1)
        fastest = speed.idxmax(axis=1)
        slowest = speed.idxmin(axis=1)
        eff_fast = pd.Series({idx: eff.loc[idx, venue] for idx, venue in fastest.items()})
        eff_slow = pd.Series({idx: eff.loc[idx, venue] for idx, venue in slowest.items()})
        rows.append(
            {
                "slice": f"matched_triple_month_{month}",
                "n_cells": int(len(wide)),
                "metric": "fastest_vs_slowest_venue",
                "share_faster_lower_eff": float((eff_fast < eff_slow).mean()),
                "sw_delta_eff_fast_minus_slow": float(((eff_fast - eff_slow) * w).sum() / w.sum()),
                "sw_delta_speed_fast_minus_slow": float(((speed.max(axis=1) - speed.min(axis=1)) * w).sum() / w.sum()),
                "corr_speed_eff_iex": float(
                    np.corrcoef(group.loc[group.venue.eq("IEX"), "share_lt_100us"], group.loc[group.venue.eq("IEX"), "eff_bps"])[0, 1]
                )
                if group.venue.eq("IEX").any()
                else np.nan,
            }
        )

    for name, pair in pairs.items():
        w = pair["pair_weight"]
        rows.append(
            {
                "slice": name,
                "n_cells": int(len(pair)),
                "metric": "pairwise_a_minus_b",
                "sw_d_speed": float((pair["d_speed"] * w).sum() / w.sum()),
                "sw_d_eff_bps": float((pair["d_eff"] * w).sum() / w.sum()),
                "sw_d_efq": float((pair["d_efq"] * w).sum() / w.sum()) if pair["d_efq"].notna().any() else np.nan,
                "sw_d_rs_bps": float((pair["d_rs"] * w).sum() / w.sum()),
                "share_faster_lower_eff": float(pair["faster_lower_eff"].mean()),
                "equal_weight_d_eff": float(pair["d_eff"].mean()),
                "corr_d_speed_d_eff": float(np.corrcoef(pair["d_speed"], pair["d_eff"])[0, 1]),
            }
        )
        # OLS slope d_eff on d_speed, symbol-clustered SE via grouped means first pass: use HC0 by symbol
        slope, se, tstat = clustered_slope(pair, "d_eff", "d_speed", "Symbol")
        rows[-1]["ols_slope_deff_on_dspeed"] = slope
        rows[-1]["ols_se_symbol_cluster"] = se
        rows[-1]["ols_t"] = tstat
    return pd.DataFrame(rows)


def clustered_slope(frame: pd.DataFrame, y: str, x: str, cluster: str) -> tuple[float, float, float]:
    """Simple bivariate OLS with cluster-robust SE (one-way)."""
    use = frame[[y, x, cluster]].dropna()
    if len(use) < 3:
        return float("nan"), float("nan"), float("nan")
    yv = use[y].to_numpy(dtype=float)
    xv = use[x].to_numpy(dtype=float)
    x_demean = xv - xv.mean()
    y_demean = yv - yv.mean()
    denom = (x_demean**2).sum()
    if denom <= 0:
        return float("nan"), float("nan"), float("nan")
    beta = float((x_demean * y_demean).sum() / denom)
    resid = y_demean - beta * x_demean
    # Cluster sandwich
    scores = pd.DataFrame({"s": x_demean * resid, "c": use[cluster].to_numpy()})
    meat = scores.groupby("c")["s"].sum()
    meat_val = float((meat**2).sum())
    se = float(np.sqrt(meat_val) / denom)
    tstat = beta / se if se > 0 else float("nan")
    return beta, se, tstat


def heterogeneity_slices(matched: pd.DataFrame, pairs_iex_nyse: pd.DataFrame) -> pd.DataFrame:
    rows = []
    # By notional size on matched triples
    for size, group in matched.groupby("OrderSize"):
        for venue, g in group.groupby("venue"):
            rows.append(
                {
                    "slice_type": "order_size",
                    "slice": SIZE_LABELS.get(int(size), str(size)),
                    "venue": venue,
                    "n_cells": len(g) // 1,
                    "executed_shares": float(g["executed_qty"].sum()),
                    "share_lt_100us": share_weighted(g, "share_lt_100us"),
                    "eff_bps": share_weighted(g, "eff_bps"),
                    "rs_1min_bps": share_weighted(g, "rs_1min_bps"),
                }
            )
    # By liquidity quintile
    keep = matched.loc[matched["liquidity_quintile"].notna()]
    for q, group in keep.groupby("liquidity_quintile"):
        for venue, g in group.groupby("venue"):
            rows.append(
                {
                    "slice_type": "liquidity_quintile",
                    "slice": f"Q{int(q)}",
                    "venue": venue,
                    "n_cells": len(g),
                    "executed_shares": float(g["executed_qty"].sum()),
                    "share_lt_100us": share_weighted(g, "share_lt_100us"),
                    "eff_bps": share_weighted(g, "eff_bps"),
                    "rs_1min_bps": share_weighted(g, "rs_1min_bps"),
                }
            )
    # Pairwise IEX-NYSE by size / month
    for month, group in pairs_iex_nyse.groupby("RptDate"):
        w = group["pair_weight"]
        rows.append(
            {
                "slice_type": "pair_iex_nyse_month",
                "slice": str(int(month)),
                "venue": "IEX-NYSE",
                "n_cells": len(group),
                "executed_shares": float(w.sum()),
                "share_lt_100us": float((group["d_speed"] * w).sum() / w.sum()),
                "eff_bps": float((group["d_eff"] * w).sum() / w.sum()),
                "rs_1min_bps": float((group["d_rs"] * w).sum() / w.sum()),
            }
        )
    return pd.DataFrame(rows)


def robustness_checks(panel: pd.DataFrame, order_type: str = PRIMARY_ORDER) -> pd.DataFrame:
    rows = []
    specs = [
        ("baseline_min100", 100.0, False),
        ("min_exec_1000", 1000.0, False),
        ("min_exec_10000", 10000.0, False),
        ("mid_ge_1", 100.0, True),
    ]
    for label, min_exec, mid_filter in specs:
        frame = panel.copy()
        if mid_filter:
            frame = frame.loc[frame["ExctdOrderMidPtAvg"].ge(1.0)].copy()
        matched = three_venue_match(frame, order_type, min_exec=min_exec)
        if matched.empty:
            continue
        for venue, g in matched.groupby("venue"):
            rows.append(
                {
                    "spec": label,
                    "venue": venue,
                    "n_cells": len(g),
                    "executed_shares": float(g["executed_qty"].sum()),
                    "share_lt_100us": share_weighted(g, "share_lt_100us"),
                    "eff_bps": share_weighted(g, "eff_bps"),
                    "efq": share_weighted(g, "AvgEFQPct"),
                    "rs_1min_bps": share_weighted(g, "rs_1min_bps"),
                }
            )
        pair = pairwise_match(frame, order_type, "IEX", "NYSE", min_exec=min_exec)
        if mid_filter:
            pair = pair.loc[pair["mid_a"].ge(1.0) & pair["mid_b"].ge(1.0)]
        if not pair.empty:
            w = pair["pair_weight"]
            slope, se, tstat = clustered_slope(pair, "d_eff", "d_speed", "Symbol")
            rows.append(
                {
                    "spec": label,
                    "venue": "IEX-NYSE_pair",
                    "n_cells": len(pair),
                    "executed_shares": float(w.sum()),
                    "share_lt_100us": float((pair["d_speed"] * w).sum() / w.sum()),
                    "eff_bps": float((pair["d_eff"] * w).sum() / w.sum()),
                    "efq": float((pair["d_efq"] * w).sum() / w.sum()),
                    "rs_1min_bps": float((pair["d_rs"] * w).sum() / w.sum()),
                    "ols_slope": slope,
                    "ols_t": tstat,
                    "share_faster_lower_eff": float(pair["faster_lower_eff"].mean()),
                }
            )
    # Leave-one-venue: IEX vs Arca only, NYSE vs Arca only already in pairs; add equal-weight venue means
    matched = three_venue_match(panel, order_type, min_exec=MIN_CELL_EXEC)
    for venue, g in matched.groupby("venue"):
        rows.append(
            {
                "spec": "equal_weight_cells",
                "venue": venue,
                "n_cells": len(g),
                "executed_shares": float(g["executed_qty"].sum()),
                "share_lt_100us": float(g["share_lt_100us"].mean()),
                "eff_bps": float(g["eff_bps"].mean()),
                "efq": float(g["AvgEFQPct"].mean()),
                "rs_1min_bps": float(g["rs_1min_bps"].mean()),
            }
        )
    return pd.DataFrame(rows)


def make_figure_venue_profiles(matched: pd.DataFrame, path: Path) -> None:
    """Figure 1: matched-sample share-weighted speed and effective spread by venue."""
    stats = []
    for venue in VENUE_ORDER:
        g = matched.loc[matched["venue"].eq(venue)]
        stats.append(
            {
                "venue": venue,
                "share_lt_100us": share_weighted(g, "share_lt_100us") * 100,
                "eff_bps": share_weighted(g, "eff_bps"),
            }
        )
    tab = pd.DataFrame(stats)

    fig, ax1 = plt.subplots(figsize=(7.2, 4.2))
    x = np.arange(len(tab))
    width = 0.35
    bars = ax1.bar(x - width / 2, tab["share_lt_100us"], width, color="#1f4e79", label="Share executed <100 μs (%)")
    ax1.set_ylabel("Share executed < 100 μs (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(tab["venue"])
    ax1.set_ylim(0, 105)

    ax2 = ax1.twinx()
    ax2.plot(x + width / 2, tab["eff_bps"], color="#c45911", marker="o", linewidth=2, label="Effective spread (bps)")
    ax2.set_ylabel("Share-weighted effective spread (bps)")

    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines + lines2, labels + labels2, loc="upper center", frameon=False)
    ax1.set_title("Matched round-lot marketable IOC cells: speed vs effective spread")
    ax1.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def make_figure_pairwise_bins(pair: pd.DataFrame, path: Path) -> None:
    """Figure 2: bins of IEX−NYSE speed gap vs effective-spread gap."""
    use = pair.loc[pair["pair_weight"].gt(0)].copy()
    # Display window only; means use all weight.
    y_lo, y_hi = use["d_eff"].quantile([0.01, 0.99]).tolist()
    use["speed_bin"] = pd.qcut(use["d_speed"], 10, duplicates="drop")
    rows = []
    for _, g in use.groupby("speed_bin", observed=True):
        w = g["pair_weight"]
        rows.append(
            {
                "d_speed": float((g["d_speed"] * w).sum() / w.sum()),
                "d_eff": float((g["d_eff"] * w).sum() / w.sum()),
                "n": len(g),
            }
        )
    bins = pd.DataFrame(rows)
    overall = float((use["d_eff"] * use["pair_weight"]).sum() / use["pair_weight"].sum())

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.axhline(0, color="0.6", linewidth=0.8)
    ax.axvline(0, color="0.6", linewidth=0.8)
    ax.axhline(overall, color="#c45911", linewidth=1.2, linestyle="--", label=f"SW mean Δeff = {overall:.2f} bps")
    visible = use.loc[use["d_eff"].between(y_lo, y_hi)]
    ax.scatter(visible["d_speed"], visible["d_eff"], s=4, alpha=0.12, color="0.55", rasterized=True)
    ax.plot(bins["d_speed"], bins["d_eff"], color="#1f4e79", marker="o", linewidth=2, label="Share-weighted decile means")
    ax.set_ylim(y_lo, y_hi)
    ax.set_xlabel("IEX − NYSE share executed < 100 μs")
    ax.set_ylabel("IEX − NYSE effective spread (bps)")
    ax.set_title("Matched cell gaps: is a slower venue also a wider-spread venue?")
    ax.legend(frameon=False, loc="best")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main_table_one(venue_tab: pd.DataFrame) -> pd.DataFrame:
    """Main Table 1: matched pooled LYNYN venue profile."""
    use = venue_tab.loc[
        venue_tab["sample"].eq("matched_three_venue")
        & venue_tab["order_type"].eq(PRIMARY_ORDER)
        & venue_tab["month"].eq("pooled")
    ].copy()
    use = use.set_index("venue").reindex(VENUE_ORDER).reset_index()
    cols = [
        "venue",
        "cells",
        "executed_shares",
        "share_lt_100us",
        "share_lt_1ms",
        "approx_avg_ms",
        "eff_bps",
        "efq",
        "rs_1min_bps",
    ]
    return use[cols]


def main_table_two(assoc: pd.DataFrame, het: pd.DataFrame) -> pd.DataFrame:
    """Main Table 2: pairwise associations + key heterogeneity."""
    pair_rows = assoc.loc[assoc["slice"].str.contains("pair_", na=False)].copy()
    pair_rows = pair_rows[
        [
            "slice",
            "n_cells",
            "sw_d_speed",
            "sw_d_eff_bps",
            "sw_d_rs_bps",
            "share_faster_lower_eff",
            "corr_d_speed_d_eff",
            "ols_slope_deff_on_dspeed",
            "ols_t",
        ]
    ]
    # Compact liquidity Q1/Q5 IEX vs NYSE style from heterogeneity venue means
    liq = het.loc[het["slice_type"].eq("liquidity_quintile")].copy()
    return pair_rows


def run() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    panel = pd.concat([load_venue(path, venue) for venue, path in VENUE_SPECS], ignore_index=True)
    panel = attach_liquidity_quintiles(panel)

    # Full eligible vs matched
    full_lynyn = eligible_cells(panel, PRIMARY_ORDER)
    matched = three_venue_match(panel, PRIMARY_ORDER)
    matched_lynnn = three_venue_match(panel, ROBUST_ORDER)

    venue_tab = pd.concat(
        [
            venue_summary(full_lynyn.assign(OrderType=PRIMARY_ORDER), "full_eligible"),
            venue_summary(matched, "matched_three_venue"),
            venue_summary(matched_lynnn, "matched_three_venue_LYNNN"),
        ],
        ignore_index=True,
    )
    # Fix OrderType on full_eligible summary (already set)
    venue_tab.to_csv(RESULTS / "venue_speed_quality_summary.csv", index=False)

    pairs = {
        "pair_IEX_NYSE": pairwise_match(panel, PRIMARY_ORDER, "IEX", "NYSE"),
        "pair_IEX_Arca": pairwise_match(panel, PRIMARY_ORDER, "IEX", "Arca"),
        "pair_NYSE_Arca": pairwise_match(panel, PRIMARY_ORDER, "NYSE", "Arca"),
        "pair_IEX_NYSE_LYNNN": pairwise_match(panel, ROBUST_ORDER, "IEX", "NYSE"),
    }
    for name, frame in pairs.items():
        frame.to_csv(RESULTS / f"{name}.csv", index=False)

    assoc = association_table(matched, pairs)
    assoc.to_csv(RESULTS / "speed_quality_associations.csv", index=False)

    het = heterogeneity_slices(matched, pairs["pair_IEX_NYSE"])
    het.to_csv(RESULTS / "heterogeneity_slices.csv", index=False)

    rob = robustness_checks(panel, PRIMARY_ORDER)
    rob.to_csv(RESULTS / "robustness_checks.csv", index=False)

    table1 = main_table_one(venue_tab)
    table1.to_csv(RESULTS / "table1_matched_venue_profiles.csv", index=False)

    table2 = main_table_two(assoc, het)
    table2.to_csv(RESULTS / "table2_matched_associations.csv", index=False)

    # Month-split main profiles
    month_tab = venue_tab.loc[
        venue_tab["sample"].eq("matched_three_venue")
        & venue_tab["order_type"].eq(PRIMARY_ORDER)
        & venue_tab["month"].ne("pooled")
    ]
    month_tab.to_csv(RESULTS / "matched_profiles_by_month.csv", index=False)

    make_figure_venue_profiles(matched, FIGURES / "fig1_matched_speed_and_effective_spread.png")
    make_figure_pairwise_bins(pairs["pair_IEX_NYSE"], FIGURES / "fig2_iex_nyse_speed_eff_gaps.png")

    # Console digest
    print("Matched LYNYN cells (x3 venues):", len(matched) // 3)
    print(table1.to_string(index=False))
    print(table2.to_string(index=False))
    print("Wrote", RESULTS)
    print("Wrote", FIGURES)


if __name__ == "__main__":
    run()
