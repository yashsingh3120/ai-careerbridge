"""Domain services for eligibility verification, PDF parsing via PyMuPDF, and notifications."""

import logging
from typing import Any

from django.conf import settings
from django.core.mail import send_mail

from accounts.models import StudentProfile
from placements.models import Job, Notification

logger = logging.getLogger(__name__)


def extract_pdf_text(file_obj) -> str:
    """Extract plain text from an uploaded PDF file using PyMuPDF (fitz)."""
    try:
        import pymupdf

        file_obj.seek(0)
        raw_bytes = file_obj.read()
        file_obj.seek(0)
        if not raw_bytes:
            return ""
        with pymupdf.open(stream=raw_bytes, filetype="pdf") as doc:
            pages = [page.get_text("text") for page in doc]
        return "\n".join(pages).strip()
    except Exception as exc:
        logger.warning("PyMuPDF extraction skipped or failed: %s", exc)
        return ""


def check_job_eligibility(student: StudentProfile, job: Job) -> dict[str, Any]:
    """Evaluate student academic & skill eligibility using institution-verified records."""
    reasons: list[str] = []

    if (
        not student.is_academic_verified
        or student.academic_verification_status
        != StudentProfile.AcademicVerificationStatus.VERIFIED
    ):
        reasons.append(
            "Academic records are pending Placement Cell verification."
        )

    if student.cgpa < job.min_cgpa:
        reasons.append(f"Minimum CGPA required is {job.min_cgpa} (yours: {student.cgpa}).")

    if student.backlogs > job.max_backlogs:
        reasons.append(f"Maximum allowed backlogs is {job.max_backlogs} (yours: {student.backlogs}).")

    if job.eligible_departments:
        normalized_depts = {d.strip().upper() for d in job.eligible_departments}
        verified_dept = (student.department or "").strip().upper()
        if not verified_dept or verified_dept not in normalized_depts:
            reasons.append(
                f"Eligible departments: {', '.join(job.eligible_departments)} (verified: {student.department or 'Unverified'})."
            )

    if student.placement_status == StudentProfile.PlacementStatus.OPTED_OUT:
        reasons.append("You have opted out of campus placements.")

    # Compute skill match percentage
    requirements = list(job.requirements.select_related("skill").all())
    student_skill_ids = set(student.student_skills.values_list("skill_id", flat=True))

    if requirements:
        total_weight = sum(req.weight for req in requirements) or 1
        matched_weight = sum(req.weight for req in requirements if req.skill_id in student_skill_ids)
        missing_mandatory = [
            req.skill.name
            for req in requirements
            if req.is_mandatory and req.skill_id not in student_skill_ids
        ]
        matched_skills = [req.skill.name for req in requirements if req.skill_id in student_skill_ids]
        missing_skills = [req.skill.name for req in requirements if req.skill_id not in student_skill_ids]
        match_score = round((matched_weight / total_weight) * 100, 1)
    else:
        matched_skills = []
        missing_skills = []
        missing_mandatory = []
        match_score = 75.0 if not reasons else 45.0

    return {
        "is_eligible": len(reasons) == 0,
        "reasons": reasons,
        "match_score": match_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "missing_mandatory": missing_mandatory,
    }


def notify_user(
    user,
    title: str,
    message: str,
    category: str = Notification.Category.SYSTEM,
    action_url: str = "",
    send_email: bool = False,
) -> Notification:
    """Create an in-app notification and optionally dispatch an SMTP email."""
    email_sent = False
    if send_email and user.email:
        try:
            send_mail(
                subject=f"[AI CareerBridge] {title}",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            email_sent = True
        except Exception as exc:
            logger.warning("Email send failed for %s: %s", user.email, exc)

    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        category=category,
        action_url=action_url,
        email_sent=email_sent,
    )
