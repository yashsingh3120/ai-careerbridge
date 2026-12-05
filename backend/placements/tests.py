"""End-to-end backend API tests for AI CareerBridge."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from placements.models import Application, Job, Notification, Resume


class CareerBridgeAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")

    def _auth_as(self, identifier: str, password: str):
        resp = self.client.post(
            reverse("auth-login"),
            {"identifier": identifier, "password": password},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        token = resp.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return resp.data

    def test_all_fifteen_tables_exist(self):
        expected_tables = {
            "users",
            "student_profiles",
            "recruiter_profiles",
            "companies",
            "skills",
            "student_skills",
            "resumes",
            "jobs",
            "job_requirements",
            "applications",
            "placement_drives",
            "interviews",
            "interview_results",
            "notifications",
            "ai_analysis",
        }
        existing_tables = set(connection.introspection.table_names())
        self.assertTrue(expected_tables.issubset(existing_tables))

    def test_student_registration_and_login(self):
        resp = self.client.post(
            reverse("auth-register"),
            {
                "username": "new_mca_student",
                "email": "newmca@careerbridge.edu",
                "password": "StrongPass123!",
                "first_name": "Kiran",
                "last_name": "Das",
                "role": User.Role.STUDENT,
                "roll_number": "MCA2026-099",
                "cgpa": "8.40",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", resp.data)
        self.assertEqual(resp.data["user"]["role"], User.Role.STUDENT)

    def test_student_job_eligibility_and_application_flow(self):
        self._auth_as("student@careerbridge.edu", "Student@123")
        # Aarav has CGPA 8.75 and hasn't applied to Atlassian job yet
        atlassian_job = Job.objects.get(company__name="Atlassian India")

        elig_resp = self.client.get(reverse("job-check-eligibility", args=[atlassian_job.id]))
        self.assertEqual(elig_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(elig_resp.data["is_eligible"])

        apply_resp = self.client.post(
            reverse("application-list"),
            {"job": atlassian_job.id, "cover_note": "Ready for backend systems work"},
            format="json",
        )
        self.assertEqual(apply_resp.status_code, status.HTTP_201_CREATED)
        app_id = apply_resp.data["id"]

        # Officer updates status -> notification created
        self._auth_as("officer@careerbridge.edu", "Officer@123")
        upd_resp = self.client.patch(
            reverse("application-update-status", args=[app_id]),
            {"status": Application.Status.SHORTLISTED, "reviewer_notes": "Great CGPA & skills"},
            format="json",
        )
        self.assertEqual(upd_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_resp.data["status"], Application.Status.SHORTLISTED)
        self.assertTrue(
            Notification.objects.filter(
                user__email="student@careerbridge.edu",
                title__icontains="Application Status Updated",
            ).exists()
        )

    def test_ai_modular_endpoints_without_gemini_key(self):
        self._auth_as("student@careerbridge.edu", "Student@123")

        resume_resp = self.client.post(
            reverse("ai-resume-analyze"),
            {"target_role": "Full Stack Developer"},
            format="json",
        )
        self.assertEqual(resume_resp.status_code, status.HTTP_200_OK)
        self.assertIn("ats_score", resume_resp.data)
        self.assertEqual(resume_resp.data["provider"], "heuristic_fallback")

        rec_resp = self.client.get(reverse("ai-job-recommendations"))
        self.assertEqual(rec_resp.status_code, status.HTTP_200_OK)
        self.assertGreater(len(rec_resp.data["recommendations"]), 0)

        gap_resp = self.client.post(
            reverse("ai-skill-gap"),
            {"target_role": "AI/ML Engineer"},
            format="json",
        )
        self.assertEqual(gap_resp.status_code, status.HTTP_200_OK)
        self.assertIn("roadmap", gap_resp.data)

        prep_resp = self.client.post(
            reverse("ai-interview-prep"),
            {"topic": "Full Stack Developer", "round_type": "TECHNICAL_1"},
            format="json",
        )
        self.assertEqual(prep_resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(prep_resp.data["questions"]), 3)

        chat_resp = self.client.post(
            reverse("ai-career-assistant"),
            {"message": "How can I improve my resume ATS score?"},
            format="json",
        )
        self.assertEqual(chat_resp.status_code, status.HTTP_200_OK)
        self.assertIn("reply", chat_resp.data)

    def test_analytics_and_reportlab_pdf_generation(self):
        self._auth_as("officer@careerbridge.edu", "Officer@123")

        analytics_resp = self.client.get(reverse("reports-analytics"))
        self.assertEqual(analytics_resp.status_code, status.HTTP_200_OK)
        self.assertIn("kpis", analytics_resp.data)

        pdf_resp = self.client.get(reverse("reports-placement-pdf"))
        self.assertEqual(pdf_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_resp["Content-Type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))

        csv_resp = self.client.get(reverse("reports-applications-csv"))
        self.assertEqual(csv_resp.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", csv_resp["Content-Type"])
