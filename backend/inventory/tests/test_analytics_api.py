import json
import os
import secrets
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from inventory.models import Product, Transaction, User

SEED_FILE = Path(__file__).resolve().parents[3] / "database" / "seed_data.json"


@override_settings(DEBUG=True, ALLOW_DEMO_SEED=True, PASSWORD_HASHERS=["inventory.tests.hashers.FastBCryptSHA256PasswordHasher"])
class SeedAndAnalyticsTests(APITestCase):
    def setUp(self):
        self.password = secrets.token_urlsafe(24)
        with patch.dict(os.environ, {"DEMO_ADMIN_EMAIL": "demo@example.test", "DEMO_ADMIN_PASSWORD": self.password}):
            call_command("seed_demo", stdout=StringIO())
        self.admin = User.objects.get(email="demo@example.test")
        token = AccessToken.for_user(self.admin)
        token["token_version"] = self.admin.token_version
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_f21_seed_final_stocks_are_not_subtracted_twice(self):
        expected = {row["id"]: row["current_stock"] for row in json.loads(SEED_FILE.read_text())["products"]}
        self.assertEqual(dict(Product.objects.values_list("id", "current_stock")), expected)
        self.assertEqual(Transaction.objects.count(), 36)
        self.assertEqual(self.admin.role, "ADMIN")
        self.assertTrue(self.admin.check_password(self.password))
        self.assertTrue(self.admin.password.startswith("bcrypt_sha256$"))
        self.assertTrue(all(product.created_at.date() <= timezone.datetime(2026, 12, 13).date() for product in Product.objects.all()))

    def test_seed_rerun_refuses_without_changing_existing_data(self):
        before = list(Product.objects.values())
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())
        self.assertEqual(list(Product.objects.values()), before)
        self.assertEqual(Transaction.objects.count(), 36)

    def test_dashboard_matches_pdf_seed_contract(self):
        response = self.client.get("/api/dashboard")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["history_window"], {"start": "2026-12-14", "end": "2026-12-20", "days": 7})
        self.assertEqual(response.data["totals"], {
            "total_units": 555, "total_value_fen": 2377500, "products_needing_attention": 2,
            "status_counts": {"OUT_OF_STOCK": 0, "NO_FORECAST": 0, "STOCKOUT_RISK": 1, "REORDER": 1, "SUFFICIENT": 3},
        })
        white = response.data["products"][0]
        self.assertEqual((white["average_daily_sales"], white["days_remaining"], white["expected_shortage"], white["reorder_point"]), (15.0, 6.7, 5, 135))
        self.assertEqual([day["units"] for day in response.data["daily_sales"]], [63, 48, 53, 58, 43, 58, 48])

    def test_f17_simulate_matches_contract_and_writes_nothing(self):
        before_products = list(Product.objects.values())
        before_transactions = list(Transaction.objects.values())
        response = self.client.post("/api/simulate", {"product_id": 1, "lead_time": 8}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(response.data["saved"])
        self.assertEqual(response.data["inputs"], {"demand_change_percent": 0, "lead_time": 8, "current_stock": 100, "buffer_days": 2})
        self.assertEqual(response.data["baseline"]["expected_shortage"], 5)
        self.assertEqual(response.data["simulated"]["expected_shortage"], 20)
        self.assertEqual(response.data["simulated"]["daily_demand"], 15.0)
        self.assertNotIn("simulated_daily_demand", response.data["simulated"])
        self.assertEqual(list(Product.objects.values()), before_products)
        self.assertEqual(list(Transaction.objects.values()), before_transactions)

    def test_simulator_rejects_unknown_and_out_of_range_fields(self):
        for changes in [{"stock": 5}, {"user_id": 1}, {"lead_time": 0}, {"lead_time": 366}, {"buffer_days": 366}, {"demand_change_percent": -101}, {"demand_change_percent": 1001}, {"quantity": 1}]:
            with self.subTest(changes=changes):
                response = self.client.post("/api/simulate", {"product_id": 1, **changes}, format="json")
                self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(self.client.post("/api/simulate", {"product_id": 99999}, format="json").status_code, 404)

    def test_inactive_product_simulation_is_400_and_dashboard_omits_it(self):
        Product.objects.filter(pk=1).update(active=False)
        self.assertEqual(self.client.post("/api/simulate", {"product_id": 1}, format="json").status_code, 400)
        response = self.client.get("/api/dashboard")
        self.assertNotIn(1, [row["product_id"] for row in response.data["products"]])

    def test_new_product_has_no_forecast_in_dashboard_and_both_simulation_blocks(self):
        source = Product.objects.get(pk=1)
        product = Product.objects.create(name="New product", category=source.category, supplier=source.supplier, current_stock=10, unit_cost_fen=100, created_at=timezone.now() + timedelta(days=1))
        rows = self.client.get("/api/dashboard").data["products"]
        row = next(row for row in rows if row["product_id"] == product.pk)
        self.assertEqual(row["status"], "NO_FORECAST")
        self.assertIsNone(row["days_remaining"])
        response = self.client.post("/api/simulate", {"product_id": product.pk, "current_stock": 0}, format="json")
        self.assertEqual(response.data["baseline"]["status"], "NO_FORECAST")
        self.assertEqual(response.data["simulated"]["status"], "OUT_OF_STOCK")
        self.assertIsNone(response.data["baseline"]["days_remaining"])
        self.assertIsNone(response.data["simulated"]["days_remaining"])

    def test_empty_inventory_has_zero_totals_and_empty_lists(self):
        Transaction.objects.all().delete()
        Product.objects.all().delete()
        response = self.client.get("/api/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["history_window"])
        self.assertEqual(response.data["products"], [])
        self.assertEqual(response.data["daily_sales"], [])
        self.assertEqual(response.data["totals"]["total_units"], 0)

    def test_zero_demand_simulation_has_null_days_remaining(self):
        response = self.client.post("/api/simulate", {"product_id": 1, "demand_change_percent": -100}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["simulated"]["daily_demand"], 0)
        self.assertIsNone(response.data["simulated"]["days_remaining"])

    def test_analytics_endpoints_require_authentication(self):
        self.client.credentials()
        self.assertEqual(self.client.get("/api/dashboard").status_code, 401)
        self.assertEqual(self.client.post("/api/simulate", {"product_id": 1}, format="json").status_code, 401)
