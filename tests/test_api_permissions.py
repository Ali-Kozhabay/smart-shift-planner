import pytest
from rest_framework.test import APIClient

from accounts.models import User
from employees.models import Department, EmployeeProfile
from requests_app.models import DayOffRequest


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def manager_user():
    return User.objects.create_user(
        username="manager_api",
        password="testpass123",
        role=User.Role.MANAGER,
    )


@pytest.fixture
def employee_user():
    return User.objects.create_user(
        username="employee_api",
        password="testpass123",
        role=User.Role.EMPLOYEE,
    )


@pytest.fixture
def department():
    return Department.objects.create(name="Support API")


@pytest.fixture
def employee_profile(employee_user, department):
    return EmployeeProfile.objects.create(
        user=employee_user,
        department=department,
        max_hours_per_week=40,
        can_work_night_shift=False,
        is_active=True,
    )


@pytest.mark.django_db
def test_employee_cannot_create_schedule(api_client, employee_user):
    api_client.force_authenticate(user=employee_user)

    response = api_client.post(
        "/api/scheduling/schedules/",
        {
            "title": "Week 1",
            "start_date": "2026-05-04",
            "end_date": "2026-05-10",
            "status": "DRAFT",
        },
        format="json",
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_manager_can_create_schedule(api_client, manager_user):
    api_client.force_authenticate(user=manager_user)

    response = api_client.post(
        "/api/scheduling/schedules/",
        {
            "title": "Week 1",
            "start_date": "2026-05-04",
            "end_date": "2026-05-10",
            "status": "DRAFT",
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["title"] == "Week 1"
    assert response.data["created_by"] == manager_user.id


@pytest.mark.django_db
def test_employee_can_create_own_day_off_request(
    api_client,
    employee_user,
    employee_profile,
):
    api_client.force_authenticate(user=employee_user)

    response = api_client.post(
        "/api/requests/day-off-requests/",
        {
            "start_date": "2026-05-04",
            "end_date": "2026-05-04",
            "reason": "Family reason",
        },
        format="json",
    )

    assert response.status_code == 201
    assert DayOffRequest.objects.count() == 1

    day_off_request = DayOffRequest.objects.first()
    assert day_off_request.employee == employee_profile
    assert day_off_request.status == DayOffRequest.Status.PENDING


@pytest.mark.django_db
def test_manager_can_approve_day_off_request(
    api_client,
    manager_user,
    employee_profile,
):
    day_off_request = DayOffRequest.objects.create(
        employee=employee_profile,
        start_date="2026-05-04",
        end_date="2026-05-04",
        reason="Family reason",
    )

    api_client.force_authenticate(user=manager_user)

    response = api_client.post(
        f"/api/requests/day-off-requests/{day_off_request.id}/approve/",
        format="json",
    )

    assert response.status_code == 200

    day_off_request.refresh_from_db()
    assert day_off_request.status == DayOffRequest.Status.APPROVED
    assert day_off_request.reviewed_by == manager_user