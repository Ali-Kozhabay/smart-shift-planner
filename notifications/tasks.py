from celery import shared_task

from notifications.models import Notification
from schedules.models import Schedule


@shared_task
def notify_employees_schedule_published(schedule_id):
    schedule = (
        Schedule.objects
        .prefetch_related("shifts__assignments__employee__user")
        .get(id=schedule_id)
    )

    notified_user_ids = set()

    for shift in schedule.shifts.all():
        for assignment in shift.assignments.all():
            user = assignment.employee.user

            if user.id in notified_user_ids:
                continue

            Notification.objects.create(
                recipient=user,
                notification_type=Notification.Type.SCHEDULE_PUBLISHED,
                title="New schedule published",
                message=f"Schedule '{schedule.title}' has been published.",
            )

            notified_user_ids.add(user.id)

    return len(notified_user_ids)