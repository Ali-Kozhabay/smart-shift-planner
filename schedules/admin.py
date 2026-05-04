from django.contrib import admin

from .models import Schedule, Shift, Availability, ShiftAssignment


class ShiftInline(admin.TabularInline):
    model = Shift
    extra = 1


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "start_date", "end_date", "status", "created_by")
    list_filter = ("status", "start_date")
    search_fields = ("title",)
    inlines = [ShiftInline]


@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "schedule",
        "date",
        "start_time",
        "end_time",
        "required_employees",
        "required_skill",
        "is_night_shift",
    )
    list_filter = ("date", "is_night_shift", "required_skill")
    search_fields = ("schedule__title",)


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ("id", "employee", "date", "start_time", "end_time", "status")
    list_filter = ("status", "date")
    search_fields = ("employee__user__username", "employee__user__email")


@admin.register(ShiftAssignment)
class ShiftAssignmentAdmin(admin.ModelAdmin):
    list_display = ("id", "shift", "employee", "assigned_by", "assigned_at")
    list_filter = ("shift__date",)
    search_fields = ("employee__user__username", "employee__user__email")