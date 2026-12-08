from django.urls import path
from .models import ApprovalRequest
from .views import (
    ApprovalActionView,
    ApprovalListView,
    ContentDetailView,
    ContentGenerateView,
    ContentListView,
    InternalContentGenerateView,
)

urlpatterns = [
    path("content/", ContentListView.as_view(), name="content-list"),
    path("content/generate/", ContentGenerateView.as_view(), name="content-generate"),
    path("content/<uuid:pk>/", ContentDetailView.as_view(), name="content-detail"),
    path("content/internal/generate/", InternalContentGenerateView.as_view(), name="content-internal-generate"),
    path("approvals/", ApprovalListView.as_view(), name="approval-list"),
    path(
        "approvals/<uuid:pk>/approve/",
        ApprovalActionView.as_view(decision=ApprovalRequest.Status.APPROVED),
        name="approval-approve",
    ),
    path(
        "approvals/<uuid:pk>/reject/",
        ApprovalActionView.as_view(decision=ApprovalRequest.Status.REJECTED),
        name="approval-reject",
    ),
]