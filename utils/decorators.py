
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def role_required(*allowed_roles):
    """
    Restrict a route to authenticated, active users
    with one of the permitted roles.
    """

    def decorator(view_function):

        @wraps(view_function)
        @login_required
        def wrapped_view(*args, **kwargs):

            # Check whether the user account is active
            if not current_user.is_active_user:
                abort(403)

            # Check whether the user has an allowed role
            if current_user.role not in allowed_roles:
                abort(403)

            # Execute the original route
            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator
