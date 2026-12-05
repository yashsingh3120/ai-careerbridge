from django.urls import include, path
from rest_framework.routers import DefaultRouter

from placements.views import (
    ApplicationViewSet,
    CompanyViewSet,
    InterviewResultViewSet,
    InterviewViewSet,
    JobViewSet,
    NotificationViewSet,
    PlacementDriveViewSet,
    ResumeViewSet,
)

router = DefaultRouter()
router.register("companies", CompanyViewSet, basename="company")
router.register("drives", PlacementDriveViewSet, basename="placement-drive")
router.register("jobs", JobViewSet, basename="job")
router.register("resumes", ResumeViewSet, basename="resume")
router.register("applications", ApplicationViewSet, basename="application")
router.register("interviews", InterviewViewSet, basename="interview")
router.register("interview-results", InterviewResultViewSet, basename="interview-result")
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    path("", include(router.urls)),
]
