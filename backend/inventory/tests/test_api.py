from datetime import timedelta
import secrets
from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from inventory.models import Category, Product, Supplier, Transaction, User


@override_settings(PASSWORD_HASHERS=["inventory.tests.hashers.FastBCryptSHA256PasswordHasher"])
class BackendTestCase(APITestCase):
    def setUp(self):
        self.password = secrets.token_urlsafe(24)
        self.admin = User.objects.create_user(email="admin@example.test", password=self.password, name="Admin", role="ADMIN")
        self.staff = User.objects.create_user(email="staff@example.test", password=self.password, name="Staff")
        self.category = Category.objects.create(name="T-shirts")
        self.supplier = Supplier.objects.create(name="Demo supplier", lead_time=5)
        self.product = Product.objects.create(
            name="White T-shirt", category=self.category, supplier=self.supplier,
            unit_cost_fen=6000, current_stock=100, buffer_days=2,
            created_at=timezone.now() - timedelta(days=30),
        )

    def authorize(self, user=None):
        user = user or self.admin
        token = AccessToken.for_user(user)
        token["token_version"] = user.token_version
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return str(token)

    def movement(self, **overrides):
        payload = {"product_id": self.product.pk, "type": "SALE", "quantity": 10,
                   "transaction_date": timezone.localdate().isoformat()}
        payload.update(overrides)
        return self.client.post("/api/transactions", payload, format="json")


class AuthenticationTests(BackendTestCase):
    def test_f01_register_normalizes_email_and_stores_bcrypt(self):
        response = self.client.post("/api/auth/register", {
            "name": " New Staff ", "email": "NEW@example.test", "password": self.password,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(email="new@example.test")
        self.assertEqual((user.name, user.role), ("New Staff", "USER"))
        self.assertTrue(user.check_password(self.password))
        self.assertTrue(user.password.startswith("bcrypt_sha256$"))
        self.assertNotIn("password", response.data)

    def test_f02_email_duplicate_is_case_insensitive(self):
        response = self.client.post("/api/auth/register", {
            "name": "Duplicate", "email": "STAFF@example.test", "password": self.password,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), 2)

    def test_f03_login_returns_60_minute_token(self):
        response = self.client.post("/api/auth/login", {"email": "STAFF@example.test", "password": self.password}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        token = AccessToken(response.data["token"])
        self.assertEqual(token["exp"] - token["iat"], 3600)
        self.assertEqual(response.data["user"]["role"], "USER")

    def test_f04_unknown_email_and_wrong_password_are_401(self):
        for email, password in [(self.staff.email, "wrong"), ("absent@example.test", self.password)]:
            with self.subTest(email=email):
                response = self.client.post("/api/auth/login", {"email": email, "password": password}, format="json")
                self.assertEqual(response.status_code, 401, response.data)

    def test_f05_missing_invalid_and_expired_tokens_are_401(self):
        self.assertEqual(self.client.get("/api/products").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid")
        self.assertEqual(self.client.get("/api/products").status_code, 401)
        token = AccessToken.for_user(self.staff)
        token["token_version"] = 0
        token.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get("/api/products").status_code, 401)

    def test_f07_logout_revokes_multiple_tokens(self):
        first = self.authorize(self.staff)
        second = self.authorize(self.staff)
        self.assertEqual(self.client.post("/api/auth/logout", {}, format="json").status_code, 200)
        for token in [first, second]:
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
            self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_f22_registration_cannot_set_role_or_status(self):
        for field, value in [("role", "ADMIN"), ("is_active", True), ("id", 99)]:
            response = self.client.post("/api/auth/register", {
                "name": "New", "email": "new@example.test", "password": self.password, field: value,
            }, format="json")
            self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), 2)

    def test_blocked_user_cannot_login_or_reuse_token_after_unblock(self):
        old_token = self.authorize(self.staff)
        self.authorize()
        path = f"/api/admin/users/{self.staff.pk}"
        self.assertEqual(self.client.patch(path, {"is_active": False}, format="json").status_code, 200)
        self.assertEqual(self.client.post("/api/auth/login", {"email": self.staff.email, "password": self.password}, format="json").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {old_token}")
        self.assertEqual(self.client.get("/api/products").status_code, 401)
        self.authorize()
        self.client.patch(path, {"is_active": True}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {old_token}")
        self.assertEqual(self.client.get("/api/products").status_code, 401)


class ProfileAndRolesTests(BackendTestCase):
    def test_f06_staff_cannot_manage_catalog_or_accounts(self):
        self.authorize(self.staff)
        for path, payload in [
            ("/api/products", {}), ("/api/categories", {"name": "New"}),
            ("/api/suppliers", {"name": "New", "lead_time": 2}),
        ]:
            self.assertEqual(self.client.post(path, payload, format="json").status_code, 403)
        self.assertEqual(self.client.get("/api/admin/users").status_code, 403)
        self.assertEqual(self.client.patch(f"/api/admin/users/{self.admin.pk}", {"role": "USER"}, format="json").status_code, 403)

    def test_last_active_admin_is_protected(self):
        self.authorize()
        for changes in [{"role": "USER"}, {"is_active": False}]:
            self.assertEqual(self.client.patch(f"/api/admin/users/{self.admin.pk}", changes, format="json").status_code, 409)
        self.admin.refresh_from_db()
        self.assertEqual((self.admin.role, self.admin.is_active), ("ADMIN", True))

    def test_admin_can_manage_another_account_without_exposing_password(self):
        self.authorize()
        response = self.client.patch(f"/api/admin/users/{self.staff.pk}", {"role": "ADMIN"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["role"], "ADMIN")
        self.assertNotIn("password", response.data)
        self.assertTrue(all("password" not in user for user in self.client.get("/api/admin/users").data))

    def test_f26_name_persists_across_login_for_both_roles(self):
        for user in [self.staff, self.admin]:
            self.authorize(user)
            response = self.client.patch("/api/auth/me", {"name": " Updated Name "}, format="json")
            self.assertEqual(response.status_code, 200, response.data)
            self.client.post("/api/auth/logout", {}, format="json")
            response = self.client.post("/api/auth/login", {"email": user.email, "password": self.password}, format="json")
            self.assertEqual(response.data["user"]["name"], "Updated Name")
            self.assertEqual(response.data["user"]["role"], user.role)

    def test_f27_extra_fields_reject_entire_profile_update(self):
        self.authorize(self.staff)
        for field, value in [("id", self.admin.pk), ("role", "ADMIN"), ("email", "change@example.test"), ("status", False), ("is_active", False)]:
            response = self.client.patch("/api/auth/me", {"name": "Changed", field: value}, format="json")
            self.assertEqual(response.status_code, 400)
            self.staff.refresh_from_db()
            self.assertEqual(self.staff.name, "Staff")

    def test_f28_profile_name_boundaries(self):
        self.authorize(self.staff)
        for name, expected in [("   ", 400), ("x" * 81, 400), ("x" * 80, 200)]:
            self.assertEqual(self.client.patch("/api/auth/me", {"name": name}, format="json").status_code, expected)
        self.client.credentials()
        self.assertEqual(self.client.patch("/api/auth/me", {"name": "Name"}, format="json").status_code, 401)


class CatalogTests(BackendTestCase):
    def test_f08_category_full_crud(self):
        self.authorize()
        response = self.client.post("/api/categories", {"name": "Accessories"}, format="json")
        self.assertEqual(response.status_code, 201)
        path = f"/api/categories/{response.data['id']}"
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.patch(path, {"name": "Bags"}, format="json").data["name"], "Bags")
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_f09_supplier_full_crud_and_lead_validation(self):
        self.authorize()
        self.assertEqual(self.client.post("/api/suppliers", {"name": "Invalid", "lead_time": 0}, format="json").status_code, 400)
        response = self.client.post("/api/suppliers", {"name": "New supplier", "lead_time": 3}, format="json")
        self.assertEqual(response.status_code, 201)
        path = f"/api/suppliers/{response.data['id']}"
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.patch(path, {"name": "Updated"}, format="json").status_code, 200)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_f10_product_full_crud_and_edit_cannot_change_stock(self):
        self.authorize()
        response = self.client.post("/api/products", {
            "name": "Black T-shirt", "category_id": self.category.pk, "supplier_id": self.supplier.pk,
            "unit_cost_fen": 6000, "current_stock": 50, "buffer_days": 2,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        path = f"/api/products/{response.data['id']}"
        self.assertEqual(self.client.patch(path, {"name": "Updated", "current_stock": 999}, format="json").status_code, 400)
        self.assertEqual(self.client.get(path).data["name"], "Black T-shirt")
        self.assertEqual(self.client.patch(path, {"name": "Updated"}, format="json").status_code, 200)
        self.assertEqual(self.client.get(path).data["current_stock"], 50)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_f11_referenced_category_and_supplier_are_protected(self):
        self.authorize()
        for path in [f"/api/categories/{self.category.pk}", f"/api/suppliers/{self.supplier.pk}"]:
            self.assertEqual(self.client.delete(path).status_code, 409)
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_f12_search_and_filters(self):
        self.authorize(self.staff)
        self.assertEqual(len(self.client.get("/api/products?search=SHIRT").data), 1)
        self.assertEqual(self.client.get("/api/products?search=missing").data, [])
        self.assertEqual(len(self.client.get(f"/api/products?category_id={self.category.pk}&active=true").data), 1)
        self.assertEqual(self.client.get("/api/products?active=false").data, [])
        self.assertEqual(self.client.get("/api/products?active=maybe").status_code, 400)

    def test_f19_delete_product_with_history_deactivates(self):
        self.authorize()
        self.movement()
        response = self.client.delete(f"/api/products/{self.product.pk}")
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertFalse(self.product.active)
        self.assertEqual(Transaction.objects.count(), 1)

    def test_f23_f24_f25_both_roles_can_read_one_and_missing_returns_404(self):
        for user in [self.staff, self.admin]:
            self.authorize(user)
            for resource, pk in [("products", self.product.pk), ("categories", self.category.pk), ("suppliers", self.supplier.pk)]:
                self.assertEqual(self.client.get(f"/api/{resource}/{pk}").status_code, 200)
                self.assertEqual(self.client.get(f"/api/{resource}/99999").status_code, 404)


class TransactionTests(BackendTestCase):
    def test_f13_sale_and_f15_restock(self):
        self.authorize(self.staff)
        self.assertEqual(self.movement().status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_stock, 90)
        self.assertEqual(self.movement(type="RESTOCK", quantity=50).status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_stock, 140)
        self.assertEqual(Transaction.objects.count(), 2)

    def test_f14_overselling_changes_nothing(self):
        self.authorize(self.staff)
        self.assertEqual(self.movement(quantity=101).status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_stock, 100)
        self.assertFalse(Transaction.objects.exists())

    def test_f16_quantity_must_be_a_positive_json_integer(self):
        self.authorize(self.staff)
        for quantity in [0, -1, 1.5, True, "2", 1.0]:
            with self.subTest(quantity=quantity):
                self.assertEqual(self.movement(quantity=quantity).status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_stock, 100)
        self.assertFalse(Transaction.objects.exists())

    def test_inactive_and_missing_product_do_not_change_stock(self):
        self.authorize(self.staff)
        self.product.active = False
        self.product.save(update_fields=["active"])
        self.assertEqual(self.movement().status_code, 400)
        self.assertEqual(self.movement(product_id=99999).status_code, 404)
        self.assertFalse(Transaction.objects.exists())

    def test_f06_user_id_rejected_and_mine_filters_by_logged_in_user(self):
        self.authorize(self.staff)
        self.assertEqual(self.movement(user_id=self.admin.pk).status_code, 400)
        self.movement(quantity=1)
        self.authorize()
        self.movement(quantity=2)
        for user in [self.staff, self.admin]:
            self.authorize(user)
            rows = self.client.get("/api/transactions?mine=true").data
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["user_id"], user.pk)

    def test_saved_transactions_have_no_edit_or_delete_route(self):
        self.authorize()
        response = self.movement()
        for verb in [self.client.patch, self.client.delete]:
            self.assertEqual(verb(f"/api/transactions/{response.data['id']}", {}, format="json").status_code, 404)

    @override_settings(DEBUG=False)
    def test_nfr04_history_failure_rolls_back_stock_and_nfr08_returns_json_500(self):
        self.authorize(self.staff)
        with patch("inventory.services.Transaction.objects.create", side_effect=RuntimeError("private test diagnostic")):
            response = self.movement()
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.data, {"detail": "An unexpected server error occurred."})
        self.assertNotIn("private test diagnostic", response.content.decode())
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_stock, 100)
        self.assertFalse(Transaction.objects.exists())

    def test_nfr04_foreign_keys_and_quantity_constraints_are_enforced(self):
        for values in [{"product_id": 99999, "quantity": 1}, {"product_id": self.product.pk, "quantity": 0}]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Transaction.objects.create(user=self.staff, type="SALE", transaction_date=timezone.localdate(), **values)
                # SQLite FK checks can be deferred until transaction commit.
                from django.db import connection
                connection.check_constraints()
