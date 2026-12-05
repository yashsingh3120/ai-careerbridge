"""AI CareerBridge endpoints for Resume Analyzer, Job Matching, Skill Gap, Interview Prep, and Career Assistant."""

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import StudentProfile
from accounts.permissions import IsStudent
from ai_engine.models import AIAnalysis
from ai_engine.serializers import AIAnalysisSerializer
from ai_engine.services import (
    analyze_resume,
    analyze_skill_gap,
    career_assistant_chat,
    generate_interview_prep,
    recommend_jobs,
)
from placements.models import Job, Resume


def _get_student_profile(request) -> StudentProfile:
    if hasattr(request.user, "student_profile"):
        return request.user.student_profile
    student_id = request.data.get("student_id") or request.query_params.get("student_id")
    if student_id:
        return StudentProfile.objects.get(pk=student_id)
    raise StudentProfile.DoesNotExist("No student profile associated with this account.")


class AIHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if hasattr(request.user, "student_profile"):
            qs = AIAnalysis.objects.filter(student=request.user.student_profile)
        else:
            qs = AIAnalysis.objects.all()
        analysis_type = request.query_params.get("analysis_type")
        if analysis_type:
            qs = qs.filter(analysis_type=analysis_type)
        return Response(AIAnalysisSerializer(qs[:25], many=True).data)


class ResumeAnalyzeView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        student = request.user.student_profile
        resume_id = request.data.get("resume_id")
        target_role = request.data.get("target_role", "")
        raw_text = (request.data.get("resume_text") or "").strip()

        resume = None
        if resume_id:
            resume = Resume.objects.filter(id=resume_id, student=student).first()
            if not resume:
                return Response({"detail": "Resume not found."}, status=status.HTTP_404_NOT_FOUND)
            if not raw_text:
                raw_text = resume.extracted_text

        if not raw_text:
            # Fallback to primary resume or profile summary
            primary = student.resumes.filter(is_primary=True).first() or student.resumes.first()
            if primary:
                resume = primary
                raw_text = primary.extracted_text

        if not raw_text:
            skills_text = ", ".join(
                student.student_skills.select_related("skill").values_list("skill__name", flat=True)
            )
            raw_text = (
                f"{student.user.get_full_name()} | {student.department} ({student.graduation_year}) | "
                f"CGPA {student.cgpa}. Goal: {student.career_goal}. Skills: {skills_text}. {student.bio}"
            )

        payload, provider, score = analyze_resume(student, raw_text, target_role)
        if resume:
            resume.ats_score = round(score)
            resume.save(update_fields=["ats_score"])

        record = AIAnalysis.objects.create(
            student=student,
            resume=resume,
            analysis_type=AIAnalysis.AnalysisType.RESUME,
            provider=provider,
            score=score,
            input_summary=f"Target role: {target_role or student.career_goal}",
            result_payload=payload,
        )
        return Response(
            {"analysis": AIAnalysisSerializer(record).data, **payload, "provider": provider},
            status=status.HTTP_200_OK,
        )


class JobRecommendView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        student = request.user.student_profile
        open_jobs = list(
            Job.objects.filter(status=Job.Status.OPEN)
            .select_related("company")
            .prefetch_related("requirements__skill")
        )
        recommendations, provider = recommend_jobs(student, open_jobs)
        top_score = recommendations[0]["match_score"] if recommendations else 0

        AIAnalysis.objects.create(
            student=student,
            analysis_type=AIAnalysis.AnalysisType.JOB_MATCH,
            provider=provider,
            score=top_score,
            input_summary=f"Evaluated {len(open_jobs)} open jobs",
            result_payload={"recommendations": recommendations[:10]},
        )
        return Response({"provider": provider, "recommendations": recommendations})


class SkillGapView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        student = request.user.student_profile
        target_role = request.data.get("target_role", "")
        payload, provider = analyze_skill_gap(student, target_role)

        AIAnalysis.objects.create(
            student=student,
            analysis_type=AIAnalysis.AnalysisType.SKILL_GAP,
            provider=provider,
            score=payload.get("readiness_score", 0),
            input_summary=f"Target role: {payload.get('target_role')}",
            result_payload=payload,
        )
        return Response({"provider": provider, **payload})


class InterviewPrepView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        student = request.user.student_profile
        job_id = request.data.get("job_id")
        round_type = request.data.get("round_type", "TECHNICAL_1")
        topic = request.data.get("topic", "")

        job = Job.objects.select_related("company").filter(id=job_id).first() if job_id else None
        payload, provider = generate_interview_prep(student, job=job, round_type=round_type, topic=topic)

        AIAnalysis.objects.create(
            student=student,
            job=job,
            analysis_type=AIAnalysis.AnalysisType.INTERVIEW_PREP,
            provider=provider,
            input_summary=f"{payload.get('role')} ({round_type})",
            result_payload=payload,
        )
        return Response({"provider": provider, **payload})


class CareerAssistantView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        student = request.user.student_profile
        message = (request.data.get("message") or "").strip()
        if not message:
            return Response({"detail": "Message cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)

        reply, provider = career_assistant_chat(student, message)
        AIAnalysis.objects.create(
            student=student,
            analysis_type=AIAnalysis.AnalysisType.CAREER_CHAT,
            provider=provider,
            input_summary=message[:300],
            result_payload={"question": message, "reply": reply},
        )
        return Response({"provider": provider, "reply": reply})
