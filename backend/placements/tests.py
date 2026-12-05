"""End-to-end backend API tests for AI CareerBridge."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase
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


class CareerBridgeSecurityTests(APITestCase):
    """Defensive security tests covering privilege escalation, IDOR, OAuth, and upload validation."""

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
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
        return resp.data

    def test_privilege_escalation_blocked_on_me_and_user_management(self):
        from accounts.models import Skill, StudentProfile

        auth_data = self._auth_as("student@careerbridge.edu", "Student@123")
        student_user_id = auth_data["user"]["id"]

        # Student cannot escalate role, is_verified, or username via /api/auth/me/
        resp = self.client.patch(
            reverse("auth-me"),
            {
                "role": User.Role.SUPER_ADMIN,
                "is_verified": True,
                "is_active": False,
                "username": "pwned_admin",
                "first_name": "Aarav",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        user_obj = User.objects.get(id=student_user_id)
        self.assertEqual(user_obj.role, User.Role.STUDENT)
        self.assertEqual(user_obj.username, "student_aarav")

        # Student cannot access UserManagementViewSet or delete global skills
        self.assertEqual(
            self.client.get(reverse("user-management-list")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        skill = Skill.objects.first()
        self.assertEqual(
            self.client.delete(reverse("skill-detail", args=[skill.id])).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Placement Officer cannot promote anyone to SUPER_ADMIN or modify SUPER_ADMIN
        self._auth_as("officer@careerbridge.edu", "Officer@123")
        super_admin = User.objects.get(role=User.Role.SUPER_ADMIN)
        self.assertEqual(
            self.client.patch(
                reverse("user-management-detail", args=[super_admin.id]),
                {"is_active": False},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                reverse("user-management-detail", args=[student_user_id]),
                {"role": User.Role.SUPER_ADMIN},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Verify student profile IDOR & self-tampering blocked
        self._auth_as("student@careerbridge.edu", "Student@123")
        ananya = StudentProfile.objects.get(roll_number="MCA2026-002")
        self.assertIn(
            self.client.patch(
                reverse("student-profile-detail", args=[ananya.id]),
                {"cgpa": "9.99"},
                format="json",
            ).status_code,
            (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND),
        )
        self.client.patch(
            reverse("student-profile-me"),
            {"placement_status": "PLACED", "roll_number": "FORGED-01", "backlogs": 0},
            format="json",
        )
        aarav = StudentProfile.objects.get(roll_number="MCA2026-001")
        self.assertNotEqual(aarav.placement_status, StudentProfile.PlacementStatus.PLACED)

    def test_recruiter_requires_approval_and_cannot_self_approve(self):
        from accounts.models import RecruiterProfile

        reg_resp = self.client.post(
            reverse("auth-register"),
            {
                "username": "pending_recruiter",
                "email": "pending.hr@example.com",
                "password": "StrongPassword!99",
                "first_name": "Meera",
                "last_name": "K",
                "role": User.Role.RECRUITER,
                "designation": "HR Lead",
            },
            format="json",
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(reg_resp.data.get("approval_pending"))
        self.assertNotIn("access", reg_resp.data)

        # Unapproved recruiter cannot log in
        login_resp = self.client.post(
            reverse("auth-login"),
            {"identifier": "pending.hr@example.com", "password": "StrongPassword!99"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Officer approves recruiter -> now login succeeds
        rec_profile = RecruiterProfile.objects.get(user__username="pending_recruiter")
        self._auth_as("officer@careerbridge.edu", "Officer@123")
        app_resp = self.client.post(
            reverse("recruiter-profile-approve", args=[rec_profile.id]),
            {"is_approved": True},
            format="json",
        )
        self.assertEqual(app_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(app_resp.data["is_approved"])

        self.client.credentials()
        ok_login = self.client.post(
            reverse("auth-login"),
            {"identifier": "pending.hr@example.com", "password": "StrongPassword!99"},
            format="json",
        )
        self.assertEqual(ok_login.status_code, status.HTTP_200_OK)
        self.assertIn("access", ok_login.data)

        # Recruiter cannot self-assign another company or alter approval
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {ok_login.data['access']}")
        from placements.models import Company

        razorpay = Company.objects.get(name="Razorpay")
        self.client.patch(
            reverse("recruiter-profile-detail", args=[rec_profile.id]),
            {"company": razorpay.id, "is_approved": False},
            format="json",
        )
        rec_profile.refresh_from_db()
        self.assertIsNone(rec_profile.company)
        self.assertTrue(rec_profile.is_approved)

    def test_cross_company_idor_and_application_tampering_blocked(self):
        from accounts.models import StudentProfile
        from placements.models import Company, Interview

        # Razorpay recruiter cannot edit Zoho Corp or Zoho's jobs/applications/interviews
        self._auth_as("recruiter@careerbridge.edu", "Recruiter@123")
        zoho = Company.objects.get(name="Zoho Corp")
        zoho_job = Job.objects.get(company=zoho)
        zoho_app = Application.objects.filter(job=zoho_job).first()

        self.assertEqual(
            self.client.patch(
                reverse("company-detail", args=[zoho.id]),
                {"name": "Hijacked Corp"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                reverse("job-detail", args=[zoho_job.id]),
                {"title": "Hijacked Role"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertIn(
            self.client.patch(
                reverse("application-update-status", args=[zoho_app.id]),
                {"status": Application.Status.REJECTED},
                format="json",
            ).status_code,
            (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND),
        )
        self.assertEqual(
            self.client.get(reverse("ai-history")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Cannot download readiness PDF for student who never applied to Razorpay
        rohan = StudentProfile.objects.get(roll_number="MCA2026-003")
        self.assertEqual(
            self.client.get(f"{reverse('reports-student-pdf')}?student_id={rohan.id}").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Student cannot tamper application status or attach another student's resume
        self._auth_as("student@careerbridge.edu", "Student@123")
        aarav = StudentProfile.objects.get(roll_number="MCA2026-001")
        ananya = StudentProfile.objects.get(roll_number="MCA2026-002")
        other_resume = Resume.objects.create(
            student=ananya, title="Ananya_Private.pdf", extracted_text="Private"
        )
        atlassian_job = Job.objects.get(company__name="Atlassian India")
        self.assertEqual(
            self.client.post(
                reverse("application-list"),
                {"job": atlassian_job.id, "resume": other_resume.id},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        aarav_app = Application.objects.filter(student=aarav).first()
        self.assertEqual(
            self.client.patch(
                reverse("application-detail", args=[aarav_app.id]),
                {"status": Application.Status.ACCEPTED},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Users cannot forge notifications
        self.assertEqual(
            self.client.post(
                reverse("notification-list"),
                {"title": "Fake", "message": "Fake"},
                format="json",
            ).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_resume_pdf_upload_validation(self):
        self._auth_as("student@careerbridge.edu", "Student@123")

        bad_ext = SimpleUploadedFile("malware.exe", b"MZ\x90\x00", content_type="application/octet-stream")
        resp1 = self.client.post(
            reverse("resume-list"),
            {"title": "Bad File", "file": bad_ext},
            format="multipart",
        )
        self.assertEqual(resp1.status_code, status.HTTP_400_BAD_REQUEST)

        fake_pdf = SimpleUploadedFile("fake.pdf", b"not actually a pdf", content_type="application/pdf")
        resp2 = self.client.post(
            reverse("resume-list"),
            {"title": "Fake PDF", "file": fake_pdf},
            format="multipart",
        )
        self.assertEqual(resp2.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid PDF generated by ReportLab parses cleanly via PyMuPDF
        from io import BytesIO
        from reportlab.pdfgen import canvas

        buf = BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(72, 720, "Aarav Sharma MCA Python Django PostgreSQL Resume")
        c.save()
        valid_pdf = SimpleUploadedFile("valid_resume.pdf", buf.getvalue(), content_type="application/pdf")
        resp3 = self.client.post(
            reverse("resume-list"),
            {"title": "Valid PDF Resume", "file": valid_pdf},
            format="multipart",
        )
        self.assertEqual(resp3.status_code, status.HTTP_201_CREATED)
        self.assertIn("Django", resp3.data["extracted_text"])

    def test_google_oauth_security_checks(self):
        from unittest.mock import patch
        from django.test import override_settings

        with override_settings(GOOGLE_OAUTH_CLIENT_ID="test-google-client-id"):
            with patch(
                "google.oauth2.id_token.verify_oauth2_token",
                return_value={
                    "iss": "https://accounts.google.com",
                    "sub": "google-sub-unverified",
                    "email": "unverified@careerbridge.edu",
                    "email_verified": False,
                },
            ):
                resp = self.client.post(
                    reverse("auth-google"), {"credential": "dummy"}, format="json"
                )
                self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

            # Privileged officer account cannot be auto-linked via email claim alone
            with patch(
                "google.oauth2.id_token.verify_oauth2_token",
                return_value={
                    "iss": "https://accounts.google.com",
                    "sub": "google-sub-attacker",
                    "email": "officer@careerbridge.edu",
                    "email_verified": True,
                },
            ):
                resp2 = self.client.post(
                    reverse("auth-google"), {"credential": "dummy"}, format="json"
                )
                self.assertEqual(resp2.status_code, status.HTTP_403_FORBIDDEN)

            # Verified student email signs in cleanly
            with patch(
                "google.oauth2.id_token.verify_oauth2_token",
                return_value={
                    "iss": "https://accounts.google.com",
                    "sub": "google-sub-verified-student",
                    "email": "google.student@careerbridge.edu",
                    "email_verified": True,
                    "given_name": "Gauri",
                    "family_name": "Sen",
                },
            ):
                resp3 = self.client.post(
                    reverse("auth-google"), {"credential": "dummy"}, format="json"
                )
                self.assertEqual(resp3.status_code, status.HTTP_200_OK)
                self.assertEqual(resp3.data["user"]["role"], User.Role.STUDENT)

    def test_token_refresh_logout_and_health_privacy(self):
        health = self.client.get(reverse("health-check"))
        self.assertEqual(health.status_code, status.HTTP_200_OK)
        health_json = health.json()
        self.assertEqual(health_json["status"], "ok")
        self.assertNotIn("database_engine", health_json)
        self.assertNotIn("gemini_configured", health_json)

        auth_data = self._auth_as("student@careerbridge.edu", "Student@123")
        refresh_token = auth_data["refresh"]

        ref_resp = self.client.post(
            reverse("auth-refresh"), {"refresh": refresh_token}, format="json"
        )
        self.assertEqual(ref_resp.status_code, status.HTTP_200_OK)
        new_refresh = ref_resp.data["refresh"]

        # Logout blacklists the current refresh token
        out_resp = self.client.post(
            reverse("auth-logout"), {"refresh": new_refresh}, format="json"
        )
        self.assertEqual(out_resp.status_code, status.HTTP_200_OK)
        reuse_resp = self.client.post(
            reverse("auth-refresh"), {"refresh": new_refresh}, format="json"
        )
        self.assertEqual(reuse_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_student_cannot_modify_academic_records_but_can_update_personal_fields(self):
        from decimal import Decimal
        from accounts.models import StudentProfile

        # Public student registration ignores self-reported CGPA
        reg_resp = self.client.post(
            reverse("auth-register"),
            {
                "username": "cgpa_spoof_attempt",
                "email": "spoof@careerbridge.edu",
                "password": "StrongPassword!99",
                "first_name": "Riya",
                "last_name": "Sen",
                "role": User.Role.STUDENT,
                "cgpa": "9.95",
            },
            format="json",
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)
        spoof_profile = StudentProfile.objects.get(user__username="cgpa_spoof_attempt")
        self.assertEqual(spoof_profile.cgpa, Decimal("0.00"))

        # Existing student Vikram attempts to alter all academic eligibility fields
        self._auth_as("vikram@careerbridge.edu", "Student@123")
        vikram = StudentProfile.objects.get(roll_number="IT2026-021")
        tamper_payload = {
            "cgpa": "9.90",
            "department": "MCA",
            "graduation_year": 2028,
            "tenth_percentage": "99.00",
            "twelfth_percentage": "99.00",
            "backlogs": 0,
            "roll_number": "MCA2026-999",
            "placement_status": StudentProfile.PlacementStatus.PLACED,
            # Permitted personal profile fields
            "headline": "Backend Developer Enthusiast",
            "career_goal": "Backend Engineer",
            "bio": "Building scalable APIs with Python and PostgreSQL.",
            "linkedin_url": "https://linkedin.com/in/vikram-reddy",
            "github_url": "https://github.com/vikram-reddy",
            "portfolio_url": "https://vikram.dev",
            "first_name": "Vikram",
            "last_name": "Reddy-Updated",
            "phone": "+91 9000011111",
        }
        for endpoint in (
            reverse("student-profile-me"),
            reverse("student-profile-detail", args=[vikram.id]),
        ):
            resp = self.client.patch(endpoint, tamper_payload, format="json")
            self.assertEqual(resp.status_code, status.HTTP_200_OK)

        vikram.refresh_from_db()
        vikram.user.refresh_from_db()
        # Institutional academic fields must remain untouched
        self.assertEqual(vikram.cgpa, Decimal("6.80"))
        self.assertEqual(vikram.department, "IT")
        self.assertEqual(vikram.graduation_year, 2026)
        self.assertEqual(vikram.tenth_percentage, Decimal("88.50"))
        self.assertEqual(vikram.twelfth_percentage, Decimal("86.00"))
        self.assertEqual(vikram.backlogs, 1)
        self.assertEqual(vikram.roll_number, "IT2026-021")
        self.assertEqual(vikram.placement_status, StudentProfile.PlacementStatus.UNPLACED)

        # Permitted personal profile fields must update cleanly
        self.assertEqual(vikram.headline, "Backend Developer Enthusiast")
        self.assertEqual(vikram.bio, "Building scalable APIs with Python and PostgreSQL.")
        self.assertEqual(vikram.linkedin_url, "https://linkedin.com/in/vikram-reddy")
        self.assertEqual(vikram.github_url, "https://github.com/vikram-reddy")
        self.assertEqual(vikram.portfolio_url, "https://vikram.dev")
        self.assertEqual(vikram.user.last_name, "Reddy-Updated")
        self.assertEqual(vikram.user.phone, "+91 9000011111")

        # Placement Officer CAN update official academic fields
        self._auth_as("officer@careerbridge.edu", "Officer@123")
        officer_resp = self.client.patch(
            reverse("student-profile-detail", args=[vikram.id]),
            {
                "cgpa": "8.25",
                "tenth_percentage": "91.00",
                "twelfth_percentage": "90.50",
                "backlogs": 0,
                "graduation_year": 2027,
            },
            format="json",
        )
        self.assertEqual(officer_resp.status_code, status.HTTP_200_OK)
        vikram.refresh_from_db()
        self.assertEqual(vikram.cgpa, Decimal("8.25"))
        self.assertEqual(vikram.tenth_percentage, Decimal("91.00"))
        self.assertEqual(vikram.twelfth_percentage, Decimal("90.50"))
        self.assertEqual(vikram.backlogs, 0)
        self.assertEqual(vikram.graduation_year, 2027)

    def test_eligibility_and_applications_use_institution_academic_data(self):
        from accounts.models import StudentProfile

        self._auth_as("vikram@careerbridge.edu", "Student@123")
        vikram = StudentProfile.objects.get(roll_number="IT2026-021")
        atlassian_job = Job.objects.get(company__name="Atlassian India")

        # Student attempts to fake eligibility metrics before applying
        self.client.patch(
            reverse("student-profile-me"),
            {"cgpa": "9.50", "backlogs": 0, "department": "MCA"},
            format="json",
        )
        elig_before = self.client.get(reverse("job-check-eligibility", args=[atlassian_job.id]))
        self.assertEqual(elig_before.status_code, status.HTTP_200_OK)
        self.assertFalse(elig_before.data["is_eligible"])

        apply_blocked = self.client.post(
            reverse("application-list"),
            {"job": atlassian_job.id, "cover_note": "Trying to bypass CGPA cutoff"},
            format="json",
        )
        self.assertEqual(apply_blocked.status_code, status.HTTP_400_BAD_REQUEST)

        # Placement Officer updates official verified academic records -> now eligible
        self._auth_as("officer@careerbridge.edu", "Officer@123")
        self.client.patch(
            reverse("student-profile-detail", args=[vikram.id]),
            {"cgpa": "8.50", "backlogs": 0, "department": "MCA"},
            format="json",
        )

        self._auth_as("vikram@careerbridge.edu", "Student@123")
        elig_after = self.client.get(reverse("job-check-eligibility", args=[atlassian_job.id]))
        self.assertTrue(elig_after.data["is_eligible"])
        apply_ok = self.client.post(
            reverse("application-list"),
            {"job": atlassian_job.id, "cover_note": "Verified academic record"},
            format="json",
        )
        self.assertEqual(apply_ok.status_code, status.HTTP_201_CREATED)

    def test_recruiter_isolation_across_applications_resumes_interviews_and_reports(self):
        from django.utils import timezone
        from accounts.models import StudentProfile
        from placements.models import Interview, InterviewResult

        ananya = StudentProfile.objects.get(roll_number="MCA2026-002")
        ananya_resume = Resume.objects.create(
            student=ananya,
            title="Ananya_ML_Resume.pdf",
            extracted_text="Ananya Verma PyTorch ML Resume",
        )
        freshworks_app = Application.objects.get(student=ananya, job__company__name="Freshworks")
        freshworks_interview = Interview.objects.get(application=freshworks_app)
        freshworks_result = InterviewResult.objects.get(interview=freshworks_interview)

        # Log in as Razorpay recruiter (Ananya never applied to Razorpay)
        self._auth_as("recruiter@careerbridge.edu", "Recruiter@123")

        # Applications isolation
        apps_resp = self.client.get(reverse("application-list"))
        self.assertEqual(apps_resp.status_code, status.HTTP_200_OK)
        app_ids = {item["id"] for item in apps_resp.data["results"]}
        self.assertNotIn(freshworks_app.id, app_ids)
        self.assertEqual(
            self.client.get(reverse("application-detail", args=[freshworks_app.id])).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Resumes isolation
        res_resp = self.client.get(reverse("resume-list"))
        self.assertEqual(res_resp.status_code, status.HTTP_200_OK)
        res_ids = {item["id"] for item in res_resp.data["results"]}
        self.assertNotIn(ananya_resume.id, res_ids)
        self.assertEqual(
            self.client.get(reverse("resume-detail", args=[ananya_resume.id])).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Interviews isolation (read & schedule)
        int_resp = self.client.get(reverse("interview-list"))
        self.assertEqual(int_resp.status_code, status.HTTP_200_OK)
        int_ids = {item["id"] for item in int_resp.data["results"]}
        self.assertNotIn(freshworks_interview.id, int_ids)
        self.assertEqual(
            self.client.get(reverse("interview-detail", args=[freshworks_interview.id])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                reverse("interview-list"),
                {
                    "application": freshworks_app.id,
                    "round_type": Interview.RoundType.HR,
                    "scheduled_at": (timezone.now()).isoformat(),
                },
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # InterviewResult isolation (read & write)
        ir_resp = self.client.get(reverse("interview-result-list"))
        self.assertEqual(ir_resp.status_code, status.HTTP_200_OK)
        ir_ids = {item["id"] for item in ir_resp.data["results"]}
        self.assertNotIn(freshworks_result.id, ir_ids)
        self.assertEqual(
            self.client.get(
                reverse("interview-result-detail", args=[freshworks_result.id])
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        # Create a second Freshworks interview without a result to verify 403 on result creation
        freshworks_interview_2 = Interview.objects.create(
            application=freshworks_app,
            round_type=Interview.RoundType.HR,
            scheduled_at=timezone.now(),
            status=Interview.Status.SCHEDULED,
        )
        self.assertEqual(
            self.client.post(
                reverse("interview-result-list"),
                {"interview": freshworks_interview_2.id, "outcome": InterviewResult.Outcome.PASS},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Student Readiness PDF isolation
        self.assertEqual(
            self.client.get(f"{reverse('reports-student-pdf')}?student_id={ananya.id}").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_registration_academic_data_untrusted_until_officer_verifies(self):
        from decimal import Decimal
        from accounts.models import StudentProfile

        # 1. Student registers with fake MCA department, graduation year, roll number, and CGPA
        reg_resp = self.client.post(
            reverse("auth-register"),
            {
                "username": "fake_dept_student",
                "email": "fakedept@careerbridge.edu",
                "password": "StrongPassword!99",
                "first_name": "Karan",
                "last_name": "Verma",
                "role": User.Role.STUDENT,
                "department": "MCA",
                "graduation_year": 2026,
                "roll_number": "MCA2026-FAKE",
                "cgpa": "9.85",
            },
            format="json",
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)
        token = reg_resp.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        profile = StudentProfile.objects.get(user__username="fake_dept_student")
        # Verified institutional fields must NOT trust registration inputs
        self.assertFalse(profile.is_academic_verified)
        self.assertEqual(
            profile.academic_verification_status,
            StudentProfile.AcademicVerificationStatus.PENDING,
        )
        self.assertEqual(profile.department, "")
        self.assertEqual(profile.graduation_year, 0)
        self.assertEqual(profile.cgpa, Decimal("0.00"))
        self.assertTrue(profile.roll_number.startswith("PENDING-"))
        # Requested fields preserve student input for officer review
        self.assertEqual(profile.requested_department, "MCA")
        self.assertEqual(profile.requested_graduation_year, 2026)
        self.assertEqual(profile.requested_roll_number, "MCA2026-FAKE")

        # 2. Unverified student cannot satisfy department-based job eligibility or apply
        tcs_job = Job.objects.get(company__name="TCS Digital")
        elig_resp = self.client.get(reverse("job-check-eligibility", args=[tcs_job.id]))
        self.assertEqual(elig_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(elig_resp.data["is_eligible"])

        apply_resp = self.client.post(
            reverse("application-list"),
            {"job": tcs_job.id, "cover_note": "Attempting unverified apply"},
            format="json",
        )
        self.assertEqual(apply_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. Student cannot self-approve academic verification via any endpoint
        self.client.patch(
            reverse("student-profile-me"),
            {
                "is_academic_verified": True,
                "academic_verification_status": StudentProfile.AcademicVerificationStatus.VERIFIED,
                "department": "MCA",
                "graduation_year": 2026,
                "roll_number": "MCA2026-FAKE",
            },
            format="json",
        )
        self.assertEqual(
            self.client.post(
                reverse("student-profile-verify-academic", args=[profile.id]),
                {"department": "MCA"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        profile.refresh_from_db()
        self.assertFalse(profile.is_academic_verified)
        self.assertEqual(profile.department, "")

        # 4. Placement Officer cannot verify without valid official department/roll/year
        self._auth_as("officer@careerbridge.edu", "Officer@123")
        bad_verify = self.client.post(
            reverse("student-profile-verify-academic", args=[profile.id]),
            {"is_academic_verified": True, "academic_verification_status": "VERIFIED"},
            format="json",
        )
        self.assertEqual(bad_verify.status_code, status.HTTP_400_BAD_REQUEST)

        # 5. Placement Officer verifies student's true department (e.g., CIVIL -> ineligible for MCA/CSE/IT)
        verify_civil = self.client.post(
            reverse("student-profile-verify-academic", args=[profile.id]),
            {
                "roll_number": "CIV2026-011",
                "department": "CIVIL",
                "graduation_year": 2026,
                "cgpa": "8.40",
                "backlogs": 0,
            },
            format="json",
        )
        self.assertEqual(verify_civil.status_code, status.HTTP_200_OK)
        profile.refresh_from_db()
        self.assertTrue(profile.is_academic_verified)
        self.assertEqual(profile.department, "CIVIL")

        # Still ineligible for MCA/CSE/IT job because verified department is CIVIL
        self._auth_as("fakedept@careerbridge.edu", "StrongPassword!99")
        elig_civil = self.client.get(reverse("job-check-eligibility", args=[tcs_job.id]))
        self.assertFalse(elig_civil.data["is_eligible"])

        # 6. Once Placement Officer verifies department as MCA -> student becomes eligible and can apply
        self._auth_as("officer@careerbridge.edu", "Officer@123")
        verify_mca = self.client.post(
            reverse("student-profile-verify-academic", args=[profile.id]),
            {
                "roll_number": "MCA2026-088",
                "department": "MCA",
                "graduation_year": 2026,
                "cgpa": "8.40",
                "backlogs": 0,
            },
            format="json",
        )
        self.assertEqual(verify_mca.status_code, status.HTTP_200_OK)

        self._auth_as("fakedept@careerbridge.edu", "StrongPassword!99")
        elig_mca = self.client.get(reverse("job-check-eligibility", args=[tcs_job.id]))
        self.assertTrue(elig_mca.data["is_eligible"])
        apply_ok = self.client.post(
            reverse("application-list"),
            {"job": tcs_job.id, "cover_note": "Verified MCA candidate"},
            format="json",
        )
        self.assertEqual(apply_ok.status_code, status.HTTP_201_CREATED)


class MigrationAcademicVerificationTests(TransactionTestCase):
    """Verify migration 0003/0004 behavior for legacy, incomplete, verified, and new students."""

    def test_legacy_migration_keeps_self_reported_records_pending_and_preserves_verified(self):
        from decimal import Decimal
        from django.contrib.auth.hashers import make_password
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        from django.utils import timezone
        from rest_framework.test import APIClient

        executor = MigrationExecutor(connection)
        leaf_targets = executor.loader.graph.leaf_nodes()

        # Roll back accounts app to 0002_initial (pre-verification schema)
        executor.migrate([("accounts", "0002_initial")])
        old_apps = executor.loader.project_state([("accounts", "0002_initial")]).apps
        OldUser = old_apps.get_model("accounts", "User")
        OldStudentProfile = old_apps.get_model("accounts", "StudentProfile")

        # 1. Legacy student with self-reported department, roll_number, graduation_year, cgpa
        u_legacy = OldUser.objects.create(
            username="legacy_self_reported",
            email="legacy.self@careerbridge.edu",
            password=make_password("LegacyPass!123"),
            first_name="Legacy",
            last_name="Student",
            role="STUDENT",
            is_active=True,
        )
        OldStudentProfile.objects.create(
            user_id=u_legacy.id,
            roll_number="MCA2026-LEGACY",
            department="MCA",
            graduation_year=2026,
            cgpa=Decimal("8.90"),
            backlogs=0,
        )

        # 2. Legacy student with incomplete academic data
        u_incomplete = OldUser.objects.create(
            username="legacy_incomplete",
            email="legacy.incomplete@careerbridge.edu",
            password=make_password("LegacyPass!123"),
            first_name="Incomplete",
            last_name="Student",
            role="STUDENT",
            is_active=True,
        )
        OldStudentProfile.objects.create(
            user_id=u_incomplete.id,
            roll_number="LEGACY-TMP-1",
            department="",
            graduation_year=0,
            cgpa=Decimal("0.00"),
            backlogs=0,
        )

        # Migrate forward to 0003 -> legacy records must stay PENDING (never auto-verified)
        executor = MigrationExecutor(connection)
        executor.migrate(
            [("accounts", "0003_studentprofile_academic_verification_status_and_more")]
        )
        apps_0003 = executor.loader.project_state(
            [("accounts", "0003_studentprofile_academic_verification_status_and_more")]
        ).apps
        SP0003 = apps_0003.get_model("accounts", "StudentProfile")
        User0003 = apps_0003.get_model("accounts", "User")

        sp_legacy_3 = SP0003.objects.get(user_id=u_legacy.id)
        sp_incomp_3 = SP0003.objects.get(user_id=u_incomplete.id)
        self.assertFalse(sp_legacy_3.is_academic_verified)
        self.assertEqual(sp_legacy_3.academic_verification_status, "PENDING")
        self.assertFalse(sp_incomp_3.is_academic_verified)
        self.assertEqual(sp_incomp_3.academic_verification_status, "PENDING")

        # 3. Explicitly verified institutional record created after 0003 must NOT be overwritten by 0004
        u_verified = User0003.objects.create(
            username="explicitly_verified_stu",
            email="verified.stu@careerbridge.edu",
            password=make_password("LegacyPass!123"),
            first_name="Verified",
            last_name="Scholar",
            role="STUDENT",
            is_active=True,
        )
        SP0003.objects.create(
            user_id=u_verified.id,
            roll_number="MCA2026-VER01",
            department="MCA",
            graduation_year=2026,
            cgpa=Decimal("9.00"),
            backlogs=0,
            is_academic_verified=True,
            academic_verification_status="VERIFIED",
        )

        # Migrate forward to 0004 (leaf nodes)
        executor = MigrationExecutor(connection)
        executor.migrate(leaf_targets)

        from accounts.models import StudentProfile

        sp_legacy_final = StudentProfile.objects.get(user_id=u_legacy.id)
        sp_incomp_final = StudentProfile.objects.get(user_id=u_incomplete.id)
        sp_verified_final = StudentProfile.objects.get(user_id=u_verified.id)

        self.assertFalse(sp_legacy_final.is_academic_verified)
        self.assertEqual(
            sp_legacy_final.academic_verification_status,
            StudentProfile.AcademicVerificationStatus.PENDING,
        )
        self.assertFalse(sp_incomp_final.is_academic_verified)
        self.assertEqual(
            sp_incomp_final.academic_verification_status,
            StudentProfile.AcademicVerificationStatus.PENDING,
        )
        # Explicitly verified institutional record remains VERIFIED
        self.assertTrue(sp_verified_final.is_academic_verified)
        self.assertEqual(
            sp_verified_final.academic_verification_status,
            StudentProfile.AcademicVerificationStatus.VERIFIED,
        )

        # Confirm seed_demo marks demo records explicitly verified with audit metadata
        call_command("seed_demo")
        aarav = StudentProfile.objects.get(roll_number="MCA2026-001")
        self.assertTrue(aarav.is_academic_verified)
        self.assertIsNotNone(aarav.academic_verified_by)
        self.assertIsNotNone(aarav.academic_verified_at)

        # Confirm unverified legacy student (even with legacy department="MCA", cgpa=8.90) is ineligible
        client = APIClient()
        login_legacy = client.post(
            reverse("auth-login"),
            {"identifier": "legacy.self@careerbridge.edu", "password": "LegacyPass!123"},
            format="json",
        )
        self.assertEqual(login_legacy.status_code, status.HTTP_200_OK)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_legacy.data['access']}")

        tcs_job = Job.objects.get(company__name="TCS Digital")
        elig_legacy = client.get(reverse("job-check-eligibility", args=[tcs_job.id]))
        self.assertFalse(elig_legacy.data["is_eligible"])
        self.assertEqual(
            client.post(
                reverse("application-list"),
                {"job": tcs_job.id, "cover_note": "Legacy unverified apply"},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Confirm unverified incomplete legacy student is also ineligible
        login_incomp = client.post(
            reverse("auth-login"),
            {"identifier": "legacy.incomplete@careerbridge.edu", "password": "LegacyPass!123"},
            format="json",
        )
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_incomp.data['access']}")
        self.assertFalse(
            client.get(reverse("job-check-eligibility", args=[tcs_job.id])).data["is_eligible"]
        )

        # Confirm explicitly verified institutional student IS eligible and can apply
        login_ver = client.post(
            reverse("auth-login"),
            {"identifier": "verified.stu@careerbridge.edu", "password": "LegacyPass!123"},
            format="json",
        )
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_ver.data['access']}")
        self.assertTrue(
            client.get(reverse("job-check-eligibility", args=[tcs_job.id])).data["is_eligible"]
        )
        self.assertEqual(
            client.post(
                reverse("application-list"),
                {"job": tcs_job.id, "cover_note": "Verified scholar apply"},
                format="json",
            ).status_code,
            status.HTTP_201_CREATED,
        )

        # Confirm newly registered student starts PENDING and ineligible
        reg_new = client.post(
            reverse("auth-register"),
            {
                "username": "brand_new_student",
                "email": "brand.new@careerbridge.edu",
                "password": "LegacyPass!123",
                "first_name": "New",
                "last_name": "Applicant",
                "role": User.Role.STUDENT,
                "department": "MCA",
                "graduation_year": 2026,
                "roll_number": "MCA2026-NEW99",
            },
            format="json",
        )
        self.assertEqual(reg_new.status_code, status.HTTP_201_CREATED)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg_new.data['access']}")
        self.assertFalse(
            client.get(reverse("job-check-eligibility", args=[tcs_job.id])).data["is_eligible"]
        )
        self.assertEqual(
            client.post(
                reverse("application-list"),
                {"job": tcs_job.id, "cover_note": "New unverified apply"},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
