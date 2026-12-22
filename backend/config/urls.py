from django.urls import include, path, re_path

from inventory.exceptions import not_found

urlpatterns = [path("api/", include("inventory.urls")), re_path(r"^.*$", not_found)]
handler400 = "inventory.exceptions.bad_request"
handler403 = "inventory.exceptions.permission_denied"
handler404 = "inventory.exceptions.not_found"
handler500 = "inventory.exceptions.server_error"
