import httpx
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import MarketingWorkspace
from apps.automation.models import WorkflowExecution
from apps.intelligence.models import CustomerInsight
from services.ai.client import AIServiceError
from services.marketing.content_generator import generate_marketing_content
from .models import ApprovalRequest, GeneratedContent
from .serializers import (
    ApprovalRequestSerializer,
    ContentGenerateRequestSerializer,
    GeneratedContentSerializer,
)


class ContentGenerateView(APIView):
    """
    POST: Creates a GENERATING draft + WorkflowExecution and triggers n8n Workflow 2.
    """

    def post(self, request):
        serializer = ContentGenerateRequestSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        workspace = data["workspace"]

        content = GeneratedContent.objects.create(
            workspace=workspace,
            opportunity=data.get("opportunity"),
            content_type=data["content_type"],
            topic=data["topic"],
            target_keywords=data.get("target_keywords", []),
            status=GeneratedContent.Status.GENERATING,
            created_by=request.user,
        )
        execution = WorkflowExecution.objects.create(
            workspace=workspace,
            workflow_type=WorkflowExecution.WorkflowType.CONTENT_GENERATION,
            status=WorkflowExecution.Status.PENDING,
            payload={
                "content_id": str(content.id),
                "content_type": content.content_type,
                "topic": content.topic,
            },
        )

        webhook_payload = {
            "execution_id": str(execution.id),
            "content_id": str(content.id),
            "workspace_id": str(workspace.id),
            "content_type": content.content_type,
            "topic": content.topic,
            "target_keywords": content.target_keywords,
        }

        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(
                    settings.N8N_CONTENT_GEN_WEBHOOK_URL,
                    json=webhook_payload,
                    headers={"X-N8N-Secret": settings.N8N_WEBHOOK_SECRET},
                )
                resp.raise_for_status()
            execution.status = WorkflowExecution.Status.RUNNING
            execution.save(update_fields=["status", "updated_at"])
        except Exception as exc:
            execution.status = WorkflowExecution.Status.FAILED
            execution.error_message = str(exc)
            execution.save(update_fields=["status", "error_message", "updated_at"])
            content.status = GeneratedContent.Status.FAILED
            content.save(update_fields=["status", "updated_at"])
            return Response(
                {"error": "Could not trigger content generation workflow.", "details": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "content": GeneratedContentSerializer(content).data,
                "execution_id": str(execution.id),
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ContentListView(APIView):
    def get(self, request):
        qs = GeneratedContent.objects.select_related("workspace", "approval_request")
        if not request.user.is_platform_admin():
            qs = qs.filter(workspace__company=request.user.company)
        return Response(GeneratedContentSerializer(qs, many=True).data, status=status.HTTP_200_OK)


class ContentDetailView(APIView):
    """
    GET: View a generated content draft.
    PATCH: Allow a human to edit title, body, or SEO metadata before approving.
    DELETE: Delete a draft (and its linked ApprovalRequest).
    """

    def _get_object(self, request, pk):
        qs = GeneratedContent.objects.select_related("workspace", "approval_request")
        if not request.user.is_platform_admin():
            qs = qs.filter(workspace__company=request.user.company)
        return get_object_or_404(qs, pk=pk)

    def get(self, request, pk):
        content = self._get_object(request, pk)
        return Response(GeneratedContentSerializer(content).data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        content = self._get_object(request, pk)
        serializer = GeneratedContentSerializer(content, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        content = self._get_object(request, pk)
        content.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class InternalContentGenerateView(APIView):
    """
    Internal endpoint called by n8n. Fetches Workspace Context + Customer Insights,
    calls the AI Content Generator service, and returns the draft JSON to n8n.
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        secret = request.headers.get("X-N8N-Secret", "")
        if not settings.N8N_WEBHOOK_SECRET or secret != settings.N8N_WEBHOOK_SECRET:
            return Response({"error": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)

        workspace_id = request.data.get("workspace_id")
        topic = request.data.get("topic")
        content_type = request.data.get("content_type", GeneratedContent.ContentType.LANDING_PAGE)
        target_keywords = request.data.get("target_keywords", [])

        if not workspace_id or not topic:
            return Response(
                {"error": "workspace_id and topic are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        workspace = get_object_or_404(MarketingWorkspace, pk=workspace_id)
        insights = list(
            CustomerInsight.objects.filter(workspace=workspace).values(
                "topic", "intent", "location", "frequency", "sample_questions", "common_objections"
            )[:5]
        )
        workspace_context = {
            "name": workspace.name,
            "industry": workspace.industry,
            "description": workspace.business_description,
            "target_audience": workspace.target_audience,
            "target_locations": workspace.target_locations,
            "preferred_language": workspace.preferred_language,
        }

        try:
            draft = generate_marketing_content(
                workspace_context=workspace_context,
                customer_insights=insights,
                content_type=content_type,
                topic=topic,
                target_keywords=target_keywords,
            )
            return Response(draft, status=status.HTTP_200_OK)
        except AIServiceError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)


class ApprovalListView(APIView):
    def get(self, request):
        qs = ApprovalRequest.objects.select_related("content", "content__workspace")
        if not request.user.is_platform_admin():
            qs = qs.filter(content__workspace__company=request.user.company)
        return Response(ApprovalRequestSerializer(qs, many=True).data, status=status.HTTP_200_OK)


class ApprovalActionView(APIView):
    """
    POST /approvals/<id>/approve/ or /approvals/<id>/reject/
    Human-in-the-loop decision that updates both ApprovalRequest and GeneratedContent atomically.
    """
    decision = None  # "APPROVED" or "REJECTED"

    def post(self, request, pk):
        qs = ApprovalRequest.objects.select_related("content", "content__workspace")
        if not request.user.is_platform_admin():
            qs = qs.filter(content__workspace__company=request.user.company)
        approval = get_object_or_404(qs, pk=pk)

        notes = request.data.get("reviewer_notes", "")

        with transaction.atomic():
            approval.status = self.decision
            approval.reviewed_by = request.user
            approval.reviewer_notes = notes
            approval.reviewed_at = timezone.now()
            approval.save(update_fields=["status", "reviewed_by", "reviewer_notes", "reviewed_at", "updated_at"])

            approval.content.status = self.decision
            approval.content.save(update_fields=["status", "updated_at"])

        return Response(ApprovalRequestSerializer(approval).data, status=status.HTTP_200_OK)