from django.contrib import admin

from .models import DayOffRequest,ShiftSwapRequest


@admin.register(DayOffRequest)
class DayOffRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "employee",
        "start_date",
        "end_date",
        "status",
        "reviewed_by",
        "created_at",
    )
    list_filter = ("status", "start_date", "end_date")
    search_fields = ("employee__user__username", "employee__user__email")

@admin.register(ShiftSwapRequest)
class ShiftSwapRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "requester",
        "original_assignment",
        "target_employee",
        "status",
        "reviewed_by",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "requester__user__username",
        "target_employee__user__username",
    )