"""Generate synthetic custodian and book-of-record position files with known breaks.

All data is fictional. It exists only to exercise the reconciliation pipeline.
"""
import csv
import random
from pathlib import Path

random.seed(42)
OUT = Path(__file__).parent
DATE = "2026-11-30"

FUNDS = ["FUND-EQ-01", "FUND-FI-02", "FUND-BAL-03"]
SECURITIES = [
    ("CUSIP-AAA111", "Equity A", 185.20),
    ("CUSIP-BBB222", "Government Bond 2030", 99.40),
    ("CUSIP-CCC333", "Corporate Bond 2028", 101.15),
    ("CUSIP-DDD444", "Equity D", 42.75),
    ("CUSIP-EEE555", "ETF E", 63.10),
    ("CUSIP-FFF666", "Equity F", 310.00),
]

custodian, book = [], []
for fund in FUNDS:
    for cusip, name, price in SECURITIES:
        qty = random.randint(1_000, 50_000)
        mv_custodian = round(qty * price, 2)
        custodian.append({"as_of_date": DATE, "fund_id": fund, "cusip": cusip,
                          "security_name": name, "quantity": qty,
                          "price": price, "market_value": mv_custodian})
        book_qty, book_price = qty, price
        # Planted breaks so the pipeline has something to find.
        if fund == "FUND-FI-02" and cusip == "CUSIP-BBB222":
            book_qty = qty + 250                      # quantity break
        if fund == "FUND-BAL-03" and cusip == "CUSIP-EEE555":
            book_price = round(price + 0.85, 2)       # price break
        if fund == "FUND-EQ-01" and cusip == "CUSIP-FFF666":
            continue                                  # missing in book
        book.append({"as_of_date": DATE, "fund_id": fund, "cusip": cusip,
                     "quantity": book_qty, "price": book_price,
                     "market_value": round(book_qty * book_price, 2)})

# Position present in the book only (not held at custodian)
book.append({"as_of_date": DATE, "fund_id": "FUND-EQ-01", "cusip": "CUSIP-GGG777",
             "quantity": 500, "price": 20.00, "market_value": 10000.00})


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


write(OUT / "custodian_positions.csv", custodian)
write(OUT / "book_positions.csv", book)
print(f"custodian rows: {len(custodian)}, book rows: {len(book)}")
