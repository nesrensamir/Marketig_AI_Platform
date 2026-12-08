import uuid
from django.db import models
from apps.accounts.models import MarketingWorkspace


class CustomerInsight(models.Model):
    class Sentiment(models.TextChoices):
        POSITIVE = "positive", "Positive"
        NEUTRAL = "neutral", "Neutral"
        NEGATIVE = "negative", "Negative"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        MarketingWorkspace,
        on_delete=models.CASCADE,
        related_name="customer_insights",
    )
    intent = models.CharField(max_length=100)
    topic = models.CharField(max_length=150)
    location = models.CharField(max_length=120, blank=True)
    sentiment = models.CharField(
        max_length=20,
        choices=Sentiment.choices,
        default=Sentiment.NEUTRAL,
    )
    frequency = models.PositiveIntegerField(default=1)
    sample_questions = models.JSONField(default=list, blank=True)
    common_objections = models.JSONField(default=list, blank=True)
    source = models.CharField(max_length=50, default="call_transcript")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-frequency", "-created_at"]
        indexes = [
            models.Index(fields=["workspace", "topic"]),
            models.Index(fields=["workspace", "intent"]),
        ]

    def __str__(self):
        return f"{self.topic} ({self.intent}) x{self.frequency}"


class MarketingOpportunity(models.Model):
    class Priority(models.TextChoices):
        HIGH = "HIGH", "High"
        MEDIUM = "MEDIUM", "Medium"
        LOW = "LOW", "Low"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        MarketingWorkspace,
        on_delete=models.CASCADE,
        related_name="opportunities",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=100)
    supporting_evidence = models.JSONField(default=dict, blank=True)
    suggested_action = models.TextField()
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    confidence_score = models.FloatField(default=0.75)
    estimated_value = models.CharField(max_length=255, blank=True)
    related_keywords = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Marketing opportunities"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["workspace", "priority", "status"]),
        ]

    def __str__(self):
        return f"[{self.priority}] {self.title}"