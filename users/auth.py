from django.contrib.auth.backends import BaseBackend
from django.db.models import Q

from users.models import CustomUser


class CustomUserBackend(BaseBackend):
    def authenticate(self, request, mobile=None, password=None):
        try:
            filter_conditions = (Q(mobile=mobile) | Q(email=mobile))
            user = CustomUser.objects.filter(filter_conditions).first()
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
