"""Download public IEX monthly Rule 605 files.

The detailed report for a month is the pipe-delimited text file inside the zip.
August 2026 is a single zip member. September 2026 nests the text file inside
a second zip. The file currently posted as October 2026 is a legacy March 2026
report and is not the revised October file. See docs/data_audit.md.
"""

from pathlib import Path
import requests

BASE = "https://storage.googleapis.com/iex/regulation/605/reports/IEXG_{month}.zip"
DEFAULT_MONTHS = ("202608", "202609")


def download_month(month: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = BASE.format(month=month)
    if destination.exists() and destination.stat().st_size > 0:
        return destination
    with requests.get(url, stream=True, timeout=120, headers={"User-Agent": "rule605-research"}) as response:
        response.raise_for_status()
        with destination.open("wb") as handle:
            for chunk in response.iter_content(1024 * 256):
                if chunk:
                    handle.write(chunk)
    return destination


def main() -> None:
    out = Path("data/raw/rule605/iex")
    for month in DEFAULT_MONTHS:
        path = download_month(month, out / f"IEXG_{month}.zip")
        print(f"{path.name} {path.stat().st_size}")


if __name__ == "__main__":
    main()
