from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import DayOffRequestViewSet, ShiftSwapRequestViewSet


router = DefaultRouter()
router.register("day-off-requests", DayOffRequestViewSet)
router.register("shift-swap-requests", ShiftSwapRequestViewSet)

urlpatterns = [
    path("", include(router.urls)),
]