from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError

from .exceptions import Conflict
from .models import MAX_INTEGER, Product, Transaction, User


@transaction.atomic
def record_movement(*, user, product_id, type, quantity, transaction_date):
    product = get_object_or_404(Product, pk=product_id)
    if not product.active:
        raise ValidationError({"product_id": ["This product is inactive."]})
    products = Product.objects.filter(pk=product_id, active=True)
    if type == "SALE":
        changed = products.filter(current_stock__gte=quantity).update(current_stock=F("current_stock") - quantity)
        error = "Quantity exceeds current stock."
    else:
        changed = products.filter(current_stock__lte=MAX_INTEGER - quantity).update(current_stock=F("current_stock") + quantity)
        error = "The resulting stock is too large."
    if not changed:
        raise ValidationError({"quantity": [error]})
    # The stock UPDATE and history INSERT share one atomic transaction. An
    # exception in the INSERT must roll back the UPDATE, never leave half a sale.
    return Transaction.objects.create(
        product=product, user=user, type=type, quantity=quantity,
        transaction_date=transaction_date,
    )


@transaction.atomic
def update_account(*, user_id, changes):
    user = get_object_or_404(User, pk=user_id)
    role = changes.get("role", user.role)
    active = changes.get("is_active", user.is_active)
    if user.role == "ADMIN" and user.is_active and (role != "ADMIN" or not active):
        if not User.objects.filter(role="ADMIN", is_active=True).exclude(pk=user.pk).exists():
            raise Conflict("The last active administrator cannot be demoted or blocked.")
    if role != user.role or active != user.is_active:
        user.role = role
        user.is_active = active
        # Bumping on status/role changes also prevents old tokens reviving if a
        # blocked account is later unblocked.
        user.token_version = F("token_version") + 1
        user.save(update_fields=["role", "is_active", "token_version"])
        user.refresh_from_db()
    return user
