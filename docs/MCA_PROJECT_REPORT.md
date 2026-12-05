# AI CareerBridge — MCA Final Year Project Documentation

## 1. Executive Summary
**AI CareerBridge** is a full-stack, role-based campus placement and AI-powered career management platform designed for universities and MCA/engineering placement cells. It unifies student career preparation, recruiter hiring workflows, placement drive coordination, automated eligibility checking, and modular AI career intelligence.

## 2. System Architecture

```mermaid
flowchart LR
    UI["React 19 + TypeScript + Astryx UI + Recharts"] -->|JWT / REST Axios| API["Django REST Framework"]
    API -->|ORM / Psycopg3| DB[("PostgreSQL (15 Tables)")]
    API -->|PDF Text Extraction| PYM["PyMuPDF (fitz)"]
    API -->|PDF Reports| RL["ReportLab"]
    API -->|Primary AI| GEM["Google Gemini API"]
    API -->|Fallback AI| HEUR["Heuristic NLP Career Engine"]
    API -->|Email Alerts| SMTP["SMTP / Console Mailer"]
```

## 3. Entity Relationship Overview (15 Tables)

```mermaid
erDiagram
    users ||--o| student_profiles : has
    users ||--o| recruiter_profiles : has
    companies ||--o{ recruiter_profiles : employs
    companies ||--o{ placement_drives : hosts
    companies ||--o{ jobs : posts
    placement_drives ||--o{ jobs : includes
    student_profiles ||--o{ student_skills : possesses
    skills ||--o{ student_skills : cataloged
    jobs ||--o{ job_requirements : requires
    skills ||--o{ job_requirements : referenced
    student_profiles ||--o{ resumes : uploads
    student_profiles ||--o{ applications : submits
    jobs ||--o{ applications : receives
    applications ||--o{ interviews : schedules
    interviews ||--o| interview_results : produces
    users ||--o{ notifications : receives
    student_profiles ||--o{ ai_analysis : generates
```

## 4. User Roles & Permissions
- **Super Admin**: Full platform governance, user/role management, analytics, PDF/CSV reporting.
- **College Placement Officer**: Manage companies, placement drives, jobs, student directories, application shortlisting, interview scheduling, and official PDF/CSV reports.
- **Company Recruiter**: Manage company profile, post jobs, review eligible applicants, update application statuses, schedule interviews, and record interview results.
- **Student**: Maintain academic profile & skills, upload PDF resumes, check eligibility & match scores, apply online, track interviews, use AI Career Studio, and download Readiness PDFs.

## 5. REST API Endpoints Summary
| Domain | Endpoint | Purpose |
| :--- | :--- | :--- |
| Auth | `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/google/`, `GET /api/auth/me/` | Registration, JWT login, Google OAuth, current user |
| Profiles & Skills | `/api/auth/students/`, `/api/auth/student-skills/`, `/api/auth/skills/`, `/api/auth/recruiters/` | Academic profile & skill management |
| Companies & Drives | `/api/companies/`, `/api/drives/` | Partner directory & campus drive scheduling |
| Jobs & Applications | `/api/jobs/`, `/api/jobs/{id}/check_eligibility/`, `/api/applications/`, `/api/applications/{id}/update_status/` | Job CRUD, eligibility engine, status pipeline |
| Resumes & Interviews | `/api/resumes/`, `/api/interviews/`, `/api/interview-results/` | PyMuPDF resume parsing & round evaluations |
| AI Studio | `/api/ai/resume-analyze/`, `/api/ai/job-recommendations/`, `/api/ai/skill-gap/`, `/api/ai/interview-prep/`, `/api/ai/career-assistant/` | Modular Gemini + Heuristic AI endpoints |
| Reports & Alerts | `/api/reports/analytics/`, `/api/reports/placement-summary/pdf/`, `/api/reports/student-readiness/pdf/`, `/api/reports/applications/csv/`, `/api/notifications/` | Recharts analytics, ReportLab PDFs, CSV, notifications |

## 6. Deployment Guide
- **Frontend (Vercel)**: Set root directory to `frontend`, build command `npm run build`, output directory `dist`, and update `frontend/vercel.json` rewrite destination or `VITE_API_URL`.
- **Backend (Railway / AWS)**: Deploy `backend/` using `backend/Dockerfile` or `backend/Procfile`, configure `DATABASE_URL` (PostgreSQL), `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and optional `GEMINI_API_KEY` / `GOOGLE_OAUTH_CLIENT_ID` / SMTP variables.
