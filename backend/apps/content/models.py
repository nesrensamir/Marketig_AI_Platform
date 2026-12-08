import uuid
from django.conf import settings
from django.db import models
from apps.accounts.models import MarketingWorkspace
from apps.intelligence.models import MarketingOpportunity


class GeneratedContent(models.Model):
    class ContentType(models.TextChoices):
        BLOG_POST = "BLOG_POST", "SEO Blog Article"
        LANDING_PAGE = "LANDING_PAGE", "Landing Page"
        FAQ = "FAQ", "FAQ Section"
        SOCIAL_POST = "SOCIAL_POST", "Social Media Caption"

    class Status(models.TextChoices):
        GENERATING = "GENERATING", "Generating"
        DRAFT = "DRAFT", "Draft"
        PENDING_APPROVAL = "PENDING_APPROVAL", "Pending Approval"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        MarketingWorkspace,
        on_delete=models.CASCADE,
        related_name="generated_contents",
    )
    opportunity = models.ForeignKey(
        MarketingOpportunity,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_contents",
    )
    content_type = models.CharField(
        max_length=30,
        choices=ContentType.choices,
        default=ContentType.LANDING_PAGE,
    )
    topic = models.CharField(max_length=255)
    title = models.CharField(max_length=255, blank=True)
    body = models.TextField(blank=True)
    meta_title = models.CharField(max_length=160, blank=True)
    meta_description = models.CharField(max_length=320, blank=True)
    target_keywords = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.GENERATING,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_contents",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["workspace", "status"]),
            models.Index(fields=["workspace", "content_type"]),
        ]

    def __str__(self):
        return f"[{self.content_type}] {self.title or self.topic} ({self.status})"


class ApprovalRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    content = models.OneToOneField(
        GeneratedContent,
        on_delete=models.CASCADE,
        related_name="approval_request",
    )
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
        related_name="reviewed_approvals",
    )
    reviewer_notes = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
        ]

    def __str__(self):
        return f"Approval for {self.content.topic} [{self.status}]"