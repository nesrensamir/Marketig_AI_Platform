from django.urls import path
from .views import (
    CopilotChatView,
    CustomerInsightExtractView,
    CustomerInsightListView,
    DashboardSummaryView,
    OpportunityGenerateView,
    OpportunityListView,
)

urlpatterns = [
    path("customer-insights/", CustomerInsightListView.as_view(), name="customer-insight-list"),
    path("customer-insights/extract/", CustomerInsightExtractView.as_view(), name="customer-insight-extract"),
    path("opportunities/", OpportunityListView.as_view(), name="opportunity-list"),
    path("opportunities/generate/", OpportunityGenerateView.as_view(), name="opportunity-generate"),
    path("copilot/chat/", CopilotChatView.as_view(), name="copilot-chat"),
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
]