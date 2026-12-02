from django.http import HttpResponseForbidden

from .access import role_for_user
from .models import UserProfile


class AdminAreaRoleMiddleware:
    """Keep Receptionist accounts out of Django's built-in admin URL space."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/admin/') and request.user.is_authenticated:
            if role_for_user(request.user) != UserProfile.ADMIN:
                return HttpResponseForbidden('This area is available to Admin accounts only.')
        return self.get_response(request)
