"""Root URL configuration for AI CareerBridge."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(_request):
    """Lightweight health check endpoint for deployments and monitoring."""
    return JsonResponse(
        {
            "status": "ok",
            "service": "AI CareerBridge API",
            "database_engine": settings.DATABASES["default"]["ENGINE"],
            "gemini_configured": bool(settings.GEMINI_API_KEY),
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

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
