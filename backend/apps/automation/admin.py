from django.contrib import admin
from .models import WorkflowExecution


@admin.register(WorkflowExecution)
class WorkflowExecutionAdmin(admin.ModelAdmin):
    list_display = ("workflow_type", "workspace", "status", "created_at", "updated_at")
    list_filter = ("workflow_type", "status")