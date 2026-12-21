"""Build the JSON for GET /api/dashboard and POST /api/simulate.

Pure functions on plain dicts: no Django. The DRF views read the models,
turn them into dicts with the same keys as database/seed_data.json, and call
these functions. Response shapes follow the API contract document.
"""
from datetime import date, timedelta

from services import analytics as a

WINDOW_DAYS = 7

# Simulator input rules (API contract, "POST /api/simulate").
SIM_FIELDS = {
    "product_id": (1, None),
    "demand_change_percent": (-100, 1000),
    "lead_time": (1, 365),
    "current_stock": (0, None),
    "buffer_days": (0, 365),
}


def history_window(transactions, days=WINDOW_DAYS):
    """The `days` calendar days ending on the latest transaction date.

    Ending on the latest data (not on today) keeps the seeded demo working on
    any later date. Returns (start, end) as dates, or None with no transactions.
    """
    if not transactions:
        return None
    end = max(date.fromisoformat(t["transaction_date"]) for t in transactions)
    return end - timedelta(days=days - 1), end


def _units_sold(product_id, transactions, window):
    start, end = window
    return sum(t["quantity"] for t in transactions
               if t["product_id"] == product_id and t["type"] == "SALE"
               and start <= date.fromisoformat(t["transaction_date"]) <= end)


def _has_history(product, window):
    """A product created after the window start has no complete history."""
    if window is None:
        return False
    created = product.get("created_at")
    return created is None or date.fromisoformat(created[:10]) <= window[0]


def product_metrics(product, supplier, transactions, window, days=WINDOW_DAYS):
    has_history = _has_history(product, window)
    sold = _units_sold(product["id"], transactions, window) if has_history else 0
    return a.analyze_product(product["current_stock"], product["unit_cost_fen"], sold,
                             days, supplier["lead_time"], product["buffer_days"],
                             has_history=has_history)


def build_dashboard(products, categories, suppliers, transactions, days=WINDOW_DAYS):
    """Response body for GET /api/dashboard. Deactivated products are left out."""
    cats = {c["id"]: c for c in categories}
    sups = {s["id"]: s for s in suppliers}
    window = history_window(transactions, days)
    active = [p for p in products if p.get("active", True)]

    rows = []
    for p in active:
        sup = sups[p["supplier_id"]]
        m = product_metrics(p, sup, transactions, window, days)
        rows.append({
            "product_id": p["id"],
            "name": p["name"],
            "category": cats[p["category_id"]]["name"],
            "supplier": sup["name"],
            "current_stock": p["current_stock"],
            "unit_cost_fen": p["unit_cost_fen"],
            "lead_time": sup["lead_time"],
            "buffer_days": p["buffer_days"],
            **m,
        })

    totals = a.dashboard_totals(rows)
    totals["status_counts"] = {s: sum(1 for r in rows if r["status"] == s)
                               for s in (a.OUT_OF_STOCK, a.NO_FORECAST, a.STOCKOUT_RISK,
                                         a.REORDER, a.SUFFICIENT)}

    daily = []
    if window and active:
        for i in range(days):
            d = window[0] + timedelta(days=i)
            units = sum(t["quantity"] for t in transactions
                        if t["type"] == "SALE"
                        and t["transaction_date"] == d.isoformat())
            daily.append({"date": d.isoformat(), "units": units})

    return {
        "history_window": None if window is None else
        {"start": window[0].isoformat(), "end": window[1].isoformat(), "days": days},
        "totals": totals,
        "products": rows,
        "daily_sales": daily,
    }


def validate_simulation_request(body):
    """Check a simulator request. Returns (clean, errors) in DRF's error format."""
    errors = {}
    for field in body:
        if field not in SIM_FIELDS:
            errors[field] = ["This field is not allowed."]
    if "product_id" not in body:
        errors["product_id"] = ["This field is required."]
    clean = {}
    for field, (low, high) in SIM_FIELDS.items():
        if field not in body:
            continue
        value = body[field]
        is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
        if field != "demand_change_percent" and not (is_number and float(value).is_integer()):
            errors[field] = ["A valid integer is required."]
            continue
        if not is_number:
            errors[field] = ["A valid number is required."]
            continue
        if value < low:
            errors[field] = [f"Ensure this value is greater than or equal to {low}."]
        elif high is not None and value > high:
            errors[field] = [f"Ensure this value is less than or equal to {high}."]
        else:
            clean[field] = int(value) if field != "demand_change_percent" else value
    return clean, errors


def _sim_block(result):
    return {
        "daily_demand": result["simulated_daily_demand"],
        "days_remaining": result["days_remaining"],
        "lead_time_demand": result["lead_time_demand"],
        "safety_stock": result["safety_stock"],
        "reorder_point": result["reorder_point"],
        "expected_shortage": result["expected_shortage"],
        "status": result["status"],
        "message": result["message"],
    }


def build_simulation(product, supplier, transactions, inputs, days=WINDOW_DAYS):
    """Response body for POST /api/simulate. Reads only; never changes `product`.

    `inputs` is the clean dict from validate_simulation_request. The view checks
    that the product exists (404) and is active (400) before calling this.
    """
    window = history_window(transactions, days)
    has_history = _has_history(product, window)
    sold = _units_sold(product["id"], transactions, window) if has_history else 0
    daily = a.average_daily_sales(sold, days)

    used = {
        "demand_change_percent": inputs.get("demand_change_percent", 0),
        "lead_time": inputs.get("lead_time", supplier["lead_time"]),
        "current_stock": inputs.get("current_stock", product["current_stock"]),
        "buffer_days": inputs.get("buffer_days", product["buffer_days"]),
    }
    baseline = a.simulate(product["current_stock"], daily, supplier["lead_time"],
                          product["buffer_days"])
    simulated = a.simulate(used["current_stock"], daily, used["lead_time"],
                           used["buffer_days"], used["demand_change_percent"])
    if not has_history:
        for block in (baseline, simulated):
            # The simulator contract requires NO_FORECAST in both blocks when
            # history is missing, including a hypothetical stock of zero.
            block["status"] = a.NO_FORECAST
            block["message"] = a.MESSAGES[a.NO_FORECAST]
            block["days_remaining"] = None

    return {
        "product_id": product["id"],
        "name": product["name"],
        "saved": False,
        "inputs": used,
        "baseline": _sim_block(baseline),
        "simulated": _sim_block(simulated),
    }
