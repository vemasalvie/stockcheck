from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

MAX_INTEGER = 2_147_483_647


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("An email is required.")
        user = self.model(email=email.strip().lower(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "ADMIN")
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError("A superuser must have the Django staff and superuser flags.")
        if extra_fields["role"] != "ADMIN":
            raise ValueError("A superuser must have role ADMIN.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(max_length=100, unique=True)
    name = models.CharField(max_length=80)
    role = models.CharField(max_length=5, choices=[("USER", "USER"), ("ADMIN", "ADMIN")], default="USER")
    token_version = models.PositiveIntegerField(default=0)
    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        db_table = "users"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="user_email_case_insensitive"),
            models.CheckConstraint(condition=models.Q(role__in=["USER", "ADMIN"]), name="user_valid_role"),
            models.CheckConstraint(condition=~models.Q(name=""), name="user_nonempty_name"),
        ]


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        db_table = "categories"
        ordering = ["id"]
        constraints = [models.CheckConstraint(condition=~models.Q(name=""), name="category_nonempty_name")]


class Supplier(models.Model):
    name = models.CharField(max_length=100)
    contact = models.CharField(max_length=120, blank=True, default="")
    lead_time = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(MAX_INTEGER)])

    class Meta:
        db_table = "suppliers"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(lead_time__gte=1), name="supplier_positive_lead"),
            models.CheckConstraint(condition=~models.Q(name=""), name="supplier_nonempty_name"),
        ]


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=100)
    unit_cost_fen = models.PositiveIntegerField(validators=[MaxValueValidator(MAX_INTEGER)])
    current_stock = models.PositiveIntegerField(validators=[MaxValueValidator(MAX_INTEGER)])
    buffer_days = models.PositiveIntegerField(default=0, validators=[MaxValueValidator(MAX_INTEGER)])
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "products"
        ordering = ["id"]
        constraints = [models.CheckConstraint(condition=~models.Q(name=""), name="product_nonempty_name")]


class Transaction(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="transactions")
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="transactions")
    type = models.CharField(max_length=7, choices=[("SALE", "SALE"), ("RESTOCK", "RESTOCK")])
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(MAX_INTEGER)])
    transaction_date = models.DateField()
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "transactions"
        ordering = ["-transaction_date", "-created_at", "-id"]
        indexes = [models.Index(fields=["product", "transaction_date"], name="movement_product_date")]
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="transaction_positive_quantity"),
            models.CheckConstraint(condition=models.Q(type__in=["SALE", "RESTOCK"]), name="transaction_valid_type"),
        ]
