from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction

from schedules.models import ShiftAssignment, validate_shift_assignment
from .models import DayOffRequest, ShiftSwapRequest
from .serializers import DayOffRequestSerializer, ShiftSwapRequestSerializer
from accounts.permissions import IsAdminOrManager
from .models import DayOffRequest
from .serializers import DayOffRequestSerializer


class DayOffRequestViewSet(viewsets.ModelViewSet):
    queryset = (
        DayOffRequest.objects
        .select_related(
            "employee",
            "employee__user",
            "employee__department",
            "reviewed_by",
        )
        .prefetch_related("employee__skills")
    )
    serializer_class = DayOffRequestSerializer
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

        if not hasattr(user, "employee_profile"):
            raise ValidationError("Employee profile does not exist for this user.")

        serializer.save(employee=user.employee_profile)

    def perform_update(self, serializer):
        day_off_request = self.get_object()

        if day_off_request.status != DayOffRequest.Status.PENDING:
            raise ValidationError("Only pending requests can be updated.")

        user = self.request.user

        if user.role in ["ADMIN", "MANAGER"]:
            serializer.save()
            return

        if day_off_request.employee.user != user:
            raise PermissionDenied("You can update only your own requests.")

        serializer.save()

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrManager])
    def approve(self, request, pk=None):
        day_off_request = self.get_object()

        if day_off_request.status != DayOffRequest.Status.PENDING:
            raise ValidationError("Only pending requests can be approved.")

        day_off_request.status = DayOffRequest.Status.APPROVED
        day_off_request.reviewed_by = request.user
        day_off_request.reviewed_at = timezone.now()
        day_off_request.save()

        return Response({"detail": "Day-off request approved successfully."})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrManager])
    def reject(self, request, pk=None):
        day_off_request = self.get_object()

        if day_off_request.status != DayOffRequest.Status.PENDING:
            raise ValidationError("Only pending requests can be rejected.")

        day_off_request.status = DayOffRequest.Status.REJECTED
        day_off_request.reviewed_by = request.user
        day_off_request.reviewed_at = timezone.now()
        day_off_request.save()

        return Response({"detail": "Day-off request rejected successfully."})

class ShiftSwapRequestViewSet(viewsets.ModelViewSet):
    queryset = (
        ShiftSwapRequest.objects
        .select_related(
            "requester",
            "requester__user",
            "requester__department",
            "target_employee",
            "target_employee__user",
            "target_employee__department",
            "original_assignment",
            "original_assignment__shift",
            "original_assignment__shift__schedule",
            "original_assignment__shift__required_skill",
            "reviewed_by",
        )
        .prefetch_related(
            "requester__skills",
            "target_employee__skills",
        )
    )
    serializer_class = ShiftSwapRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.role in ["ADMIN", "MANAGER"]:
            return self.queryset

        return self.queryset.filter(requester__user=user)

    def perform_create(self, serializer):
        user = self.request.user

        if user.role in ["ADMIN", "MANAGER"]:
            raise ValidationError("Managers should approve requests, not create them.")

        if not hasattr(user, "employee_profile"):
            raise ValidationError("Employee profile does not exist for this user.")

        requester = user.employee_profile
        original_assignment = serializer.validated_data["original_assignment"]

        if original_assignment.employee != requester:
            raise ValidationError("You can request swap only for your own shift.")

        serializer.save(requester=requester)

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrManager])
    def approve(self, request, pk=None):
        swap_request = self.get_object()

        if swap_request.status != ShiftSwapRequest.Status.PENDING:
            raise ValidationError("Only pending swap requests can be approved.")

        original_assignment = swap_request.original_assignment
        shift = original_assignment.shift
        target_employee = swap_request.target_employee

        try:
            validate_shift_assignment(
                employee=target_employee,
                shift=shift,
                current_assignment_id=original_assignment.id,
            )
        except Exception as error:
            raise ValidationError(str(error))

        with transaction.atomic():
            original_assignment.employee = target_employee
            original_assignment.assigned_by = request.user
            original_assignment.save()

            swap_request.status = ShiftSwapRequest.Status.APPROVED
            swap_request.reviewed_by = request.user
            swap_request.reviewed_at = timezone.now()
            swap_request.save()

        return Response({"detail": "Shift swap request approved successfully."})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrManager])
    def reject(self, request, pk=None):
        swap_request = self.get_object()

        if swap_request.status != ShiftSwapRequest.Status.PENDING:
            raise ValidationError("Only pending swap requests can be rejected.")

        swap_request.status = ShiftSwapRequest.Status.REJECTED
        swap_request.reviewed_by = request.user
        swap_request.reviewed_at = timezone.now()
        swap_request.save()

        return Response({"detail": "Shift swap request rejected successfully."})