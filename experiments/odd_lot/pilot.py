"""Odd-lot vs round-lot venue ranking pilot (LYNYN, Aug–Sep 2026).

Writes only under experiments/odd_lot/. Does not touch paper/, submission/,
existing src/, or existing results/.
"""

from __future__ import annotations

from io import BytesIO
from itertools import combinations
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RESULTS = OUT / "results"
FIGURES = OUT / "figures"

MONTHS = (202608, 202609)
VENUE_SPECS = [
    ("IEX", ROOT / "data/raw/rule605/iex/IEXG_202608.zip", 202608),
    ("IEX", ROOT / "data/raw/rule605/iex/IEXG_202609.zip", 202609),
    ("NYSE", ROOT / "data/raw/rule605/nyse/XNYS202608.zip", 202608),
    ("NYSE", ROOT / "data/raw/rule605/nyse/XNYS202609.zip", 202609),
    ("Arca", ROOT / "data/raw/rule605/nyse_group/ARCX202608.zip", 202608),
    ("Arca", ROOT / "data/raw/rule605/nyse_group/ARCX202609.zip", 202609),
]

USECOLS = [
    "RptDate",
    "Symbol",
    "LotSizeFlag",
    "OrderSize",
    "OrderType",
    "CvrdOrderQty",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
    "AvgEffctvSprdPct",
    "AvgEFQPct",
    "AvgRealSprdPct1min",
    "ExctdOrderMidPtAvg",
    "ExctdOrderAvgQuotSprd",
    "ExctdPIOrdersQty",
    "ExctdPIOrdWghtdAvgAmtPerShare",
    "ExctdPIOrderRltvBestPrQty",
    "ExctdOrderAtBestPrQty",
    "ExctdOrderOutBestPrQty",
]

ORDER_TYPE = "LYNYN"
MIN_CELL_EXEC = 100.0  # shares; thin cells excluded from matched rankings
MIN_AGG_EXEC = 1.0e6  # shares; month×lot×venue aggregates below this are flagged
VENUE_ORDER = ["IEX", "NYSE", "Arca"]
SIZE_LABELS = {
    0: "<$250",
    250: "$250-1k",
    1000: "$1-5k",
    5000: "$5-10k",
    10000: "$10-20k",
    20000: "$20-50k",
    50000: "$50-200k",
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


def load_venue(path: Path, venue: str, month: int) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_text_bytes(path)), sep="|", usecols=USECOLS)
    frame["Symbol"] = frame["Symbol"].fillna("").astype(str).str.strip()
    frame = frame.loc[frame["Symbol"].ne("") & frame["OrderType"].eq(ORDER_TYPE)].copy()
    for column in USECOLS:
        if column in {"RptDate", "Symbol", "LotSizeFlag", "OrderType"}:
            continue
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["venue"] = venue
    frame["RptDate"] = month
    frame["executed_qty"] = frame["CvrdOrderExctdQty"].fillna(0) + frame["CvrdOrderExctdAwayQty"].fillna(0)
    frame["covered_qty"] = frame["CvrdOrderQty"].fillna(0)
    frame["quoted_spread_pct"] = frame["ExctdOrderAvgQuotSprd"] / frame["ExctdOrderMidPtAvg"]
    frame["pi_qty"] = frame["ExctdPIOrdersQty"].fillna(0)
    # PI $/share is defined only when PI quantity is present; convert to % of mid.
    mid = frame["ExctdOrderMidPtAvg"]
    pi_amt = frame["ExctdPIOrdWghtdAvgAmtPerShare"]
    frame["pi_pct_mid"] = np.where(mid.gt(0) & pi_amt.notna(), pi_amt / mid, np.nan)
    return frame


def load_all() -> pd.DataFrame:
    return pd.concat(
        [load_venue(path, venue, month) for venue, path, month in VENUE_SPECS],
        ignore_index=True,
    )


def weighted_mean(frame: pd.DataFrame, column: str, weight: str = "executed_qty") -> float:
    use = frame.loc[frame[column].notna() & frame[weight].gt(0)]
    if use.empty:
        return float("nan")
    return float(np.average(use[column], weights=use[weight]))


def field_audit(frame: pd.DataFrame) -> pd.DataFrame:
    """Confirm lot/size definitions and which quality fields are populated."""
    executed = frame.loc[frame["executed_qty"].gt(0)]
    rows = []
    for lot in ("ODD", "ROUND"):
        sub = executed.loc[executed["LotSizeFlag"].eq(lot)]
        rows.append(
            {
                "lot": lot,
                "executed_rows": len(sub),
                "executed_shares": float(sub["executed_qty"].sum()),
                "symbols": int(sub["Symbol"].nunique()),
                "order_sizes_present": ",".join(str(int(x)) for x in sorted(sub["OrderSize"].dropna().unique())),
                "eff_pct_nonnull": float(sub["AvgEffctvSprdPct"].notna().mean()),
                "efq_nonnull": float(sub["AvgEFQPct"].notna().mean()),
                "rs_1min_nonnull": float(sub["AvgRealSprdPct1min"].notna().mean()),
                "pi_qty_nonzero_share": float(sub["pi_qty"].gt(0).mean()),
                "best_pr_fields_nonnull": float(
                    sub[["ExctdPIOrderRltvBestPrQty", "ExctdOrderAtBestPrQty", "ExctdOrderOutBestPrQty"]]
                    .notna()
                    .any(axis=1)
                    .mean()
                ),
            }
        )
    size_rows = (
        executed.groupby(["LotSizeFlag", "OrderSize"], as_index=False)
        .agg(executed_shares=("executed_qty", "sum"), cells=("Symbol", "size"))
        .assign(size_label=lambda d: d["OrderSize"].map(SIZE_LABELS))
    )
    return pd.DataFrame(rows), size_rows


def descriptive_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Main table 1: venue × lot × month share-weighted quality metrics."""
    rows = []
    for (venue, lot, month), group in frame.groupby(["venue", "LotSizeFlag", "RptDate"]):
        executed = group.loc[group["executed_qty"].gt(0)]
        covered = float(group["covered_qty"].sum())
        exec_shares = float(group["executed_qty"].sum())
        pi_share = float(group["pi_qty"].sum() / exec_shares) if exec_shares else float("nan")
        rows.append(
            {
                "venue": venue,
                "lot": lot,
                "month": int(month),
                "covered_shares": covered,
                "executed_shares": exec_shares,
                "fill_rate": exec_shares / covered if covered else float("nan"),
                "n_symbols": int(executed["Symbol"].nunique()),
                "eff_spread_bps": weighted_mean(executed, "AvgEffctvSprdPct") * 1e4,
                "efq": weighted_mean(executed, "AvgEFQPct"),
                "realized_1min_bps": weighted_mean(executed, "AvgRealSprdPct1min") * 1e4,
                "pi_share_of_exec": pi_share,
                "pi_pct_mid_bps": weighted_mean(
                    executed.loc[executed["pi_pct_mid"].notna()], "pi_pct_mid"
                )
                * 1e4,
                "mid_usd": weighted_mean(executed, "ExctdOrderMidPtAvg"),
                "quoted_spread_bps": weighted_mean(executed, "quoted_spread_pct") * 1e4,
                "adequate_volume": exec_shares >= MIN_AGG_EXEC,
            }
        )
    table = pd.DataFrame(rows)
    table["venue"] = pd.Categorical(table["venue"], categories=VENUE_ORDER, ordered=True)
    return table.sort_values(["month", "lot", "venue"]).reset_index(drop=True)


def support_diagnostics(frame: pd.DataFrame) -> pd.DataFrame:
    """Identify notional buckets lacking odd/round common support."""
    rows = []
    for (lot, size, month), group in frame.groupby(["LotSizeFlag", "OrderSize", "RptDate"]):
        for venue in VENUE_ORDER:
            g = group.loc[group["venue"].eq(venue)]
            exec_shares = float(g["executed_qty"].sum())
            rows.append(
                {
                    "month": int(month),
                    "lot": lot,
                    "order_size": int(size),
                    "size_label": SIZE_LABELS.get(int(size), str(size)),
                    "venue": venue,
                    "executed_shares": exec_shares,
                    "supported": exec_shares >= MIN_AGG_EXEC,
                }
            )
    support = pd.DataFrame(rows)
    # Bucket is "common" for a lot×month if all three venues clear the volume floor.
    flags = (
        support.groupby(["month", "lot", "order_size", "size_label"], as_index=False)
        .agg(venues_supported=("supported", "sum"), total_exec=("executed_shares", "sum"))
        .assign(three_venue_support=lambda d: d["venues_supported"].eq(3))
    )
    return support, flags


def cell_panel(frame: pd.DataFrame) -> pd.DataFrame:
    """Stock–month–size–lot–venue cells with execution quality."""
    use = frame.loc[frame["executed_qty"].ge(MIN_CELL_EXEC) & frame["AvgEffctvSprdPct"].notna()].copy()
    use["eff_bps"] = use["AvgEffctvSprdPct"] * 1e4
    use["efq"] = use["AvgEFQPct"]
    use["rs_bps"] = use["AvgRealSprdPct1min"] * 1e4
    use["key"] = (
        use["Symbol"].astype(str)
        + "|"
        + use["RptDate"].astype(str)
        + "|"
        + use["OrderSize"].astype(int).astype(str)
    )
    return use[
        [
            "venue",
            "LotSizeFlag",
            "RptDate",
            "Symbol",
            "OrderSize",
            "key",
            "executed_qty",
            "eff_bps",
            "efq",
            "rs_bps",
            "ExctdOrderMidPtAvg",
            "quoted_spread_pct",
        ]
    ]


def matched_ranks(cells: pd.DataFrame, lot: str, month: int | None = None) -> pd.DataFrame:
    """Keys with ≥2 venues; share-weighted venue means and ranks (1 = tightest eff)."""
    sub = cells.loc[cells["LotSizeFlag"].eq(lot)]
    if month is not None:
        sub = sub.loc[sub["RptDate"].eq(month)]
    # Collapse duplicate rows within venue×key (should be unique; sum defensively).
    # One row per key×venue already in raw files; aggregate defensively if duplicates appear.
    sub = sub.copy()
    sub["w_eff"] = sub["eff_bps"] * sub["executed_qty"]
    sub["w_efq"] = np.where(sub["efq"].notna(), sub["efq"] * sub["executed_qty"], 0.0)
    sub["w_rs"] = np.where(sub["rs_bps"].notna(), sub["rs_bps"] * sub["executed_qty"], 0.0)
    sub["w_mid"] = sub["ExctdOrderMidPtAvg"] * sub["executed_qty"]
    sub["w_qs"] = np.where(
        sub["quoted_spread_pct"].notna(), sub["quoted_spread_pct"] * sub["executed_qty"], 0.0
    )
    sub["efq_w"] = np.where(sub["efq"].notna(), sub["executed_qty"], 0.0)
    sub["rs_w"] = np.where(sub["rs_bps"].notna(), sub["executed_qty"], 0.0)
    sub["qs_w"] = np.where(sub["quoted_spread_pct"].notna(), sub["executed_qty"], 0.0)
    collapsed = sub.groupby(["key", "venue"], as_index=False).agg(
        executed_qty=("executed_qty", "sum"),
        w_eff=("w_eff", "sum"),
        w_efq=("w_efq", "sum"),
        w_rs=("w_rs", "sum"),
        w_mid=("w_mid", "sum"),
        w_qs=("w_qs", "sum"),
        efq_w=("efq_w", "sum"),
        rs_w=("rs_w", "sum"),
        qs_w=("qs_w", "sum"),
        OrderSize=("OrderSize", "first"),
        RptDate=("RptDate", "first"),
        Symbol=("Symbol", "first"),
    )
    collapsed["eff_bps"] = collapsed["w_eff"] / collapsed["executed_qty"]
    collapsed["efq"] = np.where(collapsed["efq_w"].gt(0), collapsed["w_efq"] / collapsed["efq_w"], np.nan)
    collapsed["rs_bps"] = np.where(collapsed["rs_w"].gt(0), collapsed["w_rs"] / collapsed["rs_w"], np.nan)
    collapsed["mid"] = collapsed["w_mid"] / collapsed["executed_qty"]
    collapsed["quoted_spread_pct"] = np.where(
        collapsed["qs_w"].gt(0), collapsed["w_qs"] / collapsed["qs_w"], np.nan
    )
    collapsed = collapsed.drop(columns=["w_eff", "w_efq", "w_rs", "w_mid", "w_qs", "efq_w", "rs_w", "qs_w"])
    counts = collapsed.groupby("key")["venue"].nunique()
    multi = collapsed.loc[collapsed["key"].isin(counts[counts >= 2].index)].copy()
    if multi.empty:
        return multi
    multi["rank_eff"] = multi.groupby("key")["eff_bps"].rank(method="average", ascending=True)
    return multi


def venue_rank_summary(matched: pd.DataFrame, lot: str, month_label: str) -> pd.DataFrame:
    if matched.empty:
        return pd.DataFrame()
    rows = []
    for venue, group in matched.groupby("venue"):
        w = group["executed_qty"]
        rows.append(
            {
                "sample": month_label,
                "lot": lot,
                "venue": venue,
                "n_keys": int(group["key"].nunique()),
                "executed_shares": float(w.sum()),
                "eff_spread_bps": float(np.average(group["eff_bps"], weights=w)),
                "mean_rank_eff": float(np.average(group["rank_eff"], weights=w)),
                "efq": float(np.average(group["efq"].dropna(), weights=group.loc[group["efq"].notna(), "executed_qty"]))
                if group["efq"].notna().any()
                else float("nan"),
                "realized_1min_bps": float(
                    np.average(group["rs_bps"].dropna(), weights=group.loc[group["rs_bps"].notna(), "executed_qty"])
                )
                if group["rs_bps"].notna().any()
                else float("nan"),
            }
        )
    out = pd.DataFrame(rows)
    out["venue_rank_by_eff"] = out["eff_spread_bps"].rank(method="average", ascending=True)
    return out


def reversal_table(
    odd_matched: pd.DataFrame, round_matched: pd.DataFrame, month_label: str
) -> pd.DataFrame:
    """Pairwise venue order flips on keys that support both lot flags for both venues."""
    if odd_matched.empty or round_matched.empty:
        return pd.DataFrame()

    rows = []
    for v1, v2 in combinations(VENUE_ORDER, 2):
        odd_w = odd_matched.loc[odd_matched["venue"].isin([v1, v2])]
        round_w = round_matched.loc[round_matched["venue"].isin([v1, v2])]
        odd_pivot = odd_w.pivot_table(index="key", columns="venue", values="eff_bps", aggfunc="first")
        round_pivot = round_w.pivot_table(index="key", columns="venue", values="eff_bps", aggfunc="first")
        if v1 not in odd_pivot.columns or v2 not in odd_pivot.columns:
            continue
        if v1 not in round_pivot.columns or v2 not in round_pivot.columns:
            continue
        both = odd_pivot[[v1, v2]].dropna().join(round_pivot[[v1, v2]].dropna(), how="inner", lsuffix="_odd", rsuffix="_rnd")
        if both.empty:
            rows.append(
                {
                    "sample": month_label,
                    "venue_a": v1,
                    "venue_b": v2,
                    "n_keys_both_lots": 0,
                    "flip_rate": float("nan"),
                    "mean_abs_odd_gap_bps": float("nan"),
                    "mean_abs_round_gap_bps": float("nan"),
                    "odd_share_a_tighter": float("nan"),
                    "round_share_a_tighter": float("nan"),
                }
            )
            continue
        odd_gap = both[f"{v1}_odd"] - both[f"{v2}_odd"]
        rnd_gap = both[f"{v1}_rnd"] - both[f"{v2}_rnd"]
        # Flip: sign of (a-b) differs and neither gap is exactly zero.
        flips = (np.sign(odd_gap) * np.sign(rnd_gap) < 0) & odd_gap.ne(0) & rnd_gap.ne(0)
        rows.append(
            {
                "sample": month_label,
                "venue_a": v1,
                "venue_b": v2,
                "n_keys_both_lots": int(len(both)),
                "flip_rate": float(flips.mean()),
                "mean_abs_odd_gap_bps": float(odd_gap.abs().mean()),
                "mean_abs_round_gap_bps": float(rnd_gap.abs().mean()),
                "odd_share_a_tighter": float((odd_gap < 0).mean()),
                "round_share_a_tighter": float((rnd_gap < 0).mean()),
            }
        )
    return pd.DataFrame(rows)


def control_slices(odd_matched: pd.DataFrame, round_matched: pd.DataFrame) -> pd.DataFrame:
    """Descriptive stratification of matched IEX–NYSE–Arca gaps by price/spread/size."""
    if odd_matched.empty or round_matched.empty:
        return pd.DataFrame()

    def venue_wide(matched: pd.DataFrame, lot_tag: str) -> pd.DataFrame:
        piv = matched.pivot_table(
            index=["key", "OrderSize", "RptDate"],
            columns="venue",
            values=["eff_bps", "executed_qty", "mid", "quoted_spread_pct"],
            aggfunc="first",
        )
        piv.columns = [f"{a}_{b}_{lot_tag}" for a, b in piv.columns]
        return piv.reset_index()

    odd_w = venue_wide(odd_matched, "odd")
    rnd_w = venue_wide(round_matched, "rnd")
    both = odd_w.merge(rnd_w, on=["key", "OrderSize", "RptDate"], how="inner")
    if both.empty:
        return pd.DataFrame()

    mid_cols = [c for c in both.columns if c.startswith("mid_")]
    qs_cols = [c for c in both.columns if c.startswith("quoted_spread_pct_")]
    both["mid"] = both[mid_cols].mean(axis=1, skipna=True)
    both["quoted_bps"] = both[qs_cols].mean(axis=1, skipna=True) * 1e4

    both["price_bin"] = pd.cut(
        both["mid"],
        bins=[0, 5, 20, 50, np.inf],
        labels=["<$5", "$5–20", "$20–50", "$50+"],
        right=False,
    )
    both["spread_tercile"] = pd.qcut(both["quoted_bps"], 3, labels=["tight", "mid", "wide"], duplicates="drop")
    both["size_label"] = both["OrderSize"].map(SIZE_LABELS)

    rows = []
    for slice_name, col in (
        ("price_bin", "price_bin"),
        ("spread_tercile", "spread_tercile"),
        ("order_size", "size_label"),
        ("month", "RptDate"),
    ):
        for value, group in both.groupby(col, observed=True):
            row = {"slice": slice_name, "value": str(value), "n_keys": int(len(group))}
            for v1, v2 in combinations(VENUE_ORDER, 2):
                o1, o2 = f"eff_bps_{v1}_odd", f"eff_bps_{v2}_odd"
                r1, r2 = f"eff_bps_{v1}_rnd", f"eff_bps_{v2}_rnd"
                if not all(c in group.columns for c in (o1, o2, r1, r2)):
                    continue
                use = group[[o1, o2, r1, r2]].dropna()
                if use.empty:
                    continue
                odd_gap = use[o1] - use[o2]
                rnd_gap = use[r1] - use[r2]
                flips = (np.sign(odd_gap) * np.sign(rnd_gap) < 0) & odd_gap.ne(0) & rnd_gap.ne(0)
                tag = f"{v1}_vs_{v2}"
                row[f"{tag}_n"] = int(len(use))
                row[f"{tag}_flip_rate"] = float(flips.mean())
                row[f"{tag}_mean_odd_gap_bps"] = float(odd_gap.mean())
                row[f"{tag}_mean_round_gap_bps"] = float(rnd_gap.mean())
            rows.append(row)
    return pd.DataFrame(rows)


def plot_venue_eff(desc: pd.DataFrame, path: Path) -> None:
    """Figure 1: share-weighted effective spread by venue and lot (pooled months)."""
    tmp = desc.copy()
    tmp["w"] = tmp["eff_spread_bps"] * tmp["executed_shares"]
    pooled = tmp.groupby(["venue", "lot"], as_index=False).agg(
        w=("w", "sum"), executed_shares=("executed_shares", "sum")
    )
    pooled["eff_spread_bps"] = pooled["w"] / pooled["executed_shares"]
    pooled = pooled.drop(columns=["w"])
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    x = np.arange(len(VENUE_ORDER))
    width = 0.36
    odd = pooled.loc[pooled["lot"].eq("ODD")].set_index("venue").reindex(VENUE_ORDER)
    rnd = pooled.loc[pooled["lot"].eq("ROUND")].set_index("venue").reindex(VENUE_ORDER)
    ax.bar(x - width / 2, odd["eff_spread_bps"], width, label="Odd lot", color="#4c78a8")
    ax.bar(x + width / 2, rnd["eff_spread_bps"], width, label="Round lot", color="#f58518")
    ax.set_xticks(x)
    ax.set_xticklabels(VENUE_ORDER)
    ax.set_ylabel("Share-weighted effective spread (bps)")
    ax.set_title("Marketable IOC (LYNYN) effective spreads by lot category")
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_flip_rates(rev: pd.DataFrame, path: Path) -> None:
    """Figure 2: pairwise ranking flip rates, pooled and by month."""
    if rev.empty:
        return
    plot_df = rev.loc[rev["n_keys_both_lots"].gt(0)].copy()
    if plot_df.empty:
        return
    plot_df["pair"] = plot_df["venue_a"] + " vs " + plot_df["venue_b"]
    samples = list(dict.fromkeys(plot_df["sample"]))
    pairs = list(dict.fromkeys(plot_df["pair"]))
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    x = np.arange(len(pairs))
    width = 0.8 / max(len(samples), 1)
    colors = ["#4c78a8", "#f58518", "#54a24b"]
    for i, sample in enumerate(samples):
        sub = plot_df.loc[plot_df["sample"].eq(sample)].set_index("pair").reindex(pairs)
        ax.bar(
            x + i * width - 0.4 + width / 2,
            sub["flip_rate"] * 100,
            width,
            label=sample,
            color=colors[i % len(colors)],
        )
    ax.set_xticks(x)
    ax.set_xticklabels(pairs)
    ax.set_ylabel("Ranking flip rate (%)")
    ax.set_title("Odd-lot vs round-lot pairwise venue order flips (matched keys)")
    ax.set_ylim(0, max(55, float(plot_df["flip_rate"].max() * 100) + 5))
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    frame = load_all()
    audit, size_support = field_audit(frame)
    audit.to_csv(RESULTS / "field_audit_lynyn.csv", index=False)
    size_support.to_csv(RESULTS / "size_lot_executed_volume.csv", index=False)

    desc = descriptive_table(frame)
    desc.to_csv(RESULTS / "table1_venue_lot_month_quality.csv", index=False)

    support_detail, support_flags = support_diagnostics(frame)
    support_detail.to_csv(RESULTS / "support_by_venue_size.csv", index=False)
    support_flags.to_csv(RESULTS / "common_support_flags.csv", index=False)

    cells = cell_panel(frame)
    rank_rows = []
    rev_rows = []
    for month_label, month in (("pooled", None), ("202608", 202608), ("202609", 202609)):
        odd_m = matched_ranks(cells, "ODD", month)
        rnd_m = matched_ranks(cells, "ROUND", month)
        rank_rows.append(venue_rank_summary(odd_m, "ODD", month_label))
        rank_rows.append(venue_rank_summary(rnd_m, "ROUND", month_label))
        rev_rows.append(reversal_table(odd_m, rnd_m, month_label))

    ranks = pd.concat([r for r in rank_rows if not r.empty], ignore_index=True)
    ranks["venue"] = pd.Categorical(ranks["venue"], categories=VENUE_ORDER, ordered=True)
    ranks = ranks.sort_values(["sample", "lot", "venue"]).reset_index(drop=True)
    ranks.to_csv(RESULTS / "table2_matched_ranks_and_reversals_ranks.csv", index=False)

    reversals = pd.concat([r for r in rev_rows if not r.empty], ignore_index=True)
    reversals.to_csv(RESULTS / "table2_matched_pairwise_flips.csv", index=False)

    # Combined main table 2: ranks with a compact flip appendix already separate.
    odd_all = matched_ranks(cells, "ODD", None)
    rnd_all = matched_ranks(cells, "ROUND", None)
    controls = control_slices(odd_all, rnd_all)
    controls.to_csv(RESULTS / "descriptive_controls_flips.csv", index=False)

    plot_venue_eff(desc, FIGURES / "fig1_eff_spread_by_venue_lot.png")
    plot_flip_rates(reversals, FIGURES / "fig2_pairwise_ranking_flips.png")

    # Console summary for the operator.
    print("=== Field audit (best-price fields should be ~0) ===")
    print(audit.to_string(index=False))
    print("\n=== Table 1 (head) ===")
    print(
        desc[
            [
                "venue",
                "lot",
                "month",
                "executed_shares",
                "eff_spread_bps",
                "efq",
                "pi_share_of_exec",
                "realized_1min_bps",
                "adequate_volume",
            ]
        ].to_string(index=False)
    )
    print("\n=== Matched ranks (pooled) ===")
    print(ranks.loc[ranks["sample"].eq("pooled")].to_string(index=False))
    print("\n=== Pairwise flips (pooled) ===")
    print(reversals.loc[reversals["sample"].eq("pooled")].to_string(index=False))
    unsupported = support_flags.loc[~support_flags["three_venue_support"]]
    print("\n=== Unsupported three-venue buckets ===")
    print(unsupported[["month", "lot", "size_label", "venues_supported", "total_exec"]].to_string(index=False))


if __name__ == "__main__":
    main()
