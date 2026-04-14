from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required


def role_required(allowed_roles=[]):
    """
    Decorator to restrict access based on user roles.
    Usage: @role_required(['admin', 'teacher'])
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            # Check if user has profile
            if not hasattr(request.user, 'profile'):
                messages.error(request, 'User profile not found. Please contact administrator.')
                return redirect('login')
            
            # Check if user's role is in allowed roles
            if request.user.profile.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, f'Access denied. This page is restricted to {", ".join(allowed_roles)} only.')
                return redirect('dashboard')
        
        return wrapper
    return decorator


def admin_required(view_func):
    """Shortcut decorator for admin-only views"""
    return role_required(['admin'])(view_func)


def teacher_required(view_func):
    """Shortcut decorator for teacher and admin views"""
    return role_required(['admin', 'teacher'])(view_func)


def student_required(view_func):
    """Shortcut decorator for student views (also accessible by admin)"""
    return role_required(['admin', 'student'])(view_func)
