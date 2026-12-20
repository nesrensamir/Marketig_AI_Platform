from django.urls import path
from .views import (
    InternalSEOAnalyzeView,
    SEOAuditDetailView,
    SEOAuditListCreateView,
    SEOIssueListView,
    WebsiteDetailView,
    WebsiteListCreateView,
)

urlpatterns = [
    path("websites/", WebsiteListCreateView.as_view(), name="website-list-create"),
    path("websites/<uuid:pk>/", WebsiteDetailView.as_view(), name="website-detail"),
    path("seo/audits/", SEOAuditListCreateView.as_view(), name="seo-audit-list-create"),
    path("seo/audits/<uuid:pk>/", SEOAuditDetailView.as_view(), name="seo-audit-detail"),
    path("seo/issues/", SEOIssueListView.as_view(), name="seo-issue-list"),
    path("seo/internal/analyze/", InternalSEOAnalyzeView.as_view(), name="seo-internal-analyze"),
]