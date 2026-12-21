import json
from pathlib import Path

from services import dashboard


def seed():
    return json.loads((Path(__file__).resolve().parents[2] / "database/seed_data.json").read_text(encoding="utf-8"))


def test_daily_chart_retains_historical_sales_of_deactivated_products():
    payload = seed()
    payload["products"][0]["active"] = False
    result = dashboard.build_dashboard(payload["products"], payload["categories"], payload["suppliers"], payload["transactions"])
    assert [day["units"] for day in result["daily_sales"]] == [63, 48, 53, 58, 43, 58, 48]
    assert result["totals"]["total_units"] == 455


def test_missing_history_and_zero_simulated_stock_follow_pdf_contract():
    payload = seed()
    product = payload["products"][0]
    product["created_at"] = "2026-12-19"
    result = dashboard.build_simulation(product, payload["suppliers"][0], payload["transactions"], {"current_stock": 0})
    assert result["baseline"]["status"] == "NO_FORECAST"
    assert result["simulated"]["status"] == "NO_FORECAST"
    assert result["simulated"]["days_remaining"] is None
