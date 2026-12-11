"""Matched-stock cross-venue unresolved-share gap under Rule 605 NMLO cells."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

TABLES = Path("results/tables")
SPECS = [
    ("IEX", Path("data/raw/rule605/iex/IEXG_202608.zip"), 202608),
    ("IEX", Path("data/raw/rule605/iex/IEXG_202609.zip"), 202609),
    ("NYSE", Path("data/raw/rule605/nyse/XNYS202608.zip"), 202608),
    ("NYSE", Path("data/raw/rule605/nyse/XNYS202609.zip"), 202609),
    ("Arca", Path("data/raw/rule605/nyse_group/ARCX202608.zip"), 202608),
    ("Arca", Path("data/raw/rule605/nyse_group/ARCX202609.zip"), 202609),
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


def load_nmlo_cells(path: Path, venue: str, month: int) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_text_bytes(path)), sep="|")
    frame["Symbol"] = frame["Symbol"].fillna("").astype(str).str.strip().str.upper()
    use = frame.loc[
        frame["Symbol"].ne("")
        & frame["LotSizeFlag"].eq("ROUND")
        & frame["OrderType"].eq("LNNNN")
    ].copy()
    use["venue"] = venue
    use["month"] = month
    use["C"] = use["CvrdOrderQty"].fillna(0)
    use["X_rcv"] = use["CvrdOrderExctdQty"].fillna(0)
    use["X_away"] = use["CvrdOrderExctdAwayQty"].fillna(0)
    use["K"] = use["CvrdOrderCnclQty"].fillna(0)
    use["U"] = use["C"] - use["X_rcv"] - use["X_away"] - use["K"]
    use["print_bench"] = use["RegExctdOrderQty"].fillna(0)
    use["OrderSize"] = pd.to_numeric(use["OrderSize"], errors="coerce")
    return use[
        ["venue", "month", "Symbol", "OrderSize", "C", "X_rcv", "X_away", "K", "U", "print_bench"]
    ]


def aggregate(cells: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    g = (
        cells.groupby(keys, as_index=False)
        .agg(
            C=("C", "sum"),
            X_rcv=("X_rcv", "sum"),
            X_away=("X_away", "sum"),
            K=("K", "sum"),
            U=("U", "sum"),
            print_bench=("print_bench", "sum"),
        )
    )
    g = g.loc[g["C"].gt(0)].copy()
    g["u"] = g["U"] / g["C"]
    g["rel_fill"] = g["print_bench"] / g["C"]
    g["exec_share"] = (g["X_rcv"] + g["X_away"]) / g["C"]
    return g


def paired_frame(left: pd.DataFrame, right: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    m = left.merge(right, on=keys, suffixes=("_L", "_R"))
    if m.empty:
        return m
    m["du"] = m["u_L"] - m["u_R"]
    # Combined covered shares of the pair (IEX + peer).
    m["w"] = m["C_L"] + m["C_R"]
    return m


def paired_stats(left: pd.DataFrame, right: pd.DataFrame, keys: list[str], label: str) -> dict:
    m = paired_frame(left, right, keys)
    if m.empty:
        return {"test": label, "n_pairs": 0}
    # Stock-clustered bootstrap: resample unique symbols with replacement (400 draws).
    # All month (and size) rows for a drawn symbol enter together.
    codes, uniques = pd.factorize(m["Symbol"])
    row_lists = [np.flatnonzero(codes == i) for i in range(len(uniques))]
    du = m["du"].to_numpy(dtype=float)
    w = m["w"].to_numpy(dtype=float)
    rng = np.random.default_rng(6052026)
    boots = np.empty(400, dtype=float)
    for b in range(400):
        draw = rng.integers(0, len(uniques), size=len(uniques))
        idx = np.concatenate([row_lists[i] for i in draw])
        boots[b] = float(np.average(du[idx], weights=w[idx]))
    lo, hi = np.quantile(boots, [0.025, 0.975])
    return {
        "test": label,
        "n_pairs": len(m),
        "n_symbols": int(m["Symbol"].nunique()),
        "weight": "C_IEX + C_peer",
        "n_bootstrap": 400,
        "median_du": float(m["du"].median()),
        "mean_du": float(m["du"].mean()),
        "vw_du": float(np.average(m["du"], weights=m["w"])),
        "frac_iex_higher": float((m["du"] > 0).mean()),
        "median_u_iex": float(m["u_L"].median()),
        "median_u_peer": float(m["u_R"].median()),
        "vw_u_iex": float(np.average(m["u_L"], weights=m["C_L"])),
        "vw_u_peer": float(np.average(m["u_R"], weights=m["C_R"])),
        "boot_vw_du_lo": float(lo),
        "boot_vw_du_hi": float(hi),
        "matched_iex_covered": float(m["C_L"].sum()),
        "matched_peer_covered": float(m["C_R"].sum()),
    }


def concentration(iex: pd.DataFrame) -> pd.DataFrame:
    """Symbol-month contribution to IEX unresolved mass."""
    g = iex.groupby(["month", "Symbol"], as_index=False).agg(C=("C", "sum"), U=("U", "sum"))
    g["u"] = g["U"] / g["C"]
    total_u = g["U"].sum()
    g = g.sort_values("U", ascending=False)
    g["cum_u_share"] = g["U"].cumsum() / total_u
    g["rank"] = np.arange(1, len(g) + 1)
    summary = pd.DataFrame(
        [
            {
                "metric": "top10_U_share",
                "value": float(g.head(10)["U"].sum() / total_u),
            },
            {
                "metric": "top50_U_share",
                "value": float(g.head(50)["U"].sum() / total_u),
            },
            {
                "metric": "top100_U_share",
                "value": float(g.head(100)["U"].sum() / total_u),
            },
            {
                "metric": "n_symbol_months",
                "value": float(len(g)),
            },
            {
                "metric": "total_U",
                "value": float(total_u),
            },
        ]
    )
    g.head(25).to_csv(TABLES / "iex_unresolved_top_symbols.csv", index=False)
    return summary


def relative_fill_diagnostic(iex: pd.DataFrame) -> pd.DataFrame:
    """Unresolved share vs relative-fill benchmark within IEX symbol-months."""
    g = iex.groupby(["month", "Symbol"], as_index=False).agg(
        C=("C", "sum"), U=("U", "sum"), print_bench=("print_bench", "sum")
    )
    g = g.loc[g["C"].gt(0)].copy()
    g["u"] = g["U"] / g["C"]
    g["rel_fill"] = g["print_bench"] / g["C"]
    corr = float(g["u"].corr(g["rel_fill"]))
    # quintiles of u
    g["u_q"] = pd.qcut(g["u"], 5, labels=False, duplicates="drop") + 1
    byq = (
        g.groupby("u_q", as_index=False)
        .agg(
            n=("Symbol", "size"),
            mean_u=("u", "mean"),
            mean_rel_fill=("rel_fill", "mean"),
            covered=("C", "sum"),
        )
    )
    byq["corr_u_rel_fill"] = corr
    return byq


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    parts = [load_nmlo_cells(path, venue, month) for venue, path, month in SPECS]
    cells = pd.concat(parts, ignore_index=True)

    sm = aggregate(cells, ["venue", "month", "Symbol"])
    sms = aggregate(cells, ["venue", "month", "Symbol", "OrderSize"])

    iex_sm = sm.loc[sm["venue"].eq("IEX")]
    nyse_sm = sm.loc[sm["venue"].eq("NYSE")]
    arca_sm = sm.loc[sm["venue"].eq("Arca")]
    iex_sms = sms.loc[sms["venue"].eq("IEX")]
    nyse_sms = sms.loc[sms["venue"].eq("NYSE")]
    arca_sms = sms.loc[sms["venue"].eq("Arca")]

    # exclude subdollar using IEX execution midpoint from processed panel if available
    try:
        panel = pd.read_parquet("data/processed/iex_rule605_202608_202609.parquet")
        mid = (
            panel.loc[panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].eq("LNNNN")]
            .groupby(["RptDate", "Symbol"], as_index=False)
            .agg(mid=("ExctdOrderMidPtAvg", "mean"))
        )
        mid["Symbol"] = mid["Symbol"].astype(str).str.strip().str.upper()
        mid = mid.rename(columns={"RptDate": "month"})
    except Exception:
        mid = None

    rows = [
        paired_stats(iex_sm, nyse_sm, ["month", "Symbol"], "same_stock_month_IEX_NYSE"),
        paired_stats(iex_sm, arca_sm, ["month", "Symbol"], "same_stock_month_IEX_Arca"),
        paired_stats(iex_sms, nyse_sms, ["month", "Symbol", "OrderSize"], "same_stock_month_size_IEX_NYSE"),
        paired_stats(iex_sms, arca_sms, ["month", "Symbol", "OrderSize"], "same_stock_month_size_IEX_Arca"),
    ]

    if mid is not None:
        iex_ex = iex_sm.merge(mid, on=["month", "Symbol"], how="left")
        keep = iex_ex.loc[iex_ex["mid"].isna() | (iex_ex["mid"] >= 1), ["month", "Symbol"]]
        iex_f = iex_sm.merge(keep, on=["month", "Symbol"])
        nyse_f = nyse_sm.merge(keep, on=["month", "Symbol"])
        rows.append(paired_stats(iex_f, nyse_f, ["month", "Symbol"], "excl_subdollar_mid_IEX_NYSE"))

    # drop top-10 IEX residual contributors then rematch
    iex_rank = iex_sm.sort_values("U", ascending=False)
    top10 = set(zip(iex_rank.head(10)["month"], iex_rank.head(10)["Symbol"]))
    keep_idx = ~iex_sm.apply(lambda r: (r["month"], r["Symbol"]) in top10, axis=1)
    rows.append(
        paired_stats(
            iex_sm.loc[keep_idx],
            nyse_sm,
            ["month", "Symbol"],
            "drop_top10_iex_U_IEX_NYSE",
        )
    )

    out = pd.DataFrame(rows)
    out.to_csv(TABLES / "matched_unresolved_gap.csv", index=False)

    # Distribution plot for the primary stock-month IEX-NYSE match
    import matplotlib.pyplot as plt

    FIGURES = Path("results/figures")
    FIGURES.mkdir(parents=True, exist_ok=True)
    pair = paired_frame(iex_sm, nyse_sm, ["month", "Symbol"])
    pair.to_csv(TABLES / "matched_iex_nyse_stock_month_pairs.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.9))
    ax = axes[0]
    med_iex = float(pair["u_L"].median()) * 100
    med_nyse = float(pair["u_R"].median()) * 100
    x = np.arange(2)
    ax.bar(x, [med_iex, med_nyse], color=["#b2182b", "#4d4d4d"], width=0.55)
    ax.set_xticks(x)
    ax.set_xticklabels(["IEX", "NYSE"])
    ax.set_ylabel("Median unresolved share (%)")
    ax.set_ylim(0, 110)
    ax.set_title("Matched stock-month medians")
    for xi, v in zip(x, [med_iex, med_nyse]):
        ax.text(xi, v + 2, f"{v:.1f}%", ha="center", fontsize=10)

    ax = axes[1]
    du = pair["du"].to_numpy()
    cats = [
        ("IEX higher by 0.99+", float((du >= 0.99).mean()) * 100),
        ("IEX higher by 0.90 to 0.99", float(((du >= 0.90) & (du < 0.99)).mean()) * 100),
        ("IEX higher by less than 0.90", float(((du > 0) & (du < 0.90)).mean()) * 100),
        ("NYSE higher or equal", float((du <= 0).mean()) * 100),
    ]
    y = np.arange(len(cats))
    heights = [c[1] for c in cats]
    ax.barh(y, heights, color=["#b2182b", "#ef8a62", "#fddbc7", "#4d4d4d"], height=0.6)
    ax.set_yticks(y)
    ax.set_yticklabels([c[0] for c in cats], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of matched pairs (%)")
    ax.set_title("How often the gap is large")
    for yi, v in zip(y, heights):
        ax.text(min(v + 1.2, 88), yi, f"{v:.1f}%", va="center", fontsize=9)

    n = len(pair)
    med = float(pair["du"].median())
    frac = float((du > 0).mean()) * 100
    fig.suptitle(
        f"Matched IEX vs NYSE unresolved shares (N = {n:,}; median gap = {med:.3f}; IEX higher in {frac:.1f}%)",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(FIGURES / "matched_unresolved_gap_hist.png", dpi=180)
    plt.close(fig)

    conc = concentration(iex_sm)
    conc.to_csv(TABLES / "iex_unresolved_concentration.csv", index=False)

    rel = relative_fill_diagnostic(iex_sm)
    rel.to_csv(TABLES / "iex_unresolved_vs_relfill.csv", index=False)

    print("MATCHED GAP")
    print(out.to_string(index=False))
    print("\nCONCENTRATION")
    print(conc.to_string(index=False))
    print("\nREL FILL BY U QUINTILE")
    print(rel.to_string(index=False))


if __name__ == "__main__":
    main()
