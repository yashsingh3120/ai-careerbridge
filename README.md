# AI CareerBridge — AI-Powered Placement & Career Management System

**MCA Final Year Project** built with **React 19 + TypeScript + Astryx Design System + Tailwind CSS + Recharts** on the frontend and **Python + Django + Django REST Framework + PostgreSQL + Google Gemini AI + PyMuPDF + ReportLab** on the backend.

---

## Architecture & Modules

### 15 Core Modules Implemented
1. **Student Portal** — Dashboard, academic profile, CGPA/backlogs, placement status.
2. **Admin Dashboard** — KPIs, department placement breakdown, user/cohort directory.
3. **Recruiter Portal** — Post openings, filter applicants, update statuses, schedule interviews.
4. **Company Management** — Partner directory with tiers (`TIER_1`, `TIER_2`, `TIER_3`) and verification.
5. **Job Management** — Role postings, skill weights, CGPA/backlog/department cutoffs.
6. **Placement Drive Management** — Campus drive scheduling (`ON_CAMPUS`, `VIRTUAL`, `HYBRID`) and student alerts.
7. **Online Applications** — Automated eligibility checks, skill match scores, round tracking.
8. **Resume Management** — PDF upload parsed via **PyMuPDF (`fitz`)**, primary resume switching.
9. **AI Resume Analyzer** — ATS score (0–100), section completeness, strengths, weaknesses, missing keywords.
10. **AI Job Recommendation** — Personalized ranking across open jobs with eligibility & skill-fit explanations.
11. **AI Interview Preparation** — Role/round-specific Technical, DSA, System Design, and STAR questions.
12. **Skill Gap Analysis** — Target career blueprint comparison + week-by-week learning roadmap.
13. **Placement Analytics** — Interactive Recharts visualizations (department bar chart, pipeline pie chart, top hiring companies).
14. **Notifications System** — In-app notifications with read/unread tracking and optional SMTP email dispatch.
15. **Reports & PDF Generation** — **ReportLab** Placement Summary PDF, Student Readiness PDF, and CSV exports.

### Modular AI Architecture
`backend/ai_engine/services.py` uses **Google Gemini (`google-genai`)** when `GEMINI_API_KEY` is configured and reachable, and automatically falls back to a deterministic heuristic/keyword NLP engine whenever `GEMINI_API_KEY` is empty or the Gemini API is unavailable—ensuring every AI module remains 100% functional offline and in demos.

---

## Database Schema (15 PostgreSQL Tables)
- `users`, `student_profiles`, `recruiter_profiles`, `companies`, `skills`, `student_skills`
- `resumes`, `jobs`, `job_requirements`, `applications`, `placement_drives`, `interviews`, `interview_results`
- `notifications`, `ai_analysis`

---

## Quick Start (Local Development)

### 1. Backend (Django + PostgreSQL)
```powershell
cd backend
copy .env.example .env
# Ensure PostgreSQL is running (or set DB_ENGINE=sqlite in .env for local dev without Postgres)
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

### 2. Frontend (React + TypeScript + Astryx)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Docker Compose (PostgreSQL + Backend + Frontend)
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

## Testing
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py test

cd ..\frontend
npm run build
npx astryx doctor --built dist
```
