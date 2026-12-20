from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404

from apps.accounts.models import MarketingWorkspace
from apps.content.models import ApprovalRequest, GeneratedContent
from apps.seo.models import SEOAudit, Website
from services.ai.client import AIServiceError
from services.marketing.call_extractor import extract_insights_from_scripts
from services.marketing.copilot import ask_marketing_copilot
from services.marketing.opportunity_engine import generate_marketing_opportunities
from .models import CustomerInsight, MarketingOpportunity
from .serializers import (
    CallScriptExtractSerializer,
    CopilotChatSerializer,
    CustomerInsightSerializer,
    MarketingOpportunitySerializer,
    OpportunityGenerateSerializer,
)


class CustomerInsightListView(APIView):
    def get(self, request):
        qs = CustomerInsight.objects.select_related("workspace")
        if not request.user.is_platform_admin():
            qs = qs.filter(workspace__company=request.user.company)
        return Response(CustomerInsightSerializer(qs, many=True).data, status=status.HTTP_200_OK)


class CustomerInsightExtractView(APIView):
    """
    POST: Accepts raw call scripts, anonymizes PII, extracts insights via AI,
    and aggregates frequency into CustomerInsight records.
    """

    def post(self, request):
        serializer = CallScriptExtractSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        workspace = serializer.validated_data["workspace"]
        scripts = serializer.validated_data["scripts"]

        try:
            extracted = extract_insights_from_scripts(scripts, industry=workspace.industry)
        except AIServiceError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        saved_insights = []
        for item in extracted:
            topic = item.get("topic", "general_inquiry").strip().lower()
            intent = item.get("intent", "service_inquiry").strip().lower()
            location = item.get("location", "").strip()
            freq = max(1, int(item.get("frequency", 1)))

            insight, created = CustomerInsight.objects.get_or_create(
                workspace=workspace,
                topic=topic,
                intent=intent,
                location=location,
                defaults={
                    "sentiment": item.get("sentiment", CustomerInsight.Sentiment.NEUTRAL),
                    "frequency": freq,
                    "sample_questions": item.get("sample_questions", []),
                    "common_objections": item.get("common_objections", []),
                },
            )
            if not created:
                insight.frequency += freq
                insight.sample_questions = list(
                    dict.fromkeys(insight.sample_questions + item.get("sample_questions", []))
                )[:10]
                insight.common_objections = list(
                    dict.fromkeys(insight.common_objections + item.get("common_objections", []))
                )[:10]
                insight.save(update_fields=["frequency", "sample_questions", "common_objections", "updated_at"])

            saved_insights.append(insight)

        return Response(
            CustomerInsightSerializer(saved_insights, many=True).data,
            status=status.HTTP_201_CREATED,
        )


class OpportunityListView(APIView):
    def get(self, request):
        qs = MarketingOpportunity.objects.select_related("workspace")
        if not request.user.is_platform_admin():
            qs = qs.filter(workspace__company=request.user.company)
        return Response(MarketingOpportunitySerializer(qs, many=True).data, status=status.HTTP_200_OK)


class OpportunityGenerateView(APIView):
    """
    POST: Combines Workspace Context + Latest SEO Audit + Top Customer Insights
    to generate and store prioritized MarketingOpportunity records.
    """

    def post(self, request):
        serializer = OpportunityGenerateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        workspace = serializer.validated_data["workspace"]

        latest_audit = (
            SEOAudit.objects.filter(
                website__workspace=workspace,
                status=SEOAudit.Status.COMPLETED,
            )
            .prefetch_related("issues")
            .first()
        )
        seo_summary = (
            {
                "website": latest_audit.website.url,
                "score": latest_audit.score,
                "total_issues": latest_audit.total_issues,
                "critical_issues": latest_audit.critical_issues,
                "top_issues": [i.title for i in latest_audit.issues.all()[:5]],
            }
            if latest_audit
            else {"note": "No completed SEO audit yet"}
        )

        insights_qs = CustomerInsight.objects.filter(workspace=workspace)[:10]
        customer_insights = [
            {
                "topic": ins.topic,
                "intent": ins.intent,
                "location": ins.location,
                "sentiment": ins.sentiment,
                "frequency": ins.frequency,
                "sample_questions": ins.sample_questions[:3],
                "common_objections": ins.common_objections[:3],
            }
            for ins in insights_qs
        ]

        workspace_context = {
            "name": workspace.name,
            "industry": workspace.industry,
            "description": workspace.business_description,
            "target_audience": workspace.target_audience,
            "target_locations": workspace.target_locations,
            "marketing_goals": workspace.marketing_goals,
        }

        try:
            generated = generate_marketing_opportunities(
                workspace_context=workspace_context,
                seo_summary=seo_summary,
                customer_insights=customer_insights,
            )
        except AIServiceError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        created_opps = []
        for item in generated:
            opp = MarketingOpportunity.objects.create(
                workspace=workspace,
                title=item.get("title", "Marketing Opportunity"),
                description=item.get("description", ""),
                category=item.get("category", "landing_page"),
                supporting_evidence=item.get("supporting_evidence", {}),
                suggested_action=item.get("suggested_action", ""),
                priority=item.get("priority", MarketingOpportunity.Priority.MEDIUM),
                confidence_score=float(item.get("confidence_score", 0.75)),
                estimated_value=item.get("estimated_value", ""),
                related_keywords=item.get("related_keywords", []),
            )
            created_opps.append(opp)

        return Response(
            MarketingOpportunitySerializer(created_opps, many=True).data,
            status=status.HTTP_201_CREATED,
        )


class CopilotChatView(APIView):
    """
    POST: Grounded AI Marketing Copilot Q&A over workspace SEO, call insights, and opportunities.
    """

    def post(self, request):
        serializer = CopilotChatSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        workspace = serializer.validated_data["workspace"]
        question = serializer.validated_data["question"]

        latest_audit = (
            SEOAudit.objects.filter(
                website__workspace=workspace,
                status=SEOAudit.Status.COMPLETED,
            )
            .prefetch_related("issues")
            .first()
        )
        seo_summary = (
            {
                "website": latest_audit.website.url,
                "score": latest_audit.score,
                "total_issues": latest_audit.total_issues,
                "critical_issues": latest_audit.critical_issues,
                "top_issues": [i.title for i in latest_audit.issues.all()[:5]],
            }
            if latest_audit
            else {"note": "No completed SEO audit yet"}
        )

        customer_insights = list(
            CustomerInsight.objects.filter(workspace=workspace).values(
                "topic", "intent", "location", "sentiment", "frequency", "sample_questions"
            )[:8]
        )
        opportunities = list(
            MarketingOpportunity.objects.filter(workspace=workspace, status=MarketingOpportunity.Status.OPEN).values(
                "title", "category", "priority", "suggested_action", "estimated_value"
            )[:5]
        )
        workspace_context = {
            "name": workspace.name,
            "industry": workspace.industry,
            "description": workspace.business_description,
            "target_audience": workspace.target_audience,
            "target_locations": workspace.target_locations,
        }

        try:
            reply = ask_marketing_copilot(
                question=question,
                workspace_context=workspace_context,
                seo_summary=seo_summary,
                customer_insights=customer_insights,
                opportunities=opportunities,
            )
            return Response(reply, status=status.HTTP_200_OK)
        except AIServiceError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)


class DashboardSummaryView(APIView):
    """
    GET: Single-request KPI summary for the Next.js SaaS Dashboard.
    """

    def get(self, request):
        user = request.user
        ws_qs = MarketingWorkspace.objects.all()
        if not user.is_platform_admin():
            ws_qs = ws_qs.filter(company=user.company)

        workspace = ws_qs.first()
        if not workspace:
            return Response({"workspace": None}, status=status.HTTP_200_OK)

        latest_audit = SEOAudit.objects.filter(
            website__workspace=workspace,
            status=SEOAudit.Status.COMPLETED,
        ).first()

        return Response(
            {
                "workspace": {
                    "id": str(workspace.id),
                    "name": workspace.name,
                    "industry": workspace.industry,
                },
                "kpis": {
                    "websites_count": Website.objects.filter(workspace=workspace, is_active=True).count(),
                    "latest_seo_score": latest_audit.score if latest_audit else None,
                    "total_seo_issues": latest_audit.total_issues if latest_audit else 0,
                    "customer_insights_count": CustomerInsight.objects.filter(workspace=workspace).count(),
                    "open_opportunities_count": MarketingOpportunity.objects.filter(
                        workspace=workspace, status=MarketingOpportunity.Status.OPEN
                    ).count(),
                    "pending_approvals_count": ApprovalRequest.objects.filter(
                        content__workspace=workspace, status=ApprovalRequest.Status.PENDING
                    ).count(),
                    "approved_content_count": GeneratedContent.objects.filter(
                        workspace=workspace, status=GeneratedContent.Status.APPROVED
                    ).count(),
                },
            },
            status=status.HTTP_200_OK,
        )



class CustomerInsightDetailView(APIView):
    def delete(self, request, pk):
        qs = CustomerInsight.objects.select_related("workspace")
        if not request.user.is_platform_admin():
            qs = qs.filter(workspace__company=request.user.company)
        insight = get_object_or_404(qs, pk=pk)
        insight.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OpportunityDetailView(APIView):
    def delete(self, request, pk):
        qs = MarketingOpportunity.objects.select_related("workspace")
        if not request.user.is_platform_admin():
            qs = qs.filter(workspace__company=request.user.company)
        opportunity = get_object_or_404(qs, pk=pk)
        opportunity.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)