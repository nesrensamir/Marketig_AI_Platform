from django.urls import path
from .views import (
    CopilotChatView,
    CustomerInsightDetailView,
    CustomerInsightExtractView,
    CustomerInsightListView,
    DashboardSummaryView,
    OpportunityDetailView,
    OpportunityGenerateView,
    OpportunityListView,
)

urlpatterns = [
    path("customer-insights/", CustomerInsightListView.as_view(), name="customer-insight-list"),
    path("customer-insights/extract/", CustomerInsightExtractView.as_view(), name="customer-insight-extract"),
    path("customer-insights/<uuid:pk>/", CustomerInsightDetailView.as_view(), name="customer-insight-detail"),
    path("opportunities/", OpportunityListView.as_view(), name="opportunity-list"),
    path("opportunities/generate/", OpportunityGenerateView.as_view(), name="opportunity-generate"),
    path("opportunities/<uuid:pk>/", OpportunityDetailView.as_view(), name="opportunity-detail"),
    path("copilot/chat/", CopilotChatView.as_view(), name="copilot-chat"),
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
]