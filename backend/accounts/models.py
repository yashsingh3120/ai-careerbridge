"""Models for users, profiles, and skills."""

from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class User(AbstractUser):
    """Custom user model supporting role-based access and Google OAuth."""

    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
        PLACEMENT_OFFICER = "PLACEMENT_OFFICER", "College Placement Officer"
        STUDENT = "STUDENT", "Student"
        RECRUITER = "RECRUITER", "Company Recruiter"

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=24,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )
    phone = models.CharField(max_length=20, blank=True, default="")
    avatar_url = models.URLField(blank=True, default="")
    google_sub = models.CharField(max_length=128, blank=True, null=True, unique=True)
    is_verified = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.get_full_name() or self.username} ({self.role})"


class Skill(models.Model):
    """Canonical skill taxonomy shared across student profiles and job requirements."""

    class Category(models.TextChoices):
        PROGRAMMING = "PROGRAMMING", "Programming Language"
        FRAMEWORK = "FRAMEWORK", "Framework & Library"
        DATABASE = "DATABASE", "Database"
        CLOUD = "CLOUD", "Cloud & DevOps"
        AI_ML = "AI_ML", "AI & Machine Learning"
        SOFT_SKILL = "SOFT_SKILL", "Soft Skill"
        OTHER = "OTHER", "Other"

    name = models.CharField(max_length=80, unique=True, db_index=True)
    category = models.CharField(
        max_length=24,
        choices=Category.choices,
        default=Category.PROGRAMMING,
    )
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "skills"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class StudentProfile(models.Model):
    """Academic, career, and placement profile for a student user."""

    class PlacementStatus(models.TextChoices):
        UNPLACED = "UNPLACED", "Unplaced"
        INTERVIEWING = "INTERVIEWING", "Interviewing"
        PLACED = "PLACED", "Placed"
        OPTED_OUT = "OPTED_OUT", "Opted Out"

    class AcademicVerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Verification"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Needs Correction"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    roll_number = models.CharField(max_length=40, unique=True)
    department = models.CharField(max_length=80, blank=True, default="")
    graduation_year = models.PositiveIntegerField(default=0)
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    backlogs = models.PositiveIntegerField(default=0)
    tenth_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    twelfth_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    is_academic_verified = models.BooleanField(default=False, db_index=True)
    academic_verification_status = models.CharField(
        max_length=20,
        choices=AcademicVerificationStatus.choices,
        default=AcademicVerificationStatus.PENDING,
        db_index=True,
    )
    academic_verified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_student_profiles",
    )
    academic_verified_at = models.DateTimeField(null=True, blank=True)
    requested_roll_number = models.CharField(max_length=40, blank=True, default="")
    requested_department = models.CharField(max_length=80, blank=True, default="")
    requested_graduation_year = models.PositiveIntegerField(null=True, blank=True)
    headline = models.CharField(max_length=180, blank=True, default="")
    career_goal = models.CharField(max_length=120, blank=True, default="Full Stack Developer")
    bio = models.TextField(blank=True, default="")
    linkedin_url = models.URLField(blank=True, default="")
    github_url = models.URLField(blank=True, default="")
    portfolio_url = models.URLField(blank=True, default="")
    placement_status = models.CharField(
        max_length=20,
        choices=PlacementStatus.choices,
        default=PlacementStatus.UNPLACED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "student_profiles"
        ordering = ["-cgpa", "roll_number"]

    def __str__(self) -> str:
        return f"{self.roll_number} - {self.user.get_full_name() or self.user.username}"


class StudentSkill(models.Model):
    """Join table linking students to skills with proficiency metadata."""

    class Proficiency(models.TextChoices):
        BEGINNER = "BEGINNER", "Beginner"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        ADVANCED = "ADVANCED", "Advanced"
        EXPERT = "EXPERT", "Expert"

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="student_skills",
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="student_skills",
    )
    proficiency = models.CharField(
        max_length=20,
        choices=Proficiency.choices,
        default=Proficiency.INTERMEDIATE,
    )
    years_experience = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=1.0,
        validators=[MinValueValidator(0)],
    )
    verified = models.BooleanField(default=False)

    class Meta:
        db_table = "student_skills"
        unique_together = ("student", "skill")
        ordering = ["skill__name"]

    def __str__(self) -> str:
        return f"{self.student.roll_number}: {self.skill.name} ({self.proficiency})"


class RecruiterProfile(models.Model):
    """Profile associating a recruiter user with an employer company."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="recruiter_profile",
    )
    company = models.ForeignKey(
        "placements.Company",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recruiters",
    )
    designation = models.CharField(max_length=120, default="Talent Acquisition Lead")
    work_email = models.EmailField(blank=True, default="")
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "recruiter_profiles"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        company_name = self.company.name if self.company else "Unassigned"
        return f"{self.user.get_full_name() or self.user.username} ({company_name})"
