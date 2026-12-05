"""REST API views for companies, jobs, placement drives, resumes, applications, interviews, and notifications."""

from django.db.models import Q
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from accounts.models import StudentProfile, User
from accounts.permissions import (
    IsAdminOfficerOrRecruiter,
    IsAdminOrOfficer,
    IsStudent,
    is_approved_recruiter,
)
from placements.models import (
    Application,
    Company,
    Interview,
    InterviewResult,
    Job,
    Notification,
    PlacementDrive,
    Resume,
)
from placements.serializers import (
    ApplicationSerializer,
    CompanySerializer,
    InterviewResultSerializer,
    InterviewSerializer,
    JobSerializer,
    NotificationSerializer,
    PlacementDriveSerializer,
    ResumeSerializer,
)
from placements.services import check_job_eligibility, notify_user


def _ensure_recruiter_company_access(user: User, company_id: int | None) -> None:
    """Enforce company ownership for recruiter mutations."""
    if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser:
        return
    if not is_approved_recruiter(user):
        raise PermissionDenied("Recruiter account is not approved.")
    recruiter_company_id = getattr(user.recruiter_profile, "company_id", None)
    if not recruiter_company_id or recruiter_company_id != company_id:
        raise PermissionDenied("You can only manage resources belonging to your own company.")


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.prefetch_related("jobs").all()
    serializer_class = CompanySerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        if self.action == "destroy":
            return [IsAdminOrOfficer()]
        return [IsAdminOfficerOrRecruiter()]

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get("q")
        tier = self.request.query_params.get("tier")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(industry__icontains=q) | Q(location__icontains=q))
        if tier:
            qs = qs.filter(tier=tier)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        if user.role == User.Role.RECRUITER and hasattr(user, "recruiter_profile"):
            if user.recruiter_profile.company_id:
                raise PermissionDenied("Your recruiter profile is already linked to a company.")
            company = serializer.save(created_by=user, is_verified=False)
            user.recruiter_profile.company = company
            user.recruiter_profile.save(update_fields=["company", "updated_at"])
        else:
            serializer.save(created_by=user)

    def perform_update(self, serializer):
        _ensure_recruiter_company_access(self.request.user, serializer.instance.id)
        serializer.save()


class PlacementDriveViewSet(viewsets.ModelViewSet):
    queryset = PlacementDrive.objects.select_related("company").prefetch_related("jobs").all()
    serializer_class = PlacementDriveSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [IsAdminOrOfficer()]

    def get_queryset(self):
        qs = super().get_queryset()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    def perform_create(self, serializer):
        drive = serializer.save(coordinator=self.request.user)
        eligible_students = StudentProfile.objects.select_related("user").filter(
            cgpa__gte=drive.min_cgpa,
            backlogs__lte=drive.max_backlogs,
        )
        for sp in eligible_students[:50]:
            notify_user(
                user=sp.user,
                title=f"New Placement Drive: {drive.company.name}",
                message=f"{drive.title} scheduled on {drive.drive_date} ({drive.mode}). Min CGPA: {drive.min_cgpa}.",
                category=Notification.Category.DRIVE,
                action_url="/drives",
            )


class JobViewSet(viewsets.ModelViewSet):
    queryset = (
        Job.objects.select_related("company", "drive", "posted_by")
        .prefetch_related("requirements__skill", "applications")
        .all()
    )
    serializer_class = JobSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        if self.action == "check_eligibility":
            return [IsStudent()]
        return [IsAdminOfficerOrRecruiter()]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        q = self.request.query_params.get("q")
        status_filter = self.request.query_params.get("status")
        job_type = self.request.query_params.get("job_type")
        company_id = self.request.query_params.get("company")
        mine = self.request.query_params.get("mine")

        if user.role == User.Role.RECRUITER and mine == "true":
            if hasattr(user, "recruiter_profile") and user.recruiter_profile.company_id:
                qs = qs.filter(company_id=user.recruiter_profile.company_id)
            else:
                qs = qs.filter(posted_by=user)

        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(company__name__icontains=q)
                | Q(location__icontains=q)
            )
        if status_filter:
            qs = qs.filter(status=status_filter)
        if job_type:
            qs = qs.filter(job_type=job_type)
        if company_id:
            qs = qs.filter(company_id=company_id)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        if user.role == User.Role.RECRUITER:
            if not is_approved_recruiter(user) or not user.recruiter_profile.company_id:
                raise ValidationError({"company": "Approved recruiter profile must be linked to a company."})
            requested_company = serializer.validated_data.get("company")
            if requested_company and requested_company.id != user.recruiter_profile.company_id:
                raise PermissionDenied("You cannot post jobs for another company.")
            serializer.save(posted_by=user, company=user.recruiter_profile.company)
        else:
            serializer.save(posted_by=user)

    def perform_update(self, serializer):
        _ensure_recruiter_company_access(self.request.user, serializer.instance.company_id)
        if self.request.user.role == User.Role.RECRUITER:
            requested_company = serializer.validated_data.get("company")
            if requested_company and requested_company.id != self.request.user.recruiter_profile.company_id:
                raise PermissionDenied("You cannot transfer a job to another company.")
        serializer.save()

    def perform_destroy(self, instance):
        _ensure_recruiter_company_access(self.request.user, instance.company_id)
        instance.delete()

    @action(detail=True, methods=["get"], permission_classes=[IsStudent])
    def check_eligibility(self, request, pk=None):
        job = self.get_object()
        student = request.user.student_profile
        return Response(check_job_eligibility(student, job))


class ResumeViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy", "set_primary"):
            return [IsStudent()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = Resume.objects.select_related("student__user").all()
        if user.role in (User.Role.SUPER_ADMIN, User.Role.PLACEMENT_OFFICER) or user.is_superuser:
            student_id = self.request.query_params.get("student")
            return qs.filter(student_id=student_id) if student_id else qs
        if user.role == User.Role.RECRUITER:
            if not is_approved_recruiter(user) or not user.recruiter_profile.company_id:
                return qs.none()
            # Recruiters may only view resumes for students who applied to their company
            return qs.filter(
                student__applications__job__company_id=user.recruiter_profile.company_id
            ).distinct()
        return qs.filter(student__user=user)

    def perform_create(self, serializer):
        if not hasattr(self.request.user, "student_profile"):
            raise PermissionDenied("Only students can upload resumes.")
        serializer.save(student=self.request.user.student_profile)

    def perform_update(self, serializer):
        if serializer.instance.student.user_id != self.request.user.id:
            raise PermissionDenied("You can only modify your own resumes.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.student.user_id != self.request.user.id:
            raise PermissionDenied("You can only delete your own resumes.")
        instance.delete()

    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def set_primary(self, request, pk=None):
        resume = self.get_object()
        if resume.student.user_id != request.user.id:
            raise PermissionDenied("You can only modify your own resumes.")
        Resume.objects.filter(student=resume.student, is_primary=True).update(is_primary=False)
        resume.is_primary = True
        resume.save(update_fields=["is_primary"])
        return Response(self.get_serializer(resume).data)


class ApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = ApplicationSerializer

    def get_permissions(self):
        if self.action in ("create", "withdraw"):
            return [IsStudent()]
        if self.action in ("update", "partial_update", "destroy", "update_status"):
            return [IsAdminOfficerOrRecruiter()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = Application.objects.select_related(
            "student__user", "job__company", "resume"
        ).prefetch_related("interviews__result")

        if user.role == User.Role.STUDENT:
            qs = qs.filter(student__user=user)
        elif user.role == User.Role.RECRUITER:
            if not is_approved_recruiter(user) or not user.recruiter_profile.company_id:
                return qs.none()
            qs = qs.filter(job__company_id=user.recruiter_profile.company_id)

        job_id = self.request.query_params.get("job")
        status_filter = self.request.query_params.get("status")
        if job_id:
            qs = qs.filter(job_id=job_id)
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        if not hasattr(user, "student_profile"):
            raise PermissionDenied("Only student accounts can submit job applications.")
        student = user.student_profile
        job = serializer.validated_data["job"]

        if job.status != Job.Status.OPEN:
            raise ValidationError({"job": "This job posting is currently closed."})
        if Application.objects.filter(student=student, job=job).exists():
            raise ValidationError({"job": "You have already applied to this job."})

        eligibility = check_job_eligibility(student, job)
        if not eligibility["is_eligible"]:
            raise ValidationError({"eligibility": eligibility["reasons"]})

        requested_resume = serializer.validated_data.get("resume")
        if requested_resume and requested_resume.student_id != student.id:
            raise PermissionDenied("You cannot attach another student's resume.")

        resume = requested_resume or student.resumes.filter(is_primary=True).first()
        app = serializer.save(
            student=student,
            resume=resume,
            match_score=eligibility["match_score"],
            status=Application.Status.APPLIED,
        )
        notify_user(
            user=user,
            title=f"Application Submitted: {job.title}",
            message=f"Your application to {job.company.name} for {job.title} has been received (Match Score: {app.match_score}%).",
            category=Notification.Category.APPLICATION,
            action_url="/applications",
        )

    def perform_update(self, serializer):
        _ensure_recruiter_company_access(self.request.user, serializer.instance.job.company_id)
        serializer.save()

    def perform_destroy(self, instance):
        _ensure_recruiter_company_access(self.request.user, instance.job.company_id)
        instance.delete()

    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def withdraw(self, request, pk=None):
        application = self.get_object()
        if application.student.user_id != request.user.id:
            raise PermissionDenied("You can only withdraw your own applications.")
        if application.status not in (Application.Status.APPLIED, Application.Status.UNDER_REVIEW):
            return Response(
                {"detail": "Only applications in Applied or Under Review state can be withdrawn."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        application.status = Application.Status.WITHDRAWN
        application.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(application).data)

    @action(
        detail=True,
        methods=["patch"],
        permission_classes=[IsAdminOfficerOrRecruiter],
    )
    def update_status(self, request, pk=None):
        application = self.get_object()
        _ensure_recruiter_company_access(request.user, application.job.company_id)

        new_status = request.data.get("status")
        reviewer_notes = request.data.get("reviewer_notes", application.reviewer_notes)

        if new_status not in Application.Status.values:
            return Response(
                {"detail": f"Invalid status. Choices: {Application.Status.values}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        application.status = new_status
        application.reviewer_notes = reviewer_notes
        application.save(update_fields=["status", "reviewer_notes", "updated_at"])

        student = application.student
        if new_status in (Application.Status.ACCEPTED, Application.Status.OFFERED):
            student.placement_status = StudentProfile.PlacementStatus.PLACED
            student.save(update_fields=["placement_status"])
        elif new_status in (Application.Status.SHORTLISTED, Application.Status.INTERVIEW_SCHEDULED):
            if student.placement_status == StudentProfile.PlacementStatus.UNPLACED:
                student.placement_status = StudentProfile.PlacementStatus.INTERVIEWING
                student.save(update_fields=["placement_status"])

        notify_user(
            user=student.user,
            title=f"Application Status Updated: {application.job.title}",
            message=f"Your application at {application.job.company.name} is now '{application.get_status_display()}'.",
            category=Notification.Category.APPLICATION,
            action_url="/applications",
            send_email=True,
        )
        return Response(self.get_serializer(application).data)


class InterviewViewSet(viewsets.ModelViewSet):
    serializer_class = InterviewSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [IsAdminOfficerOrRecruiter()]

    def get_queryset(self):
        user = self.request.user
        qs = Interview.objects.select_related(
            "application__student__user", "application__job__company", "result"
        )
        if user.role == User.Role.STUDENT:
            return qs.filter(application__student__user=user)
        if user.role == User.Role.RECRUITER:
            if not is_approved_recruiter(user) or not user.recruiter_profile.company_id:
                return qs.none()
            return qs.filter(application__job__company_id=user.recruiter_profile.company_id)
        return qs

    def perform_create(self, serializer):
        app = serializer.validated_data["application"]
        _ensure_recruiter_company_access(self.request.user, app.job.company_id)

        interview = serializer.save()
        app.status = Application.Status.INTERVIEW_SCHEDULED
        app.save(update_fields=["status", "updated_at"])

        notify_user(
            user=app.student.user,
            title=f"Interview Scheduled: {app.job.company.name}",
            message=(
                f"{interview.get_round_type_display()} for {app.job.title} scheduled at "
                f"{interview.scheduled_at:%Y-%m-%d %H:%M} ({interview.meeting_link_or_venue})."
            ),
            category=Notification.Category.INTERVIEW,
            action_url="/applications",
            send_email=True,
        )

    def perform_update(self, serializer):
        _ensure_recruiter_company_access(
            self.request.user, serializer.instance.application.job.company_id
        )
        serializer.save()

    def perform_destroy(self, instance):
        _ensure_recruiter_company_access(self.request.user, instance.application.job.company_id)
        instance.delete()


class InterviewResultViewSet(viewsets.ModelViewSet):
    serializer_class = InterviewResultSerializer
    permission_classes = [IsAdminOfficerOrRecruiter]

    def get_queryset(self):
        user = self.request.user
        qs = InterviewResult.objects.select_related(
            "interview__application__student__user",
            "interview__application__job__company",
        ).order_by("-evaluated_at")
        if user.role == User.Role.RECRUITER:
            if not is_approved_recruiter(user) or not user.recruiter_profile.company_id:
                return qs.none()
            return qs.filter(
                interview__application__job__company_id=user.recruiter_profile.company_id
            )
        return qs

    def perform_create(self, serializer):
        interview = serializer.validated_data["interview"]
        _ensure_recruiter_company_access(self.request.user, interview.application.job.company_id)

        result = serializer.save(evaluated_by=self.request.user)
        interview.status = Interview.Status.COMPLETED
        interview.save(update_fields=["status"])

        app = interview.application
        notify_user(
            user=app.student.user,
            title=f"Interview Result Posted: {app.job.title}",
            message=f"Result for {interview.get_round_type_display()} at {app.job.company.name}: {result.get_outcome_display()}.",
            category=Notification.Category.INTERVIEW,
            action_url="/applications",
        )

    def perform_update(self, serializer):
        _ensure_recruiter_company_access(
            self.request.user, serializer.instance.interview.application.job.company_id
        )
        serializer.save()

    def perform_destroy(self, instance):
        _ensure_recruiter_company_access(
            self.request.user, instance.interview.application.job.company_id
        )
        instance.delete()


class NotificationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Read-only + mark-read notification inbox; prevents users from forging notifications."""

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(self.get_serializer(notif).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"detail": "All notifications marked as read."})
