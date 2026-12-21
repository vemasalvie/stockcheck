"""Unit tests for services/analytics.py.

U01-U07 match the plan's unit test table (section 11.3) one to one.
U08-U13 are extra edge cases; S01-S03 check the seed data.
"""
import json
from pathlib import Path

import pytest

from services import analytics as a

SEED = Path(__file__).resolve().parents[2] / "database" / "seed_data.json"


# --- Plan unit tests U01-U07 --------------------------------------------------
def test_u01_average_sales_105_units_over_7_days():
    assert a.average_daily_sales(105, 7) == 15


def test_u02_days_remaining_with_zero_demand_has_no_forecast():
    assert a.days_remaining(100, 0) is None


def test_u03_safety_stock_rounds_up_to_whole_units():
    assert a.safety_stock(2.5, 3) == 8  # 7.5 -> 8


def test_u04_reorder_point_15_per_day_lead_5_buffer_2():
    assert a.reorder_point(15, 5, 2) == 105


def test_u05_shortage_stock_100_demand_15_lead_8():
    assert a.expected_shortage(100, 15, 8) == 20


def test_u06_stock_at_reorder_point_recommends_reorder():
    assert a.risk_status(105, 15, 5, 2) == a.REORDER


def test_u07_simulated_demand_10_plus_20_percent():
    assert a.simulated_daily_demand(10, 20) == pytest.approx(12)


# --- Extra edge cases U08-U13 --------------------------------------------------
def test_u08_average_sales_rejects_zero_days():
    with pytest.raises(ValueError):
        a.average_daily_sales(10, 0)


def test_u09_risk_order_out_of_stock_and_missing_history():
    assert a.risk_status(0, 15, 5, 2) == a.OUT_OF_STOCK
    assert a.risk_status(0, 0, 5, 2, has_history=False) == a.OUT_OF_STOCK
    assert a.risk_status(80, 15, 5, 2, has_history=False) == a.NO_FORECAST
    assert a.risk_status(50, 0, 5, 2) == a.NO_FORECAST


def test_u10_risk_thresholds():
    # demand before delivery = 75, reorder point = 105
    assert a.risk_status(74, 15, 5, 2) == a.STOCKOUT_RISK
    assert a.risk_status(75, 15, 5, 2) == a.REORDER     # equal is not "below"
    assert a.risk_status(106, 15, 5, 2) == a.SUFFICIENT


def test_u11_simulated_demand_limits():
    assert a.simulated_daily_demand(15, -100) == 0
    with pytest.raises(ValueError):
        a.simulated_daily_demand(15, -101)


def test_u12_simulate_lead_delay_does_not_change_input():
    product = {"stock": 100}
    before = a.simulate(product["stock"], 15, 5, 2)
    after = a.simulate(product["stock"], 15, 8, 2)
    assert before["expected_shortage"] == 0 and before["status"] == a.REORDER
    assert after["expected_shortage"] == 20 and after["status"] == a.STOCKOUT_RISK
    assert round(a.days_remaining(100, 15), 1) == 6.7
    assert product == {"stock": 100}


def test_u13_inventory_value_and_negative_input():
    assert a.inventory_value_fen(100, 6000) == 600000  # 6,000 CNY
    with pytest.raises(ValueError):
        a.expected_shortage(-1, 5, 3)


# --- Seed data S01-S03 ------------------------------------------------------------
@pytest.fixture(scope="module")
def seed():
    return json.loads(SEED.read_text(encoding="utf-8"))


def _analyze_all(seed):
    suppliers = {s["id"]: s for s in seed["suppliers"]}
    days = seed["history_window"]["days"]
    results = {}
    for p in seed["products"]:
        sold = sum(t["quantity"] for t in seed["transactions"]
                   if t["product_id"] == p["id"] and t["type"] == "SALE")
        r = a.analyze_product(p["current_stock"], p["unit_cost_fen"], sold, days,
                              suppliers[p["supplier_id"]]["lead_time"], p["buffer_days"])
        r["current_stock"] = p["current_stock"]
        results[p["name"]] = r
    return results


def test_s01_seed_window_is_complete_7_days(seed):
    dates = {t["transaction_date"] for t in seed["transactions"] if t["type"] == "SALE"}
    assert len(dates) == seed["history_window"]["days"] == 7


def test_s02_seed_history_reconciles_and_never_goes_negative(seed):
    for p in seed["products"]:
        txs = sorted((t for t in seed["transactions"] if t["product_id"] == p["id"]),
                     key=lambda t: t["transaction_date"])
        sold = sum(t["quantity"] for t in txs if t["type"] == "SALE")
        restocked = sum(t["quantity"] for t in txs if t["type"] == "RESTOCK")
        stock = p["current_stock"] + sold - restocked  # stock before the window
        for t in txs:
            stock += t["quantity"] if t["type"] == "RESTOCK" else -t["quantity"]
            assert stock >= 0, p["name"]
        assert stock == p["current_stock"]


def test_s03_seed_matches_plan_baseline(seed):
    results = _analyze_all(seed)
    totals = a.dashboard_totals(list(results.values()))
    assert totals["total_units"] == 555
    assert totals["total_value_fen"] == 2377500  # 23,775 CNY
    assert totals["products_needing_attention"] == 2
    assert results["White T-shirt"]["status"] == a.STOCKOUT_RISK
    assert results["Hoodie"]["status"] == a.REORDER
    for name in ("Black T-shirt", "Tote bag", "Cap"):
        assert results[name]["status"] == a.SUFFICIENT
