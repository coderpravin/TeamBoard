from rest_framework.permissions import BasePermission
from .models import Company

class IsAdminUser(BasePermission):

    def has_permission(self, request, view):
        #print("Authenticated:", request.user.is_authenticated)
        #print("Username:", request.user.username)
        #print("Has Company:", hasattr(request.user, 'company'))

        return (
            request.user.is_authenticated 
            and hasattr(request.user, 'company')
            and request.user.company.role == Company.Role.ADMIN
        )
