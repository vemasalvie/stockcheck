from .test_api import BackendTestCase


class ProtectedRouteTests(BackendTestCase):
    def test_all_24_protected_operations_require_a_token(self):
        operations = [
            ("post", "/api/auth/logout"), ("get", "/api/auth/me"), ("patch", "/api/auth/me"),
            ("get", "/api/transactions"), ("post", "/api/transactions"),
            ("get", "/api/admin/users"), ("patch", f"/api/admin/users/{self.staff.pk}"),
            ("get", "/api/dashboard"), ("post", "/api/simulate"),
        ]
        for resource, pk in [("products", self.product.pk), ("categories", self.category.pk), ("suppliers", self.supplier.pk)]:
            operations.extend([
                ("get", f"/api/{resource}"), ("post", f"/api/{resource}"),
                ("get", f"/api/{resource}/{pk}"), ("patch", f"/api/{resource}/{pk}"),
                ("delete", f"/api/{resource}/{pk}"),
            ])
        self.assertEqual(len(operations), 24)
        for method, path in operations:
            with self.subTest(method=method, path=path):
                response = getattr(self.client, method)(path, {}, format="json")
                self.assertEqual(response.status_code, 401, response.data)

    def test_trailing_slash_is_not_redirected_and_error_is_json(self):
        self.authorize()
        response = self.client.get("/api/products/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Not found."})
