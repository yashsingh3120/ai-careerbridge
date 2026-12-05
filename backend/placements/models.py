"""Models for companies, jobs, placement drives, resumes, applications, interviews, and notifications."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Company(models.Model):
    """Hiring organization registered in the placement portal."""

    name = models.CharField(max_length=160, unique=True)
    industry = models.CharField(max_length=100, default="Software & Technology")
    website = models.URLField(blank=True, default="")
    location = models.CharField(max_length=140, default="Bengaluru, India")
    description = models.TextField(blank=True, default="")
    logo_url = models.URLField(blank=True, default="")
    tier = models.CharField(
        max_length=32,
        choices=[
            ("TIER_1", "Tier 1 (Dream / Super Dream)"),
            ("TIER_2", "Tier 2 (Core / Product)"),
            ("TIER_3", "Tier 3 (Service / Growth)"),
        ],
        default="TIER_2",
    )
    is_verified = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_companies",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "companies"
        ordering = ["name"]
        verbose_name_plural = "companies"

    def __str__(self) -> str:
        return self.name


class Resume(models.Model):
    """Student resume document with PyMuPDF-extracted text."""

    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.CASCADE,
        related_name="resumes",
    )
    title = models.CharField(max_length=140, default="Primary Resume")
    file = models.FileField(upload_to="resumes/%Y/%m/", blank=True, null=True)
    extracted_text = models.TextField(blank=True, default="")
    is_primary = models.BooleanField(default=False)
    ats_score = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "resumes"
        ordering = ["-is_primary", "-uploaded_at"]

    def __str__(self) -> str:
        return f"{self.student.roll_number} - {self.title}"


class PlacementDrive(models.Model):
    """Campus placement drive coordinating one or more company openings."""

    class Status(models.TextChoices):
        UPCOMING = "UPCOMING", "Upcoming"
        ONGOING = "ONGOING", "Ongoing"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    title = models.CharField(max_length=180)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="placement_drives",
    )
    description = models.TextField(blank=True, default="")
    drive_date = models.DateField()
    registration_deadline = models.DateTimeField()
    venue = models.CharField(max_length=180, default="Main Auditorium / Virtual")
    mode = models.CharField(
        max_length=20,
        choices=[("ON_CAMPUS", "On Campus"), ("VIRTUAL", "Virtual"), ("HYBRID", "Hybrid")],
        default="HYBRID",
    )
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=6.00)
    max_backlogs = models.PositiveIntegerField(default=0)
    eligible_departments = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPCOMING,
    )
    coordinator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="coordinated_drives",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "placement_drives"
        ordering = ["-drive_date"]

    def __str__(self) -> str:
        return f"{self.title} ({self.company.name})"


class Job(models.Model):
    """Job or internship posting created by recruiters or placement officers."""

    class JobType(models.TextChoices):
        FULL_TIME = "FULL_TIME", "Full-Time"
        INTERNSHIP = "INTERNSHIP", "Internship"
        PPO = "INTERNSHIP_PPO", "Internship + PPO"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="jobs",
    )
    drive = models.ForeignKey(
        PlacementDrive,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posted_jobs",
    )
    title = models.CharField(max_length=160)
    job_type = models.CharField(max_length=20, choices=JobType.choices, default=JobType.FULL_TIME)
    location = models.CharField(max_length=140, default="Bengaluru / Hybrid")
    ctc_lpa = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=8.00,
        help_text="Annual package in LPA",
    )
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=6.50)
    max_backlogs = models.PositiveIntegerField(default=0)
    eligible_departments = models.JSONField(default=list, blank=True)
    openings = models.PositiveIntegerField(default=5)
    description = models.TextField()
    responsibilities = models.TextField(blank=True, default="")
    application_deadline = models.DateTimeField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "jobs"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} @ {self.company.name}"


class JobRequirement(models.Model):
    """Skill requirement linked to a job posting."""

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="requirements",
    )
    skill = models.ForeignKey(
        "accounts.Skill",
        on_delete=models.CASCADE,
        related_name="job_requirements",
    )
    is_mandatory = models.BooleanField(default=True)
    min_proficiency = models.CharField(
        max_length=20,
        choices=[
            ("BEGINNER", "Beginner"),
            ("INTERMEDIATE", "Intermediate"),
            ("ADVANCED", "Advanced"),
            ("EXPERT", "Expert"),
        ],
        default="INTERMEDIATE",
    )
    weight = models.PositiveIntegerField(default=10)

    class Meta:
        db_table = "job_requirements"
        unique_together = ("job", "skill")

    def __str__(self) -> str:
        return f"{self.job.title} requires {self.skill.name}"


class Application(models.Model):
    """Student job application tracking status across recruitment rounds."""

    class Status(models.TextChoices):
        APPLIED = "APPLIED", "Applied"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        SHORTLISTED = "SHORTLISTED", "Shortlisted"
        INTERVIEW_SCHEDULED = "INTERVIEW_SCHEDULED", "Interview Scheduled"
        OFFERED = "OFFERED", "Offered"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.CASCADE,
        related_name="applications",
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    resume = models.ForeignKey(
        Resume,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )
    cover_note = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.APPLIED,
        db_index=True,
    )
    match_score = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    reviewer_notes = models.TextField(blank=True, default="")
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "applications"
        unique_together = ("student", "job")
        ordering = ["-applied_at"]

    def __str__(self) -> str:
        return f"{self.student.roll_number} -> {self.job.title} ({self.status})"


class Interview(models.Model):
    """Scheduled interview round for an application."""

    class RoundType(models.TextChoices):
        ONLINE_ASSESSMENT = "ONLINE_ASSESSMENT", "Online Assessment"
        TECHNICAL_1 = "TECHNICAL_1", "Technical Round 1"
        TECHNICAL_2 = "TECHNICAL_2", "Technical Round 2"
        MANAGERIAL = "MANAGERIAL", "Managerial Round"
        HR = "HR", "HR Round"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        COMPLETED = "COMPLETED", "Completed"
        RESCHEDULED = "RESCHEDULED", "Rescheduled"
        CANCELLED = "CANCELLED", "Cancelled"

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="interviews",
    )
    round_type = models.CharField(
        max_length=24,
        choices=RoundType.choices,
        default=RoundType.TECHNICAL_1,
    )
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=45)
    meeting_link_or_venue = models.CharField(max_length=255, default="Google Meet / Room 302")
    interviewer_name = models.CharField(max_length=120, blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "interviews"
        ordering = ["scheduled_at"]

    def __str__(self) -> str:
        return f"{self.application} - {self.round_type}"


class InterviewResult(models.Model):
    """Evaluation and outcome for a scheduled interview round."""

    class Outcome(models.TextChoices):
        PASS = "PASS", "Passed"
        FAIL = "FAIL", "Not Selected"
        ON_HOLD = "ON_HOLD", "On Hold"

    interview = models.OneToOneField(
        Interview,
        on_delete=models.CASCADE,
        related_name="result",
    )
    outcome = models.CharField(max_length=16, choices=Outcome.choices, default=Outcome.ON_HOLD)
    technical_score = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=0.0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    communication_score = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=0.0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    problem_solving_score = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=0.0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    feedback = models.TextField(blank=True, default="")
    evaluated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evaluated_interviews",
    )
    evaluated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "interview_results"

    def __str__(self) -> str:
        return f"{self.interview} -> {self.outcome}"


class Notification(models.Model):
    """In-app notification with optional SMTP email dispatch record."""

    class Category(models.TextChoices):
        APPLICATION = "APPLICATION", "Application Update"
        INTERVIEW = "INTERVIEW", "Interview Schedule"
        DRIVE = "DRIVE", "Placement Drive"
        AI_INSIGHT = "AI_INSIGHT", "AI Career Insight"
        SYSTEM = "SYSTEM", "System Announcement"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=180)
    message = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.SYSTEM)
    action_url = models.CharField(max_length=255, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    email_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"To {self.user.username}: {self.title}"
