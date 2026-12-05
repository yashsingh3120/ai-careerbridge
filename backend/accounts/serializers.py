"""Serializers for authentication, users, student/recruiter profiles, and skills."""

from django.contrib.auth import authenticate
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import RecruiterProfile, Skill, StudentProfile, StudentSkill, User


class UserSerializer(serializers.ModelSerializer):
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
        read_only_fields = ["id", "created_at", "updated_at"]

    def update(self, instance: StudentProfile, validated_data: dict) -> StudentProfile:
        first_name = validated_data.pop("first_name", None)
        last_name = validated_data.pop("last_name", None)
        phone = validated_data.pop("phone", None)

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
            instance.user.save()

        return super().update(instance, validated_data)


class RecruiterProfileSerializer(serializers.ModelSerializer):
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
        read_only_fields = ["id", "created_at", "updated_at"]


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
    # Student optional fields
    roll_number = serializers.CharField(max_length=40, required=False, allow_blank=True)
    department = serializers.CharField(max_length=80, required=False, default="MCA")
    graduation_year = serializers.IntegerField(required=False, default=2026)
    cgpa = serializers.DecimalField(max_digits=4, decimal_places=2, required=False, default=7.50)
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

    @transaction.atomic
    def create(self, validated_data: dict) -> User:
        role = validated_data.get("role", User.Role.STUDENT)
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data["first_name"],
            last_name=validated_data.get("last_name", ""),
            role=role,
            phone=validated_data.get("phone", ""),
        )
        if role == User.Role.STUDENT:
            roll = validated_data.get("roll_number") or f"MCA-{user.id:04d}"
            StudentProfile.objects.create(
                user=user,
                roll_number=roll,
                department=validated_data.get("department", "MCA"),
                graduation_year=validated_data.get("graduation_year", 2026),
                cgpa=validated_data.get("cgpa", 7.50),
            )
        elif role == User.Role.RECRUITER:
            RecruiterProfile.objects.create(
                user=user,
                company_id=validated_data.get("company_id"),
                designation=validated_data.get("designation", "Talent Acquisition"),
                work_email=user.email,
                is_approved=True,
            )
        return user


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(help_text="Username or email")
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict) -> dict:
        identifier = attrs.get("identifier", "").strip()
        password = attrs.get("password", "")

        user_obj = User.objects.filter(email__iexact=identifier).first()
        username = user_obj.username if user_obj else identifier
        user = authenticate(username=username, password=password)
        if not user:
            raise serializers.ValidationError("Invalid credentials. Please check your username/email and password.")
        if not user.is_active:
            raise serializers.ValidationError("This account has been deactivated.")

        refresh = RefreshToken.for_user(user)
        return {
            "user": user,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
