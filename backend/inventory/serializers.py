import math
from collections.abc import Mapping

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import MAX_INTEGER, Category, Product, Supplier, Transaction, User


class StrictFieldsMixin:
    """Reject unknown and read-only input instead of silently dropping it."""

    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            raise serializers.ValidationError({"detail": "Expected a JSON object."})
        writable = {name for name, field in self.fields.items() if not field.read_only}
        extra = set(data) - writable
        if extra:
            raise serializers.ValidationError({name: ["This field is not allowed."] for name in sorted(extra)})
        return super().to_internal_value(data)


class StrictSerializer(StrictFieldsMixin, serializers.Serializer):
    pass


class StrictModelSerializer(StrictFieldsMixin, serializers.ModelSerializer):
    pass


class WholeNumberField(serializers.IntegerField):
    def __init__(self, **kwargs):
        kwargs.setdefault("max_value", MAX_INTEGER)
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        if type(data) is not int:
            self.fail("invalid")
        return super().to_internal_value(data)


class JSONBooleanField(serializers.BooleanField):
    def to_internal_value(self, data):
        if type(data) is not bool:
            self.fail("invalid", input=data)
        return super().to_internal_value(data)


class FiniteNumberField(serializers.FloatField):
    def to_internal_value(self, data):
        if type(data) not in (int, float):
            self.fail("invalid")
        try:
            value = super().to_internal_value(data)
        except OverflowError:
            self.fail("invalid")
        if not math.isfinite(value):
            self.fail("invalid")
        return value


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "is_active"]
        read_only_fields = fields


class ProfileSerializer(StrictModelSerializer):
    name = serializers.CharField(max_length=80, min_length=1, trim_whitespace=True)

    class Meta:
        model = User
        fields = ["id", "name", "email", "role"]
        read_only_fields = ["id", "email", "role"]


class RegisterSerializer(StrictSerializer):
    name = serializers.CharField(max_length=80, min_length=1, trim_whitespace=True)
    email = serializers.EmailField(max_length=100)
    password = serializers.CharField(min_length=8, max_length=4096, trim_whitespace=False, write_only=True)

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(StrictSerializer):
    email = serializers.EmailField(max_length=100)
    password = serializers.CharField(max_length=4096, trim_whitespace=False, write_only=True)


class CategorySerializer(StrictModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]
        read_only_fields = ["id"]


class SupplierSerializer(StrictModelSerializer):
    lead_time = WholeNumberField(min_value=1)

    class Meta:
        model = Supplier
        fields = ["id", "name", "contact", "lead_time"]
        read_only_fields = ["id"]


class ProductSerializer(StrictModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(source="category", queryset=Category.objects.all(), pk_field=WholeNumberField(min_value=1))
    supplier_id = serializers.PrimaryKeyRelatedField(source="supplier", queryset=Supplier.objects.all(), pk_field=WholeNumberField(min_value=1))
    unit_cost_fen = WholeNumberField(min_value=0)
    current_stock = WholeNumberField(min_value=0)
    buffer_days = WholeNumberField(min_value=0, required=False)
    active = JSONBooleanField(required=False)

    class Meta:
        model = Product
        fields = ["id", "name", "category_id", "supplier_id", "unit_cost_fen", "current_stock", "buffer_days", "active", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["current_stock"].read_only = True
        return fields


class MovementInputSerializer(StrictSerializer):
    product_id = WholeNumberField(min_value=1)
    type = serializers.ChoiceField(choices=["SALE", "RESTOCK"])
    quantity = WholeNumberField(min_value=1)
    transaction_date = serializers.DateField()


class TransactionSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)

    class Meta:
        model = Transaction
        fields = ["id", "product_id", "product_name", "user_id", "user_name", "type", "quantity", "transaction_date", "created_at"]
        read_only_fields = fields


class UserUpdateSerializer(StrictSerializer):
    role = serializers.ChoiceField(choices=["USER", "ADMIN"], required=False)
    is_active = JSONBooleanField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Send role or is_active.")
        return attrs


class SimulationSerializer(StrictSerializer):
    product_id = WholeNumberField(min_value=1)
    demand_change_percent = FiniteNumberField(min_value=-100, max_value=1000, default=0)
    lead_time = WholeNumberField(min_value=1, max_value=365, required=False)
    current_stock = WholeNumberField(min_value=0, required=False)
    buffer_days = WholeNumberField(min_value=0, max_value=365, required=False)
