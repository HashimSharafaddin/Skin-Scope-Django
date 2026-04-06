from rest_framework import authentication
from rest_framework import exceptions

from users.models import CustomUserToken


class BearerTokenAuthentication(authentication.BaseAuthentication):
    """Authenticate using Authorization: Bearer <token> header. No expiry; valid until user re-logs in."""

    keyword = 'Bearer'

    def authenticate(self, request):
        raw = authentication.get_authorization_header(request)
        if not raw:
            # No header: anonymous — let public views work (register/login).
            return None
        try:
            auth_header = raw.decode('utf-8', errors='replace')
        except Exception:
            return None
        if not auth_header.startswith(self.keyword + ' '):
            # e.g. Basic auth — not our scheme
            return None

        token_key = auth_header[len(self.keyword) :].strip()
        if not token_key:
            raise exceptions.AuthenticationFailed('Invalid or missing token')

        try:
            token = CustomUserToken.objects.select_related('user').get(key=token_key)
        except CustomUserToken.DoesNotExist:
            raise exceptions.AuthenticationFailed('Invalid or missing token')

        user = token.user
        if not user.is_active:
            raise exceptions.AuthenticationFailed('User is inactive')

        return (user, token)
