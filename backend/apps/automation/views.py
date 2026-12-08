from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.models import ApprovalRequest, GeneratedContent
from apps.seo.models import SEOAudit, SEOIssue
from .models import WorkflowExecution


class AutomationPingView(APIView):
    """
    Simple authenticated endpoint to verify n8n -> Django communication.
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        incoming_secret = request.headers.get("X-N8N-Secret", "")
        if not settings.N8N_WEBHOOK_SECRET or incoming_secret != settings.N8N_WEBHOOK_SECRET:
            return Response(
                {"error": "Unauthorized n8n request"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        workspace = request.data.get("workspace", "Unknown")
        message = request.data.get("message", "")

        return Response(
            {
                "status": "ok",
                "source": "django-backend",
                "received_workspace": workspace,
                "received_message": message,
                "server_time": timezone.now().isoformat(),
            },
            status=status.HTTP_200_OK,
        )


class AutomationCallbackView(APIView):
    """
    Receives completed workflow results from n8n and updates Django models idempotently.
    Supports both SEO_AUDIT (audit_id) and CONTENT_GENERATION (content_id).
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        secret = request.headers.get("X-N8N-Secret", "")
        if not settings.N8N_WEBHOOK_SECRET or secret != settings.N8N_WEBHOOK_SECRET:
            return Response({"error": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)

        execution_id = request.data.get("execution_id")
        audit_id = request.data.get("audit_id")
        content_id = request.data.get("content_id")
        result_status = request.data.get("status", "COMPLETED")
        result_data = request.data.get("result", {})

        if not execution_id:
            return Response({"error": "Missing execution_id"}, status=status.HTTP_400_BAD_REQUEST)

        execution = get_object_or_404(WorkflowExecution, pk=execution_id)

        # Idempotency guard: if already completed, return 200 without duplicating records
        if execution.status == WorkflowExecution.Status.COMPLETED:
            return Response(
                {"status": "already_processed", "execution_id": str(execution.id)},
                status=status.HTTP_200_OK,
            )

        with transaction.atomic():
            if result_status == "COMPLETED" and audit_id:
                audit = get_object_or_404(SEOAudit, pk=audit_id)
                audit.status = SEOAudit.Status.COMPLETED
                audit.score = result_data.get("score")
                audit.pages_crawled = result_data.get("pages_crawled", 1)
                audit.total_issues = result_data.get("total_issues", 0)
                audit.critical_issues = result_data.get("critical_issues", 0)
                audit.raw_summary = result_data.get("summary", {})
                audit.completed_at = timezone.now()
                audit.save()

                issues_to_create = [
                    SEOIssue(
                        audit=audit,
                        code=item.get("code", "unknown"),
                        title=item.get("title", "SEO Issue"),
                        description=item.get("description", ""),
                        recommendation=item.get("recommendation", ""),
                        severity=item.get("severity", SEOIssue.Severity.WARNING),
                        page_url=item.get("page_url", audit.website.url),
                    )
                    for item in result_data.get("issues", [])
                ]
                SEOIssue.objects.bulk_create(issues_to_create)

                execution.status = WorkflowExecution.Status.COMPLETED
                execution.result = result_data
                execution.save(update_fields=["status", "result", "updated_at"])

            elif result_status == "COMPLETED" and content_id:
                content = get_object_or_404(GeneratedContent, pk=content_id)
                content.title = result_data.get("title", content.topic)
                content.body = result_data.get("body", "")
                content.meta_title = result_data.get("meta_title", "")[:160]
                content.meta_description = result_data.get("meta_description", "")[:320]
                content.target_keywords = result_data.get("target_keywords", content.target_keywords)
                content.status = GeneratedContent.Status.PENDING_APPROVAL
                content.save()

                ApprovalRequest.objects.get_or_create(content=content)

                execution.status = WorkflowExecution.Status.COMPLETED
                execution.result = result_data
                execution.save(update_fields=["status", "result", "updated_at"])

            else:
                error_msg = request.data.get("error", "Workflow reported failure")
                execution.status = WorkflowExecution.Status.FAILED
                execution.error_message = error_msg
                execution.save(update_fields=["status", "error_message", "updated_at"])

                if audit_id:
                    SEOAudit.objects.filter(pk=audit_id).update(
                        status=SEOAudit.Status.FAILED,
                        error_message=error_msg,
                    )
                if content_id:
                    GeneratedContent.objects.filter(pk=content_id).update(
                        status=GeneratedContent.Status.FAILED,
                    )

        return Response(
            {"status": "saved", "execution_id": str(execution.id)},
            status=status.HTTP_200_OK,
        )