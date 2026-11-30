"""Share-weighted realized spreads by horizon, and the print benchmark.

Round lots, August and September 2026. IEX from the processed panel.
NYSE from the posted detailed zips. Prints a small table and stops.
"""

from io import BytesIO
from pathlib import Path
import zipfile

import pandas as pd

from src.preprocess import load_month

HORIZONS = [
    ("50 ms", "AvgRealSprdPct50millisec"),
    ("1 s", "AvgRealSprdPct1sec"),
    ("15 s", "AvgRealSprdPct15sec"),
    ("1 min", "AvgRealSprdPct1min"),
    ("5 min", "AvgRealSprdPct5min"),
]


def weighted(frame: pd.DataFrame, column: str, weight: str) -> float:
    use = frame.loc[frame[column].notna() & frame[weight].gt(0)]
    return float((use[column] * use[weight]).sum() / use[weight].sum())


def iex_round() -> pd.DataFrame:
    frame = pd.concat([load_month(month) for month in ("202608", "202609")], ignore_index=True)
    return frame.loc[frame["LotSizeFlag"].eq("ROUND")].copy()


def nyse_round() -> pd.DataFrame:
    frames = []
    for month in ("202608", "202609"):
        path = Path("data/raw/rule605/nyse") / f"XNYS{month}.zip"
        with zipfile.ZipFile(path) as outer:
            name = next(item for item in outer.namelist() if item.lower().endswith(".txt"))
            raw = pd.read_csv(BytesIO(outer.read(name)), sep="|")
        raw["executed_qty"] = raw["CvrdOrderExctdQty"].fillna(0) + raw["CvrdOrderExctdAwayQty"].fillna(0)
        raw["covered"] = raw["CvrdOrderQty"]
        frames.append(raw.loc[raw["LotSizeFlag"].eq("ROUND"), ["OrderType", "executed_qty", "covered", "AvgEffctvSprdPct", * [h[1] for h in HORIZONS], "RegExctdOrderQty"]])
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    iex = iex_round()
    rows = []
    for venue, frame in (("IEX", iex), ("NYSE", nyse_round())):
        nmlo = frame.loc[frame["OrderType"].eq("LNNNN")]
        ioc = frame.loc[frame["OrderType"].eq("LYNYN") & frame["AvgEffctvSprdPct"].notna() & frame["executed_qty"].gt(0)]
        cm = weighted(ioc, "AvgEffctvSprdPct", "executed_qty") * 1e4
        covered = float(nmlo["CvrdOrderQty"].sum()) if "CvrdOrderQty" in nmlo.columns else float(nmlo["covered"].sum())
        executed = float(nmlo["executed_qty"].sum())
        prints = float(nmlo["RegExctdOrderQty"].fillna(0).sum())
        rows.append({"venue": venue, "stat": "own_fill", "value": executed / covered})
        rows.append({"venue": venue, "stat": "print_benchmark", "value": prints / covered})
        rows.append({"venue": venue, "stat": "Cm_bps", "value": cm})
        for label, column in HORIZONS:
            filled = nmlo.loc[nmlo[column].notna() & nmlo["executed_qty"].gt(0)]
            cf = weighted(filled, column, "executed_qty") * 1e4
            pstar = (20 - cm) / (20 - cf) if 20 > cm > cf else None
            rows.append({"venue": venue, "stat": f"Cf_{label}", "value": cf})
            rows.append({"venue": venue, "stat": f"pstar20_{label}", "value": pstar})
    out = pd.DataFrame(rows)
    out.to_csv("results/tables/horizon_and_benchmark.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
