import os
import secrets
import tempfile
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase, override_settings

from config.environment import load_environment
from inventory.models import User


@override_settings(PASSWORD_HASHERS=["inventory.tests.hashers.FastBCryptSHA256PasswordHasher"])
class SeedControlTests(TestCase):
    def test_both_demo_flags_are_required(self):
        for debug, allowed in [(False, False), (False, True), (True, False)]:
            with self.subTest(debug=debug, allowed=allowed), override_settings(DEBUG=debug, ALLOW_DEMO_SEED=allowed):
                with self.assertRaises(CommandError):
                    call_command("seed_demo", stdout=StringIO())
                self.assertFalse(User.objects.exists())

    @override_settings(DEBUG=True, ALLOW_DEMO_SEED=True)
    def test_missing_environment_credentials_leave_database_empty(self):
        with patch.dict(os.environ, {"DEMO_ADMIN_EMAIL": "", "DEMO_ADMIN_PASSWORD": ""}):
            with self.assertRaises(CommandError):
                call_command("seed_demo", stdout=StringIO())
        self.assertFalse(User.objects.exists())

    @override_settings(DEBUG=True, ALLOW_DEMO_SEED=True)
    def test_seed_reads_admin_identity_from_environment(self):
        password = secrets.token_urlsafe(24)
        with patch.dict(os.environ, {"DEMO_ADMIN_EMAIL": "env@example.test", "DEMO_ADMIN_PASSWORD": password, "DEMO_ADMIN_NAME": "Environment Admin"}):
            call_command("seed_demo", stdout=StringIO())
        user = User.objects.get(email="env@example.test")
        self.assertEqual((user.name, user.role), ("Environment Admin", "ADMIN"))
        self.assertTrue(user.check_password(password))

    def test_sqlite_foreign_keys_are_enabled(self):
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA foreign_keys")
            self.assertEqual(cursor.fetchone()[0], 1)


class EnvironmentFileTests(TestCase):
    def test_literal_values_and_process_precedence(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / ".env"
            path.write_text("# comment\nEXAMPLE_SETTING='value # literal'\nEXAMPLE_EXISTING=file\n", encoding="utf-8")
            with patch.dict(os.environ, {"EXAMPLE_EXISTING": "process"}):
                load_environment(path)
                self.assertEqual(os.environ["EXAMPLE_SETTING"], "value # literal")
                self.assertEqual(os.environ["EXAMPLE_EXISTING"], "process")
