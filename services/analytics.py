"""StockCheck analytics formulas.

Pure functions only: no database, no Flask. Backend and the simulator call these.
Units: quantities are whole units, money is integer fen, time is days.

Team decisions recorded here (change together, then update tests):
- Average daily sales uses COMPLETE calendar days in the analysis period.
- Reorder point and expected shortage are rounded UP to whole units.
- Zero demand: days_until_stockout returns None (meaning "no stockout expected").
- Status: "shortage" if expected_shortage > 0, else "reorder" if stock <= reorder point,
  else "normal".
"""
import math

STATUS_NORMAL = "normal"
STATUS_REORDER = "reorder"
STATUS_SHORTAGE = "shortage"


def _check_non_negative(**values):
    for name, value in values.items():
        if value < 0:
            raise ValueError(f"{name} must not be negative (got {value})")


def average_daily_sales(units_sold, days):
    """Units sold divided by complete calendar days."""
    if days <= 0:
        raise ValueError("days must be at least 1")
    _check_non_negative(units_sold=units_sold)
    return units_sold / days


def days_until_stockout(stock, daily_sales):
    """Stock / daily sales. None when daily sales is zero (no stockout expected)."""
    _check_non_negative(stock=stock, daily_sales=daily_sales)
    if daily_sales == 0:
        return None
    return stock / daily_sales


def safety_stock(daily_sales, buffer_days):
    """Daily sales x buffer days."""
    _check_non_negative(daily_sales=daily_sales, buffer_days=buffer_days)
    return daily_sales * buffer_days


def reorder_point(daily_sales, lead_time, buffer_days):
    """Daily sales x (lead time + buffer days), rounded up. Not a purchase quantity."""
    _check_non_negative(daily_sales=daily_sales, lead_time=lead_time, buffer_days=buffer_days)
    return math.ceil(daily_sales * (lead_time + buffer_days))


def expected_shortage(stock, daily_sales, lead_time):
    """max(0, daily sales x lead time - stock), rounded up."""
    _check_non_negative(stock=stock, daily_sales=daily_sales, lead_time=lead_time)
    return max(0, math.ceil(daily_sales * lead_time - stock))


def stock_status(stock, daily_sales, lead_time, buffer_days):
    if expected_shortage(stock, daily_sales, lead_time) > 0:
        return STATUS_SHORTAGE
    if stock <= reorder_point(daily_sales, lead_time, buffer_days):
        return STATUS_REORDER
    return STATUS_NORMAL


def analyze_product(stock, units_sold, days, lead_time, buffer_days):
    """Everything the dashboard needs for one product, as a dict."""
    daily = average_daily_sales(units_sold, days)
    stockout = days_until_stockout(stock, daily)
    return {
        "average_daily_sales": round(daily, 2),
        "days_until_stockout": None if stockout is None else round(stockout, 1),
        "safety_stock": round(safety_stock(daily, buffer_days), 2),
        "reorder_point": reorder_point(daily, lead_time, buffer_days),
        "expected_shortage": expected_shortage(stock, daily, lead_time),
        "status": stock_status(stock, daily, lead_time, buffer_days),
    }


def simulate(stock, daily_sales, lead_time, buffer_days):
    """Hypothetical result. Takes plain numbers and returns a dict; never touches inventory."""
    stockout = days_until_stockout(stock, daily_sales)
    return {
        "reorder_point": reorder_point(daily_sales, lead_time, buffer_days),
        "expected_shortage": expected_shortage(stock, daily_sales, lead_time),
        "days_until_stockout": None if stockout is None else round(stockout, 1),
        "status": stock_status(stock, daily_sales, lead_time, buffer_days),
    }
