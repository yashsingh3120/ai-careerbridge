"""Serializers for companies, jobs, placement drives, resumes, applications, interviews, and notifications."""

import os

from django.conf import settings
from django.db import transaction
from rest_framework import serializers

from accounts.models import Skill
from placements.models import (
    Application,
    Company,
    Interview,
    InterviewResult,
    Job,
    JobRequirement,
    Notification,
    PlacementDrive,
    Resume,
)
from placements.services import check_job_eligibility, extract_pdf_text

MAX_PDF_PAGES = 25


class CompanySerializer(serializers.ModelSerializer):
    open_jobs_count = serializers.IntegerField(source="jobs.count", read_only=True)

    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "industry",
            "website",
            "location",
            "description",
            "logo_url",
            "tier",
            "is_verified",
            "open_jobs_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_verified", "created_at", "updated_at"]


class JobRequirementSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)

    class Meta:
        model = JobRequirement
        fields = ["id", "skill", "skill_name", "is_mandatory", "min_proficiency", "weight"]


class JobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    company_tier = serializers.CharField(source="company.tier", read_only=True)
    drive_title = serializers.CharField(source="drive.title", read_only=True, default="")
    requirements = JobRequirementSerializer(many=True, read_only=True)
    skill_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
    )
    applications_count = serializers.IntegerField(source="applications.count", read_only=True)
    eligibility = serializers.SerializerMethodField()
    has_applied = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            "id",
            "company",
            "company_name",
            "company_tier",
            "drive",
            "drive_title",
            "posted_by",
            "title",
            "job_type",
            "location",
            "ctc_lpa",
            "min_cgpa",
            "max_backlogs",
            "eligible_departments",
            "openings",
            "description",
            "responsibilities",
            "application_deadline",
            "status",
            "requirements",
            "skill_ids",
            "applications_count",
            "eligibility",
            "has_applied",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "posted_by", "created_at", "updated_at"]

    def get_eligibility(self, obj: Job):
        request = self.context.get("request")
        if request and request.user.is_authenticated and hasattr(request.user, "student_profile"):
            return check_job_eligibility(request.user.student_profile, obj)
        return None

    def get_has_applied(self, obj: Job) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated and hasattr(request.user, "student_profile"):
            return obj.applications.filter(student=request.user.student_profile).exists()
        return False

    @transaction.atomic
    def create(self, validated_data: dict) -> Job:
        skill_ids = validated_data.pop("skill_ids", [])
        job = super().create(validated_data)
        self._sync_requirements(job, skill_ids)
        return job

    @transaction.atomic
    def update(self, instance: Job, validated_data: dict) -> Job:
        skill_ids = validated_data.pop("skill_ids", None)
        job = super().update(instance, validated_data)
        if skill_ids is not None:
            instance.requirements.all().delete()
            self._sync_requirements(job, skill_ids)
        return job

    @staticmethod
    def _sync_requirements(job: Job, skill_ids: list[int]) -> None:
        valid_skills = Skill.objects.filter(id__in=skill_ids)
        for skill in valid_skills:
            JobRequirement.objects.create(job=job, skill=skill, is_mandatory=True, weight=10)


class PlacementDriveSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    jobs_count = serializers.IntegerField(source="jobs.count", read_only=True)

    class Meta:
        model = PlacementDrive
        fields = [
            "id",
            "title",
            "company",
            "company_name",
            "description",
            "drive_date",
            "registration_deadline",
            "venue",
            "mode",
            "min_cgpa",
            "max_backlogs",
            "eligible_departments",
            "status",
            "coordinator",
            "jobs_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "coordinator", "created_at", "updated_at"]


class ResumeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    roll_number = serializers.CharField(source="student.roll_number", read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Resume
        fields = [
            "id",
            "student",
            "student_name",
            "roll_number",
            "title",
            "file",
            "file_url",
            "extracted_text",
            "is_primary",
            "ats_score",
            "uploaded_at",
            "updated_at",
        ]
        read_only_fields = ["id", "student", "ats_score", "uploaded_at", "updated_at"]

    def get_file_url(self, obj: Resume) -> str:
        if not obj.file:
            return ""
        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url

    def validate_file(self, value):
        if value is None:
            return value

        max_bytes = getattr(settings, "MAX_RESUME_UPLOAD_BYTES", 5 * 1024 * 1024)
        if value.size > max_bytes:
            raise serializers.ValidationError("Resume PDF must not exceed 5 MB.")

        raw_name = value.name or ""
        base_name = os.path.basename(raw_name)
        if not base_name or ".." in raw_name or base_name != raw_name.replace("\\", "/").split("/")[-1]:
            raise serializers.ValidationError("Invalid filename.")
        _, ext = os.path.splitext(base_name)
        if ext.lower() != ".pdf":
            raise serializers.ValidationError("Only PDF (.pdf) resume uploads are permitted.")
        value.name = base_name

        content_type = (getattr(value, "content_type", "") or "").lower()
        if content_type and content_type not in ("application/pdf", "application/x-pdf", "application/octet-stream"):
            raise serializers.ValidationError("Invalid MIME type for PDF upload.")

        value.seek(0)
        header = value.read(5)
        value.seek(0)
        if header != b"%PDF-":
            raise serializers.ValidationError("Uploaded file is not a valid PDF document.")

        try:
            import pymupdf

            raw_bytes = value.read()
            value.seek(0)
            with pymupdf.open(stream=raw_bytes, filetype="pdf") as doc:
                if doc.page_count < 1 or doc.page_count > MAX_PDF_PAGES:
                    raise serializers.ValidationError(
                        f"PDF must contain between 1 and {MAX_PDF_PAGES} pages."
                    )
        except serializers.ValidationError:
            raise
        except Exception:
            raise serializers.ValidationError("Corrupted or unreadable PDF document.")

        return value

    def validate(self, attrs: dict) -> dict:
        if self.instance is None:
            has_file = bool(attrs.get("file"))
            has_text = bool((attrs.get("extracted_text") or "").strip())
            if not has_file and not has_text:
                raise serializers.ValidationError(
                    "Upload a PDF file or provide resume text."
                )
        return attrs

    def create(self, validated_data: dict) -> Resume:
        uploaded_file = validated_data.get("file")
        if uploaded_file and not validated_data.get("extracted_text"):
            validated_data["extracted_text"] = extract_pdf_text(uploaded_file)
        if validated_data.get("is_primary"):
            Resume.objects.filter(student=validated_data["student"], is_primary=True).update(
                is_primary=False
            )
        return super().create(validated_data)


class InterviewResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewResult
        fields = [
            "id",
            "interview",
            "outcome",
            "technical_score",
            "communication_score",
            "problem_solving_score",
            "feedback",
            "evaluated_by",
            "evaluated_at",
        ]
        read_only_fields = ["id", "evaluated_by", "evaluated_at"]


class InterviewSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(
        source="application.student.user.get_full_name", read_only=True
    )
    roll_number = serializers.CharField(source="application.student.roll_number", read_only=True)
    job_title = serializers.CharField(source="application.job.title", read_only=True)
    company_name = serializers.CharField(source="application.job.company.name", read_only=True)
    result = InterviewResultSerializer(read_only=True)

    class Meta:
        model = Interview
        fields = [
            "id",
            "application",
            "student_name",
            "roll_number",
            "job_title",
            "company_name",
            "round_type",
            "scheduled_at",
            "duration_minutes",
            "meeting_link_or_venue",
            "interviewer_name",
            "status",
            "notes",
            "result",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ApplicationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    student_email = serializers.EmailField(source="student.user.email", read_only=True)
    roll_number = serializers.CharField(source="student.roll_number", read_only=True)
    student_cgpa = serializers.DecimalField(
        source="student.cgpa", max_digits=4, decimal_places=2, read_only=True
    )
    student_department = serializers.CharField(source="student.department", read_only=True)
    job_title = serializers.CharField(source="job.title", read_only=True)
    company_name = serializers.CharField(source="job.company.name", read_only=True)
    ctc_lpa = serializers.DecimalField(
        source="job.ctc_lpa", max_digits=6, decimal_places=2, read_only=True
    )
    interviews = InterviewSerializer(many=True, read_only=True)

    class Meta:
        model = Application
        fields = [
            "id",
            "student",
            "student_name",
            "student_email",
            "roll_number",
            "student_cgpa",
            "student_department",
            "job",
            "job_title",
            "company_name",
            "ctc_lpa",
            "resume",
            "cover_note",
            "status",
            "match_score",
            "reviewer_notes",
            "interviews",
            "applied_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "student",
            "status",
            "match_score",
            "reviewer_notes",
            "applied_at",
            "updated_at",
        ]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "title",
            "message",
            "category",
            "action_url",
            "is_read",
            "email_sent",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "title",
            "message",
            "category",
            "action_url",
            "email_sent",
            "created_at",
        ]
