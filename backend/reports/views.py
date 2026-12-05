"""Analytics aggregation, ReportLab PDF report generation, and CSV exports."""

import csv
from io import BytesIO
from xml.sax.saxutils import escape

from django.db.models import Avg, Count, Max
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import StudentProfile, User
from accounts.permissions import IsAdminOfficerOrRecruiter, IsAdminOrOfficer, is_approved_recruiter
from ai_engine.models import AIAnalysis
from placements.models import Application, Company, Interview, Job, PlacementDrive


class AnalyticsOverviewView(APIView):
    """Role-aware placement and portal analytics for dashboards and Recharts."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        total_students = StudentProfile.objects.count()
        placed_students = StudentProfile.objects.filter(
            placement_status=StudentProfile.PlacementStatus.PLACED
        ).count()
        interviewing_students = StudentProfile.objects.filter(
            placement_status=StudentProfile.PlacementStatus.INTERVIEWING
        ).count()
        total_companies = Company.objects.count()
        open_jobs = Job.objects.filter(status=Job.Status.OPEN).count()
        total_applications = Application.objects.count()
        upcoming_drives = PlacementDrive.objects.filter(
            status__in=[PlacementDrive.Status.UPCOMING, PlacementDrive.Status.ONGOING]
        ).count()

        avg_ctc = Job.objects.filter(status=Job.Status.OPEN).aggregate(avg=Avg("ctc_lpa"))["avg"] or 0
        highest_ctc = Job.objects.aggregate(mx=Max("ctc_lpa"))["mx"] or 0

        status_rows = (
            Application.objects.values("status")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        application_pipeline = [
            {"status": row["status"], "count": row["count"]} for row in status_rows
        ]

        dept_rows = (
            StudentProfile.objects.values("department")
            .annotate(
                total=Count("id"),
                placed=Count("id", filter=models_Q_placed()),
                avg_cgpa=Avg("cgpa"),
            )
            .order_by("department")
        )
        department_stats = [
            {
                "department": row["department"],
                "total": row["total"],
                "placed": row["placed"],
                "avg_cgpa": round(float(row["avg_cgpa"] or 0), 2),
            }
            for row in dept_rows
        ]

        company_rows = (
            Company.objects.annotate(
                applications_count=Count("jobs__applications"),
                jobs_count=Count("jobs", distinct=True),
            )
            .order_by("-applications_count")[:6]
        )
        top_companies = [
            {
                "name": c.name,
                "applications": c.applications_count,
                "jobs": c.jobs_count,
                "tier": c.tier,
            }
            for c in company_rows
        ]

        trend_rows = (
            Application.objects.annotate(month=TruncMonth("applied_at"))
            .values("month")
            .annotate(applications=Count("id"))
            .order_by("month")
        )
        monthly_trend = [
            {
                "month": row["month"].strftime("%b %Y") if row["month"] else "Current",
                "applications": row["applications"],
            }
            for row in trend_rows
        ]

        placement_rate = round((placed_students / total_students) * 100, 1) if total_students else 0.0

        return Response(
            {
                "kpis": {
                    "total_students": total_students,
                    "placed_students": placed_students,
                    "interviewing_students": interviewing_students,
                    "placement_rate": placement_rate,
                    "total_companies": total_companies,
                    "open_jobs": open_jobs,
                    "total_applications": total_applications,
                    "upcoming_drives": upcoming_drives,
                    "avg_ctc_lpa": round(float(avg_ctc), 2),
                    "highest_ctc_lpa": round(float(highest_ctc), 2),
                },
                "application_pipeline": application_pipeline,
                "department_stats": department_stats,
                "top_companies": top_companies,
                "monthly_trend": monthly_trend,
            }
        )


def models_Q_placed():
    from django.db.models import Q

    return Q(placement_status=StudentProfile.PlacementStatus.PLACED)


class PlacementSummaryPDFView(APIView):
    """Generate a formal ReportLab PDF report of campus placement statistics."""

    permission_classes = [IsAdminOfficerOrRecruiter]

    def get(self, request):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, title="AI CareerBridge Placement Report")
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("AI CareerBridge — Campus Placement Summary Report", styles["Title"]))
        elements.append(Spacer(1, 12))

        total_students = StudentProfile.objects.count()
        placed = StudentProfile.objects.filter(placement_status=StudentProfile.PlacementStatus.PLACED).count()
        total_companies = Company.objects.count()
        open_jobs = Job.objects.filter(status=Job.Status.OPEN).count()
        total_apps = Application.objects.count()
        scheduled_interviews = Interview.objects.filter(status=Interview.Status.SCHEDULED).count()
        rate = round((placed / total_students) * 100, 1) if total_students else 0

        summary_data = [
            ["Metric", "Value"],
            ["Total Registered Students", str(total_students)],
            ["Placed Students", f"{placed} ({rate}%)"],
            ["Registered Partner Companies", str(total_companies)],
            ["Open Job Postings", str(open_jobs)],
            ["Total Applications Submitted", str(total_apps)],
            ["Scheduled Interviews", str(scheduled_interviews)],
        ]
        summary_table = Table(summary_data, colWidths=[260, 200])
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(summary_table)
        elements.append(Spacer(1, 20))

        elements.append(Paragraph("Recent Job Offerings & Applications", styles["Heading2"]))
        elements.append(Spacer(1, 8))
        job_rows = [["Company", "Role", "CTC (LPA)", "Min CGPA", "Applications"]]
        for job in Job.objects.select_related("company").annotate(app_cnt=Count("applications"))[:12]:
            job_rows.append(
                [
                    job.company.name[:24],
                    job.title[:28],
                    f"{job.ctc_lpa}",
                    f"{job.min_cgpa}",
                    str(job.app_cnt),
                ]
            )
        job_table = Table(job_rows, colWidths=[110, 150, 70, 65, 75])
        job_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#374151")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(job_table)

        doc.build(elements)
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="careerbridge_placement_report.pdf"'
        return response


class StudentReadinessPDFView(APIView):
    """Generate a personalized Student Career & AI Readiness PDF report with access control."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        user = request.user
        if user.role == User.Role.STUDENT:
            if not hasattr(user, "student_profile"):
                return Response({"detail": "No student profile found."}, status=404)
            student = user.student_profile
        elif user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser:
            student_id = request.query_params.get("student_id")
            student = (
                StudentProfile.objects.filter(id=student_id).first()
                if student_id
                else StudentProfile.objects.first()
            )
            if not student:
                return Response({"detail": "No student profile found."}, status=404)
        elif user.role == User.Role.RECRUITER:
            if not is_approved_recruiter(user) or not user.recruiter_profile.company_id:
                raise PermissionDenied("Approved recruiter profile required.")
            student_id = request.query_params.get("student_id")
            if not student_id:
                return Response({"detail": "student_id query parameter is required."}, status=400)
            student = StudentProfile.objects.filter(
                id=student_id,
                applications__job__company_id=user.recruiter_profile.company_id,
            ).first()
            if not student:
                raise PermissionDenied("You can only view readiness reports for applicants to your company.")
        else:
            raise PermissionDenied("Not authorized.")

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, title="Student Career Readiness Report")
        styles = getSampleStyleSheet()
        full_name = escape(student.user.get_full_name() or student.user.username)
        elements = [
            Paragraph(
                f"AI CareerBridge — Career Readiness Report: {full_name}",
                styles["Title"],
            ),
            Spacer(1, 10),
            Paragraph(
                escape(
                    f"Roll No: {student.roll_number} | Department: {student.department} | "
                    f"CGPA: {student.cgpa} | Target Role: {student.career_goal} | Status: {student.placement_status}"
                ),
                styles["Normal"],
            ),
            Spacer(1, 14),
        ]

        skills = list(student.student_skills.select_related("skill").all())
        skill_rows = [["Skill", "Category", "Proficiency", "Years"]]
        for ss in skills:
            skill_rows.append([ss.skill.name, ss.skill.category, ss.proficiency, str(ss.years_experience)])
        if len(skill_rows) == 1:
            skill_rows.append(["No skills added yet", "-", "-", "-"])

        skill_table = Table(skill_rows, colWidths=[160, 120, 110, 70])
        skill_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(Paragraph("Verified Skill Inventory", styles["Heading2"]))
        elements.append(skill_table)
        elements.append(Spacer(1, 16))

        latest_ai = AIAnalysis.objects.filter(student=student).first()
        elements.append(Paragraph("Latest AI Assessment Summary", styles["Heading2"]))
        if latest_ai:
            elements.append(
                Paragraph(
                    escape(
                        f"Type: {latest_ai.get_analysis_type_display()} | Engine: {latest_ai.provider} | "
                        f"Score: {latest_ai.score or 'N/A'}"
                    ),
                    styles["Normal"],
                )
            )
        else:
            elements.append(
                Paragraph("Run Resume Analyzer or Skill Gap Analysis to populate insights.", styles["Normal"])
            )

        doc.build(elements)
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="readiness_{student.roll_number}.pdf"'
        return response


class ApplicationsCSVExportView(APIView):
    """Export placement applications to CSV for spreadsheet review."""

    permission_classes = [IsAdminOrOfficer]

    def get(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="careerbridge_applications.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Application ID",
                "Roll Number",
                "Student Name",
                "Department",
                "CGPA",
                "Company",
                "Role",
                "Match Score",
                "Status",
                "Applied At",
            ]
        )
        for app in Application.objects.select_related("student__user", "job__company").all():
            writer.writerow(
                [
                    app.id,
                    app.student.roll_number,
                    app.student.user.get_full_name() or app.student.user.username,
                    app.student.department,
                    app.student.cgpa,
                    app.job.company.name,
                    app.job.title,
                    app.match_score,
                    app.status,
                    app.applied_at.strftime("%Y-%m-%d %H:%M"),
                ]
            )
        return response
