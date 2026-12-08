from rest_framework import serializers
from .models import MarketingWorkspace


class MarketingWorkspaceSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = MarketingWorkspace
        fields = [
            "id",
            "company",
            "company_name",
            "name",
            "industry",
            "business_description",
            "target_audience",
            "target_locations",
            "marketing_goals",
            "preferred_language",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "company", "company_name", "created_at", "updated_at"]