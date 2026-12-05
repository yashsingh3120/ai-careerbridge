from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import (
    GoogleOAuthView,
    LoginView,
    LogoutView,
    MeView,
    RecruiterProfileViewSet,
    RegisterView,
    SkillViewSet,
    StudentProfileViewSet,
    StudentSkillViewSet,
    UserManagementViewSet,
)

router = DefaultRouter()
router.register("skills", SkillViewSet, basename="skill")
router.register("students", StudentProfileViewSet, basename="student-profile")
router.register("student-skills", StudentSkillViewSet, basename="student-skill")
router.register("recruiters", RecruiterProfileViewSet, basename="recruiter-profile")
router.register("users", UserManagementViewSet, basename="user-management")

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("google/", GoogleOAuthView.as_view(), name="auth-google"),
    path("refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("", include(router.urls)),
]
