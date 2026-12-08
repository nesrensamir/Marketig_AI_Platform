from urllib.parse import urlparse
from rest_framework import serializers
from .models import Website, SEOAudit, SEOIssue


class WebsiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Website
        fields = [
            "id",
            "workspace",
            "url",
            "domain",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "domain", "created_at", "updated_at"]

    def validate_workspace(self, workspace):
        user = self.context["request"].user
        if not user.is_platform_admin() and workspace.company_id != user.company_id:
            raise serializers.ValidationError(
                "You do not have permission to add websites to this workspace."
            )
        return workspace

    def create(self, validated_data):
        parsed = urlparse(validated_data["url"])
        validated_data["domain"] = parsed.netloc.lower()
        return super().create(validated_data)



class SEOIssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = SEOIssue
        fields = [
            "id",
            "code",
            "title",
            "description",
            "recommendation",
            "severity",
            "page_url",
            "created_at",
        ]


class SEOAuditSerializer(serializers.ModelSerializer):
    website_url = serializers.CharField(source="website.url", read_only=True)
    issues = SEOIssueSerializer(many=True, read_only=True)

    class Meta:
        model = SEOAudit
        fields = [
            "id",
            "website",
            "website_url",
            "status",
            "score",
            "pages_crawled",
            "total_issues",
            "critical_issues",
            "raw_summary",
            "error_message",
            "started_at",
            "completed_at",
            "created_at",
            "issues",
        ]
        read_only_fields = [
            "id",
            "website_url",
            "status",
            "score",
            "pages_crawled",
            "total_issues",
            "critical_issues",
            "raw_summary",
            "error_message",
            "started_at",
            "completed_at",
            "created_at",
            "issues",
        ]

    def validate_website(self, website):
        user = self.context["request"].user
        if not user.is_platform_admin() and website.workspace.company_id != user.company_id:
            raise serializers.ValidationError("You do not have permission to audit this website.")
        return website


