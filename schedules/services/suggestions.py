from django.core.exceptions import ValidationError

from employees.models import EmployeeProfile
from schedules.models import ShiftAssignment, validate_shift_assignment


def suggest_employees_for_shift(shift):
    """
    Returns ranked employee suggestions for a shift.

    This does not assign employees.
    It only checks who is suitable and gives a score.
    """

    employees = (
        EmployeeProfile.objects
        .filter(is_active=True)
        .select_related("user", "department")
        .prefetch_related("skills")
    )

    suggestions = []

    for employee in employees:
        score = 0
        reasons = []
        warnings = []

        # Required skill
        if shift.required_skill:
            if employee.skills.filter(id=shift.required_skill_id).exists():
                score += 30
                reasons.append("Has required skill")
            else:
                warnings.append("Missing required skill")
                continue
        else:
            score += 10
            reasons.append("No specific skill required")

        # Night shift
        if shift.is_night_shift:
            if employee.can_work_night_shift:
                score += 20
                reasons.append("Can work night shifts")
            else:
                warnings.append("Cannot work night shifts")
                continue

        # Main validation
        try:
            validate_shift_assignment(employee=employee, shift=shift)
            score += 40
            reasons.append("Passes conflict validation")
        except ValidationError as error:
            warnings.append(str(error))
            continue

        # Prefer employees with lower current weekly workload
        current_week_hours = get_employee_weekly_hours(employee, shift)
        remaining_hours = employee.max_hours_per_week - current_week_hours

        if remaining_hours >= shift.duration_hours:
            score += 10
            reasons.append(f"Has enough weekly capacity ({remaining_hours}h remaining)")
        else:
            warnings.append("Not enough weekly capacity")
            continue

        suggestions.append(
            {
                "employee_id": employee.id,
                "username": employee.user.username,
                "department": employee.department.name if employee.department else None,
                "score": score,
                "reasons": reasons,
                "warnings": warnings,
            }
        )

    return sorted(suggestions, key=lambda item: item["score"], reverse=True)


def get_employee_weekly_hours(employee, shift):
    from django.utils import timezone
    from schedules.models import ShiftAssignment

    week_start = shift.date - timezone.timedelta(days=shift.date.weekday())
    week_end = week_start + timezone.timedelta(days=6)

    assignments = (
        ShiftAssignment.objects
        .filter(
            employee=employee,
            shift__date__range=(week_start, week_end),
        )
        .select_related("shift")
    )

    return sum(assignment.shift.duration_hours for assignment in assignments)


def auto_assign_best_employee(shift, assigned_by):
    """
    Assigns the best suggested employee to the shift.
    """

    suggestions = suggest_employees_for_shift(shift)

    if not suggestions:
        raise ValidationError("No suitable employees found for this shift.")

    best_suggestion = suggestions[0]
    employee_id = best_suggestion["employee_id"]

    employee = EmployeeProfile.objects.get(id=employee_id)

    assignment = ShiftAssignment.objects.create(
        shift=shift,
        employee=employee,
        assigned_by=assigned_by,
    )

    return assignment, best_suggestion