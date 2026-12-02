from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    RoleBasedLoginView,
    AdminLoginView,
    admin_profile,
    my_profile,
    SecurePasswordChangeView,
    receptionist_create,
    receptionist_list,
    receptionist_update,
    signup_view,
)

urlpatterns = [
    path('signup/', signup_view, name='signup'),
    path('login/', RoleBasedLoginView.as_view(), name='login'),
    path('admin-login/', AdminLoginView.as_view(), name='admin_login'),
    path('admin-profile/', admin_profile, name='admin_profile'),
    path('profile/', my_profile, name='my_profile'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/password/', SecurePasswordChangeView.as_view(), name='password_change'),
    path('manage/receptionists/', receptionist_list, name='receptionist_list'),
    path('manage/receptionists/add/', receptionist_create, name='receptionist_create'),
    path('manage/receptionists/<int:pk>/edit/', receptionist_update, name='receptionist_update'),
]
