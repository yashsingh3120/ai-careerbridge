"""Root URL configuration for AI CareerBridge."""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(_request):
    """Lightweight health check endpoint without exposing internal settings."""
    return JsonResponse(
        {
            "status": "ok",
            "service": "AI CareerBridge API",
        }
    )


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("placements.urls")),
    path("api/ai/", include("ai_engine.urls")),
    path("api/reports/", include("reports.urls")),
]
