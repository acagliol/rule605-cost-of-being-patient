"""ARCA detailed Rule 605: disposition and break-even vs IEX/NYSE."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import pandas as pd

from src.execution_model import breakeven_execution_probability, executability_threshold

RAW = Path("data/raw/rule605/nyse_group")
TABLES = Path("results/tables")
CN = 20.0


def load(month: str) -> pd.DataFrame:
    path = RAW / f"ARCX{month}.zip"
    with zipfile.ZipFile(path) as outer:
        name = next(item for item in outer.namelist() if item.lower().endswith(".txt"))
        frame = pd.read_csv(BytesIO(outer.read(name)), sep="|")
    frame["executed_qty"] = frame["CvrdOrderExctdQty"].fillna(0) + frame["CvrdOrderExctdAwayQty"].fillna(0)
    frame["cancelled_qty"] = frame["CvrdOrderCnclQty"].fillna(0)
    frame["residual_qty"] = frame["CvrdOrderQty"] - frame["executed_qty"] - frame["cancelled_qty"]
    return frame


def weighted(frame: pd.DataFrame, column: str) -> float:
    use = frame.loc[frame[column].notna() & frame["executed_qty"].gt(0)]
    return float((use[column] * use["executed_qty"]).sum() / use["executed_qty"].sum() * 1e4)


def main() -> None:
    frame = pd.concat([load("202608"), load("202609")], ignore_index=True)
    round_lots = frame.loc[frame["LotSizeFlag"].eq("ROUND")]
    rows = []
    for otype, label in (
        ("LYNYN", "marketable_ioc"),
        ("LNNNN", "executable_nmlo"),
        ("MXXNN", "market"),
    ):
        g = round_lots.loc[round_lots["OrderType"].eq(otype)]
        covered = g["CvrdOrderQty"].sum()
        executed = g["executed_qty"].sum()
        cancelled = g["cancelled_qty"].sum()
        residual = g["residual_qty"].clip(lower=0).sum()
        row = {
            "order_type": label,
            "code": otype,
            "orders": g["CvrdOrderCnt"].sum() if "CvrdOrderCnt" in g else len(g),
            "exec_share": executed / covered if covered else float("nan"),
            "cancel_share": cancelled / covered if covered else float("nan"),
            "residual_share": residual / covered if covered else float("nan"),
        }
        if otype == "LYNYN":
            row["cm_bps"] = weighted(g, "AvgEffctvSprdPct")
            row["realized_1min_bps"] = weighted(g, "AvgRealSprdPct1min")
        if otype == "LNNNN":
            row["cf_bps"] = weighted(g, "AvgRealSprdPct1min")
            prints = g["RegExctdOrderQty"].fillna(0).sum()
            row["print_benchmark"] = prints / covered if covered else float("nan")
        rows.append(row)

    ioc = round_lots.loc[round_lots["OrderType"].eq("LYNYN")]
    nmlo = round_lots.loc[round_lots["OrderType"].eq("LNNNN")]
    cm = weighted(ioc, "AvgEffctvSprdPct")
    cf = weighted(nmlo, "AvgRealSprdPct1min")
    f = nmlo["executed_qty"].sum() / nmlo["CvrdOrderQty"].sum()
    out = {
        "venue": "ARCA",
        "cm_bps": cm,
        "cf_bps": cf,
        "f_recorded": f,
        "residual_share": nmlo["residual_qty"].clip(lower=0).sum() / nmlo["CvrdOrderQty"].sum(),
        "print_benchmark": nmlo["RegExctdOrderQty"].fillna(0).sum() / nmlo["CvrdOrderQty"].sum(),
    }
    if cf < cm < CN:
        p = breakeven_execution_probability(cm, cf, CN)
        out["pstar_cn20"] = p
        out["qstar_recorded"] = executability_threshold(p, f)
        out["reject_recorded"] = executability_threshold(p, f) > 1
        thr = (cm - f * cf) / (1 - f)
        out["cn_reject_threshold_bps"] = thr
    else:
        out["pstar_cn20"] = float("nan")
        out["reject_recorded"] = True
        out["cn_reject_threshold_bps"] = float("nan")

    disp = pd.DataFrame(rows)
    summary = pd.DataFrame([out])
    disp.to_csv(TABLES / "arca_disposition.csv", index=False)
    summary.to_csv(TABLES / "arca_breakeven.csv", index=False)
    print(disp.to_string(index=False))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
