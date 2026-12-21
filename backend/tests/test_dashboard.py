"""Tests for services/dashboard.py against the API contract examples (D01-D12)."""
import copy
import json
from pathlib import Path

import pytest

from services import analytics as a
from services import dashboard as d

SEED = Path(__file__).resolve().parents[2] / "database" / "seed_data.json"


@pytest.fixture()
def seed():
    return json.loads(SEED.read_text(encoding="utf-8"))


def _dash(seed):
    return d.build_dashboard(seed["products"], seed["categories"],
                             seed["suppliers"], seed["transactions"])


def _white(seed):
    product = next(p for p in seed["products"] if p["name"] == "White T-shirt")
    supplier = next(s for s in seed["suppliers"] if s["id"] == product["supplier_id"])
    return product, supplier


# --- GET /api/dashboard ------------------------------------------------------
def test_d01_history_window_ends_on_latest_transaction(seed):
    assert _dash(seed)["history_window"] == {"start": "2026-12-14", "end": "2026-12-20", "days": 7}


def test_d02_totals_match_contract(seed):
    totals = _dash(seed)["totals"]
    assert totals["total_units"] == 555
    assert totals["total_value_fen"] == 2377500
    assert totals["products_needing_attention"] == 2
    assert totals["status_counts"] == {"OUT_OF_STOCK": 0, "NO_FORECAST": 0,
                                       "STOCKOUT_RISK": 1, "REORDER": 1, "SUFFICIENT": 3}


def test_d03_white_tshirt_row_matches_contract(seed):
    row = _dash(seed)["products"][0]
    assert row == {
        "product_id": 1, "name": "White T-shirt", "category": "T-shirts",
        "supplier": "Nanjing Cotton Co. (demo)", "current_stock": 100,
        "unit_cost_fen": 6000, "lead_time": 7, "buffer_days": 2,
        "average_daily_sales": 15.0, "days_remaining": 6.7, "lead_time_demand": 105.0,
        "safety_stock": 30, "reorder_point": 135, "expected_shortage": 5,
        "inventory_value_fen": 600000, "status": "STOCKOUT_RISK",
        "message": "Stock will run out before a new delivery arrives.",
    }


def test_d04_daily_sales_match_contract(seed):
    units = [day["units"] for day in _dash(seed)["daily_sales"]]
    assert units == [63, 48, 53, 58, 43, 58, 48]


def test_d05_inactive_product_left_out(seed):
    seed["products"][0]["active"] = False
    dash = _dash(seed)
    assert [r["name"] for r in dash["products"]][0] == "Black T-shirt"
    assert dash["totals"]["total_units"] == 455


def test_d06_product_created_after_window_start_has_no_forecast(seed):
    seed["products"][1]["created_at"] = "2026-12-18T10:00:00"
    row = next(r for r in _dash(seed)["products"] if r["name"] == "Black T-shirt")
    assert row["status"] == a.NO_FORECAST and row["days_remaining"] is None


def test_d07_empty_database(seed):
    dash = d.build_dashboard([], [], [], [])
    assert dash["totals"]["total_units"] == 0
    assert dash["products"] == [] and dash["daily_sales"] == []
    assert dash["history_window"] is None


# --- POST /api/simulate --------------------------------------------------------
def test_d08_simulate_lead_delay_matches_contract(seed):
    product, supplier = _white(seed)
    clean, errors = d.validate_simulation_request({"product_id": 1, "lead_time": 8})
    assert errors == {}
    result = d.build_simulation(product, supplier, seed["transactions"], clean)
    assert result["saved"] is False
    assert result["inputs"] == {"demand_change_percent": 0, "lead_time": 8,
                                "current_stock": 100, "buffer_days": 2}
    assert result["baseline"]["reorder_point"] == 135
    assert result["baseline"]["expected_shortage"] == 5
    assert result["simulated"]["lead_time_demand"] == 120.0
    assert result["simulated"]["reorder_point"] == 150
    assert result["simulated"]["expected_shortage"] == 20
    assert result["simulated"]["status"] == a.STOCKOUT_RISK


def test_d09_simulate_never_changes_data(seed):
    product, supplier = _white(seed)
    before = copy.deepcopy(seed)
    d.build_simulation(product, supplier, seed["transactions"],
                       {"lead_time": 30, "current_stock": 0, "demand_change_percent": 50})
    assert seed == before


def test_d10_demand_change_applies(seed):
    product, supplier = _white(seed)
    result = d.build_simulation(product, supplier, seed["transactions"],
                                {"demand_change_percent": 20})
    assert result["simulated"]["daily_demand"] == 18.0


def test_d11_validation_errors_use_drf_format():
    _, errors = d.validate_simulation_request(
        {"product_id": 1, "lead_time": 0, "buffer_days": 2.5, "user_id": 3})
    assert errors == {
        "lead_time": ["Ensure this value is greater than or equal to 1."],
        "buffer_days": ["A valid integer is required."],
        "user_id": ["This field is not allowed."],
    }
    _, errors = d.validate_simulation_request({"demand_change_percent": -101})
    assert errors["product_id"] == ["This field is required."]
    assert errors["demand_change_percent"] == ["Ensure this value is greater than or equal to -100."]


def test_d12_product_without_history_simulates_as_no_forecast(seed):
    product, supplier = _white(seed)
    product["created_at"] = "2026-12-19"
    result = d.build_simulation(product, supplier, seed["transactions"], {"lead_time": 8})
    assert result["baseline"]["status"] == a.NO_FORECAST
    assert result["simulated"]["status"] == a.NO_FORECAST
    assert result["simulated"]["days_remaining"] is None
