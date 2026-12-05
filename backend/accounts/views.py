"""API views for authentication, Google OAuth, user profiles, and skills."""

from django.conf import settings
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import RecruiterProfile, Skill, StudentProfile, StudentSkill, User
from accounts.permissions import IsAdminOrOfficer, IsStudent
from accounts.serializers import (
    LoginSerializer,
    RecruiterProfileSerializer,
    RegisterSerializer,
    SkillSerializer,
    StudentProfileSerializer,
    StudentSkillSerializer,
    UserSerializer,
)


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

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            _serialize_auth_payload(user, str(refresh.access_token), str(refresh)),
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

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
        except Exception as exc:
            return Response(
                {"detail": f"Invalid Google ID token: {exc}"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        email = (id_info.get("email") or "").lower()
        sub = id_info.get("sub")
        if not email:
            return Response(
                {"detail": "Google account did not return an email address."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(google_sub=sub).first() or User.objects.filter(email__iexact=email).first()
        if not user:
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
                is_verified=bool(id_info.get("email_verified", True)),
            )
            StudentProfile.objects.create(user=user, roll_number=f"MCA-{user.id:04d}")
        elif not user.google_sub and sub:
            user.google_sub = sub
            user.save(update_fields=["google_sub"])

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
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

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
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = StudentProfile.objects.select_related("user").prefetch_related("student_skills__skill")
        if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER, User.Role.RECRUITER):
            dept = self.request.query_params.get("department")
            status_filter = self.request.query_params.get("placement_status")
            q = self.request.query_params.get("q")
            if dept:
                qs = qs.filter(department__iexact=dept)
            if status_filter:
                qs = qs.filter(placement_status=status_filter)
            if q:
                qs = qs.filter(user__first_name__icontains=q) | qs.filter(roll_number__icontains=q)
            return qs
        return qs.filter(user=user)

    @action(detail=False, methods=["get", "patch"], permission_classes=[IsStudent])
    def me(self, request):
        profile, _ = StudentProfile.objects.get_or_create(
            user=request.user,
            defaults={"roll_number": f"MCA-{request.user.id:04d}"},
        )
        if request.method == "PATCH":
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)
        return Response(self.get_serializer(profile).data)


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
    serializer_class = RecruiterProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = RecruiterProfile.objects.select_related("user", "company")
        if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER):
            return qs
        return qs.filter(user=user)


class UserManagementViewSet(viewsets.ModelViewSet):
    """Admin/Officer endpoint to view and manage portal users."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminOrOfficer]

    def get_queryset(self):
        qs = super().get_queryset()
        role = self.request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        return qs
