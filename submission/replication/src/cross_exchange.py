"""Compare IEX with the restated NYSE detailed Rule 605 files.

NYSE's page, checked on 27 November 2026, says the August 2026 NYSE Group
reports were restated after NBBO quotes wider than $1 plus 5 percent of the
midpoint had been excluded. This script uses the files posted at that check.
"""

from io import BytesIO
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import pandas as pd
import requests

COLUMNS = [
    "RptDate",
    "Symbol",
    "LotSizeFlag",
    "OrderType",
    "CvrdOrderQty",
    "CvrdOrderCnclQty",
    "CvrdOrderExctdQty",
    "CvrdOrderExctdAwayQty",
    "AvgEffctvSprdPct",
    "AvgRealSprdPct1min",
]
NYSE_FILES = {
    "202608": "https://public.s3.com/rule605/nyse/XNYS202608.zip",
    "202609": "https://public.s3.com/rule605/nyse/XNYS202609.zip",
}
OUT = Path("results/tables/iex_nyse_round_lot_comparison.csv")


def _download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        return
    with requests.get(url, stream=True, timeout=180, headers={"User-Agent": "rule605-research"}) as response:
        response.raise_for_status()
        with destination.open("wb") as handle:
            for chunk in response.iter_content(1024 * 256):
                if chunk:
                    handle.write(chunk)


def _detailed_bytes(path: Path) -> bytes:
    with zipfile.ZipFile(path) as outer:
        name = next(item for item in outer.namelist() if item.lower().endswith((".txt", ".zip")))
        payload = outer.read(name)
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(BytesIO(payload)) as inner:
                text_name = next(item for item in inner.namelist() if item.lower().endswith(".txt"))
                payload = inner.read(text_name)
    return payload


def load_exchange(path: Path, venue: str) -> pd.DataFrame:
    frame = pd.read_csv(BytesIO(_detailed_bytes(path)), sep="|", usecols=COLUMNS)
    for column in COLUMNS[4:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.loc[frame["LotSizeFlag"].eq("ROUND") & frame["OrderType"].isin(["LYNYN", "LNNNN"])].copy()
    frame["venue"] = venue
    frame["executed_qty"] = frame["CvrdOrderExctdQty"].fillna(0) + frame["CvrdOrderExctdAwayQty"].fillna(0)
    frame["residual_qty"] = frame["CvrdOrderQty"] - frame["executed_qty"] - frame["CvrdOrderCnclQty"].fillna(0)
    return frame


def summarize(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (venue, order_type), group in frame.groupby(["venue", "OrderType"]):
        covered = group["CvrdOrderQty"].sum()
        executed = group["executed_qty"].sum()
        fills = group.loc[group["AvgEffctvSprdPct"].notna() & group["executed_qty"].gt(0)]
        weight = fills["executed_qty"].sum()
        effective = float((fills["AvgEffctvSprdPct"] * fills["executed_qty"]).sum() / weight * 1e4) if weight else float("nan")
        realized = group.loc[group["AvgRealSprdPct1min"].notna() & group["executed_qty"].gt(0)]
        realized_weight = realized["executed_qty"].sum()
        realized_bps = (
            float((realized["AvgRealSprdPct1min"] * realized["executed_qty"]).sum() / realized_weight * 1e4)
            if realized_weight
            else float("nan")
        )
        rows.append(
            {
                "venue": venue,
                "order_type": order_type,
                "covered_shares": covered,
                "executed_share": executed / covered,
                "cancelled_share": group["CvrdOrderCnclQty"].fillna(0).sum() / covered,
                "residual_share": group["residual_qty"].sum() / covered,
                "effective_spread_bps": effective,
                "realized_1min_bps": realized_bps,
                "months": ",".join(str(int(value)) for value in sorted(group["RptDate"].dropna().unique())),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    frames = [load_exchange(Path("data/processed").parent / "raw/rule605/iex" / f"IEXG_{month}.zip", "IEX") for month in ("202608", "202609")]
    # The line above rebuilds IEX from the zips already on disk. NYSE is downloaded next.
    nyse_dir = Path("data/raw/rule605/nyse")
    for month, url in NYSE_FILES.items():
        destination = nyse_dir / f"XNYS{month}.zip"
        _download(url, destination)
        frames.append(load_exchange(destination, "NYSE"))
    table = summarize(pd.concat(frames, ignore_index=True))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    plot_disposition(table, Path("results/figures/iex_nyse_disposition.png"))
    print(table.to_string(index=False))


def plot_disposition(table: pd.DataFrame, path: Path) -> None:
    labels = {"LYNYN": "Marketable IOC", "LNNNN": "Executable NMLO"}
    metrics = [
        ("executed_share", "Executed"),
        ("cancelled_share", "Cancelled"),
        ("residual_share", "Still open"),
    ]
    venues = ["IEX", "NYSE"]
    order_types = ["LYNYN", "LNNNN"]
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 4.2), sharey=True)
    colors = ["#1f4e79", "#9dc3e6", "#d0d0d0"]
    for ax, order_type in zip(axes, order_types):
        subset = table.loc[table["order_type"].eq(order_type)].set_index("venue")
        bottom = [0.0, 0.0]
        for (column, name), color in zip(metrics, colors):
            heights = [float(subset.loc[venue, column]) for venue in venues]
            ax.bar(venues, heights, bottom=bottom, color=color, label=name)
            bottom = [bottom[i] + heights[i] for i in range(2)]
        ax.set_title(labels[order_type])
        ax.set_ylim(0, 1)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    axes[0].set_ylabel("Share of covered shares")
    axes[1].legend(frameon=False, loc="upper right")
    fig.suptitle("Round lots, August–September 2026")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
