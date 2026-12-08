from django.urls import path
from .views import AutomationPingView,AutomationCallbackView

urlpatterns = [
    path("ping/", AutomationPingView.as_view(), name="automation-ping"),
    path("callback/", AutomationCallbackView.as_view(), name="automation-callback"),
]