from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone

from employees.models import EmployeeProfile, Skill


class Schedule(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    title = models.CharField(max_length=150)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_schedules",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_date"]

    def clean(self):
        if self.start_date > self.end_date:
            raise ValidationError("Start date cannot be later than end date.")

    def __str__(self):
        return f"{self.title} ({self.start_date} - {self.end_date})"


class Shift(models.Model):
    schedule = models.ForeignKey(
        Schedule,
        on_delete=models.CASCADE,
        related_name="shifts",
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    required_employees = models.PositiveIntegerField(default=1)
    required_skill = models.ForeignKey(
        Skill,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="required_shifts",
    )
    is_night_shift = models.BooleanField(default=False)

    class Meta:
        ordering = ["date", "start_time"]

    def clean(self):
        if self.schedule_id:
            if not (self.schedule.start_date <= self.date <= self.schedule.end_date):
                raise ValidationError("Shift date must be inside the schedule date range.")

        if self.start_time == self.end_time:
            raise ValidationError("Shift start time and end time cannot be the same.")

    def __str__(self):
        return f"{self.date}: {self.start_time} - {self.end_time}"

    @property
    def duration_hours(self):
        start_dt = timezone.datetime.combine(self.date, self.start_time)
        end_dt = timezone.datetime.combine(self.date, self.end_time)

        # Night shift example: 22:00 - 06:00
        if end_dt <= start_dt:
            end_dt += timezone.timedelta(days=1)

        duration = end_dt - start_dt
        return duration.total_seconds() / 3600


class Availability(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        UNAVAILABLE = "UNAVAILABLE", "Unavailable"

    employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name="availabilities",
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["date", "start_time"]
        unique_together = ("employee", "date", "start_time", "end_time")

    def clean(self):
        if self.start_time == self.end_time:
            raise ValidationError("Availability start time and end time cannot be the same.")

    def __str__(self):
        return f"{self.employee} - {self.date} - {self.status}"


class ShiftAssignment(models.Model):
    shift = models.ForeignKey(
        Shift,
        on_delete=models.CASCADE,
        related_name="assignments",
    )
    employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name="shift_assignments",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_shifts",
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("shift", "employee")
        ordering = ["shift__date", "shift__start_time"]

    def clean(self):
        validate_shift_assignment(self.employee, self.shift, current_assignment_id=self.id)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee} assigned to {self.shift}"


def times_overlap(start1, end1, start2, end2):
    """
    Checks overlap for normal same-day time intervals.
    For MVP, we will keep this simple.
    Night shift duration is handled separately.
    """
    return start1 < end2 and start2 < end1


def validate_shift_assignment(employee, shift, current_assignment_id=None):
    """
    Main conflict validation for assigning employee to shift.
    """

    if not employee.is_active:
        raise ValidationError("Inactive employee cannot be assigned to shifts.")

    if shift.is_night_shift and not employee.can_work_night_shift:
        raise ValidationError("This employee is not allowed to work night shifts.")

    if shift.required_skill and not employee.skills.filter(id=shift.required_skill_id).exists():
        raise ValidationError("Employee does not have the required skill for this shift.")

    # Check approved day-off requests
    from requests_app.models import DayOffRequest

    has_approved_day_off = DayOffRequest.objects.filter(
        employee=employee,
        status=DayOffRequest.Status.APPROVED,
        start_date__lte=shift.date,
        end_date__gte=shift.date,
    ).exists()

    if has_approved_day_off:
        raise ValidationError("Employee has approved day-off request during this shift.")

    # Check unavailable periods
    unavailable_exists = Availability.objects.filter(
        employee=employee,
        date=shift.date,
        status=Availability.Status.UNAVAILABLE,
    ).filter(
        start_time__lt=shift.end_time,
        end_time__gt=shift.start_time,
    ).exists()

    existing_assignments = (
        ShiftAssignment.objects
        .filter(
            employee=employee,
            shift__date=shift.date,
        )
        .exclude(id=current_assignment_id)
        .select_related("shift")
    )

    for assignment in existing_assignments:
        existing_shift = assignment.shift

        if times_overlap(
                existing_shift.start_time,
                existing_shift.end_time,
                shift.start_time,
                shift.end_time,
        ):
            raise ValidationError("Employee already has an overlapping shift.")