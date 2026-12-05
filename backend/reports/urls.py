from django.urls import path

from reports.views import (
    AnalyticsOverviewView,
    ApplicationsCSVExportView,
    PlacementSummaryPDFView,
    StudentReadinessPDFView,
)

urlpatterns = [
    path("analytics/", AnalyticsOverviewView.as_view(), name="reports-analytics"),
    path("placement-summary/pdf/", PlacementSummaryPDFView.as_view(), name="reports-placement-pdf"),
    path("student-readiness/pdf/", StudentReadinessPDFView.as_view(), name="reports-student-pdf"),
    path("applications/csv/", ApplicationsCSVExportView.as_view(), name="reports-applications-csv"),
]
