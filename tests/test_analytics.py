import json
from pathlib import Path

import pytest

from services import analytics as a

SEED = Path(__file__).resolve().parent.parent / "data" / "seed.json"


# --- Proposal example: 100 shirts, 15 units/day, 2 buffer days ---------------
def test_proposal_example_5_day_delivery():
    assert a.reorder_point(15, 5, 2) == 105
    assert a.expected_shortage(100, 15, 5) == 0


def test_proposal_example_8_day_delivery():
    assert a.reorder_point(15, 8, 2) == 150
    assert a.expected_shortage(100, 15, 8) == 20


# --- Individual formulas -------------------------------------------------------
def test_average_daily_sales_uses_complete_days():
    assert a.average_daily_sales(140, 14) == 10


def test_average_daily_sales_rejects_zero_days():
    with pytest.raises(ValueError):
        a.average_daily_sales(10, 0)


def test_reorder_point_rounds_up():
    assert a.reorder_point(2.5, 3, 0) == 8  # 7.5 -> 8


def test_safety_stock():
    assert a.safety_stock(15, 2) == 30


def test_days_until_stockout():
    assert a.days_until_stockout(100, 15) == pytest.approx(6.667, rel=1e-3)


def test_zero_demand_has_no_stockout():
    assert a.days_until_stockout(50, 0) is None
    assert a.expected_shortage(50, 0, 5) == 0
    assert a.reorder_point(0, 5, 2) == 0


def test_negative_inputs_rejected():
    with pytest.raises(ValueError):
        a.expected_shortage(-1, 5, 3)


# --- Status --------------------------------------------------------------------
def test_status_normal_reorder_shortage():
    assert a.stock_status(200, 15, 5, 2) == a.STATUS_NORMAL
    assert a.stock_status(100, 15, 5, 2) == a.STATUS_REORDER
    assert a.stock_status(100, 15, 8, 2) == a.STATUS_SHORTAGE


# --- Simulation never changes the input ----------------------------------------
def test_simulate_does_not_modify_inputs():
    product = {"stock": 100}
    a.simulate(product["stock"], 15, 8, 2)
    assert product == {"stock": 100}


# --- Seed data -----------------------------------------------------------------
@pytest.fixture(scope="module")
def seed():
    return json.loads(SEED.read_text(encoding="utf-8"))


def test_seed_stock_reconciles(seed):
    for p in seed["products"]:
        txs = [t for t in seed["transactions"] if t["product_id"] == p["id"]]
        sold = sum(t["quantity"] for t in txs if t["transaction_type"] == "SALE")
        restocked = sum(t["quantity"] for t in txs if t["transaction_type"] == "RESTOCK")
        assert p["starting_stock"] + restocked - sold == p["current_stock"], p["name"]


def test_seed_has_all_three_scenarios(seed):
    days = seed["analysis_period"]["days"]
    statuses = set()
    for p in seed["products"]:
        sold = sum(t["quantity"] for t in seed["transactions"]
                   if t["product_id"] == p["id"] and t["transaction_type"] == "SALE")
        result = a.analyze_product(p["current_stock"], sold, days,
                                   p["lead_time"], p["buffer_days"])
        statuses.add(result["status"])
    assert statuses == {a.STATUS_NORMAL, a.STATUS_REORDER, a.STATUS_SHORTAGE}
