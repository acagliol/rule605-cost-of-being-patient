"""Confirm whether any 2026 TAQ/CRSP/MIDAS is on this WRDS account."""

from __future__ import annotations

import os
from pathlib import Path

import wrds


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
    try:
        libs = db.list_libraries()
        hits = sorted(
            lib
            for lib in libs
            if lib.lower().startswith("taqm")
            or "taqm_" in lib.lower()
            or "intraday" in lib.lower()
            or lib.lower() in {"idi", "taq", "taqm"}
        )
        print("taqm_or_idi_hits=", hits)
        y2026 = sorted(lib for lib in libs if "2026" in lib)
        print("libs_with_2026_count=", len(y2026))
        print("libs_with_2026_sample=", y2026[:40])

        checks = [
            "select count(*) as n from crsp.stkdlysecuritydata where dlycaldt >= date '2026-01-01'",
            "select count(*) as n from midas.security where date >= date '2026-01-01'",
        ]
        for sql in checks:
            try:
                n = db.raw_sql(sql).iloc[0, 0]
                print("OK", n, sql)
            except Exception as exc:  # noqa: BLE001
                print("FAIL", type(exc).__name__, str(exc)[:160])
    finally:
        db.close()


if __name__ == "__main__":
    main()
