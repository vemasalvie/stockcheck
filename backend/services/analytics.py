"""StockCheck inventory calculation engine (plan section 9).

Pure functions only: no Django, no database. The DRF views for /api/dashboard and
/api/simulate collect the numbers from the models and pass them in here.

Units: quantities in whole units, money in integer fen (100 fen = 1 CNY), time in days.
Assumptions: constant demand, no outstanding purchase orders.
"""
import math

# Risk statuses, checked in this order (plan section 9).
OUT_OF_STOCK = "OUT_OF_STOCK"    # current stock is 0
NO_FORECAST = "NO_FORECAST"      # missing history or zero demand
STOCKOUT_RISK = "STOCKOUT_RISK"  # stock < demand before delivery
REORDER = "REORDER"              # stock <= reorder point
SUFFICIENT = "SUFFICIENT"        # stock above reorder point

MESSAGES = {
    OUT_OF_STOCK: "Out of stock. Restock now.",
    NO_FORECAST: "No reliable depletion forecast (missing history or zero demand).",
    STOCKOUT_RISK: "Stock will run out before a new delivery arrives.",
    REORDER: "Reorder recommended.",
    SUFFICIENT: "Stock is sufficient.",
}


def _check_non_negative(**values):
    for name, value in values.items():
        if value < 0:
            raise ValueError(f"{name} must not be negative (got {value})")


def average_daily_sales(units_sold, days):
    """d = units sold / complete calendar days. Days with no sales count as 0."""
    if days <= 0:
        raise ValueError("days must be at least 1")
    _check_non_negative(units_sold=units_sold)
    return units_sold / days


def days_remaining(stock, daily_sales):
    """stock / d, only if d > 0. Returns None when there is no demand."""
    _check_non_negative(stock=stock, daily_sales=daily_sales)
    if daily_sales == 0:
        return None
    return stock / daily_sales


def lead_time_demand(daily_sales, lead_time):
    """Demand before delivery = d x lead_time."""
    _check_non_negative(daily_sales=daily_sales, lead_time=lead_time)
    return daily_sales * lead_time


def safety_stock(daily_sales, buffer_days):
    """ceil(d x buffer_days)."""
    _check_non_negative(daily_sales=daily_sales, buffer_days=buffer_days)
    return math.ceil(daily_sales * buffer_days)


def reorder_point(daily_sales, lead_time, buffer_days):
    """ceil(d x (lead_time + buffer_days)). A trigger level, not a purchase quantity."""
    _check_non_negative(daily_sales=daily_sales, lead_time=lead_time, buffer_days=buffer_days)
    return math.ceil(daily_sales * (lead_time + buffer_days))


def expected_shortage(stock, daily_sales, lead_time):
    """max(0, ceil(d x lead_time - stock))."""
    _check_non_negative(stock=stock, daily_sales=daily_sales, lead_time=lead_time)
    return max(0, math.ceil(daily_sales * lead_time - stock))


def inventory_value_fen(stock, unit_cost_fen):
    """current_stock x unit_cost_fen. Divide by 100 only for display (CNY)."""
    _check_non_negative(stock=stock, unit_cost_fen=unit_cost_fen)
    return stock * unit_cost_fen


def simulated_daily_demand(daily_sales, percentage_change):
    """d x (1 + percentage_change / 100). -100% means no demand."""
    if percentage_change < -100:
        raise ValueError("percentage_change must be -100 or more")
    _check_non_negative(daily_sales=daily_sales)
    return daily_sales * (1 + percentage_change / 100)


def risk_status(stock, daily_sales, lead_time, buffer_days, has_history=True):
    _check_non_negative(stock=stock, daily_sales=daily_sales,
                        lead_time=lead_time, buffer_days=buffer_days)
    if stock == 0:
        return OUT_OF_STOCK
    if not has_history or daily_sales == 0:
        return NO_FORECAST
    if stock < lead_time_demand(daily_sales, lead_time):
        return STOCKOUT_RISK
    if stock <= reorder_point(daily_sales, lead_time, buffer_days):
        return REORDER
    return SUFFICIENT


def _metrics(stock, daily_sales, lead_time, buffer_days, has_history):
    status = risk_status(stock, daily_sales, lead_time, buffer_days, has_history)
    remaining = days_remaining(stock, daily_sales) if has_history else None
    return {
        "average_daily_sales": round(daily_sales, 2),
        "days_remaining": None if remaining is None else round(remaining, 1),
        "lead_time_demand": round(lead_time_demand(daily_sales, lead_time), 2),
        "safety_stock": safety_stock(daily_sales, buffer_days),
        "reorder_point": reorder_point(daily_sales, lead_time, buffer_days),
        "expected_shortage": expected_shortage(stock, daily_sales, lead_time),
        "status": status,
        "message": MESSAGES[status],
    }


def analyze_product(stock, unit_cost_fen, units_sold, days, lead_time, buffer_days,
                    has_history=True):
    """All dashboard metrics for one product.

    has_history=False when the product has no complete historical window;
    pass units_sold=0 and days=1 in that case.
    """
    daily = average_daily_sales(units_sold, days)
    result = _metrics(stock, daily, lead_time, buffer_days, has_history)
    result["inventory_value_fen"] = inventory_value_fen(stock, unit_cost_fen)
    return result


def simulate(stock, daily_sales, lead_time, buffer_days, percentage_change=0):
    """What-if result from plain numbers. Never reads or writes the database."""
    demand = simulated_daily_demand(daily_sales, percentage_change)
    result = _metrics(stock, demand, lead_time, buffer_days, has_history=True)
    result["simulated_daily_demand"] = result.pop("average_daily_sales")
    return result


def dashboard_totals(products):
    """products: list of dicts with current_stock, inventory_value_fen and status."""
    attention = {OUT_OF_STOCK, STOCKOUT_RISK, REORDER}
    return {
        "total_units": sum(p["current_stock"] for p in products),
        "total_value_fen": sum(p["inventory_value_fen"] for p in products),
        "products_needing_attention": sum(1 for p in products if p["status"] in attention),
    }
