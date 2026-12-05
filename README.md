# AI CareerBridge — AI-Powered Placement & Career Management System

**MCA Final Year Project** built with **React 19 + TypeScript + Astryx Design System + Tailwind CSS + Recharts + TanStack Query + Axios** on the frontend and **Python + Django + Django REST Framework + PostgreSQL + Google Gemini AI + PyMuPDF + ReportLab** on the backend.

---

## Architecture & Modules

### 15 Core Modules Implemented
1. **Student Portal** — Dashboard, academic profile, CGPA/backlogs, placement status.
2. **Admin Dashboard** — KPIs, department placement breakdown, user/cohort directory, recruiter approval.
3. **Recruiter Portal** — Post openings for assigned company, filter applicants, update statuses, schedule interviews.
4. **Company Management** — Partner directory with tiers (`TIER_1`, `TIER_2`, `TIER_3`) and verification.
5. **Job Management** — Role postings, skill weights, CGPA/backlog/department cutoffs.
6. **Placement Drive Management** — Campus drive scheduling (`ON_CAMPUS`, `VIRTUAL`, `HYBRID`) and student alerts.
7. **Online Applications** — Automated eligibility checks, skill match scores, withdrawal, round tracking.
8. **Resume Management** — PDF upload validated (`.pdf`, `<= 5 MB`, `%PDF-` magic header, PyMuPDF page check) and parsed via **PyMuPDF**, primary resume switching.
9. **AI Resume Analyzer** — ATS score (0–100), section completeness, strengths, weaknesses, missing keywords.
10. **AI Job Recommendation** — Personalized ranking across open jobs with eligibility & skill-fit explanations.
11. **AI Interview Preparation** — Role/round-specific Technical, DSA, System Design, and STAR questions.
12. **Skill Gap Analysis** — Target career blueprint comparison + week-by-week learning roadmap.
13. **Placement Analytics** — Interactive Recharts visualizations (department bar chart, pipeline pie chart, top hiring companies).
14. **Notifications System** — Read-only in-app inbox with read/unread tracking and optional SMTP email dispatch.
15. **Reports & PDF Generation** — **ReportLab** Placement Summary PDF, Student Readiness PDF (escaped & role-scoped), and CSV exports.

### Security & Access Controls
- **Role-Based Access Control (RBAC)**: Strict enforcement across `SUPER_ADMIN`, `PLACEMENT_OFFICER`, `RECRUITER`, and `STUDENT`. Administrative fields (`role`, `is_active`, `is_verified`) are read-only for normal users.
- **Recruiter Approval Gate**: Self-registered recruiters start inactive (`is_active=False`, `is_approved=False`) and cannot log in or access recruiter APIs until approved by a Placement Officer or Super Admin.
- **Academic Record Protection**: Student registration stores self-reported `requested_roll_number`, `requested_department`, and `requested_graduation_year` separately while keeping verified institutional fields pending (`is_academic_verified=False`, `department=""`, `graduation_year=0`, `cgpa=0.00`, `roll_number="PENDING-..."`). Eligibility checks reject unverified student accounts until a Placement Officer or Super Admin verifies official academic metrics (recording `academic_verified_by` and `academic_verified_at`); legacy student rows remain pending across migrations (`0003`/`0004`), while `seed_demo` explicitly marks demo students as verified. Students cannot edit or self-approve academic fields through any API endpoint.
- **Company & Student Isolation (IDOR Protection)**: Recruiters can only manage their own company's jobs, applications, interviews, results, and applicants' resumes/readiness PDFs. Students can only edit their own non-institutional profile fields, resumes, and withdraw eligible applications.
- **Google OAuth Hardening**: Verifies `iss`, `email_verified === true`, and `sub`; refuses unverified emails and silent email-based account linking onto `SUPER_ADMIN` / `PLACEMENT_OFFICER` accounts.
- **Production & Upload Safety**: Requires strong `DJANGO_SECRET_KEY` when `DJANGO_DEBUG=False`, enables HTTPS/HSTS/secure cookies in production, throttles auth endpoints, and validates PDF uploads (`5 MB` max, `%PDF-` header, PyMuPDF structure check).

### Modular AI Architecture
`backend/ai_engine/services.py` uses **Google Gemini (`google-genai`)** when `GEMINI_API_KEY` is configured and reachable, and automatically falls back to a deterministic heuristic/keyword NLP engine whenever `GEMINI_API_KEY` is empty or the Gemini API is unavailable.

---

## Database Schema (15 PostgreSQL Tables)
- `users`, `student_profiles`, `recruiter_profiles`, `companies`, `skills`, `student_skills`
- `resumes`, `jobs`, `job_requirements`, `applications`, `placement_drives`, `interviews`, `interview_results`
- `notifications`, `ai_analysis`

---

## Quick Start (Local Development — Windows PowerShell)

### 1. Backend (Django + PostgreSQL / Local SQLite Fallback)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
# Edit .env:
#   - For PostgreSQL: keep DB_ENGINE=postgresql and configure POSTGRES_* (or DATABASE_URL)
#   - For local dev without PostgreSQL: set DB_ENGINE=sqlite
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### 2. Frontend (React + TypeScript + Astryx)
In a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Docker Compose (PostgreSQL 16 + Backend + Frontend)
```bash
docker compose up --build
```

---

## Seeded Demo Credentials
| Role | Email | Password |
| :--- | :--- | :--- |
| **Student** | `student@careerbridge.edu` | `Student@123` |
| **Placement Officer** | `officer@careerbridge.edu` | `Officer@123` |
| **Recruiter (Razorpay)** | `recruiter@careerbridge.edu` | `Recruiter@123` |
| **Super Admin** | `admin@careerbridge.edu` | `Admin@123` |

---

## Implementation & Verification Status

| Area | Status | Notes |
| :--- | :--- | :--- |
| **Auth, JWT, Refresh, Logout & RBAC** | Verified | Tested across all 4 roles (`16` automated backend tests passing on SQLite). |
| **Academic Record & IDOR Protections** | Verified | Migration and regression tests confirm legacy and newly registered students stay pending until verified, registration requests cannot bypass department/CGPA eligibility, students cannot alter/self-approve academic fields, and recruiters are isolated to their own company. |
| **PDF Upload, PyMuPDF & ReportLab Reports** | Verified | Validated `.pdf`/magic-byte/`5 MB`/page checks, text extraction, Placement PDF, Readiness PDF, and CSV export. |
| **AI Career Modules (Heuristic Fallback)** | Verified | Resume Analyzer, Job Matching, Skill Gap, Interview Prep, and Career Assistant tested without external API key. |
| **Frontend Build & Astryx Audit** | Verified | `npm run build` (`tsc -b && vite build`) and `npx astryx doctor --built dist` pass with `0` failures. |
| **PostgreSQL Runtime** | Configured (Not Live-Tested) | Primary PostgreSQL 16 config in `settings.py` & `docker-compose.yml`; local tests ran on SQLite (`DB_ENGINE=sqlite`) because Postgres/Docker is not installed on this host. |
| **Google Gemini Live API & SMTP** | Configured (Not Live-Tested) | Modular hooks in `ai_engine/services.py` and `settings.py`; requires `GEMINI_API_KEY` and `EMAIL_HOST` credentials. |
| **Google OAuth** | Partial | Backend `POST /api/auth/google/` verified with mocked `verify_oauth2_token`; frontend `LoginPage.tsx` does not yet embed the Google Identity Services button (calls `googleLogin` helper once wired). |

---

## Verification & Testing Commands
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test

cd ..\frontend
npm run build
npx astryx doctor --built dist
```
