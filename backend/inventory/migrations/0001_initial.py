import django.core.validators
import django.db.models.deletion
import django.db.models.functions.text
import django.utils.timezone
from django.db import migrations, models

import inventory.models


class Migration(migrations.Migration):
    initial = True
    dependencies = [("auth", "0012_alter_user_first_name_max_length")]

    operations = [
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("password", models.CharField(max_length=128, verbose_name="password")),
                ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
                ("is_superuser", models.BooleanField(default=False, help_text="Designates that this user has all permissions without explicitly assigning them.", verbose_name="superuser status")),
                ("first_name", models.CharField(blank=True, max_length=150, verbose_name="first name")),
                ("last_name", models.CharField(blank=True, max_length=150, verbose_name="last name")),
                ("is_staff", models.BooleanField(default=False, help_text="Designates whether the user can log into this admin site.", verbose_name="staff status")),
                ("is_active", models.BooleanField(default=True, help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.", verbose_name="active")),
                ("date_joined", models.DateTimeField(default=django.utils.timezone.now, verbose_name="date joined")),
                ("email", models.EmailField(max_length=100, unique=True)),
                ("name", models.CharField(max_length=80)),
                ("role", models.CharField(choices=[("USER", "USER"), ("ADMIN", "ADMIN")], default="USER", max_length=5)),
                ("token_version", models.PositiveIntegerField(default=0)),
                ("groups", models.ManyToManyField(blank=True, help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.", related_name="user_set", related_query_name="user", to="auth.group", verbose_name="groups")),
                ("user_permissions", models.ManyToManyField(blank=True, help_text="Specific permissions for this user.", related_name="user_set", related_query_name="user", to="auth.permission", verbose_name="user permissions")),
            ],
            options={"db_table": "users", "constraints": [
                models.UniqueConstraint(django.db.models.functions.text.Lower("email"), name="user_email_case_insensitive"),
                models.CheckConstraint(condition=models.Q(role__in=["USER", "ADMIN"]), name="user_valid_role"),
                models.CheckConstraint(condition=~models.Q(name=""), name="user_nonempty_name"),
            ]},
            managers=[("objects", inventory.models.UserManager())],
        ),
        migrations.CreateModel(
            name="Category",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=80, unique=True)),
            ],
            options={"db_table": "categories", "ordering": ["id"], "constraints": [models.CheckConstraint(condition=~models.Q(name=""), name="category_nonempty_name")]},
        ),
        migrations.CreateModel(
            name="Supplier",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("contact", models.CharField(blank=True, default="", max_length=120)),
                ("lead_time", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(2147483647)])),
            ],
            options={"db_table": "suppliers", "ordering": ["id"], "constraints": [
                models.CheckConstraint(condition=models.Q(lead_time__gte=1), name="supplier_positive_lead"),
                models.CheckConstraint(condition=~models.Q(name=""), name="supplier_nonempty_name"),
            ]},
        ),
        migrations.CreateModel(
            name="Product",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("unit_cost_fen", models.PositiveIntegerField(validators=[django.core.validators.MaxValueValidator(2147483647)])),
                ("current_stock", models.PositiveIntegerField(validators=[django.core.validators.MaxValueValidator(2147483647)])),
                ("buffer_days", models.PositiveIntegerField(default=0, validators=[django.core.validators.MaxValueValidator(2147483647)])),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("category", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="products", to="inventory.category")),
                ("supplier", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="products", to="inventory.supplier")),
            ],
            options={"db_table": "products", "ordering": ["id"], "constraints": [models.CheckConstraint(condition=~models.Q(name=""), name="product_nonempty_name")]},
        ),
        migrations.CreateModel(
            name="Transaction",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("type", models.CharField(choices=[("SALE", "SALE"), ("RESTOCK", "RESTOCK")], max_length=7)),
                ("quantity", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(2147483647)])),
                ("transaction_date", models.DateField()),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transactions", to="inventory.product")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transactions", to="inventory.user")),
            ],
            options={"db_table": "transactions", "ordering": ["-transaction_date", "-created_at", "-id"],
                     "indexes": [models.Index(fields=["product", "transaction_date"], name="movement_product_date")],
                     "constraints": [
                         models.CheckConstraint(condition=models.Q(quantity__gte=1), name="transaction_positive_quantity"),
                         models.CheckConstraint(condition=models.Q(type__in=["SALE", "RESTOCK"]), name="transaction_valid_type"),
                     ]},
        ),
    ]
