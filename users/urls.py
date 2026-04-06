
from django.urls import path, include
from . import views

urlpatterns = [
    path('register', views.register_user),
    path('checkLogin', views.check_login),
    path('editUserData', views.edit_user_data),
    path('uploadProfileImage', views.upload_profile_image),
]
