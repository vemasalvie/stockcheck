from django.urls import path

from . import analytics_views, views

urlpatterns = [
    path("auth/register", views.RegisterView.as_view(), name="register"),
    path("auth/login", views.LoginView.as_view(), name="login"),
    path("auth/logout", views.LogoutView.as_view(), name="logout"),
    path("auth/me", views.ProfileView.as_view(), name="profile"),
    path("products", views.ProductListView.as_view(), name="product-list"),
    path("products/<int:pk>", views.ProductDetailView.as_view(), name="product-detail"),
    path("categories", views.CategoryListView.as_view(), name="category-list"),
    path("categories/<int:pk>", views.CategoryDetailView.as_view(), name="category-detail"),
    path("suppliers", views.SupplierListView.as_view(), name="supplier-list"),
    path("suppliers/<int:pk>", views.SupplierDetailView.as_view(), name="supplier-detail"),
    path("transactions", views.TransactionListView.as_view(), name="transactions"),
    path("admin/users", views.UserListView.as_view(), name="user-list"),
    path("admin/users/<int:pk>", views.UserDetailView.as_view(), name="user-detail"),
    path("dashboard", analytics_views.DashboardView.as_view(), name="dashboard"),
    path("simulate", analytics_views.SimulateView.as_view(), name="simulate"),
]
