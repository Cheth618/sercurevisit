from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.http import HttpResponseForbidden

from .access import role_for_user


def role_required(*roles):
    def decorate(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if role_for_user(request.user) in roles:
                return view(request, *args, **kwargs)
            return HttpResponseForbidden('You do not have permission to access this page.')
        return wrapped
    return decorate
