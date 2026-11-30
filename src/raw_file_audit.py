"""Independent raw-file audit of Rule 605 residuals.

Does NOT import preprocess, empirical, matched_venue_gap, or v5_polish.
Re-downloads IEX Aug/Sep into an audit folder, streams the 55-field detailed
text, and cross-checks committed reconciliation totals plus symbol samples.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
AUDIT_DIR = ROOT / "data" / "raw" / "rule605" / "audit_independent"
OUT_DIR = ROOT / "results" / "tables"
COMMITTED_RECON = OUT_DIR / "field_reconciliation_nmlo.csv"

IEX_URL = "https://storage.googleapis.com/iex/regulation/605/reports/IEXG_{month}.zip"
NYSE_URL = "https://public.s3.com/rule605/nyse/XNYS{month}.zip"
MONTHS = ("202608", "202609")
SYMBOLS = ("AAPL", "MSFT", "SPY")

# Exhibit A field positions (0-based) in the 55-field detailed file.
F_SYMBOL = 3
F_LOT = 4
F_ORDERTYPE = 6
F_COVERED = 9
F_CANCEL = 10
F_EXCTD = 11
F_AWAY = 12


def _download(url: str, dest: Path, force: bool = False) -> dict:
    """Download if missing. Pass force=True for a fresh independent fetch."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    meta = {"url": url, "path": str(dest), "forced": force}
    if force or not dest.exists() or dest.stat().st_size == 0:
        with requests.get(url, stream=True, timeout=180, headers={"User-Agent": "rule605-raw-audit"}) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_content(1024 * 256):
                    if chunk:
                        f.write(chunk)
    h = hashlib.sha256()
    with dest.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    meta["bytes"] = dest.stat().st_size
    meta["sha256"] = h.hexdigest()
    return meta


def _detailed_text_bytes(zip_path: Path) -> tuple[bytes, list[str]]:
    """Return detailed .txt bytes and zip member names (for summary inventory)."""
    with zipfile.ZipFile(zip_path) as outer:
        members = outer.namelist()
        # Prefer a top-level .txt; else nested zip containing .txt (IEX Sep pattern).
        txt_names = [n for n in members if n.lower().endswith(".txt")]
        if txt_names:
            return outer.read(txt_names[0]), members
        nested = [n for n in members if n.lower().endswith(".zip")]
        if not nested:
            raise FileNotFoundError(f"No detailed text in {zip_path}")
        payload = outer.read(nested[0])
        with zipfile.ZipFile(io.BytesIO(payload)) as inner:
            inner_txt = next(n for n in inner.namelist() if n.lower().endswith(".txt"))
            return inner.read(inner_txt), members + [f"{nested[0]}::{inner_txt}"]


def _to_float(cell: str) -> float | None:
    cell = cell.strip()
    if cell == "":
        return None
    return float(cell)


def stream_lnnnn_round(zip_path: Path) -> dict:
    """Accumulate LNNNN / ROUND totals and blank-field diagnostics without pandas."""
    text, members = _detailed_text_bytes(zip_path)
    lines = text.splitlines()
    header = lines[0].decode("utf-8", errors="replace").split("|")
    assert len(header) == 55, f"expected 55 fields, got {len(header)} in {zip_path}"
    assert header[F_COVERED] == "CvrdOrderQty"
    assert header[F_CANCEL] == "CvrdOrderCnclQty"
    assert header[F_EXCTD] == "CvrdOrderExctdQty"
    assert header[F_AWAY] == "CvrdOrderExctdAwayQty"

    by_type = defaultdict(lambda: {
        "rows": 0,
        "C": 0.0,
        "K": 0.0,
        "X": 0.0,
        "A": 0.0,
        "blank_cancel_rows": 0,
        "blank_cancel_covered": 0.0,
        "nonzero_cancel_rows": 0,
    })
    symbols = {
        s: {"C": 0.0, "K": 0.0, "X": 0.0, "A": 0.0, "rows": 0, "blank_cancel_rows": 0, "example": None}
        for s in SYMBOLS
    }
    blank_sym_lnnnn = {"rows": 0, "C": 0.0, "K": 0.0, "X": 0.0, "A": 0.0, "note": ""}
    n_data = 0
    neg_residual_rows = 0

    for raw in lines[1:]:
        if not raw.strip():
            continue
        parts = raw.decode("utf-8", errors="replace").split("|")
        if len(parts) < 13:
            continue
        n_data += 1
        lot = parts[F_LOT].strip()
        otype = parts[F_ORDERTYPE].strip()
        if lot != "ROUND":
            continue
        C = _to_float(parts[F_COVERED]) or 0.0
        K_raw = parts[F_CANCEL]
        X_raw = parts[F_EXCTD]
        A_raw = parts[F_AWAY]
        K = _to_float(K_raw)
        X = _to_float(X_raw) or 0.0
        A = _to_float(A_raw) or 0.0
        blank_k = K is None
        K_use = 0.0 if blank_k else K
        U = C - X - A - K_use
        if U < -1e-6:
            neg_residual_rows += 1

        sym = parts[F_SYMBOL].strip()
        # Match pandas read_csv default NA-sentinel handling used in preprocess:
        # the ticker string "NA" becomes NaN, then strip/fillna("") drops the row.
        if (not sym) or (sym.upper() == "NA"):
            if otype == "LNNNN":
                blank_sym_lnnnn["rows"] += 1
                blank_sym_lnnnn["C"] += C
                blank_sym_lnnnn["K"] += K_use
                blank_sym_lnnnn["X"] += X
                blank_sym_lnnnn["A"] += A
                blank_sym_lnnnn["note"] = "includes literal ticker NA dropped by pandas NA sentinel"
            continue

        cell = by_type[otype]
        cell["rows"] += 1
        cell["C"] += C
        cell["K"] += K_use
        cell["X"] += X
        cell["A"] += A
        if blank_k:
            cell["blank_cancel_rows"] += 1
            cell["blank_cancel_covered"] += C
        elif K_use > 0:
            cell["nonzero_cancel_rows"] += 1

        if sym in symbols and otype == "LNNNN":
            symbols[sym]["rows"] += 1
            symbols[sym]["C"] += C
            symbols[sym]["K"] += K_use
            symbols[sym]["X"] += X
            symbols[sym]["A"] += A
            if blank_k:
                symbols[sym]["blank_cancel_rows"] += 1
            if symbols[sym]["example"] is None:
                symbols[sym]["example"] = {
                    "LotSizeFlag": lot,
                    "OrderType": otype,
                    "CvrdOrderQty": parts[F_COVERED],
                    "CvrdOrderCnclQty": K_raw,
                    "CvrdOrderExctdQty": X_raw,
                    "CvrdOrderExctdAwayQty": A_raw,
                    "OrderSize": parts[5].strip(),
                }

    # Serialize order-type table
    type_rows = []
    for otype, cell in sorted(by_type.items()):
        C = cell["C"]
        U = C - cell["X"] - cell["A"] - cell["K"]
        type_rows.append({
            "OrderType": otype,
            "rows": cell["rows"],
            "C": C,
            "X": cell["X"],
            "A": cell["A"],
            "K": cell["K"],
            "U": U,
            "u": (U / C) if C else None,
            "blank_cancel_rows": cell["blank_cancel_rows"],
            "blank_cancel_share_of_rows": cell["blank_cancel_rows"] / cell["rows"] if cell["rows"] else None,
            "blank_cancel_covered": cell["blank_cancel_covered"],
            "blank_cancel_covered_share": cell["blank_cancel_covered"] / C if C else None,
            "nonzero_cancel_rows": cell["nonzero_cancel_rows"],
        })

    sym_rows = []
    for sym, cell in symbols.items():
        C = cell["C"]
        U = C - cell["X"] - cell["A"] - cell["K"]
        sym_rows.append({
            "Symbol": sym,
            "rows": cell["rows"],
            "C": C,
            "X": cell["X"],
            "A": cell["A"],
            "K": cell["K"],
            "U": U,
            "u": (U / C) if C else None,
            "blank_cancel_rows": cell["blank_cancel_rows"],
            "example_row": cell["example"],
        })

    return {
        "zip_members": members,
        "n_data_rows": n_data,
        "neg_residual_rows_round": neg_residual_rows,
        "blank_symbol_lnnnn_round": blank_sym_lnnnn,
        "by_ordertype_round": type_rows,
        "symbols_lnnnn_round": sym_rows,
        "lnnnn": next((r for r in type_rows if r["OrderType"] == "LNNNN"), None),
    }


def summary_csv_inventory(zip_path: Path) -> dict:
    """IEX zips ship a legacy-style summary CSV; document what it can/cannot match."""
    with zipfile.ZipFile(zip_path) as z:
        csv_names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        pdf_names = [n for n in z.namelist() if n.lower().endswith(".pdf")]
        if not csv_names:
            return {"has_summary_csv": False, "pdf": pdf_names}
        raw = z.read(csv_names[0]).decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(raw))
        cols = reader.fieldnames or []
        n = sum(1 for _ in reader)
        disposition_cols = [c for c in cols if any(k in c.lower() for k in ("cncl", "cancel", "cvrd", "exctd", "qty"))]
        return {
            "has_summary_csv": True,
            "summary_name": csv_names[0],
            "n_rows": n,
            "columns": cols,
            "disposition_like_columns": disposition_cols,
            "pdf": pdf_names,
            "note": (
                "IEX summary CSV uses order-type labels M/ML/... and average spreads; "
                "it does not publish CvrdOrderQty / CvrdOrderCnclQty cell totals comparable "
                "to the detailed LNNNN reconciliation."
            ),
        }


def compare_committed(indep: dict) -> list[dict]:
    if not COMMITTED_RECON.exists():
        return [{"status": "missing_committed_recon"}]
    rows = list(csv.DictReader(COMMITTED_RECON.open(encoding="utf-8")))
    out = []
    for month, block in indep.items():
        lnnnn = block["lnnnn"]
        if not lnnnn:
            out.append({"month": month, "status": "no_lnnnn"})
            continue
        for committed in rows:
            if committed.get("venue") != "IEX" or str(committed.get("month")) != month:
                continue
            diffs = {}
            for key, indep_key in (
                ("C", "C"),
                ("X_receiving", "X"),
                ("X_away", "A"),
                ("K", "K"),
                ("U", "U"),
            ):
                a = float(committed[key])
                b = float(lnnnn[indep_key])
                diffs[key] = {"committed": a, "independent": b, "abs_diff": abs(a - b)}
            out.append({
                "month": month,
                "status": "ok" if all(d["abs_diff"] < 1.0 for d in diffs.values()) else "MISMATCH",
                "diffs": diffs,
            })
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "purpose": "Independent raw extraction of IEX/NYSE Rule 605 detailed files",
        "imports_forbidden": ["src.preprocess", "src.empirical", "src.matched_venue_gap", "src.v5_polish"],
        "faq30_note": (
            "Staff FAQ 30 (1 Apr 2026): orders left unexecuted and uncancelled at the end of "
            "regular trading hours on the day of coverage are reported as received; remaining "
            "quantity is NOT treated as cancelled. Each day begins with a clean slate. "
            "Therefore a venue that codes DAY expiration as a cancel will show low U; a venue "
            "that leaves end-of-regular-hours DAY remnants uncancelled will show high U. "
            "That coding difference is allowed by the FAQ and would survive stock matching."
        ),
        "downloads": {},
        "iex": {},
        "nyse": {},
        "iex_summary": {},
        "committed_compare": [],
    }

    for month in MONTHS:
        iex_path = AUDIT_DIR / f"IEXG_{month}.zip"
        nyse_path = AUDIT_DIR / f"XNYS{month}.zip"
        # Fresh fetch when audit copies are absent; otherwise reuse the audit-folder copies.
        report["downloads"][f"IEX_{month}"] = _download(IEX_URL.format(month=month), iex_path, force=False)
        report["downloads"][f"NYSE_{month}"] = _download(NYSE_URL.format(month=month), nyse_path, force=False)

        report["iex"][month] = stream_lnnnn_round(iex_path)
        report["nyse"][month] = stream_lnnnn_round(nyse_path)
        report["iex_summary"][month] = summary_csv_inventory(iex_path)

    report["committed_compare"] = compare_committed(report["iex"])

    # Compact CSV for LNNNN IEX vs NYSE by month
    compact_path = OUT_DIR / "raw_audit_lnnnn_totals.csv"
    with compact_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "venue", "month", "C", "X", "A", "K", "U", "u",
                "blank_cancel_rows", "blank_cancel_covered_share", "rows",
            ],
        )
        w.writeheader()
        for venue, block in (("IEX", report["iex"]), ("NYSE", report["nyse"])):
            for month, payload in block.items():
                row = payload["lnnnn"]
                w.writerow({
                    "venue": venue,
                    "month": month,
                    "C": row["C"],
                    "X": row["X"],
                    "A": row["A"],
                    "K": row["K"],
                    "U": row["U"],
                    "u": row["u"],
                    "blank_cancel_rows": row["blank_cancel_rows"],
                    "blank_cancel_covered_share": row["blank_cancel_covered_share"],
                    "rows": row["rows"],
                })

    # Symbol samples
    sym_path = OUT_DIR / "raw_audit_symbol_samples.csv"
    with sym_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["venue", "month", "Symbol", "rows", "C", "X", "A", "K", "U", "u", "blank_cancel_rows"],
        )
        w.writeheader()
        for venue, block in (("IEX", report["iex"]), ("NYSE", report["nyse"])):
            for month, payload in block.items():
                for s in payload["symbols_lnnnn_round"]:
                    row = {k: s[k] for k in w.fieldnames if k not in {"venue", "month"}}
                    w.writerow({"venue": venue, "month": month, **row})

    # IEX order-type residual pattern (pooled months)
    otype_path = OUT_DIR / "raw_audit_iex_ordertype_residuals.csv"
    pooled = defaultdict(lambda: {"C": 0.0, "X": 0.0, "A": 0.0, "K": 0.0, "rows": 0, "blank_cancel_rows": 0})
    for month, payload in report["iex"].items():
        for r in payload["by_ordertype_round"]:
            p = pooled[r["OrderType"]]
            for k in ("C", "X", "A", "K"):
                p[k] += r[k]
            p["rows"] += r["rows"]
            p["blank_cancel_rows"] += r["blank_cancel_rows"]
    with otype_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["OrderType", "rows", "C", "X", "A", "K", "U", "u", "blank_cancel_rows", "blank_cancel_row_share"],
        )
        w.writeheader()
        for otype, p in sorted(pooled.items()):
            U = p["C"] - p["X"] - p["A"] - p["K"]
            w.writerow({
                "OrderType": otype,
                "rows": p["rows"],
                "C": p["C"],
                "X": p["X"],
                "A": p["A"],
                "K": p["K"],
                "U": U,
                "u": U / p["C"] if p["C"] else None,
                "blank_cancel_rows": p["blank_cancel_rows"],
                "blank_cancel_row_share": p["blank_cancel_rows"] / p["rows"] if p["rows"] else None,
            })

    json_path = OUT_DIR / "raw_audit_report.json"
    # JSON-serializable copy (drop huge nested if needed — already compact)
    json_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    print("INDEPENDENT RAW AUDIT")
    print(f"wrote {compact_path}")
    print(f"wrote {sym_path}")
    print(f"wrote {otype_path}")
    print(f"wrote {json_path}")
    print("\nCOMMITTED COMPARE")
    for row in report["committed_compare"]:
        print(row)
    print("\nIEX LNNNN by month")
    for month, payload in report["iex"].items():
        r = payload["lnnnn"]
        print(month, f"u={r['u']:.6f}", f"C={r['C']:.0f}", f"blank_cancel_cov={r['blank_cancel_covered_share']:.4f}")
    print("\nNYSE LNNNN by month")
    for month, payload in report["nyse"].items():
        r = payload["lnnnn"]
        print(month, f"u={r['u']:.6f}", f"C={r['C']:.0f}", f"blank_cancel_cov={r['blank_cancel_covered_share']:.4f}")


if __name__ == "__main__":
    main()
