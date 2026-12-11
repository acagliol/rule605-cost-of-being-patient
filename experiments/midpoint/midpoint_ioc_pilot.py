"""Midpoint-or-better IOC (LNYYN) vs marketable IOC (LYNYN) pilot.

Self-contained under experiments/midpoint/. Reads public Rule 605 zips
already on disk; writes only tables/ and figures/ in this folder.
Does not modify the essay, submission package, or main project results.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TABLES = HERE / "tables"
FIGURES = HERE / "figures"

MONTHS = (202608, 202609)
MID = "LNYYN"
MKT = "LYNYN"
MARKETABLE_FOR_LIQ = ("LYNNN", "LYNYN", "MXXNN")
ORDER_TYPES = (MID, MKT)

HORIZONS = [
    ("50ms", "AvgRealSprdPct50millisec"),
    ("1s", "AvgRealSprdPct1sec"),
    ("15s", "AvgRealSprdPct15sec"),
    ("1min", "AvgRealSprdPct1min"),
    ("5min", "AvgRealSprdPct5min"),
]

USECOLS = [
    "RptDate",
    "Symbol",
    "LotSizeFlag",
    "OrderSize",
    "OrderType",
    "CvrdOrderCnt",
    "CvrdOrderQty",
    "CvrdOrderCnclQty",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
    "FilledOrderCnt",
    "AvgRealSprdPct50millisec",
    "AvgRealSprdPct1sec",
    "AvgRealSprdPct15sec",
    "AvgRealSprdPct1min",
    "AvgRealSprdPct5min",
    "ExctdOrderMidPtAvg",
    "ExctdOrderAvgQuotSprd",
    "AvgEffctvSprdPct",
    "AvgEFQPct",
]

VENUE_PATHS = {
    "IEX": ROOT / "data" / "raw" / "rule605" / "iex",
    "NYSE": ROOT / "data" / "raw" / "rule605" / "nyse",
    "ARCA": ROOT / "data" / "raw" / "rule605" / "nyse_group",
}
VENUE_FILE = {
    "IEX": "IEXG_{month}.zip",
    "NYSE": "XNYS{month}.zip",
    "ARCA": "ARCX{month}.zip",
}

BOOTSTRAPS = 400
SEED = 6052026
SIZE_BUCKETS = {
    "tiny_<1k": (0, 250),
    "small_1k_5k": (1000, 5000),
    "mid_10k_20k": (10000, 20000),
    "large_50k_plus": (50000, 200000),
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


def _weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not mask.any():
        return float("nan")
    return float(np.average(values[mask], weights=weights[mask]))


def stock_cluster_ci(values: np.ndarray, weights: np.ndarray, symbols: np.ndarray) -> tuple[float, float, float]:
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


def load_venue(venue: str) -> pd.DataFrame:
    pieces = []
    directory = VENUE_PATHS[venue]
    for month in MONTHS:
        path = directory / VENUE_FILE[venue].format(month=month)
        if not path.exists():
            raise FileNotFoundError(path)
        raw = pd.read_csv(BytesIO(_text_bytes(path)), sep="|", usecols=USECOLS, low_memory=False)
        raw["Symbol"] = raw["Symbol"].fillna("").astype(str).str.strip().str.upper()
        raw = raw.loc[raw["Symbol"].ne("")].copy()
        for column in USECOLS:
            if column in {"RptDate", "Symbol", "LotSizeFlag", "OrderType"}:
                continue
            raw[column] = pd.to_numeric(raw[column], errors="coerce")
        raw["venue"] = venue
        raw["month"] = int(month)
        raw["executed_qty"] = raw["CvrdOrderExctdQty"].fillna(0) + raw["CvrdOrderExctdAwayQty"].fillna(0)
        raw["cancelled_qty"] = raw["CvrdOrderCnclQty"].fillna(0)
        raw["residual_qty"] = raw["CvrdOrderQty"].fillna(0) - raw["executed_qty"] - raw["cancelled_qty"]
        pieces.append(raw)
    frame = pd.concat(pieces, ignore_index=True)
    return frame


def assign_liquidity(frame: pd.DataFrame) -> pd.DataFrame:
    """Venue-month quintiles from marketable percentage quoted spreads."""
    use = frame.loc[
        frame["OrderType"].isin(MARKETABLE_FOR_LIQ)
        & frame["LotSizeFlag"].eq("ROUND")
        & frame["executed_qty"].gt(0)
        & frame["ExctdOrderAvgQuotSprd"].notna()
        & frame["ExctdOrderMidPtAvg"].notna()
        & frame["ExctdOrderMidPtAvg"].gt(0)
    ].copy()
    use["quoted_pct"] = use["ExctdOrderAvgQuotSprd"] / use["ExctdOrderMidPtAvg"]
    use["w"] = use["quoted_pct"] * use["executed_qty"]
    ranks = use.groupby(["venue", "month", "Symbol"], as_index=False).agg(
        w=("w", "sum"),
        executed_qty=("executed_qty", "sum"),
    )
    ranks["marketable_quoted_spread_pct"] = ranks["w"] / ranks["executed_qty"]
    ranks["liquidity_quintile"] = ranks.groupby(["venue", "month"])["marketable_quoted_spread_pct"].transform(
        lambda s: pd.qcut(s, 5, labels=[1, 2, 3, 4, 5], duplicates="drop")
    )
    ranks["liquidity_quintile"] = ranks["liquidity_quintile"].astype(float)
    return ranks[["venue", "month", "Symbol", "liquidity_quintile", "marketable_quoted_spread_pct"]]


def symbol_month_mid(frame: pd.DataFrame) -> pd.DataFrame:
    use = frame.loc[
        frame["LotSizeFlag"].eq("ROUND")
        & frame["executed_qty"].gt(0)
        & frame["ExctdOrderMidPtAvg"].notna()
        & frame["ExctdOrderMidPtAvg"].gt(0)
    ].copy()
    use["w"] = use["ExctdOrderMidPtAvg"] * use["executed_qty"]
    out = use.groupby(["venue", "month", "Symbol"], as_index=False).agg(w=("w", "sum"), executed_qty=("executed_qty", "sum"))
    out["symbol_mid"] = out["w"] / out["executed_qty"]
    return out[["venue", "month", "Symbol", "symbol_mid"]]


def size_group(order_size: float) -> str:
    for label, values in SIZE_BUCKETS.items():
        if order_size in values:
            return label
    return "other"


def prepare_panel(venues: list[str] | None = None) -> pd.DataFrame:
    venues = venues or list(VENUE_PATHS)
    frames = []
    for venue in venues:
        print(f"loading {venue}...")
        frames.append(load_venue(venue))
    panel = pd.concat(frames, ignore_index=True)
    ranks = assign_liquidity(panel)
    mids = symbol_month_mid(panel)
    panel = panel.merge(ranks, on=["venue", "month", "Symbol"], how="left")
    panel = panel.merge(mids, on=["venue", "month", "Symbol"], how="left")
    panel["size_group"] = panel["OrderSize"].map(size_group)
    panel["quoted_pct"] = panel["ExctdOrderAvgQuotSprd"] / panel["ExctdOrderMidPtAvg"]
    return panel


def round_ioc(panel: pd.DataFrame) -> pd.DataFrame:
    return panel.loc[panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].isin(ORDER_TYPES)].copy()


def share_weighted(frame: pd.DataFrame, column: str, weight: str = "executed_qty") -> float:
    use = frame.loc[frame[column].notna() & frame[weight].gt(0)]
    if use.empty:
        return float("nan")
    return float((use[column] * use[weight]).sum() / use[weight].sum())


def disposition_and_quality(frame: pd.DataFrame, slice_name: str) -> dict:
    covered = float(frame["CvrdOrderQty"].fillna(0).sum())
    executed = float(frame["executed_qty"].sum())
    cancelled = float(frame["cancelled_qty"].sum())
    residual = float(frame["residual_qty"].sum())
    fills = frame.loc[frame["executed_qty"].gt(0)]
    quoted_pct = share_weighted(fills, "quoted_pct")
    efq_field = share_weighted(fills, "AvgEFQPct")
    # Ratio of share-weighted averages (diagnostic; field AvgEFQPct preferred).
    es = share_weighted(fills, "AvgEffctvSprdPct")
    efq_ratio = (es / quoted_pct) if quoted_pct and np.isfinite(quoted_pct) and quoted_pct != 0 else float("nan")
    row = {
        "slice": slice_name,
        "n_rows": int(len(frame)),
        "n_symbols": int(frame["Symbol"].nunique()),
        "covered_shares": covered,
        "executed_shares": executed,
        "cancelled_shares": cancelled,
        "residual_shares": residual,
        "exec_over_covered": executed / covered if covered else float("nan"),
        "cancel_over_covered": cancelled / covered if covered else float("nan"),
        "residual_over_covered": residual / covered if covered else float("nan"),
        "any_fill_rate": float("nan"),
        "eff_spread_bps": es * 1e4 if np.isfinite(es) else float("nan"),
        "quoted_spread_bps": quoted_pct * 1e4 if np.isfinite(quoted_pct) else float("nan"),
        "efq_field": efq_field,
        "efq_ratio_sw": efq_ratio,
        "mid_avg": share_weighted(fills, "ExctdOrderMidPtAvg"),
        "exec_shares_for_spreads": float(fills["executed_qty"].sum()),
    }
    if frame["FilledOrderCnt"].notna().any() and frame["CvrdOrderCnt"].fillna(0).sum() > 0:
        row["any_fill_rate"] = float(frame["FilledOrderCnt"].fillna(0).sum() / frame["CvrdOrderCnt"].fillna(0).sum())
    for label, col in HORIZONS:
        row[f"rs_{label}_bps"] = share_weighted(fills, col) * 1e4
    return row


def venue_summary(ioc: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for venue, vframe in ioc.groupby("venue"):
        for otype, oframe in vframe.groupby("OrderType"):
            rows.append(disposition_and_quality(oframe, f"{venue}|{otype}|all"))
            for mid_floor, tag in ((1.0, "mid1"), (5.0, "mid5")):
                filt = oframe.loc[oframe["symbol_mid"].ge(mid_floor)]
                rows.append(disposition_and_quality(filt, f"{venue}|{otype}|{tag}"))
    return pd.DataFrame(rows)


def by_quintile(ioc: pd.DataFrame, mid_floor: float = 1.0) -> pd.DataFrame:
    use = ioc.loc[ioc["symbol_mid"].ge(mid_floor) & ioc["liquidity_quintile"].notna()].copy()
    rows = []
    for (venue, q, otype), group in use.groupby(["venue", "liquidity_quintile", "OrderType"]):
        row = disposition_and_quality(group, f"{venue}|Q{int(q)}|{otype}|mid{int(mid_floor)}")
        row["venue"] = venue
        row["liquidity_quintile"] = int(q)
        row["order_type"] = otype
        row["mid_floor"] = mid_floor
        rows.append(row)
    return pd.DataFrame(rows)


def by_size(ioc: pd.DataFrame, mid_floor: float = 1.0) -> pd.DataFrame:
    use = ioc.loc[ioc["symbol_mid"].ge(mid_floor)].copy()
    rows = []
    for (venue, sg, otype), group in use.groupby(["venue", "size_group", "OrderType"]):
        if sg == "other":
            continue
        row = disposition_and_quality(group, f"{venue}|{sg}|{otype}|mid{int(mid_floor)}")
        row["venue"] = venue
        row["size_group"] = sg
        row["order_type"] = otype
        row["mid_floor"] = mid_floor
        rows.append(row)
    return pd.DataFrame(rows)


def cell_aggregates(ioc: pd.DataFrame) -> pd.DataFrame:
    """Collapse to venue-month-symbol-size-order_type cells."""
    use = ioc.copy()
    keys = ["venue", "month", "Symbol", "OrderSize", "OrderType"]
    use["w_eff"] = use["AvgEffctvSprdPct"] * use["executed_qty"]
    use["w_qs"] = use["quoted_pct"] * use["executed_qty"]
    use["w_efq"] = use["AvgEFQPct"] * use["executed_qty"]
    use["w_mid"] = use["ExctdOrderMidPtAvg"] * use["executed_qty"]
    for _, col in HORIZONS:
        use[f"w_{col}"] = use[col] * use["executed_qty"]
    agg = {
        "CvrdOrderQty": "sum",
        "executed_qty": "sum",
        "cancelled_qty": "sum",
        "residual_qty": "sum",
        "CvrdOrderCnt": "sum",
        "FilledOrderCnt": "sum",
        "w_eff": "sum",
        "w_qs": "sum",
        "w_efq": "sum",
        "w_mid": "sum",
        "liquidity_quintile": "first",
        "symbol_mid": "first",
        "size_group": "first",
        "marketable_quoted_spread_pct": "first",
        **{f"w_{col}": "sum" for _, col in HORIZONS},
    }
    g = use.groupby(keys, as_index=False).agg(agg)
    g["exec_rate"] = g["executed_qty"] / g["CvrdOrderQty"]
    g["eff_bps"] = np.where(g["executed_qty"] > 0, g["w_eff"] / g["executed_qty"] * 1e4, np.nan)
    g["quoted_bps"] = np.where(g["executed_qty"] > 0, g["w_qs"] / g["executed_qty"] * 1e4, np.nan)
    g["efq"] = np.where(g["executed_qty"] > 0, g["w_efq"] / g["executed_qty"], np.nan)
    g["cell_mid"] = np.where(g["executed_qty"] > 0, g["w_mid"] / g["executed_qty"], np.nan)
    for label, col in HORIZONS:
        g[f"rs_{label}_bps"] = np.where(g["executed_qty"] > 0, g[f"w_{col}"] / g["executed_qty"] * 1e4, np.nan)
    g["delta_rs_bps"] = g["rs_5min_bps"] - g["rs_50ms_bps"]
    return g


def matched_pairs(cells: pd.DataFrame, mid_floor: float = 1.0) -> pd.DataFrame:
    mid = cells.loc[cells["OrderType"].eq(MID)].copy()
    mkt = cells.loc[cells["OrderType"].eq(MKT)].copy()
    keys = ["venue", "month", "Symbol", "OrderSize"]
    paired = mid.merge(mkt, on=keys, suffixes=("_mid", "_mkt"))
    paired = paired.loc[paired["symbol_mid_mid"].fillna(paired["symbol_mid_mkt"]).ge(mid_floor)].copy()
    paired["liquidity_quintile"] = paired["liquidity_quintile_mid"].fillna(paired["liquidity_quintile_mkt"])
    paired["symbol_mid"] = paired["symbol_mid_mid"].fillna(paired["symbol_mid_mkt"])
    paired["delta_exec_rate"] = paired["exec_rate_mid"] - paired["exec_rate_mkt"]
    paired["delta_eff_bps"] = paired["eff_bps_mid"] - paired["eff_bps_mkt"]
    paired["delta_efq"] = paired["efq_mid"] - paired["efq_mkt"]
    # Spread-normalized price advantage: ES gap / marketable quoted spread.
    paired["es_gap_over_qs"] = paired["delta_eff_bps"] / paired["quoted_bps_mkt"]
    paired["delta_rs_5min"] = paired["rs_5min_bps_mid"] - paired["rs_5min_bps_mkt"]
    paired["delta_delta_rs"] = paired["delta_rs_bps_mid"] - paired["delta_rs_bps_mkt"]
    paired["pair_weight_disp"] = paired["CvrdOrderQty_mid"] + paired["CvrdOrderQty_mkt"]
    paired["pair_weight_exec"] = paired["executed_qty_mid"] + paired["executed_qty_mkt"]
    paired["both_executed"] = paired["executed_qty_mid"].gt(0) & paired["executed_qty_mkt"].gt(0)
    return paired


def summarize_matched(paired: pd.DataFrame, slice_name: str, quality_only: bool = False) -> pd.DataFrame:
    rows = []
    use = paired.loc[paired["both_executed"]] if quality_only else paired
    if use.empty:
        return pd.DataFrame()

    def add_row(group: pd.DataFrame, name: str) -> None:
        w_disp = group["pair_weight_disp"].to_numpy(float)
        w_exec = group["pair_weight_exec"].to_numpy(float)
        sym = group["Symbol"].to_numpy()
        d_exec, d_exec_lo, d_exec_hi = stock_cluster_ci(group["delta_exec_rate"].to_numpy(float), w_disp, sym)
        row = {
            "slice": name,
            "n_pairs": len(group),
            "n_symbols": int(group["Symbol"].nunique()),
            "vw_exec_mid": _weighted_mean(group["exec_rate_mid"].to_numpy(float), w_disp),
            "vw_exec_mkt": _weighted_mean(group["exec_rate_mkt"].to_numpy(float), w_disp),
            "vw_delta_exec": d_exec,
            "delta_exec_ci_lo": d_exec_lo,
            "delta_exec_ci_hi": d_exec_hi,
        }
        if quality_only or group["both_executed"].any():
            q = group if quality_only else group.loc[group["both_executed"]]
            if not q.empty:
                wq = q["pair_weight_exec"].to_numpy(float)
                sq = q["Symbol"].to_numpy()
                d_eff, lo, hi = stock_cluster_ci(q["delta_eff_bps"].to_numpy(float), wq, sq)
                d_efq, efq_lo, efq_hi = stock_cluster_ci(q["delta_efq"].to_numpy(float), wq, sq)
                d_gap, gap_lo, gap_hi = stock_cluster_ci(q["es_gap_over_qs"].to_numpy(float), wq, sq)
                d_rs, rs_lo, rs_hi = stock_cluster_ci(q["delta_rs_5min"].to_numpy(float), wq, sq)
                d_drs, drs_lo, drs_hi = stock_cluster_ci(q["delta_delta_rs"].to_numpy(float), wq, sq)
                row.update(
                    {
                        "n_quality_pairs": len(q),
                        "vw_eff_mid": _weighted_mean(q["eff_bps_mid"].to_numpy(float), wq),
                        "vw_eff_mkt": _weighted_mean(q["eff_bps_mkt"].to_numpy(float), wq),
                        "vw_delta_eff_bps": d_eff,
                        "delta_eff_ci_lo": lo,
                        "delta_eff_ci_hi": hi,
                        "vw_efq_mid": _weighted_mean(q["efq_mid"].to_numpy(float), wq),
                        "vw_efq_mkt": _weighted_mean(q["efq_mkt"].to_numpy(float), wq),
                        "vw_delta_efq": d_efq,
                        "delta_efq_ci_lo": efq_lo,
                        "delta_efq_ci_hi": efq_hi,
                        "vw_es_gap_over_qs": d_gap,
                        "es_gap_over_qs_ci_lo": gap_lo,
                        "es_gap_over_qs_ci_hi": gap_hi,
                        "vw_rs5_mid": _weighted_mean(q["rs_5min_bps_mid"].to_numpy(float), wq),
                        "vw_rs5_mkt": _weighted_mean(q["rs_5min_bps_mkt"].to_numpy(float), wq),
                        "vw_delta_rs5": d_rs,
                        "delta_rs5_ci_lo": rs_lo,
                        "delta_rs5_ci_hi": rs_hi,
                        "vw_delta_delta_rs": d_drs,
                        "delta_delta_rs_ci_lo": drs_lo,
                        "delta_delta_rs_ci_hi": drs_hi,
                    }
                )
        rows.append(row)

    add_row(use, slice_name)
    if "liquidity_quintile" in use.columns:
        for q, group in use.groupby("liquidity_quintile"):
            if pd.isna(q):
                continue
            add_row(group, f"{slice_name}|Q{int(q)}")
    return pd.DataFrame(rows)


def mechanical_benchmark(ioc: pd.DataFrame) -> pd.DataFrame:
    """Compare observed midpoint ES to the mechanical 0 vs marketable ~ quoted.

    If midpoint pricing is literal, ES_mid ≈ 0 and ES_mkt ≈ quoted_spread,
    so ES_mid - ES_mkt ≈ -QS and (ES_mid - ES_mkt)/QS ≈ -1.
    """
    out = []
    for venue, vframe in ioc.groupby("venue"):
        for mid_floor, tag in ((0.0, "all"), (1.0, "mid1"), (5.0, "mid5")):
            use = vframe.loc[vframe["symbol_mid"].ge(mid_floor)] if mid_floor else vframe
            mid = use.loc[use["OrderType"].eq(MID)]
            mkt = use.loc[use["OrderType"].eq(MKT)]
            mid_x = mid.loc[mid["executed_qty"].gt(0)]
            mkt_x = mkt.loc[mkt["executed_qty"].gt(0)]
            es_mid = share_weighted(mid_x, "AvgEffctvSprdPct")
            es_mkt = share_weighted(mkt_x, "AvgEffctvSprdPct")
            qs_mkt = share_weighted(mkt_x, "quoted_pct")
            gap = (es_mid - es_mkt) if np.isfinite(es_mid) and np.isfinite(es_mkt) else float("nan")
            out.append(
                {
                    "venue": venue,
                    "filter": tag,
                    "eff_mid_bps": es_mid * 1e4 if np.isfinite(es_mid) else float("nan"),
                    "eff_mkt_bps": es_mkt * 1e4 if np.isfinite(es_mkt) else float("nan"),
                    "quoted_mkt_bps": qs_mkt * 1e4 if np.isfinite(qs_mkt) else float("nan"),
                    "gap_bps": gap * 1e4 if np.isfinite(gap) else float("nan"),
                    "gap_over_qs": gap / qs_mkt if qs_mkt and np.isfinite(qs_mkt) and qs_mkt != 0 else float("nan"),
                    "mechanical_gap_over_qs": -1.0,
                    "efq_mid": share_weighted(mid_x, "AvgEFQPct"),
                    "efq_mkt": share_weighted(mkt_x, "AvgEFQPct"),
                    "exec_rate_mid": mid["executed_qty"].sum() / mid["CvrdOrderQty"].sum()
                    if mid["CvrdOrderQty"].sum()
                    else float("nan"),
                    "exec_rate_mkt": mkt["executed_qty"].sum() / mkt["CvrdOrderQty"].sum()
                    if mkt["CvrdOrderQty"].sum()
                    else float("nan"),
                    "rs5_mid_bps": share_weighted(mid_x, "AvgRealSprdPct5min") * 1e4,
                    "rs5_mkt_bps": share_weighted(mkt_x, "AvgRealSprdPct5min") * 1e4,
                    "rs50ms_mid_bps": share_weighted(mid_x, "AvgRealSprdPct50millisec") * 1e4,
                    "rs50ms_mkt_bps": share_weighted(mkt_x, "AvgRealSprdPct50millisec") * 1e4,
                }
            )
    return pd.DataFrame(out)


def plot_disposition(summary: pd.DataFrame, path: Path) -> None:
    # Use all-filter rows: slice like IEX|LNYYN|all
    use = summary.loc[summary["slice"].str.endswith("|all")].copy()
    use["venue"] = use["slice"].str.split("|").str[0]
    use["order_type"] = use["slice"].str.split("|").str[1]
    venues = ["IEX", "NYSE", "ARCA"]
    x = np.arange(len(venues))
    width = 0.35
    fig, ax = plt.subplots(figsize=(8, 4.5))
    mid_vals = [
        use.loc[(use["venue"] == v) & (use["order_type"] == MID), "exec_over_covered"].mean() for v in venues
    ]
    mkt_vals = [
        use.loc[(use["venue"] == v) & (use["order_type"] == MKT), "exec_over_covered"].mean() for v in venues
    ]
    ax.bar(x - width / 2, mid_vals, width, label="Midpoint IOC (LNYYN)", color="#1f4e79")
    ax.bar(x + width / 2, mkt_vals, width, label="Marketable IOC (LYNYN)", color="#c45911")
    ax.set_xticks(x)
    ax.set_xticklabels(venues)
    ax.set_ylabel("Executed / covered shares")
    ax.set_title("Covered-share disposition: midpoint vs marketable IOC")
    ax.legend(frameon=False)
    ax.set_ylim(0, max(mkt_vals + mid_vals) * 1.25 if max(mkt_vals + mid_vals) > 0 else 1)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_eff_by_quintile(qtab: pd.DataFrame, path: Path) -> None:
    use = qtab.loc[qtab["mid_floor"].eq(1.0)].copy()
    fig, axes = plt.subplots(1, 3, figsize=(11, 4), sharey=True)
    for ax, venue in zip(axes, ["IEX", "NYSE", "ARCA"]):
        sub = use.loc[use["venue"] == venue]
        for otype, color, label in (
            (MID, "#1f4e79", "Midpoint IOC"),
            (MKT, "#c45911", "Marketable IOC"),
        ):
            g = sub.loc[sub["order_type"] == otype].sort_values("liquidity_quintile")
            ax.plot(g["liquidity_quintile"], g["eff_spread_bps"], marker="o", color=color, label=label)
        ax.set_title(venue)
        ax.set_xlabel("Liquidity quintile (1=tight)")
        ax.set_xticks([1, 2, 3, 4, 5])
    axes[0].set_ylabel("Effective spread (bps)")
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Conditional effective spreads by liquidity (mid ≥ $1)", y=1.02)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_rs_profiles(summary: pd.DataFrame, path: Path) -> None:
    use = summary.loc[summary["slice"].str.endswith("|mid1")].copy()
    use["venue"] = use["slice"].str.split("|").str[0]
    use["order_type"] = use["slice"].str.split("|").str[1]
    labels = [h[0] for h in HORIZONS]
    fig, axes = plt.subplots(1, 3, figsize=(11, 4), sharey=True)
    for ax, venue in zip(axes, ["IEX", "NYSE", "ARCA"]):
        for otype, color, name in (
            (MID, "#1f4e79", "Midpoint IOC"),
            (MKT, "#c45911", "Marketable IOC"),
        ):
            row = use.loc[(use["venue"] == venue) & (use["order_type"] == otype)]
            if row.empty:
                continue
            vals = [float(row[f"rs_{lab}_bps"].iloc[0]) for lab in labels]
            ax.plot(labels, vals, marker="o", color=color, label=name)
        ax.set_title(venue)
        ax.set_xlabel("Horizon after execution")
        ax.axhline(0, color="gray", lw=0.8)
    axes[0].set_ylabel("Realized spread (bps)")
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Share-weighted realized-spread profiles (mid ≥ $1)", y=1.02)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_matched_tradeoff(matched_sum: pd.DataFrame, path: Path) -> None:
    """Scatter-style summary: Δ exec rate vs Δ effective spread by venue."""
    rows = matched_sum.loc[~matched_sum["slice"].str.contains(r"\|Q", regex=True)].copy()
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    colors = {"IEX": "#1f4e79", "NYSE": "#2e7d32", "ARCA": "#6a1b9a"}
    for _, row in rows.iterrows():
        venue = row["slice"].split("|")[0]
        ax.scatter(
            row["vw_delta_exec"] * 100,
            row["vw_delta_eff_bps"],
            s=80,
            color=colors.get(venue, "black"),
            label=venue,
        )
        ax.annotate(venue, (row["vw_delta_exec"] * 100, row["vw_delta_eff_bps"]), textcoords="offset points", xytext=(6, 4))
    ax.axhline(0, color="gray", lw=0.8)
    ax.axvline(0, color="gray", lw=0.8)
    ax.set_xlabel("Δ execution rate, midpoint − marketable (pp)")
    ax.set_ylabel("Δ effective spread, midpoint − marketable (bps)")
    ax.set_title("Matched trade-off (mid ≥ $1, both sides executed for spreads)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def definition_check() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "code": MID,
                "label": "midpoint_or_better_ioc",
                "rule600": "Midpoint-or-better limit + IOC",
                "marketable_at_receipt": False,
                "effective_quoted_required": True,
                "filled_order_cnt_required": True,
                "residual_expected": "near_zero",
                "exec_over_covered_interpretation": "conditional_execution_rate_for_covered_ioc_shares",
            },
            {
                "code": MKT,
                "label": "marketable_ioc",
                "rule600": "Marketable limit + IOC",
                "marketable_at_receipt": True,
                "effective_quoted_required": True,
                "filled_order_cnt_required": False,
                "residual_expected": "near_zero",
                "exec_over_covered_interpretation": "conditional_execution_rate_for_covered_ioc_shares",
            },
        ]
    )


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    definition_check().to_csv(TABLES / "definition_check.csv", index=False)

    panel = prepare_panel()
    ioc = round_ioc(panel)
    print(f"round-lot IOC rows: {len(ioc):,} symbols: {ioc['Symbol'].nunique():,}")

    summary = venue_summary(ioc)
    summary.to_csv(TABLES / "venue_disposition_quality.csv", index=False)

    mech = mechanical_benchmark(ioc)
    mech.to_csv(TABLES / "mechanical_price_benchmark.csv", index=False)

    qtab = by_quintile(ioc, mid_floor=1.0)
    qtab.to_csv(TABLES / "by_liquidity_quintile_mid1.csv", index=False)
    qtab5 = by_quintile(ioc, mid_floor=5.0)
    qtab5.to_csv(TABLES / "by_liquidity_quintile_mid5.csv", index=False)

    stab = by_size(ioc, mid_floor=1.0)
    stab.to_csv(TABLES / "by_size_mid1.csv", index=False)

    cells = cell_aggregates(ioc)
    pairs = matched_pairs(cells, mid_floor=1.0)
    pairs_mid5 = matched_pairs(cells, mid_floor=5.0)

    matched_rows = []
    for venue, group in pairs.groupby("venue"):
        matched_rows.append(summarize_matched(group, f"{venue}|mid1|disp"))
        matched_rows.append(summarize_matched(group, f"{venue}|mid1|quality", quality_only=True))
    for venue, group in pairs_mid5.groupby("venue"):
        matched_rows.append(summarize_matched(group, f"{venue}|mid5|quality", quality_only=True))
    matched_sum = pd.concat(matched_rows, ignore_index=True)
    matched_sum.to_csv(TABLES / "matched_summary.csv", index=False)

    # Cross-venue pooled matched quality (IEX/NYSE/ARCA stacked).
    cross = summarize_matched(pairs, "ALL|mid1|quality", quality_only=True)
    cross.to_csv(TABLES / "matched_all_venues_mid1.csv", index=False)

    plot_disposition(summary, FIGURES / "disposition_exec_rate.png")
    plot_eff_by_quintile(qtab, FIGURES / "eff_spread_by_quintile.png")
    plot_rs_profiles(summary, FIGURES / "realized_spread_profiles.png")
    # Prefer quality slices for tradeoff plot
    quality_slices = matched_sum.loc[matched_sum["slice"].str.endswith("|quality") & matched_sum["slice"].str.contains("mid1")]
    if not quality_slices.empty:
        plot_matched_tradeoff(quality_slices, FIGURES / "matched_tradeoff.png")

    # Console decision inputs
    print("\n=== Mechanical / price benchmark (mid>=$1) ===")
    print(mech.loc[mech["filter"].eq("mid1")].to_string(index=False))
    print("\n=== Matched quality summary (mid>=$1) ===")
    print(
        matched_sum.loc[matched_sum["slice"].str.endswith("mid1|quality") & ~matched_sum["slice"].str.contains(r"\|Q")]
        .to_string(index=False)
    )
    print(f"\nWrote tables to {TABLES}")
    print(f"Wrote figures to {FIGURES}")


if __name__ == "__main__":
    main()
