from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Company, MarketingWorkspace, User


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Platform Access", {"fields": ("role", "company")}),
    )
    list_display = ("username", "email", "role", "company", "is_staff")


@admin.register(MarketingWorkspace)
class MarketingWorkspaceAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "industry", "preferred_language", "created_at")
    list_filter = ("industry", "preferred_language")