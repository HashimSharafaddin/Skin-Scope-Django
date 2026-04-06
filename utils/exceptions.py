from rest_framework import status
from rest_framework.views import exception_handler
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, NotAuthenticated
from rest_framework.response import Response

from utils.response_handler import get_response
from utils.app_constants import ErrorNumbers


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if isinstance(exc, AuthenticationFailed):
        return Response(get_response('Authentication failed', ErrorNumbers.auth_failed_error_no, {}), status=401)
    elif isinstance(exc, PermissionDenied):
        return Response(get_response('Permission denied', 403, {}), status=403)
    elif isinstance(exc, NotAuthenticated):
        return Response(get_response('user is not active', ErrorNumbers.auth_failed_error_no, {}), status=401)
    else:
        return response
