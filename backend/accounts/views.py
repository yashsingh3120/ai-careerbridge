"""API views for authentication, Google OAuth, user profiles, and skills."""

from django.conf import settings
from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import RecruiterProfile, Skill, StudentProfile, StudentSkill, User
from accounts.permissions import (
    IsAdminOfficerOrRecruiter,
    IsAdminOrOfficer,
    IsStudent,
    is_approved_recruiter,
)
from accounts.serializers import (
    AdminUserManagementSerializer,
    LoginSerializer,
    RecruiterAdminSerializer,
    RecruiterProfileSerializer,
    RegisterSerializer,
    SkillSerializer,
    StudentProfileSerializer,
    StudentSelfProfileSerializer,
    StudentSkillSerializer,
    UserSerializer,
)

VALID_GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


def _serialize_auth_payload(user: User, access: str, refresh: str) -> dict:
    payload: dict = {
        "access": access,
        "refresh": refresh,
        "user": UserSerializer(user).data,
    }
    if hasattr(user, "student_profile"):
        payload["student_profile"] = StudentProfileSerializer(user.student_profile).data
    if hasattr(user, "recruiter_profile"):
        payload["recruiter_profile"] = RecruiterProfileSerializer(user.recruiter_profile).data
    return payload


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        if not user.is_active:
            return Response(
                {
                    "approval_pending": True,
                    "detail": "Recruiter account created and pending Placement Officer or Super Admin approval.",
                    "user": UserSerializer(user).data,
                },
                status=status.HTTP_201_CREATED,
            )

        refresh = RefreshToken.for_user(user)
        return Response(
            _serialize_auth_payload(user, str(refresh.access_token), str(refresh)),
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            _serialize_auth_payload(data["user"], data["access"], data["refresh"]),
            status=status.HTTP_200_OK,
        )


class GoogleOAuthView(APIView):
    """Verify a Google Identity Services ID token and issue CareerBridge JWTs."""

    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        id_token_value = request.data.get("credential") or request.data.get("id_token")
        if not id_token_value:
            return Response(
                {"detail": "Google ID token ('credential') is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "").strip()
        if not client_id:
            return Response(
                {"detail": "GOOGLE_OAUTH_CLIENT_ID is not configured on the server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            from google.auth.transport import requests as google_requests
            from google.oauth2 import id_token

            id_info = id_token.verify_oauth2_token(
                id_token_value,
                google_requests.Request(),
                client_id,
            )
        except Exception:
            return Response(
                {"detail": "Invalid or expired Google ID token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if id_info.get("iss") not in VALID_GOOGLE_ISSUERS:
            return Response(
                {"detail": "Invalid Google token issuer."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if id_info.get("email_verified") is not True:
            return Response(
                {"detail": "Google account email must be verified before signing in."},
                status=status.HTTP_403_FORBIDDEN,
            )

        email = (id_info.get("email") or "").strip().lower()
        sub = (id_info.get("sub") or "").strip()
        if not email or not sub:
            return Response(
                {"detail": "Google token missing required identity claims."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(google_sub=sub).first()
        if not user:
            existing_by_email = User.objects.filter(email__iexact=email).first()
            if existing_by_email:
                # Prevent unlinked email-based takeover on privileged or previously bound accounts
                if existing_by_email.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER):
                    return Response(
                        {"detail": "Privileged institutional accounts must sign in with password."},
                        status=status.HTTP_403_FORBIDDEN,
                    )
                if existing_by_email.google_sub and existing_by_email.google_sub != sub:
                    return Response(
                        {"detail": "This email is already linked to a different Google account."},
                        status=status.HTTP_403_FORBIDDEN,
                    )
                user = existing_by_email
                user.google_sub = sub
                user.is_verified = True
                user.save(update_fields=["google_sub", "is_verified", "updated_at"])
            else:
                base_username = email.split("@")[0][:30]
                username = base_username
                counter = 1
                while User.objects.filter(username=username).exists():
                    username = f"{base_username}_{counter}"
                    counter += 1
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=id_info.get("given_name", ""),
                    last_name=id_info.get("family_name", ""),
                    avatar_url=id_info.get("picture", ""),
                    google_sub=sub,
                    role=User.Role.STUDENT,
                    is_verified=True,
                )
                StudentProfile.objects.create(
                    user=user,
                    roll_number=f"PENDING-{user.id:05d}",
                    department="",
                    graduation_year=0,
                    cgpa=0.00,
                    is_academic_verified=False,
                    academic_verification_status=StudentProfile.AcademicVerificationStatus.PENDING,
                )

        if not user.is_active:
            return Response(
                {"detail": "Account is inactive or awaiting administrator approval."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if user.role == User.Role.RECRUITER and not is_approved_recruiter(user):
            return Response(
                {"detail": "Recruiter account is pending Placement Officer or Super Admin approval."},
                status=status.HTTP_403_FORBIDDEN,
            )

        refresh = RefreshToken.for_user(user)
        return Response(
            _serialize_auth_payload(user, str(refresh.access_token), str(refresh)),
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        return Response({"detail": "Logged out successfully."}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        data = {"user": UserSerializer(user).data}
        if hasattr(user, "student_profile"):
            data["student_profile"] = StudentProfileSerializer(user.student_profile).data
        if hasattr(user, "recruiter_profile"):
            data["recruiter_profile"] = RecruiterProfileSerializer(user.recruiter_profile).data
        return Response(data)

    def patch(self, request):
        user = request.user
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"user": serializer.data})


class SkillViewSet(viewsets.ModelViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        if self.action == "create":
            return [IsAdminOfficerOrRecruiter()]
        return [IsAdminOrOfficer()]

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get("q")
        category = self.request.query_params.get("category")
        if q:
            qs = qs.filter(name__icontains=q)
        if category:
            qs = qs.filter(category=category)
        return qs


class StudentProfileViewSet(viewsets.ModelViewSet):
    serializer_class = StudentProfileSerializer

    def get_permissions(self):
        if self.action in ("create", "destroy", "verify_academic"):
            return [IsAdminOrOfficer()]
        if self.action == "me":
            return [IsStudent()]
        return [permissions.IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.user.is_authenticated and self.request.user.role == User.Role.STUDENT:
            return StudentSelfProfileSerializer
        return StudentProfileSerializer

    def get_queryset(self):
        user = self.request.user
        qs = StudentProfile.objects.select_related("user").prefetch_related("student_skills__skill")
        if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser:
            pass
        elif user.role == User.Role.RECRUITER:
            if not is_approved_recruiter(user) or not user.recruiter_profile.company_id:
                return qs.none()
            qs = qs.filter(
                applications__job__company_id=user.recruiter_profile.company_id
            ).distinct()
        else:
            qs = qs.filter(user=user)

        dept = self.request.query_params.get("department")
        status_filter = self.request.query_params.get("placement_status")
        q = self.request.query_params.get("q")
        if dept:
            qs = qs.filter(department__iexact=dept)
        if status_filter:
            qs = qs.filter(placement_status=status_filter)
        if q:
            qs = qs.filter(Q(user__first_name__icontains=q) | Q(roll_number__icontains=q))
        return qs

    def _ensure_can_modify(self, obj: StudentProfile) -> None:
        user = self.request.user
        if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser:
            return
        if user.role == User.Role.STUDENT and obj.user_id == user.id:
            return
        raise PermissionDenied("You do not have permission to modify this student profile.")

    def perform_update(self, serializer):
        self._ensure_can_modify(serializer.instance)
        serializer.save()

    @action(detail=False, methods=["get", "patch"], permission_classes=[IsStudent])
    def me(self, request):
        profile, _ = StudentProfile.objects.get_or_create(
            user=request.user,
            defaults={
                "roll_number": f"PENDING-{request.user.id:05d}",
                "department": "",
                "graduation_year": 0,
                "cgpa": 0.00,
                "is_academic_verified": False,
                "academic_verification_status": StudentProfile.AcademicVerificationStatus.PENDING,
            },
        )
        if request.method == "PATCH":
            serializer = StudentSelfProfileSerializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)
        return Response(StudentSelfProfileSerializer(profile).data)

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrOfficer])
    def verify_academic(self, request, pk=None):
        """Verify or update a student's official academic eligibility records."""
        profile = self.get_object()
        payload = request.data.copy()
        if "academic_verification_status" not in payload and "is_academic_verified" not in payload:
            payload["academic_verification_status"] = StudentProfile.AcademicVerificationStatus.VERIFIED
            payload["is_academic_verified"] = True
        serializer = StudentProfileSerializer(
            profile, data=payload, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()

        from placements.models import Notification
        from placements.services import notify_user

        notify_user(
            user=updated.user,
            title="Academic Profile Verification Updated",
            message=(
                f"Your academic records are now {updated.get_academic_verification_status_display()} "
                f"({updated.department or 'Unassigned'}, CGPA {updated.cgpa})."
            ),
            category=Notification.Category.SYSTEM,
            action_url="/resume-skills",
        )
        return Response(StudentProfileSerializer(updated).data)


class StudentSkillViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSkillSerializer
    permission_classes = [IsStudent]
    pagination_class = None

    def get_queryset(self):
        return StudentSkill.objects.select_related("skill").filter(student__user=self.request.user)

    def perform_create(self, serializer):
        profile = self.request.user.student_profile
        serializer.save(student=profile)


class RecruiterProfileViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        if self.action in ("create", "destroy", "approve"):
            return [IsAdminOrOfficer()]
        if self.action in ("update", "partial_update"):
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]

    def get_serializer_class(self):
        user = self.request.user
        if user.is_authenticated and (
            user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser
        ):
            return RecruiterAdminSerializer
        return RecruiterProfileSerializer

    def get_queryset(self):
        user = self.request.user
        qs = RecruiterProfile.objects.select_related("user", "company")
        if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser:
            return qs
        if user.role == User.Role.RECRUITER:
            return qs.filter(user=user)
        return qs.none()

    def perform_update(self, serializer):
        user = self.request.user
        if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser:
            serializer.save()
            return
        if user.role == User.Role.RECRUITER and serializer.instance.user_id == user.id:
            serializer.save()
            return
        raise PermissionDenied("You cannot modify this recruiter profile.")

    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrOfficer])
    def approve(self, request, pk=None):
        recruiter = self.get_object()
        approved = bool(request.data.get("is_approved", True))
        recruiter.is_approved = approved
        recruiter.save(update_fields=["is_approved", "updated_at"])
        recruiter.user.is_active = approved
        recruiter.user.save(update_fields=["is_active", "updated_at"])
        return Response(RecruiterAdminSerializer(recruiter).data)


class UserManagementViewSet(viewsets.ModelViewSet):
    """Admin/Officer endpoint to view and manage portal users."""

    queryset = User.objects.all()
    serializer_class = AdminUserManagementSerializer
    permission_classes = [IsAdminOrOfficer]

    def get_queryset(self):
        qs = super().get_queryset()
        role = self.request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        return qs

    def _guard_privileged_target(self, target_user: User):
        actor = self.request.user
        if actor.role != User.Role.SUPER_ADMIN and not actor.is_superuser:
            if target_user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or target_user.is_superuser:
                raise PermissionDenied("Only a Super Admin can modify admin or placement officer accounts.")

    def perform_update(self, serializer):
        self._guard_privileged_target(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._guard_privileged_target(instance)
        instance.delete()
