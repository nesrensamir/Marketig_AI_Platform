import uuid
from django.db import models
from apps.accounts.models import MarketingWorkspace


class Website(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        MarketingWorkspace,
        on_delete=models.CASCADE,
        related_name="websites",
    )
    url = models.URLField(max_length=500)
    domain = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("workspace", "url")
        indexes = [
            models.Index(fields=["workspace", "is_active"]),
        ]

    def __str__(self):
        return f"{self.url} ({self.workspace.name})"



class SEOAudit(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    website = models.ForeignKey(
        Website,
        on_delete=models.CASCADE,
        related_name="audits",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    pages_crawled = models.PositiveIntegerField(default=0)
    total_issues = models.PositiveIntegerField(default=0)
    critical_issues = models.PositiveIntegerField(default=0)
    raw_summary = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["website", "status"]),
        ]

    def __str__(self):
        return f"Audit {self.website.domain} ({self.status})"


class SEOIssue(models.Model):
    class Severity(models.TextChoices):
        CRITICAL = "CRITICAL", "Critical"
        WARNING = "WARNING", "Warning"
        INFO = "INFO", "Info"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    audit = models.ForeignKey(
        SEOAudit,
        on_delete=models.CASCADE,
        related_name="issues",
    )
    code = models.CharField(max_length=100)
    title = models.CharField(max_length=255)
    description = models.TextField()
    recommendation = models.TextField()
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.WARNING,
    )
    page_url = models.URLField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["severity", "-created_at"]
        indexes = [
            models.Index(fields=["audit", "severity"]),
        ]

    def __str__(self):
        return f"[{self.severity}] {self.title}"