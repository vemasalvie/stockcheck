"""Generate data/seed.json: 5 synthetic products, 14 complete days of transactions.

Run:  .\.venv\Scripts\python.exe data\generate_seed.py
Stock reconciles: starting_stock + restocks - sales = current_stock, never negative.
"""
import json
from datetime import date, timedelta
from pathlib import Path

PERIOD_START = date(2026, 12, 1)
DAYS = 14
# Day-to-day variation; sums to 0 so each product's total = avg x 14 exactly.
VARIATION = [2, -1, 0, 1, -2, 3, -1, -2, 1, 0, -1, 2, -1, -1]

# name, unit_cost (fen), avg daily sales, lead_time, buffer_days, current_stock, restocks {day: qty}
PRODUCTS = [
    ("White T-shirt", 3900, 10, 5, 2, 150, {6: 100}),   # normal
    ("Black T-shirt", 3900, 12, 5, 2, 80, {}),          # reorder warning
    ("Hoodie", 12900, 6, 8, 3, 30, {}),                 # predicted shortage
    ("Tote bag", 2500, 4, 4, 2, 60, {8: 30}),           # normal
    ("Baseball cap", 4900, 2, 6, 2, 45, {}),            # normal, low demand
]


def build():
    assert sum(VARIATION) == 0 and len(VARIATION) == DAYS
    products, transactions = [], []
    for pid, (name, cost, avg, lead, buffer, current, restocks) in enumerate(PRODUCTS, start=1):
        sales = [avg + v for v in VARIATION]
        starting = current + sum(sales) - sum(restocks.values())
        stock = starting
        for day in range(DAYS):
            d = (PERIOD_START + timedelta(days=day)).isoformat()
            if day in restocks:
                stock += restocks[day]
                transactions.append({"product_id": pid, "transaction_type": "RESTOCK",
                                     "quantity": restocks[day], "transaction_date": d})
            if sales[day] > 0:
                stock -= sales[day]
                assert stock >= 0, f"{name} went negative on {d}"
                transactions.append({"product_id": pid, "transaction_type": "SALE",
                                     "quantity": sales[day], "transaction_date": d})
        assert stock == current
        products.append({"id": pid, "name": name, "unit_cost": cost, "starting_stock": starting,
                         "current_stock": current, "lead_time": lead, "buffer_days": buffer,
                         "active": True})
    end = PERIOD_START + timedelta(days=DAYS - 1)
    return {"analysis_period": {"start": PERIOD_START.isoformat(), "end": end.isoformat(),
                                "days": DAYS},
            "products": products, "transactions": transactions}


if __name__ == "__main__":
    out = Path(__file__).with_name("seed.json")
    out.write_text(json.dumps(build(), indent=2), encoding="utf-8")
    print(f"Wrote {out}")
