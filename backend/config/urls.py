from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("admin/", admin.site.urls),
    # JWT Auth
    path("api/v1/auth/login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    # Marketing APIs
    path("api/v1/marketing/", include("apps.accounts.urls")),
    path("api/v1/marketing/", include("apps.seo.urls")),
    path("api/v1/marketing/automation/", include("apps.automation.urls")),
    path("api/v1/marketing/", include("apps.intelligence.urls")),
    path("api/v1/marketing/", include("apps.content.urls")),
]