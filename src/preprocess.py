"""Clean the August and September 2026 IEX detailed Rule 605 files.

October is excluded: the posted zip is a legacy March 2026 file.
See docs/data_audit.md.
"""

from io import BytesIO
from pathlib import Path
import zipfile

import pandas as pd

MONTHS = ("202608", "202609")
RAW = Path("data/raw/rule605/iex")
OUT = Path("data/processed")

MARKETABLE = ("LYNNN", "LYNYN", "MXXNN")
PASSIVE_FILL = ("LNYNN", "LNYYN", "LNNNN", "LNNYN")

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
    "AvgRealSprdPct50millisec",
    "AvgRealSprdPct1sec",
    "AvgRealSprdPct15sec",
    "AvgRealSprdPct1min",
    "AvgRealSprdPct5min",
    "ExctdOrderMidPtAvg",
    "ExctdOrderAvgQuotSprd",
    "AvgEffctvSprdPct",
    "FilledOrderCnt",
    "RegExctdOrderQty",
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


def load_month(month: str) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_text_bytes(RAW / f"IEXG_{month}.zip")), sep="|", usecols=USECOLS)
    for column in USECOLS:
        if column in {"RptDate", "Symbol", "LotSizeFlag", "OrderType"}:
            continue
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["Symbol"] = frame["Symbol"].fillna("").str.strip()
    frame = frame.loc[frame["Symbol"].ne("")].copy()
    frame["executed_qty"] = frame["CvrdOrderExctdQty"].fillna(0) + frame["CvrdOrderExctdAwayQty"].fillna(0)
    frame["cancelled_qty"] = frame["CvrdOrderCnclQty"].fillna(0)
    frame["terminal_qty"] = frame["executed_qty"] + frame["cancelled_qty"]
    frame["residual_qty"] = frame["CvrdOrderQty"] - frame["terminal_qty"]
    frame["quoted_spread_pct"] = frame["ExctdOrderAvgQuotSprd"] / frame["ExctdOrderMidPtAvg"]
    return frame


def liquidity_quintiles(frame: pd.DataFrame) -> pd.DataFrame:
    """Symbol-month percentage quoted spread from executed marketable orders."""
    marketable = frame.loc[frame["OrderType"].isin(MARKETABLE) & frame["quoted_spread_pct"].notna() & frame["executed_qty"].gt(0)]
    weights = marketable["executed_qty"]
    grouped = marketable.assign(weighted=marketable["quoted_spread_pct"] * weights).groupby(["RptDate", "Symbol"], as_index=False).agg(
        quoted_spread_pct=("weighted", "sum"),
        executed_qty=("executed_qty", "sum"),
    )
    grouped["quoted_spread_pct"] = grouped["quoted_spread_pct"] / grouped["executed_qty"]
    grouped["liquidity_quintile"] = grouped.groupby("RptDate")["quoted_spread_pct"].transform(
        lambda series: pd.qcut(series, 5, labels=[1, 2, 3, 4, 5], duplicates="drop")
    )
    return grouped[["RptDate", "Symbol", "quoted_spread_pct", "liquidity_quintile"]].rename(
        columns={"quoted_spread_pct": "marketable_quoted_spread_pct"}
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    panel = pd.concat([load_month(month) for month in MONTHS], ignore_index=True)
    ranks = liquidity_quintiles(panel)
    panel = panel.merge(ranks, on=["RptDate", "Symbol"], how="left")
    panel.to_parquet(OUT / "iex_rule605_202608_202609.parquet", index=False)
    print(f"rows {len(panel)} symbols {panel['Symbol'].nunique()} months {sorted(panel['RptDate'].unique())}")
    print(f"liquidity coverage {panel['liquidity_quintile'].notna().mean():.3f}")


if __name__ == "__main__":
    main()
