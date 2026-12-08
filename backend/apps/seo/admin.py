from django.contrib import admin
from .models import SEOAudit, SEOIssue, Website


@admin.register(Website)
class WebsiteAdmin(admin.ModelAdmin):
    list_display = ("url", "workspace", "is_active", "created_at")
    list_filter = ("is_active",)


@admin.register(SEOAudit)
class SEOAuditAdmin(admin.ModelAdmin):
    list_display = ("website", "status", "score", "total_issues", "critical_issues", "created_at")
    list_filter = ("status",)


@admin.register(SEOIssue)
class SEOIssueAdmin(admin.ModelAdmin):
    list_display = ("title", "severity", "audit", "page_url")
    list_filter = ("severity",)