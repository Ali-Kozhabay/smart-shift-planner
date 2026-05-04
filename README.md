# Smart Shift Planner

Smart Shift Planner is a Django REST API for employee shift planning.  
The system helps managers create schedules, assign employees to shifts, handle availability, approve day-off requests, process shift swap requests, and automatically suggest suitable employees for shifts.

## Main Goal

The goal of this project is to demonstrate backend development skills using Django, Django REST Framework, PostgreSQL, Docker, JWT authentication, role-based permissions, business-rule validation, and automated testing.

This is not a simple CRUD project. The main focus is real business logic around workforce scheduling.

---

## Tech Stack

- Python 3.13
- Django
- Django REST Framework
- PostgreSQL
- Docker and Docker Compose
- JWT Authentication
- drf-spectacular / Swagger
- Pytest
- pytest-django

---

## Main Features

### Authentication and Roles

The system has a custom user model with roles:

- Admin
- Manager
- Employee

Permissions are role-based:

- Admin and Manager can manage schedules, shifts, assignments, departments, and skills.
- Employee can view their own schedule, create availability records, create day-off requests, and request shift swaps.

---

## Core Modules

### Employees

Employees have profiles with:

- Department
- Skills
- Weekly hour limit
- Night shift permission
- Active/inactive status

### Schedules and Shifts

Managers can create schedules and shifts.

A schedule is a period, for example one week.

A shift is a specific working time inside a schedule, for example:

```text
2026-05-04, 09:00–17:00
Required skill: English
Required employees: 1