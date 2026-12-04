"""Reconcile custodian positions against book-of-record positions.

Loads both files into SQLite, runs the comparison in sql/reconciliation.sql,
and writes a break report plus a summary for BI tools (Power BI or Tableau).

Usage: python3 src/reconcile.py
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "output"
SQL = ROOT / "sql" / "reconciliation.sql"

QTY_TOLERANCE = 0.0
MV_TOLERANCE = 1.00  # dollars


def load(conn, table, path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0].keys())
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(f"CREATE TABLE {table} ({', '.join(c + ' TEXT' for c in cols)})")
    conn.executemany(
        f"INSERT INTO {table} VALUES ({', '.join('?' for _ in cols)})",
        [tuple(r[c] for c in cols) for r in rows],
    )
    return len(rows)


def run(db_path=":memory:"):
    OUT.mkdir(exist_ok=True)
    conn = sqlite3.connect(db_path)
    counts = {
        "custodian": load(conn, "custodian_positions", DATA / "custodian_positions.csv"),
        "book": load(conn, "book_positions", DATA / "book_positions.csv"),
    }
    conn.executescript(SQL.read_text())

    # Break classification is done in SQL. Tolerances are passed in as parameters.
    cur = conn.execute("SELECT * FROM recon_results ORDER BY fund_id, cusip")
    cols = [d[0] for d in cur.description]
    results = [dict(zip(cols, r)) for r in cur.fetchall()]

    with open(OUT / "reconciliation_detail.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(results)

    summary = conn.execute("SELECT * FROM recon_summary ORDER BY fund_id").fetchall()
    scols = [d[0] for d in conn.execute("SELECT * FROM recon_summary LIMIT 1").description]
    with open(OUT / "reconciliation_summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(scols)
        w.writerows(summary)

    breaks = [r for r in results if r["break_type"] != "MATCHED"]
    print(f"Loaded custodian={counts['custodian']} book={counts['book']}")
    print(f"Positions compared: {len(results)}  Breaks: {len(breaks)}")
    for b in breaks:
        print(f"  {b['fund_id']} {b['cusip']}: {b['break_type']} ({b['comment']})")
    return results, breaks


if __name__ == "__main__":
    run()
