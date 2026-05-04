from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsAdminOrManager, IsAdminOrManagerOrReadOnly
from .models import Schedule, Shift, Availability, ShiftAssignment, validate_shift_assignment
from .serializers import (
    ScheduleSerializer,
    ShiftSerializer,
    AvailabilitySerializer,
    ShiftAssignmentSerializer,
)


class ScheduleViewSet(viewsets.ModelViewSet):
    queryset = Schedule.objects.select_related("created_by").all()
    serializer_class = ScheduleSerializer
    permission_classes = [IsAdminOrManagerOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrManager])
    def publish(self, request, pk=None):
        from notifications.tasks import notify_employees_schedule_published

        schedule = self.get_object()
        schedule.status = Schedule.Status.PUBLISHED
        schedule.save()

        notify_employees_schedule_published.delay(schedule.id)

        return Response(
            {
                "detail": "Schedule published successfully.",
                "notification_task": "started",
            }
        )


class ShiftViewSet(viewsets.ModelViewSet):
    queryset = (
        Shift.objects
        .select_related("schedule", "required_skill")
        .prefetch_related("assignments")
    )
    serializer_class = ShiftSerializer
    permission_classes = [IsAdminOrManagerOrReadOnly]

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrManager],url_path="suggest-employees")
    def suggest_employees(self, request, pk=None):
        from schedules.services.suggestions import suggest_employees_for_shift

        shift = self.get_object()
        suggestions = suggest_employees_for_shift(shift)

        return Response(
            {
                "shift_id": shift.id,
                "suggestions": suggestions,
            }
        )

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAdminOrManager],
        url_path="auto-assign",
    )
    def auto_assign(self, request, pk=None):
        from django.core.exceptions import ValidationError as DjangoValidationError
        from schedules.services.suggestions import auto_assign_best_employee

        shift = self.get_object()

        try:
            assignment, suggestion = auto_assign_best_employee(
                shift=shift,
                assigned_by=request.user,
            )
        except DjangoValidationError as error:
            raise ValidationError(error.messages)

        serializer = ShiftAssignmentSerializer(assignment)

        return Response(
            {
                "detail": "Employee assigned successfully.",
                "assignment": serializer.data,
                "selected_suggestion": suggestion,
            },
            status=status.HTTP_201_CREATED,
        )

class AvailabilityViewSet(viewsets.ModelViewSet):
    queryset = (
        Availability.objects
        .select_related("employee", "employee__user", "employee__department")
        .prefetch_related("employee__skills")
    )
    serializer_class = AvailabilitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.role in ["ADMIN", "MANAGER"]:
            return self.queryset

        return self.queryset.filter(employee__user=user)

    def perform_create(self, serializer):
        user = self.request.user

        if user.role in ["ADMIN", "MANAGER"]:
            serializer.save()
            return

        employee_profile = user.employee_profile
        serializer.save(employee=employee_profile)

    def perform_update(self, serializer):
        user = self.request.user

        if user.role in ["ADMIN", "MANAGER"]:
            serializer.save()
            return

        if serializer.instance.employee.user != user:
            raise ValidationError("You can update only your own availability.")

        serializer.save()


class ShiftAssignmentViewSet(viewsets.ModelViewSet):
    queryset = (
        ShiftAssignment.objects
        .select_related(
            "shift",
            "shift__schedule",
            "shift__required_skill",
            "employee",
            "employee__user",
            "employee__department",
            "assigned_by",
        )
        .prefetch_related("employee__skills")
    )
    serializer_class = ShiftAssignmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.role in ["ADMIN", "MANAGER"]:
            return self.queryset

        return self.queryset.filter(employee__user=user)

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy", "validate_assignment"]:
            return [IsAdminOrManager()]

        return [IsAuthenticated()]

    def perform_create(self, serializer):
        try:
            serializer.save(assigned_by=self.request.user)
        except DjangoValidationError as error:
            raise ValidationError(error.message_dict if hasattr(error, "message_dict") else error.messages)

    def perform_update(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as error:
            raise ValidationError(error.message_dict if hasattr(error, "message_dict") else error.messages)

    @action(detail=False, methods=["post"], url_path="validate")
    def validate_assignment(self, request):
        """
        Allows manager to check assignment before saving it.
        Expected body:
        {
            "employee": 1,
            "shift": 2
        }
        """
        employee_id = request.data.get("employee")
        shift_id = request.data.get("shift")

        if not employee_id or not shift_id:
            return Response(
                {"detail": "employee and shift are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            from employees.models import EmployeeProfile

            employee = EmployeeProfile.objects.get(id=employee_id)
            shift = Shift.objects.get(id=shift_id)
            validate_shift_assignment(employee, shift)

        except EmployeeProfile.DoesNotExist:
            return Response(
                {"detail": "Employee not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except Shift.DoesNotExist:
            return Response(
                {"detail": "Shift not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except DjangoValidationError as error:
            return Response(
                {"valid": False, "errors": error.messages},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({"valid": True, "detail": "Assignment is valid."})