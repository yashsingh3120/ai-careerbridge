"""Role-based DRF permission classes."""

from rest_framework.permissions import BasePermission, SAFE_METHODS

from accounts.models import User


class HasAnyRole(BasePermission):
    """Allow access only to users with one of the specified roles."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role in self.allowed_roles or request.user.is_superuser)
        )


class IsAdminOrOfficer(HasAnyRole):
    allowed_roles = (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER)


class IsSuperAdmin(HasAnyRole):
    allowed_roles = (User.Role.SUPER_ADMIN,)


class IsStudent(HasAnyRole):
    allowed_roles = (User.Role.STUDENT,)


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
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in (
            User.Role.SUPER_ADMIN,
            User.Role.PLACEMENT_OFFICER,
        ) or request.user.is_superuser
