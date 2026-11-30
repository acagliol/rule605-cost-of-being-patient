"""Two checks on the first-pass liquidity results.

1. September outcomes grouped by the August quoted-spread quintile.
2. Whether the Q5 NMLO realized-spread sign flip remains after low-priced symbols are removed.
"""

from pathlib import Path

import pandas as pd

PANEL = Path("data/processed/iex_rule605_202608_202609.parquet")
TABLES = Path("results/tables")


def _bps(frame: pd.DataFrame, column: str) -> float:
    use = frame.loc[frame[column].notna() & frame["executed_qty"].gt(0)]
    weight = use["executed_qty"].sum()
    if weight == 0:
        return float("nan")
    return float((use[column] * use["executed_qty"]).sum() / weight * 1e4)


def symbol_price(frame: pd.DataFrame) -> pd.DataFrame:
    marketable = frame.loc[
        frame["OrderType"].isin(["LYNNN", "LYNYN", "MXXNN"])
        & frame["ExctdOrderMidPtAvg"].notna()
        & frame["executed_qty"].gt(0)
    ]
    marketable = marketable.assign(weighted=marketable["ExctdOrderMidPtAvg"] * marketable["executed_qty"])
    prices = marketable.groupby(["RptDate", "Symbol"], as_index=False).agg(
        weighted=("weighted", "sum"),
        executed_qty=("executed_qty", "sum"),
    )
    prices["midpoint"] = prices["weighted"] / prices["executed_qty"]
    return prices[["RptDate", "Symbol", "midpoint"]]


def lagged_sort(panel: pd.DataFrame) -> pd.DataFrame:
    august = panel.loc[panel["RptDate"].eq(202608), ["Symbol", "liquidity_quintile"]].drop_duplicates()
    september = panel.loc[panel["RptDate"].eq(202609) & panel["LotSizeFlag"].eq("ROUND")].merge(
        august, on="Symbol", how="inner", suffixes=("", "_august")
    )
    rows = []
    for quintile, group in september.groupby("liquidity_quintile_august", observed=True):
        for order_type in ("LYNYN", "LNNNN"):
            subset = group.loc[group["OrderType"].eq(order_type)]
            covered = subset["CvrdOrderQty"].sum()
            rows.append(
                {
                    "august_quintile": int(quintile),
                    "order_type": order_type,
                    "symbols": subset["Symbol"].nunique(),
                    "executed_share": subset["executed_qty"].sum() / covered if covered else float("nan"),
                    "effective_spread_bps": _bps(subset, "AvgEffctvSprdPct"),
                    "realized_1min_bps": _bps(subset, "AvgRealSprdPct1min"),
                }
            )
    return pd.DataFrame(rows)


def price_filter(panel: pd.DataFrame) -> pd.DataFrame:
    prices = symbol_price(panel)
    nmlo = panel.loc[
        panel["LotSizeFlag"].eq("ROUND") & panel["OrderType"].eq("LNNNN") & panel["liquidity_quintile"].notna()
    ].merge(prices, on=["RptDate", "Symbol"], how="left")
    rows = []
    for minimum in (0, 1, 5):
        kept = nmlo.loc[nmlo["midpoint"].ge(minimum)]
        for quintile, group in kept.groupby("liquidity_quintile", observed=True):
            rows.append(
                {
                    "minimum_midpoint": minimum,
                    "liquidity_quintile": int(quintile),
                    "symbols": group.loc[group["executed_qty"].gt(0), "Symbol"].nunique(),
                    "executed_shares": group["executed_qty"].sum(),
                    "realized_1min_bps": _bps(group, "AvgRealSprdPct1min"),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(PANEL)
    lagged = lagged_sort(panel)
    filtered = price_filter(panel)
    lagged.to_csv(TABLES / "september_by_august_quintile.csv", index=False)
    filtered.to_csv(TABLES / "nmlo_realized_spread_price_filter.csv", index=False)
    print(lagged.to_string(index=False))
    print(filtered.to_string(index=False))


if __name__ == "__main__":
    main()
