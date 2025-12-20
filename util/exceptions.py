from rest_framework import status
from rest_framework.views import exception_handler
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, APIException, NotAuthenticated
from django.http import JsonResponse
from util.response_handler import getResponse
from util.app_constants import ErrorNumbers
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if isinstance(exc, AuthenticationFailed):
        # return JsonResponse({'error': 'Authentication failed'}, status=401)
        return Response(getResponse('Authentication failed', ErrorNumbers.auth_failed_error_no, {}), status=401)
    elif isinstance(exc, PermissionDenied):
        return Response(getResponse('Permission denied', 403, {}), status=403)
    elif isinstance(exc, NotAuthenticated):
        return Response(getResponse('user is not active', ErrorNumbers.auth_failed_error_no, {}), status=401)
    else:
        return response
