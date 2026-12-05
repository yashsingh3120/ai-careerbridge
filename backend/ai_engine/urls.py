from django.urls import path

from ai_engine.views import (
    AIHistoryView,
    CareerAssistantView,
    InterviewPrepView,
    JobRecommendView,
    ResumeAnalyzeView,
    SkillGapView,
)

urlpatterns = [
    path("history/", AIHistoryView.as_view(), name="ai-history"),
    path("resume-analyze/", ResumeAnalyzeView.as_view(), name="ai-resume-analyze"),
    path("job-recommendations/", JobRecommendView.as_view(), name="ai-job-recommendations"),
    path("skill-gap/", SkillGapView.as_view(), name="ai-skill-gap"),
    path("interview-prep/", InterviewPrepView.as_view(), name="ai-interview-prep"),
    path("career-assistant/", CareerAssistantView.as_view(), name="ai-career-assistant"),
]
