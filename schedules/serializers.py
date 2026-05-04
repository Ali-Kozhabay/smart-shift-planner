from rest_framework import serializers

from employees.serializers import EmployeeProfileSerializer, SkillSerializer
from employees.models import EmployeeProfile, Skill
from .models import Schedule, Shift, Availability, ShiftAssignment


class ScheduleSerializer(serializers.ModelSerializer):
    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:
        model = Schedule
        fields = (
            "id",
            "title",
            "start_date",
            "end_date",
            "status",
            "created_by",
            "created_by_username",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")


class ShiftSerializer(serializers.ModelSerializer):
    duration_hours = serializers.FloatField(read_only=True)
    required_skill_detail = SkillSerializer(
        source="required_skill",
        read_only=True,
    )

    class Meta:
        model = Shift
        fields = (
            "id",
            "schedule",
            "date",
            "start_time",
            "end_time",
            "duration_hours",
            "required_employees",
            "required_skill",
            "required_skill_detail",
            "is_night_shift",
        )


class AvailabilitySerializer(serializers.ModelSerializer):
    employee_detail = EmployeeProfileSerializer(
        source="employee",
        read_only=True,
    )

    class Meta:
        model = Availability
        fields = (
            "id",
            "employee",
            "employee_detail",
            "date",
            "start_time",
            "end_time",
            "status",
            "reason",
        )

    extra_kwargs = {
        "employee": {"required": False},
    }


class ShiftAssignmentSerializer(serializers.ModelSerializer):
    employee_detail = EmployeeProfileSerializer(
        source="employee",
        read_only=True,
    )
    shift_detail = ShiftSerializer(
        source="shift",
        read_only=True,
    )

    class Meta:
        model = ShiftAssignment
        fields = (
            "id",
            "shift",
            "shift_detail",
            "employee",
            "employee_detail",
            "assigned_by",
            "assigned_at",
        )
        read_only_fields = ("id", "assigned_by", "assigned_at")