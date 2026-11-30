"""Round-lot share disposition by notional order size, IEX and NYSE.

August and September 2026 detailed Rule 605 files, summed across the two
months. Marketable IOC is LYNYN. Executable non-marketable limit is LNNNN.
Executed shares are at-venue plus away executions. Residual shares are
covered shares that are neither executed nor cancelled in the month.
"""

from io import BytesIO
from pathlib import Path
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "tables" / "iex_nyse_by_order_size.csv"
MONTHS = ("202608", "202609")
ORDER_TYPES = ("LYNYN", "LNNNN")
ORDER_SIZES = (0, 250, 1000, 5000, 10000, 20000, 50000, 200000)
COLUMNS = [
    "RptDate",
    "LotSizeFlag",
    "OrderType",
    "OrderSize",
    "CvrdOrderQty",
    "CvrdOrderCnclQty",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
]
QTY_COLUMNS = [
    "CvrdOrderQty",
    "CvrdOrderCnclQty",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
]
FILES = {
    "IEX": {month: ROOT / "data" / "raw" / "rule605" / "iex" / f"IEXG_{month}.zip" for month in MONTHS},
    "NYSE": {month: ROOT / "data" / "raw" / "rule605" / "nyse" / f"XNYS{month}.zip" for month in MONTHS},
}


def _text_bytes(path: Path) -> bytes:
    with zipfile.ZipFile(path) as outer:
        name = next(item for item in outer.namelist() if item.lower().endswith((".txt", ".zip")))
        payload = outer.read(name)
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(BytesIO(payload)) as inner:
                text_name = next(item for item in inner.namelist() if item.lower().endswith(".txt"))
                payload = inner.read(text_name)
    return payload


def load_month(path: Path, venue: str, month: str) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_text_bytes(path)), sep="|", usecols=COLUMNS)
    frame["LotSizeFlag"] = frame["LotSizeFlag"].fillna("").astype(str).str.strip()
    frame["OrderType"] = frame["OrderType"].fillna("").astype(str).str.strip()
    frame["RptDate"] = pd.to_numeric(frame["RptDate"], errors="coerce")
    frame["OrderSize"] = pd.to_numeric(frame["OrderSize"], errors="coerce")
    for column in QTY_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0)
    frame = frame.loc[
        frame["RptDate"].eq(int(month))
        & frame["LotSizeFlag"].eq("ROUND")
        & frame["OrderType"].isin(ORDER_TYPES)
        & frame["OrderSize"].isin(ORDER_SIZES)
    ].copy()
    if frame.empty:
        raise RuntimeError(f"No round-lot LYNYN or LNNNN rows in {path} for {month}")
    frame["venue"] = venue
    frame["executed_qty"] = frame["CvrdOrderExctdQty"] + frame["CvrdOrderExctdAwayQty"]
    frame["cancelled_qty"] = frame["CvrdOrderCnclQty"]
    frame["residual_qty"] = frame["CvrdOrderQty"] - frame["executed_qty"] - frame["cancelled_qty"]
    return frame


def summarize(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    grouped = frame.groupby(["venue", "OrderType", "OrderSize"], sort=False)
    for (venue, order_type, order_size), group in grouped:
        covered = float(group["CvrdOrderQty"].sum())
        rows.append(
            {
                "venue": venue,
                "order_type": order_type,
                "order_size": int(order_size),
                "covered_shares": covered,
                "executed_share": group["executed_qty"].sum() / covered,
                "cancelled_share": group["cancelled_qty"].sum() / covered,
                "residual_share": group["residual_qty"].sum() / covered,
            }
        )
    table = pd.DataFrame(rows)
    table["venue"] = pd.Categorical(table["venue"], ["IEX", "NYSE"])
    table["order_type"] = pd.Categorical(table["order_type"], list(ORDER_TYPES))
    table["order_size"] = pd.Categorical(table["order_size"], list(ORDER_SIZES))
    table = table.sort_values(["venue", "order_type", "order_size"]).reset_index(drop=True)
    table["venue"] = table["venue"].astype(str)
    table["order_type"] = table["order_type"].astype(str)
    table["order_size"] = table["order_size"].astype(int)
    expected = {(venue, order_type, size) for venue in ("IEX", "NYSE") for order_type in ORDER_TYPES for size in ORDER_SIZES}
    found = set(zip(table["venue"], table["order_type"], table["order_size"]))
    missing = expected - found
    if missing:
        raise RuntimeError(f"Missing venue, order type, and size cells: {sorted(missing)}")
    return table


def main() -> None:
    frames = [
        load_month(path, venue, month)
        for venue, months in FILES.items()
        for month, path in months.items()
    ]
    table = summarize(pd.concat(frames, ignore_index=True))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
