"""Pull every WRDS extract this account can usefully give the essay.

No 2026 TAQ / Intraday Indicators on this subscription. Pulls:
- CRSP daily characteristics and names as of 2025-12-31
- CRSP daily max-date check
- MIDAS security-level summary for the last available month (2025-12)
- Sample-TAQ date inventory (documentation only; not used in estimates)

Credentials from Windows pgpass. Nothing printed that is a password.
Outputs under data/wrds/ (gitignored).
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import wrds

DATA = Path("data/wrds")
TABLES = Path("results/tables")
DATA.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)


def credentials_from_pgpass() -> tuple[str, str]:
    path = Path(os.environ.get("APPDATA", "")) / "postgresql" / "pgpass.conf"
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        host, port, dbname, user, password = line.split(":", 4)
        if "wrds-pgdata" in host and dbname == "wrds":
            return user, password
    raise RuntimeError("No WRDS row in pgpass")


def main() -> None:
    user, password = credentials_from_pgpass()
    db = wrds.Connection(wrds_username=user, wrds_password=password)
    log_rows: list[dict] = []
    try:
        # Coverage checks
        for label, sql in (
            ("crsp_daily_max", "select max(dlycaldt) as max_date from crsp.stkdlysecuritydata"),
            ("crsp_dsf_max", "select max(date) as max_date from crsp.dsf"),
            ("midas_max", "select max(date) as max_date from midas.security"),
            ("crsp_2026_rows", "select count(*) as n from crsp.stkdlysecuritydata where dlycaldt >= date '2026-01-01'"),
            ("midas_2026_rows", "select count(*) as n from midas.security where date >= date '2026-01-01'"),
        ):
            frame = db.raw_sql(sql)
            log_rows.append({"extract": label, "detail": str(frame.iloc[0, 0]), "rows": 1})

        crsp = db.raw_sql(
            """
            select
                h.permno,
                h.ticker,
                h.primaryexch,
                h.sharetype,
                h.securitytype,
                h.securitysubtype,
                h.issuertype,
                h.secinfostartdt,
                h.secinfoenddt,
                d.dlycaldt,
                d.dlyprc,
                d.dlycap,
                d.dlyvol,
                d.dlyret,
                d.dlybid,
                d.dlyask
            from crsp.stkdlysecuritydata d
            join crsp.stksecurityinfohist h
              on d.permno = h.permno
             and d.dlycaldt >= h.secinfostartdt
             and (h.secinfoenddt is null or d.dlycaldt <= h.secinfoenddt)
            where d.dlycaldt = date '2025-12-31'
            """
        )
        crsp["ticker"] = crsp["ticker"].astype(str).str.strip().str.upper()
        crsp["closing_spread_pct"] = (crsp["dlyask"] - crsp["dlybid"]) / (
            (crsp["dlyask"] + crsp["dlybid"]) / 2.0
        )
        crsp.loc[crsp["dlybid"].isna() | crsp["dlyask"].isna() | (crsp["dlybid"] <= 0) | (crsp["dlyask"] <= 0), "closing_spread_pct"] = pd.NA
        path = DATA / "crsp_lagged_20251231.parquet"
        crsp.to_parquet(path, index=False)
        log_rows.append({"extract": "crsp_lagged_20251231", "detail": path.as_posix(), "rows": len(crsp)})

        # One ticker per row for the merge: keep common stock-like rows, then
        # if duplicates remain take the largest market cap.
        common = crsp.loc[crsp["ticker"].ne("") & crsp["ticker"].ne("NAN")].copy()
        if "sharetype" in common.columns:
            # CRSP sharetype NS is ordinary common shares in the new schema when present.
            pass
        common = common.sort_values(["ticker", "dlycap"], ascending=[True, False])
        common = common.drop_duplicates("ticker", keep="first")
        merge_path = DATA / "crsp_lagged_ticker_unique.parquet"
        common.to_parquet(merge_path, index=False)
        log_rows.append({"extract": "crsp_ticker_unique", "detail": merge_path.as_posix(), "rows": len(common)})

        midas = db.raw_sql(
            """
            select
                date,
                ticker,
                security,
                mcaprank,
                turnrank,
                volatilityrank,
                pricerank,
                cancel_to_trade,
                trade_to_order_volume,
                hidden_rate,
                hidden_volume,
                oddlot_rate,
                oddlot_volume,
                litvol,
                littrades
            from midas.security
            where date >= date '2025-12-01'
              and date <= date '2025-12-31'
            """
        )
        midas_path = DATA / "midas_202512.parquet"
        midas.to_parquet(midas_path, index=False)
        # Month-end cross-section for optional merge documentation only.
        last = midas.loc[midas["date"].eq(midas["date"].max())].copy()
        last["ticker"] = last["ticker"].astype(str).str.strip().str.upper()
        last = last.drop_duplicates("ticker", keep="first")
        last_path = DATA / "midas_20251231_ticker.parquet"
        last.to_parquet(last_path, index=False)
        log_rows.append({"extract": "midas_202512", "detail": midas_path.as_posix(), "rows": len(midas)})
        log_rows.append({"extract": "midas_20251231_ticker", "detail": last_path.as_posix(), "rows": len(last)})

        # Sample TAQ table inventory only
        for lib in ("taqsamp", "taqmsamp"):
            try:
                tables = db.list_tables(library=lib)
                (DATA / f"{lib}_tables.txt").write_text("\n".join(tables) + "\n", encoding="utf-8")
                log_rows.append({"extract": f"{lib}_tables", "detail": f"n={len(tables)}", "rows": len(tables)})
            except Exception as exc:  # noqa: BLE001
                log_rows.append({"extract": f"{lib}_tables", "detail": str(exc)[:200], "rows": 0})

    finally:
        db.close()

    log = pd.DataFrame(log_rows)
    log.to_csv(TABLES / "wrds_pull_log.csv", index=False)
    print(log.to_string(index=False))


if __name__ == "__main__":
    main()
