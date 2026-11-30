"""Equal-weight spreads and break-evens by notional size.

Share-weighted numbers are the main essay results. This script checks
whether equal-weighting symbols, or cutting by OrderSize, changes the
recorded-fill rejection at Cn = 20. Descriptive only.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.execution_model import breakeven_execution_probability, executability_threshold
from src.size_comparison import load_month, FILES, MONTHS

PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
TABLES = Path("results/tables")
DOCS = Path("docs")
CN = 20.0


def equal_weight_symbol(frame: pd.DataFrame, column: str) -> float:
    """Mean across symbols of each symbol's share-weighted spread."""
    rows = []
    for _, g in frame.groupby("Symbol"):
        use = g.loc[g[column].notna() & g["executed_qty"].gt(0)]
        if use.empty:
            continue
        rows.append((use[column] * use["executed_qty"]).sum() / use["executed_qty"].sum())
    if not rows:
        return float("nan")
    return float(pd.Series(rows).mean() * 1e4)


def share_weight(frame: pd.DataFrame, column: str) -> float:
    use = frame.loc[frame[column].notna() & frame["executed_qty"].gt(0)]
    if use.empty:
        return float("nan")
    return float((use[column] * use["executed_qty"]).sum() / use["executed_qty"].sum() * 1e4)


def iex_equal_weight() -> pd.DataFrame:
    panel = pd.read_parquet(PANEL)
    round_lots = panel.loc[panel["LotSizeFlag"].eq("ROUND")]
    ioc = round_lots.loc[round_lots["OrderType"].eq("LYNYN")]
    nmlo = round_lots.loc[round_lots["OrderType"].eq("LNNNN")]
    covered = nmlo["CvrdOrderQty"].sum()
    executed = nmlo["executed_qty"].sum()
    residual = nmlo["residual_qty"].clip(lower=0).sum()
    f_low = executed / covered
    f_high = min((executed + residual) / covered, 1.0)
    rows = []
    for label, cm, cf in (
        ("share_weighted", share_weight(ioc, "AvgEffctvSprdPct"), share_weight(nmlo, "AvgRealSprdPct1min")),
        ("equal_weight_symbol", equal_weight_symbol(ioc, "AvgEffctvSprdPct"), equal_weight_symbol(nmlo, "AvgRealSprdPct1min")),
    ):
        row = {
            "weighting": label,
            "cm_bps": cm,
            "cf_bps": cf,
            "f_low": f_low,
            "f_high": f_high,
        }
        if cf < cm < CN:
            p = breakeven_execution_probability(cm, cf, CN)
            row["pstar_cn20"] = p
            row["qstar_recorded"] = executability_threshold(p, f_low)
            row["reject_recorded"] = executability_threshold(p, f_low) > 1
        else:
            row["pstar_cn20"] = float("nan")
            row["qstar_recorded"] = float("nan")
            row["reject_recorded"] = True
        rows.append(row)
    return pd.DataFrame(rows)


def size_breakevens(venue: str) -> pd.DataFrame:
    frames = [load_month(FILES[venue][m], venue, m) for m in MONTHS]
    frame = pd.concat(frames, ignore_index=True)
    frame = frame.loc[frame["LotSizeFlag"].eq("ROUND") & frame["OrderType"].isin(["LYNYN", "LNNNN"])]
    # Need spreads: reload with extra columns for IEX from panel, for NYSE from raw.
    if venue == "IEX":
        panel = pd.read_parquet(PANEL)
        use = panel.loc[panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].isin(["LYNYN", "LNNNN"])]
    else:
        from io import BytesIO
        import zipfile

        parts = []
        for month in MONTHS:
            path = FILES[venue][month]
            with zipfile.ZipFile(path) as outer:
                name = next(item for item in outer.namelist() if item.lower().endswith(".txt"))
                raw = pd.read_csv(BytesIO(outer.read(name)), sep="|")
            raw = raw.loc[raw["LotSizeFlag"].eq("ROUND") & raw["OrderType"].isin(["LYNYN", "LNNNN"])].copy()
            raw["executed_qty"] = raw["CvrdOrderExctdQty"].fillna(0) + raw["CvrdOrderExctdAwayQty"].fillna(0)
            raw["cancelled_qty"] = raw["CvrdOrderCnclQty"].fillna(0)
            raw["residual_qty"] = raw["CvrdOrderQty"] - raw["executed_qty"] - raw["cancelled_qty"]
            parts.append(raw)
        use = pd.concat(parts, ignore_index=True)

    rows = []
    for size, group in use.groupby("OrderSize", observed=True):
        ioc = group.loc[group["OrderType"].eq("LYNYN")]
        nmlo = group.loc[group["OrderType"].eq("LNNNN")]
        covered = nmlo["CvrdOrderQty"].sum()
        if covered <= 0:
            continue
        executed = nmlo["executed_qty"].sum()
        residual = nmlo["residual_qty"].clip(lower=0).sum()
        cm = share_weight(ioc, "AvgEffctvSprdPct")
        cf = share_weight(nmlo, "AvgRealSprdPct1min")
        f_low = executed / covered
        f_high = min((executed + residual) / covered, 1.0)
        row = {
            "venue": venue,
            "order_size_lower": int(size),
            "cm_bps": cm,
            "cf_bps": cf,
            "f_low": f_low,
            "f_high": f_high,
            "ioc_fill": ioc["executed_qty"].sum() / ioc["CvrdOrderQty"].sum() if ioc["CvrdOrderQty"].sum() else float("nan"),
        }
        if pd.notna(cf) and pd.notna(cm) and cf < cm < CN:
            p = breakeven_execution_probability(cm, cf, CN)
            row["pstar_cn20"] = p
            row["reject_recorded"] = executability_threshold(p, f_low) > 1
        else:
            row["pstar_cn20"] = float("nan")
            row["reject_recorded"] = True if not (pd.notna(cm) and cm < CN) else (f_low < 1)
            if pd.notna(cm) and cm >= CN:
                row["reject_recorded"] = True
        rows.append(row)
    return pd.DataFrame(rows).sort_values("order_size_lower")


def main() -> None:
    eq = iex_equal_weight()
    eq.to_csv(TABLES / "equal_weight_breakeven.csv", index=False)
    iex_size = size_breakevens("IEX")
    nyse_size = size_breakevens("NYSE")
    size = pd.concat([iex_size, nyse_size], ignore_index=True)
    size.to_csv(TABLES / "breakeven_by_order_size.csv", index=False)

    lines = [
        "# Equal-weight and size-bucket break-evens",
        "",
        "Stated missing-trade cost is 20 basis points. Recorded fill is executed/covered.",
        "",
        "## IEX equal-weight vs share-weight",
        "",
        eq.to_string(index=False),
        "",
        "## By notional size",
        "",
        size.to_string(index=False),
        "",
    ]
    (DOCS / "equal_weight_size_breakeven.md").write_text("\n".join(lines), encoding="utf-8")
    print(eq.to_string(index=False))
    print(size.to_string(index=False))


if __name__ == "__main__":
    main()
