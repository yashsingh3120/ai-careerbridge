from rest_framework import serializers

from ai_engine.models import AIAnalysis


class AIAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIAnalysis
        fields = [
            "id",
            "student",
            "resume",
            "job",
            "analysis_type",
            "provider",
            "score",
            "input_summary",
            "result_payload",
            "created_at",
        ]
        read_only_fields = ["id", "student", "provider", "created_at"]
