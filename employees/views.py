from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdminOrManager, IsAdminOrManagerOrReadOnly
from .models import Department, Skill, EmployeeProfile
from .serializers import (
    DepartmentSerializer,
    SkillSerializer,
    EmployeeProfileSerializer,
)


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrManagerOrReadOnly]


class SkillViewSet(viewsets.ModelViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    permission_classes = [IsAdminOrManagerOrReadOnly]


class EmployeeProfileViewSet(viewsets.ModelViewSet):
    queryset = (
        EmployeeProfile.objects
        .select_related("user", "department")
        .prefetch_related("skills")
    )
    serializer_class = EmployeeProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in ["ADMIN", "MANAGER"]:
            return self.queryset

        return self.queryset.filter(user=user)

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsAdminOrManager()]

        return [IsAuthenticated()]