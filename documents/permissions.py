"""
Custom DRF Permissions for Smart Legal Document Manager.

These are plug-and-play permission classes.
Currently the project runs without authentication for ease of development.
Enable them per-view by adding:  permission_classes = [IsAuthenticatedLawyer]
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAuthenticatedLawyer(BasePermission):
    """
    Allows access only to authenticated users.
    Replace with group/role checks once you have a Lawyer profile model.
    """
    message = "Authentication required to access legal documents."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsOwnerOrReadOnly(BasePermission):
    """
    Object-level permission:
      - Anyone authenticated can READ (GET, HEAD, OPTIONS)
      - Only the document creator can WRITE (PUT, PATCH, DELETE)
    """
    message = "Only the document owner can modify this resource."

    def has_object_permission(self, request, view, obj):
        # Safe methods (read) are always allowed for authenticated users
        if request.method in SAFE_METHODS:
            return True

        # obj could be Document or DocumentVersion
        creator = getattr(obj, 'created_by', None)
        return creator == request.user


class IsAdminOrReadOnly(BasePermission):
    """
    Admins get full access; everyone else gets read-only.
    Useful for locking down delete endpoints.
    """
    message = "Only administrators can perform this action."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_staff)


class CanDeleteVersion(BasePermission):
    """
    Only staff or the version creator can delete a version.
    """
    message = "You do not have permission to delete this version."

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        return getattr(obj, 'created_by', None) == request.user