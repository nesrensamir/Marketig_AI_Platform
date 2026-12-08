from django.contrib import admin
from .models import ApprovalRequest, GeneratedContent


@admin.register(GeneratedContent)
class GeneratedContentAdmin(admin.ModelAdmin):
    list_display = ("topic", "content_type", "status", "workspace", "created_at")
    list_filter = ("content_type", "status")


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = ("content", "status", "reviewed_by", "reviewed_at", "created_at")
    list_filter = ("status",)