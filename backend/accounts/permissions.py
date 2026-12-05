"""Role-based DRF permission classes with recruiter approval enforcement."""

from rest_framework.permissions import BasePermission, SAFE_METHODS

from accounts.models import User


def is_approved_recruiter(user) -> bool:
    """Return True only when a recruiter user is active and approved by Placement Cell."""
    if not (user and user.is_authenticated and user.is_active):
        return False
    if user.role != User.Role.RECRUITER:
        return False
    profile = getattr(user, "recruiter_profile", None)
    return bool(profile and profile.is_approved)


class HasAnyRole(BasePermission):
    """Allow access only to active users with one of the specified roles."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if user.is_superuser or user.role in self.allowed_roles:
            if user.role == User.Role.RECRUITER and not is_approved_recruiter(user):
                return False
            return True
        return False


class IsAdminOrOfficer(HasAnyRole):
    allowed_roles = (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER)


class IsSuperAdmin(HasAnyRole):
    allowed_roles = (User.Role.SUPER_ADMIN,)


class IsStudent(BasePermission):
    """Allow access only to active student users with a student profile."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == User.Role.STUDENT
        )


class IsRecruiter(HasAnyRole):
    allowed_roles = (User.Role.RECRUITER,)


class IsAdminOfficerOrRecruiter(HasAnyRole):
    allowed_roles = (
        User.Role.SUPER_ADMIN,
        User.Role.PLACEMENT_OFFICER,
        User.Role.RECRUITER,
    )


class IsAdminOfficerOrReadOnly(BasePermission):
    """Allow authenticated reads; restrict writes to Super Admin or Placement Officer."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if user.role == User.Role.RECRUITER and not is_approved_recruiter(user):
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.role in (
            User.Role.SUPER_ADMIN,
            User.Role.PLACEMENT_OFFICER,
        ) or user.is_superuser
