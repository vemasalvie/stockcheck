"""Unit tests for services/analytics.py (plan section 11: U01-U10)."""
import json
from pathlib import Path

import pytest

from services import analytics as a

SEED = Path(__file__).resolve().parents[2] / "database" / "seed_data.json"


# U01 Proposal demo: 100 shirts, 15/day, 2 buffer days
def test_u01_demo_five_day_delivery():
    assert a.reorder_point(15, 5, 2) == 105
    assert a.expected_shortage(100, 15, 5) == 0


def test_u01_demo_eight_day_delivery():
    assert a.reorder_point(15, 8, 2) == 150
    assert a.expected_shortage(100, 15, 8) == 20


def test_u01_demo_stock_lasts():
    assert round(a.days_remaining(100, 15), 1) == 6.7


# U02 Average daily sales
def test_u02_average_daily_sales():
    assert a.average_daily_sales(105, 7) == 15


def test_u02_rejects_zero_days():
    with pytest.raises(ValueError):
        a.average_daily_sales(10, 0)


# U03 Zero demand
def test_u03_zero_demand():
    assert a.days_remaining(50, 0) is None
    assert a.expected_shortage(50, 0, 5) == 0
    assert a.risk_status(50, 0, 5, 2) == a.NO_FORECAST


# U04 Safety stock rounds up
def test_u04_safety_stock_rounds_up():
    assert a.safety_stock(2.5, 3) == 8  # 7.5 -> 8
    assert a.safety_stock(15, 2) == 30


# U05 Reorder point rounds up
def test_u05_reorder_point_rounds_up():
    assert a.reorder_point(2.5, 3, 0) == 8


# U06 Expected shortage never negative
def test_u06_shortage_floor_zero():
    assert a.expected_shortage(500, 15, 5) == 0


# U07 Risk statuses and thresholds
def test_u07_out_of_stock_first():
    assert a.risk_status(0, 15, 5, 2) == a.OUT_OF_STOCK
    assert a.risk_status(0, 0, 5, 2, has_history=False) == a.OUT_OF_STOCK


def test_u07_missing_history():
    assert a.risk_status(80, 15, 5, 2, has_history=False) == a.NO_FORECAST


def test_u07_thresholds():
    # lead-time demand = 75, reorder point = 105
    assert a.risk_status(74, 15, 5, 2) == a.STOCKOUT_RISK
    assert a.risk_status(75, 15, 5, 2) == a.REORDER     # equal is not "below"
    assert a.risk_status(105, 15, 5, 2) == a.REORDER    # at reorder point
    assert a.risk_status(106, 15, 5, 2) == a.SUFFICIENT


# U08 Simulated demand
def test_u08_simulated_demand():
    assert a.simulated_daily_demand(15, 20) == 18
    assert a.simulated_daily_demand(15, -100) == 0
    with pytest.raises(ValueError):
        a.simulated_daily_demand(15, -101)


# U09 Simulation: lead delay changes the result, inputs untouched
def test_u09_simulate_lead_delay():
    product = {"stock": 100}
    before = a.simulate(product["stock"], 15, 5, 2)
    after = a.simulate(product["stock"], 15, 8, 2)
    assert before["expected_shortage"] == 0 and before["status"] == a.REORDER
    assert after["expected_shortage"] == 20 and after["status"] == a.STOCKOUT_RISK
    assert product == {"stock": 100}


# U10 Inventory value and negative input guard
def test_u10_inventory_value_and_guards():
    assert a.inventory_value_fen(100, 6000) == 600000  # 6,000 CNY
    with pytest.raises(ValueError):
        a.expected_shortage(-1, 5, 3)


# --- Seed data ---------------------------------------------------------------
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


def test_seed_window_is_complete_7_days(seed):
    dates = {t["transaction_date"] for t in seed["transactions"] if t["type"] == "SALE"}
    assert len(dates) == seed["history_window"]["days"] == 7


def test_seed_history_never_goes_negative(seed):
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


def test_seed_matches_plan_baseline(seed):
    results = _analyze_all(seed)
    totals = a.dashboard_totals(list(results.values()))
    assert totals["total_units"] == 555
    assert totals["total_value_fen"] == 2377500  # 23,775 CNY
    assert totals["products_needing_attention"] == 2
    assert results["White T-shirt"]["status"] == a.STOCKOUT_RISK
    assert results["Hoodie"]["status"] == a.REORDER
    for name in ("Black T-shirt", "Tote bag", "Cap"):
        assert results[name]["status"] == a.SUFFICIENT
