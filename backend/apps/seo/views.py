from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Website, SEOAudit, SEOIssue
from .serializers import WebsiteSerializer, SEOAuditSerializer, SEOIssueSerializer

import httpx
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status

from apps.automation.models import WorkflowExecution
from services.seo.analyzer import UnsafeURLError, analyze_website



class WebsiteListCreateView(APIView):
    """
    GET: List websites scoped to the user's company (or all for Platform Admin).
    POST: Connect a website to a workspace owned by the user's company.
    """

    def get(self, request):
        user = request.user
        if user.is_platform_admin():
            queryset = Website.objects.select_related("workspace").all()
        else:
            queryset = Website.objects.select_related("workspace").filter(
                workspace__company=user.company
            )

        serializer = WebsiteSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = WebsiteSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)




class SEOAuditListCreateView(APIView):
    """
    GET: List SEO audits scoped to the user's company.
    POST: Create a PENDING audit + WorkflowExecution and trigger n8n.
    """

    def get(self, request):
        user = request.user
        qs = SEOAudit.objects.select_related("website", "website__workspace").prefetch_related("issues")
        if not user.is_platform_admin():
            qs = qs.filter(website__workspace__company=user.company)
        return Response(SEOAuditSerializer(qs, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = SEOAuditSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        website = serializer.validated_data["website"]

        audit = SEOAudit.objects.create(
            website=website,
            status=SEOAudit.Status.PENDING,
            started_at=timezone.now(),
        )
        execution = WorkflowExecution.objects.create(
            workspace=website.workspace,
            workflow_type=WorkflowExecution.WorkflowType.SEO_AUDIT,
            status=WorkflowExecution.Status.PENDING,
            payload={
                "audit_id": str(audit.id),
                "website_id": str(website.id),
                "url": website.url,
            },
        )

        # Trigger n8n Webhook
        webhook_payload = {
            "execution_id": str(execution.id),
            "audit_id": str(audit.id),
            "workspace_id": str(website.workspace_id),
            "url": website.url,
        }
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(
                    settings.N8N_SEO_AUDIT_WEBHOOK_URL,
                    json=webhook_payload,
                    headers={"X-N8N-Secret": settings.N8N_WEBHOOK_SECRET},
                )
                resp.raise_for_status()
            execution.status = WorkflowExecution.Status.RUNNING
            execution.save(update_fields=["status", "updated_at"])
            audit.status = SEOAudit.Status.RUNNING
            audit.save(update_fields=["status"])
        except Exception as exc:
            execution.status = WorkflowExecution.Status.FAILED
            execution.error_message = str(exc)
            execution.save(update_fields=["status", "error_message", "updated_at"])
            audit.status = SEOAudit.Status.FAILED
            audit.error_message = f"Failed to trigger automation workflow: {exc}"
            audit.save(update_fields=["status", "error_message"])
            return Response(
                {"error": "Could not trigger SEO audit workflow.", "details": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "audit": SEOAuditSerializer(audit).data,
                "execution_id": str(execution.id),
            },
            status=status.HTTP_202_ACCEPTED,
        )


class SEOAuditDetailView(APIView):
    def _get_object(self, request, pk):
        qs = SEOAudit.objects.select_related("website", "website__workspace").prefetch_related("issues")
        if not request.user.is_platform_admin():
            qs = qs.filter(website__workspace__company=request.user.company)
        return get_object_or_404(qs, pk=pk)

    def get(self, request, pk):
        audit = self._get_object(request, pk)
        return Response(SEOAuditSerializer(audit).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        audit = self._get_object(request, pk)
        audit.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SEOIssueListView(APIView):
    def get(self, request):
        user = request.user
        qs = SEOIssue.objects.select_related("audit", "audit__website", "audit__website__workspace")
        if not user.is_platform_admin():
            qs = qs.filter(audit__website__workspace__company=user.company)
        return Response(SEOIssueSerializer(qs, many=True).data, status=status.HTTP_200_OK)


class InternalSEOAnalyzeView(APIView):
    """
    Internal endpoint called by n8n to run the Python SEO analyzer.
    Protected by X-N8N-Secret instead of JWT.
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        secret = request.headers.get("X-N8N-Secret", "")
        if not settings.N8N_WEBHOOK_SECRET or secret != settings.N8N_WEBHOOK_SECRET:
            return Response({"error": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)

        url = request.data.get("url")
        if not url:
            return Response({"error": "Missing 'url' field"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            result = analyze_website(url)
            return Response(result, status=status.HTTP_200_OK)
        except UnsafeURLError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response({"error": f"Analysis failed: {exc}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class WebsiteDetailView(APIView):
    def delete(self, request, pk):
        qs = Website.objects.select_related("workspace")
        if not request.user.is_platform_admin():
            qs = qs.filter(workspace__company=request.user.company)
        website = get_object_or_404(qs, pk=pk)
        website.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)