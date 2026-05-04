from rest_framework import serializers

from employees.serializers import EmployeeProfileSerializer
from .models import DayOffRequest, ShiftSwapRequest
from employees.models import EmployeeProfile
from schedules.models import ShiftAssignment
from schedules.serializers import ShiftAssignmentSerializer


class DayOffRequestSerializer(serializers.ModelSerializer):
    employee_detail = EmployeeProfileSerializer(
        source="employee",
        read_only=True,
    )
    reviewed_by_username = serializers.CharField(
        source="reviewed_by.username",
        read_only=True,
    )

    class Meta:
        model = DayOffRequest
        fields = (
            "id",
            "employee_detail",
            "start_date",
            "end_date",
            "reason",
            "status",
            "reviewed_by",
            "reviewed_by_username",
            "reviewed_at",
            "created_at",
        )
        read_only_fields = (
            "id",
            "employee_detail",
            "status",
            "reviewed_by",
            "reviewed_by_username",
            "reviewed_at",
            "created_at",
        )

class ShiftSwapRequestSerializer(serializers.ModelSerializer):
    requester_detail = EmployeeProfileSerializer(
        source="requester",
        read_only=True,
    )
    target_employee_detail = EmployeeProfileSerializer(
        source="target_employee",
        read_only=True,
    )
    original_assignment_detail = ShiftAssignmentSerializer(
        source="original_assignment",
        read_only=True,
    )

    class Meta:
        model = ShiftSwapRequest
        fields = (
            "id",
            "requester_detail",
            "original_assignment",
            "original_assignment_detail",
            "target_employee",
            "target_employee_detail",
            "reason",
            "status",
            "reviewed_by",
            "reviewed_by_username",
            "reviewed_at",
            "created_at",
        )
        read_only_fields = (
            "id",
            "requester_detail",
            "original_assignment_detail",
            "target_employee_detail",
            "status",
            "reviewed_by",
            "reviewed_by_username",
            "reviewed_at",
            "created_at",
        )

    reviewed_by_username = serializers.CharField(
        source="reviewed_by.username",
        read_only=True,
    )