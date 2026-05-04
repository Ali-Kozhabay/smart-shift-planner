from django.contrib import admin
from .models import Department, Skill, EmployeeProfile


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "department",
        "max_hours_per_week",
        "can_work_night_shift",
        "is_active",
    )
    list_filter = ("department", "can_work_night_shift", "is_active")
    search_fields = ("user__username", "user__email")
    filter_horizontal = ("skills",)