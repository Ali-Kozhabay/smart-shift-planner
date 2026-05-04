from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ScheduleViewSet,
    ShiftViewSet,
    AvailabilityViewSet,
    ShiftAssignmentViewSet,
)


router = DefaultRouter()
router.register("schedules", ScheduleViewSet)
router.register("shifts", ShiftViewSet)
router.register("availabilities", AvailabilityViewSet)
router.register("shift-assignments", ShiftAssignmentViewSet)

urlpatterns = [
    path("", include(router.urls)),
]