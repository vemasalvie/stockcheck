import logging

from django.db import IntegrityError, OperationalError
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class Conflict(APIException):
    status_code = 409
    default_detail = "This operation conflicts with existing data."


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        return response
    if isinstance(exc, ProtectedError):
        return Response({"detail": "This record is referenced and cannot be deleted."}, status=409)
    if isinstance(exc, IntegrityError):
        return Response({"detail": "This operation conflicts with existing data."}, status=409)
    if isinstance(exc, OperationalError) and "locked" in str(exc).lower():
        return Response({"detail": "The database is busy. Please retry."}, status=409)
    # No request bodies, passwords, tokens or tracebacks are returned or logged.
    logger.error("Unhandled API exception: %s", type(exc).__name__)
    return Response({"detail": "An unexpected server error occurred."}, status=500)


def bad_request(request, exception=None):
    return JsonResponse({"detail": "Bad request."}, status=400)


def permission_denied(request, exception=None):
    return JsonResponse({"detail": "Permission denied."}, status=403)


def not_found(request, exception=None):
    return JsonResponse({"detail": "Not found."}, status=404)


def server_error(request):
    return JsonResponse({"detail": "An unexpected server error occurred."}, status=500)
