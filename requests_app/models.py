from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from employees.models import EmployeeProfile


class DayOffRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name="day_off_requests",
    )
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_day_off_requests",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.start_date > self.end_date:
            raise ValidationError("Start date cannot be later than end date.")

    def __str__(self):
        return f"{self.employee} | {self.start_date} - {self.end_date} | {self.status}"



class ShiftSwapRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    requester = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name="shift_swap_requests",
    )
    original_assignment = models.ForeignKey(
        "schedules.ShiftAssignment",
        on_delete=models.CASCADE,
        related_name="swap_requests",
    )
    target_employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name="incoming_shift_swap_requests",
    )
    reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_shift_swap_requests",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.original_assignment_id:
            if self.original_assignment.employee != self.requester:
                raise ValidationError("Requester must own the original shift assignment.")

        if self.requester_id and self.target_employee_id:
            if self.requester == self.target_employee:
                raise ValidationError("Requester and target employee cannot be the same.")

    def __str__(self):
        return f"{self.requester} -> {self.target_employee} | {self.status}"