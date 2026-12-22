"""Exercise real localhost HTTP and restart persistence on a disposable database.

Run from repo root: .venv/Scripts/python.exe backend/verify_backend.py
Prints only verification metrics, never demo passwords, signing keys or tokens.
"""
import importlib.metadata
import json
import os
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

BACKEND = Path(__file__).resolve().parent
CREATE_FLAGS = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def command(environment, *arguments, expected=0):
    completed = subprocess.run([sys.executable, str(BACKEND / "manage.py"), *arguments],
                               cwd=BACKEND, env=environment, capture_output=True, text=True,
                               encoding="utf-8", creationflags=CREATE_FLAGS, timeout=60)
    if completed.returncode != expected:
        raise RuntimeError(f"Django command {arguments[0]} returned {completed.returncode}; expected {expected}.")
    return completed


def main():
    with tempfile.TemporaryDirectory(prefix="stockcheck-verify-") as temporary:
        database = Path(temporary) / "verification.sqlite3"
        password = secrets.token_urlsafe(24)
        environment = {**os.environ,
                       "DJANGO_SECRET_KEY": secrets.token_urlsafe(64),
                       "DEBUG": "True", "ALLOW_DEMO_SEED": "1",
                       "DEMO_ADMIN_EMAIL": "verify-admin@example.test",
                       "DEMO_ADMIN_PASSWORD": password,
                       "DEMO_ADMIN_NAME": "Verification administrator",
                       "STOCKCHECK_DB_PATH": str(database), "PYTHONDONTWRITEBYTECODE": "1"}
        command(environment, "migrate", "--noinput")
        command(environment, "seed_demo")
        # Rerunning the importer must refuse without duplicating or resetting rows.
        command(environment, "seed_demo", expected=1)
        with sqlite3.connect(database) as connection:
            assert connection.execute("SELECT sum(current_stock) FROM products").fetchone()[0] == 555
            assert connection.execute("SELECT count(*) FROM transactions").fetchone()[0] == 36
        connection.close()
        command(environment, "export_schema", "--output", str(Path(temporary) / "schema.sql"))
        with sqlite3.connect(":memory:") as connection:
            connection.executescript((Path(temporary) / "schema.sql").read_text(encoding="utf-8"))
            assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            for table in ["users", "categories", "suppliers", "products", "transactions"]:
                assert connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
        connection.close()

        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        opener = build_opener(ProxyHandler({}))
        base = f"http://127.0.0.1:{port}"

        def request(method, route, payload=None, token=None):
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            body = None if payload is None else json.dumps(payload).encode("utf-8")
            try:
                response = opener.open(Request(base + route, data=body, headers=headers, method=method), timeout=5)
            except HTTPError as error:
                response = error
            with response:
                content = response.read()
                return response.status, json.loads(content) if content else None

        def start_server():
            process = subprocess.Popen([sys.executable, str(BACKEND / "manage.py"), "runserver", f"127.0.0.1:{port}", "--noreload"],
                                       cwd=BACKEND, env={**environment, "DEBUG": "False"},
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, encoding="utf-8", creationflags=CREATE_FLAGS)
            try:
                for _ in range(100):
                    if process.poll() is not None:
                        output, _ = process.communicate(timeout=5)
                        raise RuntimeError("Verification server exited during startup: " + output[-2000:])
                    try:
                        if request("GET", "/api/products")[0] == 401:
                            return process
                    except (URLError, OSError):
                        pass
                    time.sleep(0.1)
                raise RuntimeError("Verification server did not start in time.")
            except BaseException:
                process.terminate()
                process.wait(timeout=10)
                raise

        def stop_server(process):
            process.terminate()
            process.wait(timeout=10)
            if process.stdout:
                process.stdout.close()

        process = start_server()
        try:
            status, login = request("POST", "/api/auth/login", {"email": environment["DEMO_ADMIN_EMAIL"], "password": password})
            assert status == 200
            admin_token = login["token"]
            status, dashboard = request("GET", "/api/dashboard", token=admin_token)
            assert status == 200 and dashboard["totals"]["total_units"] == 555
            assert dashboard["totals"]["total_value_fen"] == 2377500
            staff_password = secrets.token_urlsafe(24)
            assert request("POST", "/api/auth/register", {"name": "Verification staff", "email": "verify-staff@example.test", "password": staff_password})[0] == 201
            status, login = request("POST", "/api/auth/login", {"email": "verify-staff@example.test", "password": staff_password})
            assert status == 200
            staff_token = login["token"]
            assert request("GET", "/api/admin/users", token=staff_token)[0] == 403
            assert request("GET", "/api/admin/users", token=admin_token)[0] == 200
            assert request("PATCH", "/api/auth/me", {"name": "Renamed staff"}, staff_token)[0] == 200
            movement = {"product_id": 1, "type": "SALE", "quantity": 2, "transaction_date": "2026-12-20"}
            assert request("POST", "/api/transactions", movement, staff_token)[0] == 201
            assert request("GET", "/api/products/1", token=staff_token)[1]["current_stock"] == 98
            movement["type"] = "RESTOCK"
            assert request("POST", "/api/transactions", movement, staff_token)[0] == 201
            assert request("GET", "/api/products/1", token=staff_token)[1]["current_stock"] == 100
            assert len(request("GET", "/api/transactions?mine=true", token=staff_token)[1]) == 2
            movement.update(type="SALE", quantity=101)
            assert request("POST", "/api/transactions", movement, staff_token)[0] == 400
            timings = []
            for _ in range(5):
                start = time.perf_counter()
                status, simulation = request("POST", "/api/simulate", {"product_id": 1, "lead_time": 8}, staff_token)
                timings.append(round((time.perf_counter() - start) * 1000, 2))
                assert status == 200 and simulation["saved"] is False
            assert max(timings) < 1000
            before_restart = request("GET", "/api/transactions", token=admin_token)[1]
            assert len(before_restart) == 38
        finally:
            stop_server(process)

        process = start_server()
        try:
            assert request("GET", "/api/products/1", token=admin_token)[1]["current_stock"] == 100
            assert request("GET", "/api/transactions", token=admin_token)[1] == before_restart
            assert request("GET", "/api/auth/me", token=staff_token)[1]["name"] == "Renamed staff"
            assert request("POST", "/api/auth/logout", {}, staff_token)[0] == 200
            assert request("GET", "/api/products", token=staff_token)[0] == 401
        finally:
            stop_server(process)
        return {"result": "PASS", "python": sys.version.split()[0],
                "django": importlib.metadata.version("Django"), "seed_units": 555,
                "history_after_sale_and_restock": 38, "restart_persistence": "PASS",
                "schema_roundtrip": "PASS", "seed_rerun_no_duplicates": "PASS",
                "simulation_request_ms": timings, "second_laptop": "NOT TESTED",
                "python_3_13": "NOT TESTED", "browser_pages_and_offline": "NOT TESTED"}


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
