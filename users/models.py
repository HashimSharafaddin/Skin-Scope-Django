import uuid

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin, Permission, Group
from django.db import models

# Create your models here.
from django.utils import timezone


class CustomUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, null=True, blank=True)
    mobile = models.CharField(max_length=15, unique=True, blank=False, editable=False)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    firebase_token = models.TextField(blank=True, null=True)  # Field name made lowercase.
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False, editable=False)
    is_superuser = models.BooleanField(default=False, editable=False)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='custom_user_updated_user_id_set')
    create_date = models.DateTimeField(auto_now_add=True, editable=False)
    update_date = models.DateTimeField(auto_now=False, editable=False, null=True, blank=True)

    USERNAME_FIELD = 'mobile'
    REQUIRED_FIELDS = ['mobile', 'username', 'password']

    def get_full_name(self):
        return self.first_name

    def has_perm(self, perm, obj=None):
        return self.is_staff

    def has_module_perms(self, app_label):
        return self.is_staff

    groups = models.ManyToManyField(
        Group,
        through='CustomUserGroup',
        related_name='custom_users_groups'  # Update this related_name
    )
    user_permissions = models.ManyToManyField(
        Permission,
        through='CustomUserPermission',
        related_name='custom_users_permissions'  # Update this related_name
    )

    def __str__(self):
        return self.first_name

    class Meta:
        db_table = 'users'


class CustomUserGroup(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='group_custom_users')

    class Meta:
        db_table = 'custom_user_group'


class CustomUserPermission(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='permission_user_custom')
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    class Meta:
        db_table = 'custom_user_permission'


class CustomUserToken(models.Model):
    key = models.CharField(max_length=40, primary_key=True)
    user = models.OneToOneField(CustomUser, related_name='custom_usr_auth_token', on_delete=models.CASCADE)
    created = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'custom_usr_token'
        verbose_name = 'custom Token'
        verbose_name_plural = 'custom Tokens'

    def generate_key(self):
        return uuid.uuid4().hex

    def save(self, *args, **kwargs):
        if not self.pk:
            try:
                # Try to retrieve the existing token for the user
                existing_token = self.user.auth_token
                existing_token.key = self.generate_key()
                existing_token.save()
                self.created = timezone.now()
            except CustomUserToken.DoesNotExist:
                # If the token doesn't exist, generate a new key for the new instance
                self.key = self.generate_key()
        else:
            self.delete()
            self.key = self.generate_key()
            self.created = timezone.now()

        super().save(*args, **kwargs)

