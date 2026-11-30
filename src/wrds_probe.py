"""Probe WRDS for TAQ / CRSP / Intraday Indicators coverage.

Uses the local PostgreSQL password file. Does not print credentials.
Writes a short audit CSV under results/tables/ and a text summary under docs/.
Extracted CRSP rows (if any) go under data/wrds/ which should stay out of git.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import wrds

OUT = Path("results/tables")
DATA = Path("data/wrds")
OUT.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)


def credentials_from_pgpass() -> tuple[str, str]:
    """Read WRDS user/password from the Windows pgpass file. Never print them."""
    path = Path(os.environ.get("APPDATA", "")) / "postgresql" / "pgpass.conf"
    if not path.exists():
        raise FileNotFoundError(f"No pgpass at {path}")
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        host, port, dbname, user, password = line.split(":", 4)
        if "wrds-pgdata" in host and dbname == "wrds":
            return user, password
    raise RuntimeError("No WRDS row in pgpass")


def main() -> None:
    rows = []
    user, password = credentials_from_pgpass()
    rows.append({"check": "auth_user", "detail": "ok", "ok": True})
    db = wrds.Connection(wrds_username=user, wrds_password=password)
    try:
        libs = db.list_libraries()
        rows.append({"check": "n_libraries", "detail": str(len(libs)), "ok": True})

        interesting = sorted(
            lib
            for lib in libs
            if any(
                key in lib.lower()
                for key in (
                    "taq",
                    "crsp",
                    "midas",
                    "intraday",
                    "idi",
                    "rule605",
                    "rule_605",
                    "sec",
                    "wrdsapps",
                )
            )
        )
        Path(DATA / "interesting_libraries.txt").write_text("\n".join(interesting) + "\n", encoding="utf-8")
        rows.append({"check": "interesting_libraries", "detail": ",".join(interesting[:80]), "ok": True})

        # CRSP max dates
        for label, sql in (
            ("crsp.stkdlysecuritydata_max", "select max(dlycaldt) as max_date from crsp.stkdlysecuritydata"),
            ("crsp.dsf_max", "select max(date) as max_date from crsp.dsf"),
        ):
            try:
                frame = db.raw_sql(sql)
                rows.append({"check": label, "detail": str(frame.iloc[0, 0]), "ok": True})
            except Exception as exc:  # noqa: BLE001
                rows.append({"check": label, "detail": str(exc)[:200], "ok": False})

        # TAQ / millisecond schemas
        for lib in interesting:
            if "taq" in lib.lower() or lib.lower().startswith("taqm") or "intraday" in lib.lower() or lib == "idi":
                try:
                    tables = db.list_tables(library=lib)
                    rows.append(
                        {
                            "check": f"tables_{lib}",
                            "detail": f"n={len(tables)}; sample={tables[:12]}",
                            "ok": True,
                        }
                    )
                except Exception as exc:  # noqa: BLE001
                    rows.append({"check": f"tables_{lib}", "detail": str(exc)[:200], "ok": False})

        # Look for 2026 TAQ monthly schemas by name pattern in library list
        taqish = [lib for lib in libs if "taq" in lib.lower() or lib.lower().startswith("taqm")]
        rows.append({"check": "all_taqish_libs", "detail": ",".join(sorted(taqish)), "ok": bool(taqish)})

        # Sample-day tables often expose dates via distinct query; try common patterns
        probes = [
            ("taqsamp.ctm", "select min(date) as mind, max(date) as maxd from taqsamp.ctm"),
            ("taqmsamp.ctm_sample", "select min(date) as mind, max(date) as maxd from taqmsamp.ctm_sample"),
            ("taqmsamp.ctm", "select min(date) as mind, max(date) as maxd from taqmsamp.ctm"),
        ]
        for label, sql in probes:
            try:
                frame = db.raw_sql(sql)
                rows.append(
                    {
                        "check": label,
                        "detail": f"min={frame.iloc[0, 0]} max={frame.iloc[0, 1]}",
                        "ok": True,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                rows.append({"check": label, "detail": str(exc)[:200], "ok": False})

        # MIDAS
        for label, sql in (
            ("midas.security_max", "select max(date) as max_date from midas.security"),
            ("wrdssec_midas.security_max", "select max(date) as max_date from wrdssec_midas.security"),
        ):
            try:
                frame = db.raw_sql(sql)
                rows.append({"check": label, "detail": str(frame.iloc[0, 0]), "ok": True})
            except Exception as exc:  # noqa: BLE001
                rows.append({"check": label, "detail": str(exc)[:200], "ok": False})

        # TAQ-CRSP link
        try:
            frame = db.raw_sql(
                "select min(date) as mind, max(date) as maxd from wrdsapps_link_crsp_taq.tclink"
            )
            rows.append(
                {
                    "check": "taq_crsp_link",
                    "detail": f"min={frame.iloc[0, 0]} max={frame.iloc[0, 1]}",
                    "ok": True,
                }
            )
        except Exception as exc:  # noqa: BLE001
            rows.append({"check": "taq_crsp_link", "detail": str(exc)[:200], "ok": False})

        # Pull lagged CRSP characteristics if still ending 2025-12-31
        try:
            crsp = db.raw_sql(
                """
                select
                    h.permno,
                    h.ticker,
                    h.primaryexch,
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
            out = DATA / "crsp_lagged_20251231.parquet"
            crsp.to_parquet(out, index=False)
            rows.append(
                {
                    "check": "crsp_lagged_extract",
                    "detail": f"rows={len(crsp)} path={out.as_posix()}",
                    "ok": True,
                }
            )
        except Exception as exc:  # noqa: BLE001
            rows.append({"check": "crsp_lagged_extract", "detail": str(exc)[:300], "ok": False})

    finally:
        db.close()

    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / "wrds_probe.csv", index=False)
    print(frame.to_string(index=False))


if __name__ == "__main__":
    main()
