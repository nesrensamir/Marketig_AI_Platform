from rest_framework import serializers
from apps.accounts.models import MarketingWorkspace
from apps.intelligence.models import MarketingOpportunity
from .models import ApprovalRequest, GeneratedContent


class ApprovalRequestSerializer(serializers.ModelSerializer):
    content_topic = serializers.CharField(source="content.topic", read_only=True)
    content_title = serializers.CharField(source="content.title", read_only=True)
    content_type = serializers.CharField(source="content.content_type", read_only=True)

    class Meta:
        model = ApprovalRequest
        fields = [
            "id",
            "content",
            "content_topic",
            "content_title",
            "content_type",
            "status",
            "reviewed_by",
            "reviewer_notes",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "status",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]


class GeneratedContentSerializer(serializers.ModelSerializer):
    approval_id = serializers.SerializerMethodField()

    class Meta:
        model = GeneratedContent
        fields = [
            "id",
            "workspace",
            "opportunity",
            "content_type",
            "topic",
            "title",
            "body",
            "meta_title",
            "meta_description",
            "target_keywords",
            "status",
            "approval_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "workspace", "opportunity", "status", "created_at", "updated_at"]

    def get_approval_id(self, obj):
        if hasattr(obj, "approval_request"):
            return str(obj.approval_request.id)
        return None


class ContentGenerateRequestSerializer(serializers.Serializer):
    workspace = serializers.PrimaryKeyRelatedField(queryset=MarketingWorkspace.objects.all())
    opportunity = serializers.PrimaryKeyRelatedField(
        queryset=MarketingOpportunity.objects.all(),
        required=False,
        allow_null=True,
    )
    content_type = serializers.ChoiceField(
        choices=GeneratedContent.ContentType.choices,
        default=GeneratedContent.ContentType.LANDING_PAGE,
    )
    topic = serializers.CharField(max_length=255)
    target_keywords = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        default=list,
    )

    def validate_workspace(self, workspace):
        user = self.context["request"].user
        if not user.is_platform_admin() and workspace.company_id != user.company_id:
            raise serializers.ValidationError("You do not have permission to access this workspace.")
        return workspace