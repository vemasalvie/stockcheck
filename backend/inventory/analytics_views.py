"""Django model adapters for Alvi's dashboard/simulator response builders."""
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from services.dashboard import build_dashboard, build_simulation

from .models import Category, Product, Supplier, Transaction
from .serializers import SimulationSerializer


def product_dictionary(product):
    return {
        "id": product.pk, "name": product.name, "category_id": product.category_id,
        "supplier_id": product.supplier_id, "unit_cost_fen": product.unit_cost_fen,
        "current_stock": product.current_stock, "buffer_days": product.buffer_days,
        "active": product.active,
        "created_at": timezone.localdate(product.created_at).isoformat(),
    }


def transaction_dictionaries():
    rows = list(Transaction.objects.values("product_id", "type", "quantity", "transaction_date"))
    for row in rows:
        row["transaction_date"] = row["transaction_date"].isoformat()
    return rows


class DashboardView(APIView):
    @transaction.atomic
    def get(self, request):
        # One consistent read snapshot, with no model writes. The small-shop
        # dataset is passed to the same pure builders exercised by Alvi's tests.
        result = build_dashboard(
            [product_dictionary(product) for product in Product.objects.all()],
            list(Category.objects.values("id", "name")),
            list(Supplier.objects.values("id", "name", "lead_time")),
            transaction_dictionaries(),
        )
        return Response(result)


class SimulateView(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = SimulationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        product = get_object_or_404(Product.objects.select_related("supplier"), pk=values["product_id"])
        if not product.active:
            raise ValidationError({"product_id": ["This product is inactive."]})
        supplier = {"id": product.supplier_id, "lead_time": product.supplier.lead_time}
        return Response(build_simulation(product_dictionary(product), supplier, transaction_dictionaries(), values))
