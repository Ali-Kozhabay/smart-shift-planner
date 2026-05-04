from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Type(models.TextChoices):
        SCHEDULE_PUBLISHED = "SCHEDULE_PUBLISHED", "Schedule published"
        DAY_OFF_APPROVED = "DAY_OFF_APPROVED", "Day off approved"
        SHIFT_SWAP_APPROVED = "SHIFT_SWAP_APPROVED", "Shift swap approved"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(
        max_length=50,
        choices=Type.choices,
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient.username}: {self.title}"