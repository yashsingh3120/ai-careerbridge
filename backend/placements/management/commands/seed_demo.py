"""Management command to seed realistic demo data for AI CareerBridge."""

from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import RecruiterProfile, Skill, StudentProfile, StudentSkill, User
from ai_engine.models import AIAnalysis
from ai_engine.services import analyze_resume, analyze_skill_gap
from placements.models import (
    Application,
    Company,
    Interview,
    InterviewResult,
    Job,
    JobRequirement,
    Notification,
    PlacementDrive,
    Resume,
)


class Command(BaseCommand):
    help = "Seeds demo users, companies, drives, jobs, applications, and AI insights."

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()

        # 1. Core Skills
        skill_defs = [
            ("Python", Skill.Category.PROGRAMMING),
            ("TypeScript", Skill.Category.PROGRAMMING),
            ("JavaScript", Skill.Category.PROGRAMMING),
            ("SQL", Skill.Category.DATABASE),
            ("PostgreSQL", Skill.Category.DATABASE),
            ("React", Skill.Category.FRAMEWORK),
            ("Django", Skill.Category.FRAMEWORK),
            ("Tailwind CSS", Skill.Category.FRAMEWORK),
            ("REST APIs", Skill.Category.OTHER),
            ("Docker", Skill.Category.CLOUD),
            ("AWS", Skill.Category.CLOUD),
            ("Git", Skill.Category.OTHER),
            ("Machine Learning", Skill.Category.AI_ML),
            ("PyTorch", Skill.Category.AI_ML),
            ("Data Structures", Skill.Category.PROGRAMMING),
            ("System Design", Skill.Category.OTHER),
        ]
        skills: dict[str, Skill] = {}
        for name, cat in skill_defs:
            skill_obj, _ = Skill.objects.get_or_create(name=name, defaults={"category": cat})
            skills[name] = skill_obj

        # 2. Users across all 4 roles
        admin_user, created = User.objects.get_or_create(
            username="superadmin",
            defaults={
                "email": "admin@careerbridge.edu",
                "first_name": "Arvind",
                "last_name": "Mehta",
                "role": User.Role.SUPER_ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("Admin@123")
            admin_user.save()

        officer_user, created = User.objects.get_or_create(
            username="placement_officer",
            defaults={
                "email": "officer@careerbridge.edu",
                "first_name": "Dr. Priya",
                "last_name": "Nair",
                "role": User.Role.PLACEMENT_OFFICER,
                "is_staff": True,
            },
        )
        if created:
            officer_user.set_password("Officer@123")
            officer_user.save()

        # 3. Companies & Recruiters
        company_defs = [
            ("Razorpay", "FinTech", "Bengaluru, India", "TIER_1", "https://razorpay.com"),
            ("Atlassian India", "Enterprise SaaS", "Bengaluru, India", "TIER_1", "https://atlassian.com"),
            ("Zoho Corp", "Cloud Software", "Chennai, India", "TIER_2", "https://zoho.com"),
            ("Freshworks", "Customer SaaS", "Chennai, India", "TIER_2", "https://freshworks.com"),
            ("TCS Digital", "IT & Consulting", "Hyderabad, India", "TIER_3", "https://tcs.com"),
        ]
        companies: dict[str, Company] = {}
        for name, industry, loc, tier, site in company_defs:
            comp, _ = Company.objects.get_or_create(
                name=name,
                defaults={
                    "industry": industry,
                    "location": loc,
                    "tier": tier,
                    "website": site,
                    "description": f"{name} is a leading {industry} organization hiring MCA & engineering graduates.",
                    "created_by": officer_user,
                },
            )
            companies[name] = comp

        recruiter_user, created = User.objects.get_or_create(
            username="recruiter_razorpay",
            defaults={
                "email": "recruiter@careerbridge.edu",
                "first_name": "Neha",
                "last_name": "Kapoor",
                "role": User.Role.RECRUITER,
            },
        )
        if created:
            recruiter_user.set_password("Recruiter@123")
            recruiter_user.save()
        RecruiterProfile.objects.get_or_create(
            user=recruiter_user,
            defaults={
                "company": companies["Razorpay"],
                "designation": "Lead Campus Recruiter",
                "work_email": "recruiter@careerbridge.edu",
                "is_approved": True,
            },
        )

        recruiter_zoho, created = User.objects.get_or_create(
            username="recruiter_zoho",
            defaults={
                "email": "zoho.hr@careerbridge.edu",
                "first_name": "Karthik",
                "last_name": "Rajan",
                "role": User.Role.RECRUITER,
            },
        )
        if created:
            recruiter_zoho.set_password("Recruiter@123")
            recruiter_zoho.save()
        RecruiterProfile.objects.get_or_create(
            user=recruiter_zoho,
            defaults={
                "company": companies["Zoho Corp"],
                "designation": "University Relations Manager",
                "work_email": "zoho.hr@careerbridge.edu",
                "is_approved": True,
            },
        )

        # 4. Students
        student_specs = [
            (
                "student_aarav",
                "student@careerbridge.edu",
                "Aarav",
                "Sharma",
                "MCA2026-001",
                "MCA",
                Decimal("8.75"),
                0,
                "Full Stack Developer",
                StudentProfile.PlacementStatus.INTERVIEWING,
                ["Python", "Django", "React", "TypeScript", "PostgreSQL", "Git", "REST APIs"],
            ),
            (
                "student_ananya",
                "ananya@careerbridge.edu",
                "Ananya",
                "Verma",
                "MCA2026-002",
                "MCA",
                Decimal("9.10"),
                0,
                "AI/ML Engineer",
                StudentProfile.PlacementStatus.PLACED,
                ["Python", "Machine Learning", "PyTorch", "SQL", "Docker", "Data Structures"],
            ),
            (
                "student_rohan",
                "rohan@careerbridge.edu",
                "Rohan",
                "Patel",
                "MCA2026-003",
                "MCA",
                Decimal("7.40"),
                0,
                "Backend Engineer",
                StudentProfile.PlacementStatus.UNPLACED,
                ["Python", "Django", "PostgreSQL", "SQL", "Git"],
            ),
            (
                "student_sneha",
                "sneha@careerbridge.edu",
                "Sneha",
                "Iyer",
                "CSE2026-014",
                "CSE",
                Decimal("8.35"),
                0,
                "Full Stack Developer",
                StudentProfile.PlacementStatus.PLACED,
                ["TypeScript", "React", "Tailwind CSS", "PostgreSQL", "Docker", "AWS"],
            ),
            (
                "student_vikram",
                "vikram@careerbridge.edu",
                "Vikram",
                "Reddy",
                "IT2026-021",
                "IT",
                Decimal("6.80"),
                1,
                "Backend Engineer",
                StudentProfile.PlacementStatus.UNPLACED,
                ["Python", "SQL", "Git"],
            ),
        ]

        students: list[StudentProfile] = []
        for uname, email, fn, ln, roll, dept, cgpa, backlogs, goal, pstat, sk_list in student_specs:
            u, created = User.objects.get_or_create(
                username=uname,
                defaults={
                    "email": email,
                    "first_name": fn,
                    "last_name": ln,
                    "role": User.Role.STUDENT,
                },
            )
            if created:
                u.set_password("Student@123")
                u.save()
            sp, created_sp = StudentProfile.objects.get_or_create(
                user=u,
                defaults={
                    "roll_number": roll,
                    "department": dept,
                    "graduation_year": 2026,
                    "cgpa": cgpa,
                    "backlogs": backlogs,
                    "tenth_percentage": Decimal("88.50"),
                    "twelfth_percentage": Decimal("86.00"),
                    "is_academic_verified": True,
                    "academic_verification_status": StudentProfile.AcademicVerificationStatus.VERIFIED,
                    "academic_verified_by": officer_user,
                    "academic_verified_at": now,
                    "headline": f"Final Year {dept} Candidate | {goal}",
                    "career_goal": goal,
                    "bio": f"Passionate {dept} student specializing in {', '.join(sk_list[:4])}.",
                    "placement_status": pstat,
                },
            )
            if not created_sp and not sp.is_academic_verified:
                sp.is_academic_verified = True
                sp.academic_verification_status = StudentProfile.AcademicVerificationStatus.VERIFIED
                sp.academic_verified_by = officer_user
                sp.academic_verified_at = now
                sp.save(
                    update_fields=[
                        "is_academic_verified",
                        "academic_verification_status",
                        "academic_verified_by",
                        "academic_verified_at",
                    ]
                )
            for idx, sname in enumerate(sk_list):
                if sname in skills:
                    StudentSkill.objects.get_or_create(
                        student=sp,
                        skill=skills[sname],
                        defaults={
                            "proficiency": (
                                StudentSkill.Proficiency.ADVANCED
                                if idx < 3
                                else StudentSkill.Proficiency.INTERMEDIATE
                            ),
                            "years_experience": Decimal("1.5"),
                            "verified": idx < 2,
                        },
                    )
            students.append(sp)

        # Primary student resume for Aarav
        aarav = students[0]
        resume_text = (
            "Aarav Sharma | MCA Final Year (CGPA 8.75) | aarav@careerbridge.edu | +91 9876543210\n"
            "SKILLS: Python, Django, React, TypeScript, PostgreSQL, REST APIs, Git, Tailwind CSS\n"
            "EXPERIENCE: Software Engineering Intern at FinStack (3 months) - Optimized PostgreSQL queries reducing API latency by 35%.\n"
            "PROJECTS: AI CareerBridge - Full-stack campus placement portal using Django REST, PostgreSQL, React, and Gemini AI.\n"
            "EDUCATION: Master of Computer Applications (MCA), 2024-2026, CGPA 8.75/10."
        )
        aarav_resume, _ = Resume.objects.get_or_create(
            student=aarav,
            title="Aarav_Sharma_MCA_2026.pdf",
            defaults={
                "extracted_text": resume_text,
                "is_primary": True,
                "ats_score": 88,
            },
        )

        # 5. Placement Drives
        drive_razorpay, _ = PlacementDrive.objects.get_or_create(
            title="Razorpay Campus Hiring Drive 2026",
            company=companies["Razorpay"],
            defaults={
                "description": "Annual campus recruitment for Software Development & Backend Engineers.",
                "drive_date": (now + timedelta(days=10)).date(),
                "registration_deadline": now + timedelta(days=7),
                "venue": "MCA Seminar Hall + HackerRank Online",
                "mode": "HYBRID",
                "min_cgpa": Decimal("7.50"),
                "max_backlogs": 0,
                "eligible_departments": ["MCA", "CSE", "IT"],
                "status": PlacementDrive.Status.ONGOING,
                "coordinator": officer_user,
            },
        )
        drive_zoho, _ = PlacementDrive.objects.get_or_create(
            title="Zoho Software Engineering Drive",
            company=companies["Zoho Corp"],
            defaults={
                "description": "Full-stack & product engineering hiring drive for 2026 batch.",
                "drive_date": (now + timedelta(days=18)).date(),
                "registration_deadline": now + timedelta(days=14),
                "venue": "Main Placement Block",
                "mode": "ON_CAMPUS",
                "min_cgpa": Decimal("7.00"),
                "max_backlogs": 0,
                "eligible_departments": ["MCA", "CSE", "IT"],
                "status": PlacementDrive.Status.UPCOMING,
                "coordinator": officer_user,
            },
        )

        # 6. Jobs & Requirements
        job_specs = [
            (
                companies["Razorpay"],
                drive_razorpay,
                recruiter_user,
                "Full Stack Software Engineer",
                Job.JobType.FULL_TIME,
                "Bengaluru / Hybrid",
                Decimal("18.50"),
                Decimal("7.50"),
                0,
                ["MCA", "CSE", "IT"],
                ["Python", "Django", "React", "TypeScript", "PostgreSQL", "REST APIs"],
            ),
            (
                companies["Atlassian India"],
                None,
                officer_user,
                "Associate Backend Engineer",
                Job.JobType.FULL_TIME,
                "Bengaluru",
                Decimal("24.00"),
                Decimal("8.00"),
                0,
                ["MCA", "CSE"],
                ["Python", "PostgreSQL", "Docker", "System Design", "Data Structures"],
            ),
            (
                companies["Zoho Corp"],
                drive_zoho,
                recruiter_zoho,
                "Member Technical Staff (Product)",
                Job.JobType.FULL_TIME,
                "Chennai",
                Decimal("11.00"),
                Decimal("7.00"),
                0,
                ["MCA", "CSE", "IT"],
                ["Python", "SQL", "JavaScript", "Data Structures", "Git"],
            ),
            (
                companies["Freshworks"],
                None,
                officer_user,
                "AI & Applied ML Intern",
                Job.JobType.PPO,
                "Chennai / Remote",
                Decimal("12.00"),
                Decimal("7.50"),
                0,
                ["MCA", "CSE"],
                ["Python", "Machine Learning", "PyTorch", "SQL", "REST APIs"],
            ),
            (
                companies["TCS Digital"],
                None,
                officer_user,
                "Digital Systems Engineer",
                Job.JobType.FULL_TIME,
                "Hyderabad",
                Decimal("7.50"),
                Decimal("6.50"),
                1,
                ["MCA", "CSE", "IT"],
                ["Python", "SQL", "Git"],
            ),
        ]

        jobs: list[Job] = []
        for comp, drive, poster, title, jtype, loc, ctc, mcgpa, mback, depts, req_names in job_specs:
            job, _ = Job.objects.get_or_create(
                company=comp,
                title=title,
                defaults={
                    "drive": drive,
                    "posted_by": poster,
                    "job_type": jtype,
                    "location": loc,
                    "ctc_lpa": ctc,
                    "min_cgpa": mcgpa,
                    "max_backlogs": mback,
                    "eligible_departments": depts,
                    "openings": 8,
                    "description": f"Join {comp.name} as a {title} building high-reliability distributed products.",
                    "responsibilities": "Design clean REST APIs, collaborate on frontend/backend features, write automated tests.",
                    "application_deadline": now + timedelta(days=20),
                    "status": Job.Status.OPEN,
                },
            )
            for idx, rname in enumerate(req_names):
                if rname in skills:
                    JobRequirement.objects.get_or_create(
                        job=job,
                        skill=skills[rname],
                        defaults={"is_mandatory": idx < 3, "weight": 15 if idx < 3 else 10},
                    )
            jobs.append(job)

        # 7. Applications, Interviews, and Results
        app1, _ = Application.objects.get_or_create(
            student=aarav,
            job=jobs[0],
            defaults={
                "resume": aarav_resume,
                "status": Application.Status.INTERVIEW_SCHEDULED,
                "match_score": Decimal("94.00"),
                "cover_note": "Excited to contribute full-stack Django & React experience to Razorpay.",
            },
        )
        Application.objects.get_or_create(
            student=aarav,
            job=jobs[2],
            defaults={
                "resume": aarav_resume,
                "status": Application.Status.SHORTLISTED,
                "match_score": Decimal("86.50"),
            },
        )
        app_ananya, _ = Application.objects.get_or_create(
            student=students[1],
            job=jobs[3],
            defaults={
                "status": Application.Status.ACCEPTED,
                "match_score": Decimal("96.00"),
            },
        )
        Application.objects.get_or_create(
            student=students[3],
            job=jobs[1],
            defaults={
                "status": Application.Status.OFFERED,
                "match_score": Decimal("91.00"),
            },
        )

        interview1 = Interview.objects.filter(
            application=app1, round_type=Interview.RoundType.TECHNICAL_1
        ).first() or Interview.objects.create(
            application=app1,
            round_type=Interview.RoundType.TECHNICAL_1,
            scheduled_at=now + timedelta(days=2, hours=3),
            duration_minutes=45,
            meeting_link_or_venue="https://meet.google.com/careerbridge-tech1",
            interviewer_name="Siddharth Rao (Staff Engineer)",
            status=Interview.Status.SCHEDULED,
        )
        interview_done = Interview.objects.filter(
            application=app_ananya, round_type=Interview.RoundType.TECHNICAL_1
        ).first() or Interview.objects.create(
            application=app_ananya,
            round_type=Interview.RoundType.TECHNICAL_1,
            scheduled_at=now - timedelta(days=5),
            duration_minutes=60,
            meeting_link_or_venue="Room 204, Placement Cell",
            interviewer_name="Deepika Krishnan",
            status=Interview.Status.COMPLETED,
        )
        InterviewResult.objects.get_or_create(
            interview=interview_done,
            defaults={
                "outcome": InterviewResult.Outcome.PASS,
                "technical_score": Decimal("9.2"),
                "communication_score": Decimal("8.8"),
                "problem_solving_score": Decimal("9.0"),
                "feedback": "Strong ML fundamentals and clean Python coding.",
                "evaluated_by": officer_user,
            },
        )

        # 8. Notifications
        Notification.objects.get_or_create(
            user=aarav.user,
            title="Interview Scheduled: Razorpay",
            defaults={
                "message": "Your Technical Round 1 for Full Stack Software Engineer is scheduled in 2 days.",
                "category": Notification.Category.INTERVIEW,
                "action_url": "/applications",
            },
        )
        Notification.objects.get_or_create(
            user=aarav.user,
            title="AI Resume Score Ready (88/100)",
            defaults={
                "message": "Your primary resume scored 88/100 for Full Stack Developer. Review missing keywords in AI Studio.",
                "category": Notification.Category.AI_INSIGHT,
                "action_url": "/ai-studio",
            },
        )

        # 9. Initial AI Analysis records
        if not AIAnalysis.objects.filter(student=aarav).exists():
            payload, provider, score = analyze_resume(aarav, resume_text, "Full Stack Developer")
            AIAnalysis.objects.create(
                student=aarav,
                resume=aarav_resume,
                analysis_type=AIAnalysis.AnalysisType.RESUME,
                provider=provider,
                score=score,
                input_summary="Initial demo resume evaluation",
                result_payload=payload,
            )
            gap_payload, gap_provider = analyze_skill_gap(aarav, "Full Stack Developer")
            AIAnalysis.objects.create(
                student=aarav,
                analysis_type=AIAnalysis.AnalysisType.SKILL_GAP,
                provider=gap_provider,
                score=gap_payload["readiness_score"],
                input_summary="Target role: Full Stack Developer",
                result_payload=gap_payload,
            )

        self.stdout.write(self.style.SUCCESS("AI CareerBridge demo data seeded successfully."))
