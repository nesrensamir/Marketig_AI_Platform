import uuid
from django.db import models
from apps.accounts.models import MarketingWorkspace


class WorkflowExecution(models.Model):
    class WorkflowType(models.TextChoices):
        SEO_AUDIT = "SEO_AUDIT", "SEO Audit"
        CONTENT_GENERATION = "CONTENT_GENERATION", "Content Generation"
        WEEKLY_REPORT = "WEEKLY_REPORT", "Weekly Report"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        MarketingWorkspace,
        on_delete=models.CASCADE,
        related_name="workflow_executions",
    )
    workflow_type = models.CharField(max_length=50, choices=WorkflowType.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payload = models.JSONField(default=dict, blank=True)
    result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["workspace", "workflow_type", "status"]),
        ]

    def __str__(self):
        return f"{self.workflow_type} [{self.status}] ({self.id})"