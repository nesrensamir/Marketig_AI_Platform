from django.contrib import admin
from .models import CustomerInsight, MarketingOpportunity


@admin.register(CustomerInsight)
class CustomerInsightAdmin(admin.ModelAdmin):
    list_display = ("topic", "intent", "location", "sentiment", "frequency", "workspace")
    list_filter = ("intent", "sentiment")


@admin.register(MarketingOpportunity)
class MarketingOpportunityAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "priority", "confidence_score", "status", "workspace")
    list_filter = ("priority", "status", "category")