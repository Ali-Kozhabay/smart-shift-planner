import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import User
from employees.models import Department, EmployeeProfile, Skill
from requests_app.models import DayOffRequest
from schedules.models import (
    Schedule,
    Shift,
    ShiftAssignment,
    validate_shift_assignment,
)


@pytest.fixture
def department():
    return Department.objects.create(name="Support")


@pytest.fixture
def skill():
    return Skill.objects.create(name="English")


@pytest.fixture
def manager_user():
    return User.objects.create_user(
        username="manager",
        password="testpass123",
        role=User.Role.MANAGER,
    )


@pytest.fixture
def employee_user():
    return User.objects.create_user(
        username="employee",
        password="testpass123",
        role=User.Role.EMPLOYEE,
    )


@pytest.fixture
def employee_profile(employee_user, department, skill):
    profile = EmployeeProfile.objects.create(
        user=employee_user,
        department=department,
        max_hours_per_week=40,
        can_work_night_shift=False,
        is_active=True,
    )
    profile.skills.add(skill)
    return profile


@pytest.fixture
def schedule(manager_user):
    return Schedule.objects.create(
        title="Week 1",
        start_date=timezone.datetime(2026, 5, 4).date(),
        end_date=timezone.datetime(2026, 5, 10).date(),
        created_by=manager_user,
    )


@pytest.fixture
def shift(schedule, skill):
    return Shift.objects.create(
        schedule=schedule,
        date=timezone.datetime(2026, 5, 4).date(),
        start_time=timezone.datetime.strptime("09:00", "%H:%M").time(),
        end_time=timezone.datetime.strptime("17:00", "%H:%M").time(),
        required_employees=1,
        required_skill=skill,
        is_night_shift=False,
    )


@pytest.mark.django_db
def test_employee_can_be_assigned_to_valid_shift(employee_profile, shift):
    validate_shift_assignment(employee_profile, shift)

    assignment = ShiftAssignment.objects.create(
        employee=employee_profile,
        shift=shift,
    )

    assert assignment.id is not None
    assert assignment.employee == employee_profile
    assert assignment.shift == shift


@pytest.mark.django_db
def test_employee_cannot_be_assigned_without_required_skill(
    employee_user,
    department,
    schedule,
):
    required_skill = Skill.objects.create(name="Technical Support")

    employee = EmployeeProfile.objects.create(
        user=employee_user,
        department=department,
        max_hours_per_week=40,
        can_work_night_shift=False,
        is_active=True,
    )

    shift = Shift.objects.create(
        schedule=schedule,
        date=timezone.datetime(2026, 5, 4).date(),
        start_time=timezone.datetime.strptime("09:00", "%H:%M").time(),
        end_time=timezone.datetime.strptime("17:00", "%H:%M").time(),
        required_employees=1,
        required_skill=required_skill,
        is_night_shift=False,
    )

    with pytest.raises(ValidationError, match="required skill"):
        validate_shift_assignment(employee, shift)


@pytest.mark.django_db
def test_employee_cannot_be_assigned_to_night_shift_if_not_allowed(
    employee_profile,
    schedule,
    skill,
):
    night_shift = Shift.objects.create(
        schedule=schedule,
        date=timezone.datetime(2026, 5, 4).date(),
        start_time=timezone.datetime.strptime("22:00", "%H:%M").time(),
        end_time=timezone.datetime.strptime("06:00", "%H:%M").time(),
        required_employees=1,
        required_skill=skill,
        is_night_shift=True,
    )

    with pytest.raises(ValidationError, match="not allowed to work night shifts"):
        validate_shift_assignment(employee_profile, night_shift)


@pytest.mark.django_db
def test_employee_cannot_be_assigned_during_approved_day_off(
    employee_profile,
    shift,
):
    DayOffRequest.objects.create(
        employee=employee_profile,
        start_date=shift.date,
        end_date=shift.date,
        status=DayOffRequest.Status.APPROVED,
    )

    with pytest.raises(ValidationError, match="approved day-off"):
        validate_shift_assignment(employee_profile, shift)


@pytest.mark.django_db
def test_employee_cannot_be_assigned_to_overlapping_shift(
    employee_profile,
    schedule,
    skill,
):
    first_shift = Shift.objects.create(
        schedule=schedule,
        date=timezone.datetime(2026, 5, 4).date(),
        start_time=timezone.datetime.strptime("09:00", "%H:%M").time(),
        end_time=timezone.datetime.strptime("17:00", "%H:%M").time(),
        required_employees=2,
        required_skill=skill,
        is_night_shift=False,
    )

    second_shift = Shift.objects.create(
        schedule=schedule,
        date=timezone.datetime(2026, 5, 4).date(),
        start_time=timezone.datetime.strptime("13:00", "%H:%M").time(),
        end_time=timezone.datetime.strptime("21:00", "%H:%M").time(),
        required_employees=2,
        required_skill=skill,
        is_night_shift=False,
    )

    ShiftAssignment.objects.create(
        employee=employee_profile,
        shift=first_shift,
    )

    with pytest.raises(ValidationError, match="overlapping shift"):
        validate_shift_assignment(employee_profile, second_shift)