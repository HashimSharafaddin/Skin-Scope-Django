from django.contrib.auth.backends import BaseBackend

from users.models import CustomUser


class CustomUserBackend(BaseBackend):
    def authenticate(self, request, username=None, password=None):
        try:
            user = CustomUser.objects.filter(email=username).first()
            if user is not None:
                if user.check_password(password):
                    return user
                else:
                    return None
        except CustomUser.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return CustomUser.objects.get(pk=user_id)
        except CustomUser.DoesNotExist:
            return None
