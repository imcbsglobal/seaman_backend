from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) == "superadmin"

class IsClientUser(BasePermission):
    """Any signed-in company login (admin or user)."""

    def has_permission(self, request, view):
        return getattr(request.user, "role", None) in ("admin", "user") and bool(
            getattr(request.user, "client_id", None)
        )

class IsClientAdmin(BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) == "admin" and bool(getattr(request.user, "client_id", None))
        
          