"""Serializers for authentication, users, student/recruiter profiles, and skills."""

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import RecruiterProfile, Skill, StudentProfile, StudentSkill, User


class UserSerializer(serializers.ModelSerializer):
    """Safe user serializer; administrative and identity fields are read-only."""

    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "phone",
            "avatar_url",
            "is_verified",
            "is_active",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "username",
            "email",
            "role",
            "is_verified",
            "is_active",
            "created_at",
        ]

    def get_full_name(self, obj: User) -> str:
        return obj.get_full_name() or obj.username


class AdminUserManagementSerializer(serializers.ModelSerializer):
    """Serializer for Super Admin / Placement Officer user administration."""

    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "phone",
            "avatar_url",
            "is_verified",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_full_name(self, obj: User) -> str:
        return obj.get_full_name() or obj.username

    def validate_role(self, value: str) -> str:
        request = self.context.get("request")
        actor = getattr(request, "user", None)
        if actor and actor.role != User.Role.SUPER_ADMIN and not actor.is_superuser:
            if value in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER):
                raise serializers.ValidationError(
                    "Only a Super Admin can assign Super Admin or Placement Officer roles."
                )
        return value


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "category", "description"]


class StudentSkillSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)
    skill_category = serializers.CharField(source="skill.category", read_only=True)

    class Meta:
        model = StudentSkill
        fields = [
            "id",
            "student",
            "skill",
            "skill_name",
            "skill_category",
            "proficiency",
            "years_experience",
            "verified",
        ]
        read_only_fields = ["id", "student", "verified"]


class StudentProfileSerializer(serializers.ModelSerializer):
    """Full student profile serializer for Officers and Super Admins."""

    user = UserSerializer(read_only=True)
    student_skills = StudentSkillSerializer(many=True, read_only=True)
    first_name = serializers.CharField(write_only=True, required=False)
    last_name = serializers.CharField(write_only=True, required=False)
    phone = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "user",
            "roll_number",
            "department",
            "graduation_year",
            "cgpa",
            "backlogs",
            "tenth_percentage",
            "twelfth_percentage",
            "is_academic_verified",
            "academic_verification_status",
            "academic_verified_by",
            "academic_verified_at",
            "requested_roll_number",
            "requested_department",
            "requested_graduation_year",
            "headline",
            "career_goal",
            "bio",
            "linkedin_url",
            "github_url",
            "portfolio_url",
            "placement_status",
            "student_skills",
            "first_name",
            "last_name",
            "phone",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "academic_verified_by",
            "academic_verified_at",
            "requested_roll_number",
            "requested_department",
            "requested_graduation_year",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs: dict) -> dict:
        if self.instance is not None:
            target_status = attrs.get(
                "academic_verification_status",
                self.instance.academic_verification_status,
            )
            target_flag = attrs.get("is_academic_verified", self.instance.is_academic_verified)

            if "academic_verification_status" in attrs and "is_academic_verified" not in attrs:
                target_flag = target_status == StudentProfile.AcademicVerificationStatus.VERIFIED
                attrs["is_academic_verified"] = target_flag
            elif "is_academic_verified" in attrs and "academic_verification_status" not in attrs:
                target_status = (
                    StudentProfile.AcademicVerificationStatus.VERIFIED
                    if target_flag
                    else StudentProfile.AcademicVerificationStatus.PENDING
                )
                attrs["academic_verification_status"] = target_status

            if target_flag or target_status == StudentProfile.AcademicVerificationStatus.VERIFIED:
                dept = (attrs.get("department", self.instance.department) or "").strip()
                roll = (attrs.get("roll_number", self.instance.roll_number) or "").strip()
                grad_year = attrs.get("graduation_year", self.instance.graduation_year)
                if not dept:
                    raise serializers.ValidationError(
                        {"department": "Verified department is required before approving academic records."}
                    )
                if not roll or roll.upper().startswith("PENDING-"):
                    raise serializers.ValidationError(
                        {"roll_number": "Verified institutional roll number is required."}
                    )
                if not grad_year or grad_year < 2000:
                    raise serializers.ValidationError(
                        {"graduation_year": "Valid graduation year is required before approving academic records."}
                    )
        return attrs

    def update(self, instance: StudentProfile, validated_data: dict) -> StudentProfile:
        first_name = validated_data.pop("first_name", None)
        last_name = validated_data.pop("last_name", None)
        phone = validated_data.pop("phone", None)

        request = self.context.get("request")
        actor = getattr(request, "user", None)
        if (
            actor
            and actor.is_authenticated
            and (actor.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or actor.is_superuser)
        ):
            new_verified = validated_data.get("is_academic_verified")
            new_status = validated_data.get("academic_verification_status")
            if new_verified is True or new_status == StudentProfile.AcademicVerificationStatus.VERIFIED:
                validated_data["academic_verified_by"] = actor
                validated_data["academic_verified_at"] = timezone.now()
            elif new_verified is False or (
                new_status in (
                    StudentProfile.AcademicVerificationStatus.PENDING,
                    StudentProfile.AcademicVerificationStatus.REJECTED,
                )
            ):
                validated_data["academic_verified_by"] = None
                validated_data["academic_verified_at"] = None

        user_changed = False
        if first_name is not None:
            instance.user.first_name = first_name
            user_changed = True
        if last_name is not None:
            instance.user.last_name = last_name
            user_changed = True
        if phone is not None:
            instance.user.phone = phone
            user_changed = True
        if user_changed:
            instance.user.save(update_fields=["first_name", "last_name", "phone", "updated_at"])

        return super().update(instance, validated_data)


class StudentSelfProfileSerializer(StudentProfileSerializer):
    """Restricted serializer preventing students from altering institutional academic or placement fields."""

    class Meta(StudentProfileSerializer.Meta):
        read_only_fields = [
            "id",
            "user",
            "roll_number",
            "department",
            "graduation_year",
            "cgpa",
            "backlogs",
            "tenth_percentage",
            "twelfth_percentage",
            "is_academic_verified",
            "academic_verification_status",
            "academic_verified_by",
            "academic_verified_at",
            "requested_roll_number",
            "requested_department",
            "requested_graduation_year",
            "placement_status",
            "created_at",
            "updated_at",
        ]


class RecruiterProfileSerializer(serializers.ModelSerializer):
    """Recruiter self-view serializer; approval and company assignment are read-only."""

    user = UserSerializer(read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True, default="")

    class Meta:
        model = RecruiterProfile
        fields = [
            "id",
            "user",
            "company",
            "company_name",
            "designation",
            "work_email",
            "is_approved",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "company", "is_approved", "created_at", "updated_at"]


class RecruiterAdminSerializer(serializers.ModelSerializer):
    """Officer/Admin serializer allowing recruiter approval and company assignment."""

    user = UserSerializer(read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True, default="")

    class Meta:
        model = RecruiterProfile
        fields = [
            "id",
            "user",
            "company",
            "company_name",
            "designation",
            "work_email",
            "is_approved",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    @transaction.atomic
    def update(self, instance: RecruiterProfile, validated_data: dict) -> RecruiterProfile:
        updated = super().update(instance, validated_data)
        if "is_approved" in validated_data and updated.user.is_active != updated.is_approved:
            updated.user.is_active = updated.is_approved
            updated.user.save(update_fields=["is_active", "updated_at"])
        return updated


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    role = serializers.ChoiceField(
        choices=[User.Role.STUDENT, User.Role.RECRUITER],
        default=User.Role.STUDENT,
    )
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    # Student requested academic fields (unverified until Placement Officer / Super Admin approves)
    requested_roll_number = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    requested_department = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    requested_graduation_year = serializers.IntegerField(required=False, allow_null=True, default=None)
    roll_number = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    department = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    graduation_year = serializers.IntegerField(required=False, allow_null=True, default=None)
    # Recruiter optional fields
    designation = serializers.CharField(max_length=120, required=False, default="Recruiter")
    company_id = serializers.IntegerField(required=False, allow_null=True)

    def validate_username(self, value: str) -> str:
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Username already exists.")
        return value

    def validate_email(self, value: str) -> str:
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def validate_roll_number(self, value: str) -> str:
        cleaned = value.strip()
        if cleaned and StudentProfile.objects.filter(roll_number__iexact=cleaned).exists():
            raise serializers.ValidationError("This roll number is already registered.")
        return cleaned

    def validate_company_id(self, value: int | None) -> int | None:
        if value is not None:
            from placements.models import Company

            if not Company.objects.filter(id=value).exists():
                raise serializers.ValidationError("Selected company does not exist.")
        return value

    @transaction.atomic
    def create(self, validated_data: dict) -> User:
        role = validated_data.get("role", User.Role.STUDENT)
        # Recruiter accounts remain inactive until Placement Officer or Super Admin approves them.
        is_active = role != User.Role.RECRUITER
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data["first_name"],
            last_name=validated_data.get("last_name", ""),
            role=role,
            phone=validated_data.get("phone", ""),
            is_active=is_active,
        )
        if role == User.Role.STUDENT:
            req_roll = (
                validated_data.get("requested_roll_number")
                or validated_data.get("roll_number")
                or ""
            ).strip()
            req_dept = (
                validated_data.get("requested_department")
                or validated_data.get("department")
                or ""
            ).strip()
            req_grad_year = (
                validated_data.get("requested_graduation_year")
                or validated_data.get("graduation_year")
            )
            StudentProfile.objects.create(
                user=user,
                roll_number=f"PENDING-{user.id:05d}",
                department="",
                graduation_year=0,
                cgpa=0.00,
                is_academic_verified=False,
                academic_verification_status=StudentProfile.AcademicVerificationStatus.PENDING,
                requested_roll_number=req_roll,
                requested_department=req_dept,
                requested_graduation_year=req_grad_year,
            )
        elif role == User.Role.RECRUITER:
            RecruiterProfile.objects.create(
                user=user,
                company_id=validated_data.get("company_id"),
                designation=validated_data.get("designation", "Talent Acquisition"),
                work_email=user.email,
                is_approved=False,
            )
        return user


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(help_text="Username or email")
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict) -> dict:
        identifier = attrs.get("identifier", "").strip()
        password = attrs.get("password", "")

        user_obj = User.objects.filter(email__iexact=identifier).first()
        if not user_obj:
            user_obj = User.objects.filter(username__iexact=identifier).first()

        if user_obj and not user_obj.is_active:
            if (
                user_obj.role == User.Role.RECRUITER
                and hasattr(user_obj, "recruiter_profile")
                and not user_obj.recruiter_profile.is_approved
            ):
                raise serializers.ValidationError(
                    "Your recruiter account is pending Placement Officer or Super Admin approval."
                )
            raise serializers.ValidationError("This account is inactive or awaiting approval.")

        username = user_obj.username if user_obj else identifier
        user = authenticate(username=username, password=password)
        if not user:
            raise serializers.ValidationError(
                "Invalid credentials. Please check your username/email and password."
            )
        if not user.is_active:
            raise serializers.ValidationError("This account has been deactivated.")
        if user.role == User.Role.RECRUITER:
            profile = getattr(user, "recruiter_profile", None)
            if not profile or not profile.is_approved:
                raise serializers.ValidationError(
                    "Your recruiter account is pending Placement Officer or Super Admin approval."
                )

        refresh = RefreshToken.for_user(user)
        return {
            "user": user,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
