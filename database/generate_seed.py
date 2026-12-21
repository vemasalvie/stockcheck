"""Generate database/seed_data.json (SYNTHETIC demo data, not a real shop).

Run from the repo root:  .\\.venv\\Scripts\\python.exe database\\generate_seed.py

- Declared complete 7-day historical window: 2026-12-14 to 2026-12-20.
- current_stock is the stock AFTER this history. The history is already reflected in it,
  so seed_demo must insert these rows WITHOUT subtracting them again.
- Transactions have no user_id: seed_demo assigns them to the demo admin.
"""
import json
from datetime import date, timedelta
from pathlib import Path

WINDOW_START = date(2026, 12, 14)
WINDOW_DAYS = 7
VARIATION = [2, -1, 0, 1, -2, 1, -1]  # sums to 0, so weekly total = avg x 7 exactly

CATEGORIES = [
    {"id": 1, "name": "T-shirts"},
    {"id": 2, "name": "Outerwear"},
    {"id": 3, "name": "Accessories"},
]

SUPPLIERS = [
    {"id": 1, "name": "Nanjing Cotton Co. (demo)", "contact": "cotton@example.com", "lead_time": 7},
    {"id": 2, "name": "Jiangsu Apparel Supply (demo)", "contact": "apparel@example.com", "lead_time": 5},
    {"id": 3, "name": "Suzhou Bag Factory (demo)", "contact": "bags@example.com", "lead_time": 3},
]

# id, name, category_id, supplier_id, unit_cost_fen, current_stock, avg daily sales, restocks {day: qty}
PRODUCTS = [
    (1, "White T-shirt", 1, 1, 6000, 100, 15, {}),
    (2, "Black T-shirt", 1, 2, 6000, 150, 10, {}),
    (3, "Hoodie", 2, 1, 9500, 45, 6, {}),
    (4, "Tote bag", 3, 3, 1500, 200, 15, {3: 50}),
    (5, "Cap", 3, 2, 2500, 60, 7, {}),
]
BUFFER_DAYS = 2


def build():
    assert sum(VARIATION) == 0 and len(VARIATION) == WINDOW_DAYS
    products, transactions = [], []
    for pid, name, cat, sup, cost, current, avg, restocks in PRODUCTS:
        sales = [avg + v for v in VARIATION]
        stock = current + sum(sales) - sum(restocks.values())  # stock before the window
        for day in range(WINDOW_DAYS):
            d = (WINDOW_START + timedelta(days=day)).isoformat()
            if day in restocks:
                stock += restocks[day]
                transactions.append({"product_id": pid, "type": "RESTOCK",
                                     "quantity": restocks[day], "transaction_date": d})
            stock -= sales[day]
            assert stock >= 0, f"{name} went negative on {d}"
            transactions.append({"product_id": pid, "type": "SALE",
                                 "quantity": sales[day], "transaction_date": d})
        assert stock == current, name
        products.append({"id": pid, "name": name, "category_id": cat, "supplier_id": sup,
                         "unit_cost_fen": cost, "current_stock": current,
                         "buffer_days": BUFFER_DAYS, "active": True})
    end = WINDOW_START + timedelta(days=WINDOW_DAYS - 1)
    return {
        "note": "Synthetic demo data for StockCheck. Not a real business.",
        "history_window": {"start": WINDOW_START.isoformat(), "end": end.isoformat(),
                           "days": WINDOW_DAYS},
        "categories": CATEGORIES,
        "suppliers": SUPPLIERS,
        "products": products,
        "transactions": transactions,
    }


if __name__ == "__main__":
    out = Path(__file__).with_name("seed_data.json")
    out.write_text(json.dumps(build(), indent=2), encoding="utf-8")
    print(f"Wrote {out}")
