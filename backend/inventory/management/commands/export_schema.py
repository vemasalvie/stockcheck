"""Export SQLite DDL only; never exports rows, credentials or signing keys."""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Export the migrated SQLite schema to database/schema.sql (no data)."

    def add_arguments(self, parser):
        parser.add_argument("--output", type=Path, default=settings.BASE_DIR.parent / "database" / "schema.sql")

    def handle(self, *args, **options):
        if connection.vendor != "sqlite":
            raise CommandError("This command is for the project's SQLite database.")
        required = {"users", "categories", "suppliers", "products", "transactions"}
        if not required <= set(connection.introspection.table_names()):
            raise CommandError("Run migrations before exporting the schema.")
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA foreign_keys")
            if cursor.fetchone()[0] != 1:
                raise CommandError("SQLite foreign-key enforcement is not enabled.")
            cursor.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL "
                           "AND name NOT LIKE 'sqlite_%' AND type IN ('table','index','trigger') "
                           "ORDER BY CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END, name")
            statements = [row[0].rstrip(";") + ";" for row in cursor.fetchall()]
        schema = "-- StockCheck: five domain tables plus Django infrastructure; DDL only.\n"
        schema += "PRAGMA foreign_keys=ON;\nBEGIN TRANSACTION;\n" + "\n\n".join(statements) + "\nCOMMIT;\n"
        output = options["output"].resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(schema, encoding="utf-8", newline="\n")
        self.stdout.write(self.style.SUCCESS(f"Exported schema to {output.name}; foreign_keys=1."))
