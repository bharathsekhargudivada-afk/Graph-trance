from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect

from accounts.models import User


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            if request.user.role not in roles:
                return HttpResponseForbidden('You do not have permission to access this page.')
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


patient_required = role_required(User.Role.PATIENT)
clinician_required = role_required(User.Role.CLINICIAN)
admin_required = role_required(User.Role.ADMIN)


def get_dashboard_url_for_user(user):
    if user.role == User.Role.PATIENT:
        return 'accounts:patient_dashboard'
    if user.role == User.Role.CLINICIAN:
        return 'accounts:clinician_dashboard'
    if user.role == User.Role.ADMIN:
        return 'accounts:admin_dashboard'
    return 'accounts:login'
