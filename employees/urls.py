from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import DepartmentViewSet, SkillViewSet, EmployeeProfileViewSet


router = DefaultRouter()
router.register("departments", DepartmentViewSet)
router.register("skills", SkillViewSet)
router.register("employee-profiles", EmployeeProfileViewSet)

urlpatterns = [
    path("", include(router.urls)),
]