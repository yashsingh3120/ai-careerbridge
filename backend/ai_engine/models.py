"""Model for storing AI analysis outputs across resume, job matching, interview prep, and skill gap."""

from django.db import models


class AIAnalysis(models.Model):
    """Persisted AI analysis result for auditability and history."""

    class AnalysisType(models.TextChoices):
        RESUME = "RESUME_ANALYSIS", "Resume Analysis"
        JOB_MATCH = "JOB_MATCH", "Job Matching"
        SKILL_GAP = "SKILL_GAP", "Skill Gap Analysis"
        INTERVIEW_PREP = "INTERVIEW_PREP", "Interview Preparation"
        CAREER_CHAT = "CAREER_CHAT", "Career Assistant"

    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.CASCADE,
        related_name="ai_analyses",
    )
    resume = models.ForeignKey(
        "placements.Resume",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_analyses",
    )
    job = models.ForeignKey(
        "placements.Job",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_analyses",
    )
    analysis_type = models.CharField(max_length=24, choices=AnalysisType.choices, db_index=True)
    provider = models.CharField(max_length=32, default="heuristic_fallback")
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    input_summary = models.TextField(blank=True, default="")
    result_payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ai_analysis"
        ordering = ["-created_at"]
        verbose_name_plural = "AI analyses"

    def __str__(self) -> str:
        return f"{self.student.roll_number} - {self.analysis_type} ({self.provider})"
