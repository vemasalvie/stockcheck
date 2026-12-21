from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

from .models import Category, Product, Supplier, Transaction, User
from .permissions import CatalogPermission, IsAdmin
from .serializers import (
    CategorySerializer, LoginSerializer, MovementInputSerializer, ProductSerializer,
    ProfileSerializer, RegisterSerializer, SupplierSerializer, TransactionSerializer,
    UserSerializer, UserUpdateSerializer,
)
from .services import record_movement, update_account


def query_integer(request, name):
    raw = request.query_params.get(name)
    if raw is None:
        return None
    if len(raw) > 10 or not raw.isascii() or not raw.isdecimal() or not 1 <= int(raw) <= 2_147_483_647:
        raise ValidationError({name: ["Use a positive integer."]})
    return int(raw)


def query_boolean(request, name):
    raw = request.query_params.get(name)
    if raw is None:
        return None
    if raw not in ("true", "false"):
        raise ValidationError({name: ["Use true or false."]})
    return raw == "true"


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                user = serializer.save()
        except IntegrityError:
            raise ValidationError({"email": ["An account with this email already exists."]})
        return Response(ProfileSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get_authenticate_header(self, request):
        return "Bearer"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        credentials = serializer.validated_data
        user = authenticate(request=request, email=credentials["email"].strip().lower(), password=credentials["password"])
        if user is None:
            raise AuthenticationFailed("Invalid email or password.")
        with transaction.atomic():
            user = User.objects.get(pk=user.pk)
            if not user.is_active:
                raise AuthenticationFailed("Invalid email or password.")
            token = AccessToken.for_user(user)
            token["token_version"] = user.token_version
            User.objects.filter(pk=user.pk).update(last_login=timezone.now())
        return Response({"token": str(token), "expires_in": 3600, "user": ProfileSerializer(user).data})


class LogoutView(APIView):
    def post(self, request):
        if request.data:
            raise ValidationError({"detail": "Logout does not accept any fields."})
        User.objects.filter(pk=request.user.pk).update(token_version=F("token_version") + 1)
        return Response({"detail": "Logged out."})


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user

    def patch(self, request, *args, **kwargs):
        if "name" not in request.data:
            raise ValidationError({"name": ["This field is required."]})
        return super().patch(request, *args, **kwargs)


class CatalogListCreateView(generics.ListCreateAPIView):
    permission_classes = [CatalogPermission]
    http_method_names = ["get", "post", "head", "options"]


class CatalogDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [CatalogPermission]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class CategoryListView(CatalogListCreateView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class CategoryDetailView(CatalogDetailView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class SupplierListView(CatalogListCreateView):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer


class SupplierDetailView(CatalogDetailView):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer


class ProductListView(CatalogListCreateView):
    serializer_class = ProductSerializer

    def get_queryset(self):
        products = Product.objects.select_related("category", "supplier").all()
        search = self.request.query_params.get("search", "").strip()
        if search:
            products = products.filter(name__icontains=search)
        category_id = query_integer(self.request, "category_id")
        if category_id is not None:
            products = products.filter(category_id=category_id)
        active = query_boolean(self.request, "active")
        if active is not None:
            products = products.filter(active=active)
        return products


class ProductDetailView(CatalogDetailView):
    queryset = Product.objects.select_related("category", "supplier").all()
    serializer_class = ProductSerializer

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        if product.transactions.exists():
            product.active = False
            product.save(update_fields=["active"])
            return Response(ProductSerializer(product).data)
        product.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TransactionListView(APIView):
    def get(self, request):
        movements = Transaction.objects.select_related("product", "user").all()
        product_id = query_integer(request, "product_id")
        if product_id is not None:
            movements = movements.filter(product_id=product_id)
        if query_boolean(request, "mine"):
            movements = movements.filter(user=request.user)
        return Response(TransactionSerializer(movements, many=True).data)

    def post(self, request):
        serializer = MovementInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        movement = record_movement(user=request.user, **serializer.validated_data)
        return Response(TransactionSerializer(movement).data, status=status.HTTP_201_CREATED)


class UserListView(generics.ListAPIView):
    permission_classes = [IsAdmin]
    queryset = User.objects.order_by("id")
    serializer_class = UserSerializer


class UserDetailView(APIView):
    permission_classes = [IsAdmin]

    def patch(self, request, pk):
        get_object_or_404(User, pk=pk)
        serializer = UserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = update_account(user_id=pk, changes=serializer.validated_data)
        return Response(UserSerializer(user).data)
