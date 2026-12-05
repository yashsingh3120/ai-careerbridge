"""Modular AI engine combining Google Gemini with a deterministic heuristic fallback."""

import json
import logging
import re
from typing import Any

from django.conf import settings

from accounts.models import StudentProfile
from placements.models import Job
from placements.services import check_job_eligibility

logger = logging.getLogger(__name__)

# Curated role skill blueprints used by the fallback analyzer & skill-gap engine
ROLE_BLUEPRINTS: dict[str, list[str]] = {
    "Full Stack Developer": [
        "TypeScript",
        "React",
        "Python",
        "Django",
        "PostgreSQL",
        "REST APIs",
        "Git",
        "Docker",
        "Tailwind CSS",
    ],
    "AI/ML Engineer": [
        "Python",
        "Machine Learning",
        "Deep Learning",
        "PyTorch",
        "SQL",
        "Data Structures",
        "FastAPI",
        "Docker",
        "NLP",
    ],
    "Backend Engineer": [
        "Python",
        "Django",
        "PostgreSQL",
        "REST APIs",
        "Redis",
        "Docker",
        "System Design",
        "Git",
        "Linux",
    ],
    "Data Analyst": [
        "Python",
        "SQL",
        "PostgreSQL",
        "Pandas",
        "Power BI",
        "Statistics",
        "Excel",
        "Data Visualization",
    ],
    "Cloud & DevOps Engineer": [
        "Linux",
        "Docker",
        "Kubernetes",
        "AWS",
        "CI/CD",
        "Terraform",
        "Python",
        "Git",
    ],
}

KNOWN_TECH_KEYWORDS = [
    "python",
    "django",
    "react",
    "typescript",
    "javascript",
    "postgresql",
    "sql",
    "docker",
    "kubernetes",
    "aws",
    "git",
    "rest",
    "graphql",
    "machine learning",
    "deep learning",
    "pytorch",
    "tensorflow",
    "gemini",
    "tailwind",
    "node",
    "java",
    "c++",
    "data structures",
    "algorithms",
    "system design",
    "linux",
    "ci/cd",
]


def _call_gemini_json(prompt: str) -> dict[str, Any] | None:
    """Invoke Google Gemini and return parsed JSON if configured and available."""
    api_key = getattr(settings, "GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        model_name = getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.35,
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            return None
        return json.loads(raw_text)
    except Exception as exc:
        logger.warning("Gemini API unavailable, falling back to modular heuristic engine: %s", exc)
        return None


def _call_gemini_text(prompt: str) -> str | None:
    """Invoke Google Gemini for conversational text if configured and available."""
    api_key = getattr(settings, "GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        model_name = getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
        response = client.models.generate_content(model=model_name, contents=prompt)
        return (response.text or "").strip() or None
    except Exception as exc:
        logger.warning("Gemini chat fallback triggered: %s", exc)
        return None


def _student_context(student: StudentProfile) -> dict[str, Any]:
    skills = list(
        student.student_skills.select_related("skill").values_list(
            "skill__name", "proficiency", "years_experience"
        )
    )
    return {
        "name": student.user.get_full_name() or student.user.username,
        "department": student.department,
        "graduation_year": student.graduation_year,
        "cgpa": float(student.cgpa),
        "backlogs": student.backlogs,
        "career_goal": student.career_goal,
        "skills": [
            {"name": name, "proficiency": prof, "years": float(yrs)}
            for name, prof, yrs in skills
        ],
    }


def analyze_resume(
    student: StudentProfile,
    resume_text: str,
    target_role: str = "",
) -> tuple[dict[str, Any], str, float]:
    """Analyze resume content and return (payload, provider, score)."""
    goal = target_role or student.career_goal or "Full Stack Developer"
    ctx = _student_context(student)

    prompt = (
        "You are an expert technical recruiter and ATS evaluator. Analyze this student's resume "
        f"for the target role '{goal}'. Return strict JSON with keys: "
        "ats_score (0-100 number), summary (string), strengths (list of strings), "
        "weaknesses (list of strings), missing_keywords (list of strings), "
        "section_checks (object with contact, education, projects, experience, skills booleans), "
        "action_items (list of strings).\n\n"
        f"Student Profile: {json.dumps(ctx)}\n"
        f"Resume Text:\n{resume_text[:8000]}"
    )

    ai_json = _call_gemini_json(prompt)
    if isinstance(ai_json, dict) and "ats_score" in ai_json:
        score = float(min(100, max(0, ai_json.get("ats_score", 70))))
        return ai_json, "gemini", score

    # Modular heuristic fallback
    lower = resume_text.lower()
    detected_keywords = [kw for kw in KNOWN_TECH_KEYWORDS if kw in lower]
    blueprint = ROLE_BLUEPRINTS.get(goal, ROLE_BLUEPRINTS["Full Stack Developer"])
    missing_keywords = [skill for skill in blueprint if skill.lower() not in lower]

    section_checks = {
        "contact": bool(re.search(r"(@|linkedin|github|\+?\d{10})", lower)),
        "education": any(w in lower for w in ("mca", "b.tech", "bachelor", "master", "cgpa", "university")),
        "projects": any(w in lower for w in ("project", "built", "developed", "architecture")),
        "experience": any(w in lower for w in ("intern", "experience", "worked", "engineer")),
        "skills": any(w in lower for w in ("skills", "technologies", "stack")) or len(detected_keywords) >= 3,
    }

    quantified_metrics = len(re.findall(r"\b\d+%|\b\d+x|\b\d+\+", resume_text))
    word_count = len(resume_text.split())

    score = 35
    score += sum(8 for ok in section_checks.values() if ok)
    score += min(20, len(detected_keywords) * 3)
    score += min(10, quantified_metrics * 3)
    if word_count >= 180:
        score += 5
    score = float(min(96, max(25, score)))

    strengths: list[str] = []
    if len(detected_keywords) >= 4:
        strengths.append(f"Strong technical keyword coverage ({', '.join(detected_keywords[:6])}).")
    if section_checks["projects"]:
        strengths.append("Includes project descriptions demonstrating practical implementation.")
    if quantified_metrics > 0:
        strengths.append("Uses quantified impact metrics (percentages/counts) that improve recruiter readability.")
    if float(student.cgpa) >= 7.5:
        strengths.append(f"Competitive academic record (CGPA {student.cgpa}).")
    if not strengths:
        strengths.append("Clear baseline profile ready for structured ATS optimization.")

    weaknesses: list[str] = []
    if not section_checks["experience"]:
        weaknesses.append("Limited internship or industry experience section detected.")
    if quantified_metrics == 0:
        weaknesses.append("Lacks quantified achievements (e.g., latency reduced by 30%, 500+ active users).")
    if word_count < 140:
        weaknesses.append("Resume content is concise; expand project architecture and outcomes.")
    if missing_keywords:
        weaknesses.append(f"Missing target role keywords: {', '.join(missing_keywords[:4])}.")

    action_items = [
        f"Incorporate missing {goal} keywords naturally into project bullet points: {', '.join(missing_keywords[:4]) or 'system scalability'}.",
        "Start every project bullet with a strong action verb and include measurable outcomes.",
        "Add direct GitHub repository and live deployment links for your top 2 MCA projects.",
    ]

    payload = {
        "ats_score": round(score),
        "target_role": goal,
        "summary": f"Heuristic ATS evaluation scored {round(score)}/100 for {goal} based on section completeness, keyword density, and project impact.",
        "detected_keywords": detected_keywords,
        "missing_keywords": missing_keywords,
        "section_checks": section_checks,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "action_items": action_items,
    }
    return payload, "heuristic_fallback", score


def recommend_jobs(student: StudentProfile, jobs: list[Job]) -> tuple[list[dict[str, Any]], str]:
    """Rank open jobs for a student using eligibility + skill overlap + optional Gemini rationale."""
    recommendations: list[dict[str, Any]] = []
    student_skill_names = {
        s.skill.name.lower() for s in student.student_skills.select_related("skill").all()
    }
    goal_words = set((student.career_goal or "").lower().split())

    for job in jobs:
        eligibility = check_job_eligibility(student, job)
        title_words = set(job.title.lower().split())
        goal_bonus = 8.0 if goal_words & title_words else 0.0
        desc_lower = f"{job.title} {job.description}".lower()
        keyword_hits = sum(1 for sk in student_skill_names if sk in desc_lower)
        combined = min(99.0, round(eligibility["match_score"] * 0.8 + keyword_hits * 4.0 + goal_bonus, 1))
        if not eligibility["is_eligible"]:
            combined = min(combined, 58.0)

        recommendations.append(
            {
                "job_id": job.id,
                "title": job.title,
                "company_name": job.company.name,
                "location": job.location,
                "ctc_lpa": float(job.ctc_lpa),
                "match_score": combined,
                "is_eligible": eligibility["is_eligible"],
                "eligibility_reasons": eligibility["reasons"],
                "matched_skills": eligibility["matched_skills"],
                "missing_skills": eligibility["missing_skills"],
                "rationale": (
                    f"Strong fit ({combined}%): matches {', '.join(eligibility['matched_skills'][:4]) or 'core profile'}"
                    if eligibility["is_eligible"]
                    else f"Currently ineligible: {'; '.join(eligibility['reasons'])}"
                ),
            }
        )

    recommendations.sort(key=lambda item: (item["is_eligible"], item["match_score"]), reverse=True)

    # Optionally enrich top 3 recommendations with Gemini insight
    if recommendations and getattr(settings, "GEMINI_API_KEY", "").strip():
        ctx = _student_context(student)
        top_slice = recommendations[:5]
        ai_json = _call_gemini_json(
            "Refine rationales for these top job recommendations. Return JSON with key 'rationales' "
            "mapping string job_id to a crisp 1-sentence recommendation.\n"
            f"Student: {json.dumps(ctx)}\nJobs: {json.dumps(top_slice)}"
        )
        if isinstance(ai_json, dict) and isinstance(ai_json.get("rationales"), dict):
            for rec in recommendations:
                custom = ai_json["rationales"].get(str(rec["job_id"]))
                if custom:
                    rec["rationale"] = custom
            return recommendations, "gemini"

    return recommendations, "heuristic_fallback"


def analyze_skill_gap(student: StudentProfile, target_role: str = "") -> tuple[dict[str, Any], str]:
    """Compare student's current skills against target role blueprint and generate a roadmap."""
    goal = target_role or student.career_goal or "Full Stack Developer"
    ctx = _student_context(student)

    prompt = (
        f"Perform a skill gap analysis for student targeting '{goal}'. Return JSON with keys: "
        "target_role, readiness_score (0-100), current_skills (list), required_skills (list), "
        "missing_skills (list), roadmap (list of objects with week, focus, deliverable).\n"
        f"Student: {json.dumps(ctx)}"
    )
    ai_json = _call_gemini_json(prompt)
    if isinstance(ai_json, dict) and "readiness_score" in ai_json:
        return ai_json, "gemini"

    required = ROLE_BLUEPRINTS.get(goal, ROLE_BLUEPRINTS["Full Stack Developer"])
    current_names = [s["name"] for s in ctx["skills"]]
    current_lower = {name.lower() for name in current_names}

    matched = [req for req in required if req.lower() in current_lower]
    missing = [req for req in required if req.lower() not in current_lower]
    readiness = round((len(matched) / max(1, len(required))) * 100)

    roadmap = []
    for idx, skill in enumerate(missing[:4], start=1):
        roadmap.append(
            {
                "week": f"Week {idx * 2 - 1}-{idx * 2}",
                "focus": f"Master {skill} fundamentals & production patterns",
                "deliverable": f"Build and push a mini-module integrating {skill} into your portfolio project.",
            }
        )
    if not roadmap:
        roadmap.append(
            {
                "week": "Week 1-2",
                "focus": f"System Design & Mock Interviews for {goal}",
                "deliverable": "Complete 3 timed coding rounds and 2 architecture walkthroughs.",
            }
        )

    payload = {
        "target_role": goal,
        "readiness_score": readiness,
        "current_skills": current_names,
        "required_skills": required,
        "matched_skills": matched,
        "missing_skills": missing,
        "roadmap": roadmap,
    }
    return payload, "heuristic_fallback"


def generate_interview_prep(
    student: StudentProfile,
    job: Job | None = None,
    round_type: str = "TECHNICAL_1",
    topic: str = "",
) -> tuple[dict[str, Any], str]:
    """Generate role/round-specific interview questions, model hints, and prep checklist."""
    role_title = job.title if job else (topic or student.career_goal or "Software Engineer")
    company_name = job.company.name if job else "Target Tech Company"
    ctx = _student_context(student)

    prompt = (
        f"Generate interview preparation for {role_title} at {company_name} ({round_type}). "
        "Return JSON with keys: role, company, round_type, questions (list of objects with "
        "question, difficulty, category, key_points list, sample_answer), checklist (list of strings).\n"
        f"Student context: {json.dumps(ctx)}"
    )
    ai_json = _call_gemini_json(prompt)
    if isinstance(ai_json, dict) and isinstance(ai_json.get("questions"), list):
        return ai_json, "gemini"

    skills_str = ", ".join(s["name"] for s in ctx["skills"][:4]) or "Python, SQL, React"
    questions = [
        {
            "question": f"Walk through the architecture of your flagship MCA project using {skills_str}. How did you handle database modeling and API performance?",
            "difficulty": "Medium",
            "category": "Architecture & Projects",
            "key_points": [
                "Explain schema normalization and foreign-key indexing",
                "Discuss authentication (JWT/RBAC) and error handling",
                "Mention measurable performance or reliability metrics",
            ],
            "sample_answer": "Structure your answer with Problem -> Stack Choice -> Data Model -> API Bottleneck Solved -> Deployment.",
        },
        {
            "question": f"Design a scalable database schema and REST endpoint workflow for a high-traffic {role_title} feature.",
            "difficulty": "Hard",
            "category": "System & Database Design",
            "key_points": [
                "Identify core entities, constraints, and pagination",
                "Discuss N+1 query prevention (select_related / prefetch_related)",
                "Cover caching and idempotency",
            ],
            "sample_answer": "Start with entity relationships, define read/write ratios, then optimize indexes and pagination.",
        },
        {
            "question": "Given an unsorted array of application scores, find the top K highest-scoring candidates in better than O(N log N) time.",
            "difficulty": "Medium",
            "category": "Data Structures & Algorithms",
            "key_points": [
                "Min-heap of size K yields O(N log K) time and O(K) space",
                "Quickselect offers O(N) average time",
                "Clarify edge cases (K > N, ties, negative scores)",
            ],
            "sample_answer": "Maintain a size-K min-heap while streaming elements; pop whenever heap size exceeds K.",
        },
        {
            "question": "Tell me about a time a critical bug or integration blocker occurred right before a deadline. How did you debug and resolve it?",
            "difficulty": "Easy",
            "category": "Behavioral (STAR)",
            "key_points": [
                "Situation & Task concisely framed",
                "Root-cause isolation steps you personally took",
                "Preventive measure added afterward (tests/monitoring)",
            ],
            "sample_answer": "Use the STAR framework and quantify how quickly service was restored.",
        },
    ]

    payload = {
        "role": role_title,
        "company": company_name,
        "round_type": round_type,
        "questions": questions,
        "checklist": [
            f"Revise core fundamentals around {skills_str}.",
            "Prepare 2 concise STAR stories from academic or internship work.",
            "Review company products, tech stack, and job description requirements.",
            "Practice writing clean SQL joins and time-complexity analysis aloud.",
        ],
    }
    return payload, "heuristic_fallback"


def career_assistant_chat(
    student: StudentProfile,
    message: str,
) -> tuple[str, str]:
    """Answer student career, resume, and placement questions."""
    ctx = _student_context(student)
    prompt = (
        "You are AI CareerBridge Assistant, an encouraging, practical college placement mentor. "
        "Keep answers concise, structured with bullet points, and grounded in the student's profile.\n"
        f"Student profile: {json.dumps(ctx)}\n"
        f"Student question: {message}"
    )
    ai_reply = _call_gemini_text(prompt)
    if ai_reply:
        return ai_reply, "gemini"

    skills_list = ", ".join(s["name"] for s in ctx["skills"]) or "no skills added yet"
    lower = message.lower()
    if any(w in lower for w in ("resume", "cv", "ats")):
        reply = (
            f"For your target role (**{ctx['career_goal']}**), focus on 3 high-impact resume upgrades:\n"
            f"1. **Highlight stack depth**: Lead your project bullets with your verified skills ({skills_list}).\n"
            "2. **Quantify outcomes**: Add latency, accuracy, or user-volume numbers to every project.\n"
            "3. **Run the AI Resume Analyzer**: Upload your PDF resume in the Resume Manager to get an exact ATS score and missing keyword list."
        )
    elif any(w in lower for w in ("interview", "prepare", "dsa", "round")):
        reply = (
            f"Here is a focused interview plan for **{ctx['career_goal']}** (CGPA {ctx['cgpa']}):\n"
            "1. **DSA & Problem Solving**: Practice arrays, hash maps, trees, and sliding-window patterns daily.\n"
            f"2. **Core Stack Deep-Dive**: Be ready to explain trade-offs in {skills_list}.\n"
            "3. **Mock Prep**: Use the **AI Interview Prep** tab to generate company-specific technical and STAR questions."
        )
    elif any(w in lower for w in ("skill", "learn", "gap", "roadmap")):
        gap, _ = analyze_skill_gap(student, ctx["career_goal"])
        missing = ", ".join(gap["missing_skills"][:5]) or "System Design & Cloud Deployment"
        reply = (
            f"Based on your current readiness (**{gap['readiness_score']}%** for {ctx['career_goal']}), "
            f"prioritize closing these skill gaps next: **{missing}**.\n"
            "Open the **Skill Gap Analysis** module for a week-by-week project roadmap."
        )
    else:
        reply = (
            f"Hi {ctx['name']}! You currently have a **{ctx['cgpa']} CGPA** in **{ctx['department']}** "
            f"with skills in **{skills_list}** targeting **{ctx['career_goal']}**.\n\n"
            "I can help you with:\n"
            "- **ATS Resume Review** & keyword optimization\n"
            "- **Job Eligibility & Match Scores** for active campus drives\n"
            "- **Skill Gap Roadmaps** and **Mock Interview Questions**\n"
            "Ask me about any company, resume section, or technical topic!"
        )

    return reply, "heuristic_fallback"
