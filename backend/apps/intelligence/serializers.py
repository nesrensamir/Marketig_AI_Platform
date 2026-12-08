from rest_framework import serializers
from apps.accounts.models import MarketingWorkspace
from .models import CustomerInsight, MarketingOpportunity


class CustomerInsightSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerInsight
        fields = [
            "id",
            "workspace",
            "intent",
            "topic",
            "location",
            "sentiment",
            "frequency",
            "sample_questions",
            "common_objections",
            "source",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class CallScriptExtractSerializer(serializers.Serializer):
    workspace = serializers.PrimaryKeyRelatedField(queryset=MarketingWorkspace.objects.all())
    scripts = serializers.ListField(
        child=serializers.CharField(min_length=5),
        min_length=1,
        max_length=50,
    )

    def validate_workspace(self, workspace):
        user = self.context["request"].user
        if not user.is_platform_admin() and workspace.company_id != user.company_id:
            raise serializers.ValidationError("You do not have permission to access this workspace.")
        return workspace


class MarketingOpportunitySerializer(serializers.ModelSerializer):
    class Meta:
        model = MarketingOpportunity
        fields = [
            "id",
            "workspace",
            "title",
            "description",
            "category",
            "supporting_evidence",
            "suggested_action",
            "priority",
            "confidence_score",
            "estimated_value",
            "related_keywords",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class OpportunityGenerateSerializer(serializers.Serializer):
    workspace = serializers.PrimaryKeyRelatedField(queryset=MarketingWorkspace.objects.all())

    def validate_workspace(self, workspace):
        user = self.context["request"].user
        if not user.is_platform_admin() and workspace.company_id != user.company_id:
            raise serializers.ValidationError("You do not have permission to access this workspace.")
        return workspace


class CopilotChatSerializer(serializers.Serializer):
    workspace = serializers.PrimaryKeyRelatedField(queryset=MarketingWorkspace.objects.all())
    question = serializers.CharField(min_length=3, max_length=1000)

    def validate_workspace(self, workspace):
        user = self.context["request"].user
        if not user.is_platform_admin() and workspace.company_id != user.company_id:
            raise serializers.ValidationError("You do not have permission to access this workspace.")
        return workspace