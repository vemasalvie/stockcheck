"""Import the team's final-stock snapshot once, without replaying its sales."""
import json
import os
from datetime import date, datetime, time, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from inventory.models import Category, Product, Supplier, Transaction, User


class Command(BaseCommand):
    help = "Load synthetic database/seed_data.json into an empty database. Never replays sales."

    def add_arguments(self, parser):
        parser.add_argument("--file", type=Path, default=Path(__file__).resolve().parents[4] / "database" / "seed_data.json")

    def handle(self, *args, **options):
        if not settings.DEBUG or not settings.ALLOW_DEMO_SEED:
            raise CommandError("Demo seeding requires DEBUG=True and ALLOW_DEMO_SEED=1.")
        try:
            self.load_seed(options)
        except (OSError, ValueError, KeyError, TypeError, ValidationError) as exc:
            raise CommandError(f"Invalid seed input ({type(exc).__name__}); no seed data was committed.") from exc

    def load_seed(self, options):
        if any(model.objects.exists() for model in (User, Category, Supplier, Product, Transaction)):
            raise CommandError("Seed refused: the database must be empty. Existing accounts and stock were not changed.")
        payload = json.loads(options["file"].read_text(encoding="utf-8"))
        start = date.fromisoformat(payload["history_window"]["start"])
        end = date.fromisoformat(payload["history_window"]["end"])
        if payload["history_window"]["days"] != 7 or end - start != timedelta(days=6):
            raise CommandError("Seed history_window must contain exactly seven days.")
        email = os.environ.get("DEMO_ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("DEMO_ADMIN_PASSWORD", "")
        name = os.environ.get("DEMO_ADMIN_NAME", "Demo administrator").strip()
        if not email or not password:
            raise CommandError("Set DEMO_ADMIN_EMAIL and DEMO_ADMIN_PASSWORD in the local environment.")
        validate_email(email)
        if len(email) > 100:
            raise CommandError("Demo admin email must be at most 100 characters.")
        validate_password(password)
        created_at = timezone.make_aware(datetime.combine(start - timedelta(days=1), time.min))
        with transaction.atomic():
            # Recheck after obtaining SQLite's IMMEDIATE write lock.
            if any(model.objects.exists() for model in (User, Category, Supplier, Product, Transaction)):
                raise CommandError("Seed refused: the database is no longer empty.")
            admin = User(email=email, name=name, role="ADMIN")
            admin.set_password(password)
            admin.full_clean()
            admin.save()
            for row in payload["categories"]:
                category = Category(**row)
                category.full_clean()
                category.save(force_insert=True)
            for row in payload["suppliers"]:
                supplier = Supplier(**row)
                supplier.full_clean()
                supplier.save(force_insert=True)
            for row in payload["products"]:
                product = Product(**row, created_at=created_at)
                product.full_clean()
                product.save(force_insert=True)
            for row in payload["transactions"]:
                movement = Transaction(**row, user=admin)
                movement.full_clean()
                if not start <= movement.transaction_date <= end:
                    raise CommandError("A seed transaction falls outside the declared window.")
                # Historical movements are already included in current_stock.
                # Save history directly; do not call record_movement().
                movement.save(force_insert=True)
        self.stdout.write(self.style.SUCCESS("Synthetic demo loaded. Password was not printed. Do not run seed_demo again."))
