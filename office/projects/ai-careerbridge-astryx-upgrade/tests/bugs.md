# Bug Log — AI CareerBridge Astryx v0.7.18 Upgrade

- **Project:** `ai-careerbridge-astryx-upgrade`
- **PRD Reference:** `office/projects/ai-careerbridge-astryx-upgrade/prd.md`
- **Tester:** Independent QA Tester
- **Last Updated:** 2026-12-06 (Retest `T6-RETEST`)

---

## Summary by Severity

| Severity | Open | Fixed & Verified | Total |
|---|---|---|---|
| Critical | 0 | 0 | 0 |
| High | 0 | 0 | 0 |
| Medium | 0 | 1 | 1 |
| Low | 0 | 2 | 2 |
| **Total** | **0** | **3** | **3** |

---

## BUG-1 — Recruiter clicking "Student Readiness PDF" on `ReportsNotificationsPage` always fails with HTTP 400 (`student_id` missing) and generic toast fallback

- **Severity:** Medium
- **Status:** Fixed & Verified (`T6-RETEST`)
- **PRD Criteria:** F5.1, F3.3 (and PRD Section 2 Recruiter role capability)
- **Location:**
  - `frontend/src/pages/ReportsNotificationsPage.tsx` lines 34, 140–155
  - `frontend/src/api/client.ts` lines 58–74, 76–107
  - `backend/reports/views.py` lines 244–255

### Steps to Reproduce
1. Sign in as a Company Recruiter (`recruiter@careerbridge.edu` / `Recruiter@123`).
2. Navigate to `/reports` (`ReportsNotificationsPage`).
3. Observe the header action buttons (`Placement Summary PDF` and `Student Readiness PDF`).
4. Click `Student Readiness PDF`, which invoked `downloadAuthenticatedBlob('/reports/student-readiness/pdf/', 'student_readiness_report.pdf')`.

### Expected Result
- A `RECRUITER` is not presented a parameterless `Student Readiness PDF` button on `ReportsNotificationsPage` that always triggers HTTP 400 (while `Placement Summary PDF` remains available and scoped `/reports/student-readiness/pdf/?student_id=...` remains supported).
- If a blob download endpoint returns a JSON error payload (`{"detail": "..."}`), `downloadAuthenticatedBlob` unwraps the `Blob` error body so `extractApiError` surfaces the specific backend error detail rather than a generic fallback.

### Actual Result & Retest Verification
- **Initial Run:** `ReportsNotificationsPage.tsx` rendered `Student Readiness PDF` for all roles without `student_id`, returning `400 Bad Request` (`"student_id query parameter is required."`) and generic toast fallback.
- **Retest (`T6-RETEST`):** Inspected `frontend/src/pages/ReportsNotificationsPage.tsx:34,140-155` (`const isRecruiter = user?.role === 'RECRUITER'` and `{!isRecruiter && (<Button label="Student Readiness PDF" ... />)}`) and `frontend/src/api/client.ts:76-107` (`downloadAuthenticatedBlob` unwraps `response.data instanceof Blob` JSON/non-HTML text before rethrowing). Verified `npm run build` (`0`), `astryx doctor --built src` (`0` warnings), and `RETEST-03` in `raw-api-matrix.txt` (`STUDENT`, `PLACEMENT_OFFICER`, `SUPER_ADMIN` readiness PDF = `200 %PDF`; `RECRUITER` Placement Summary PDF = `200 %PDF` and scoped `?student_id=...` = `200 %PDF`).

---

## BUG-2 — Unverified student warning banners on `DashboardPage` and `JobsPage` omit submitted request details

- **Severity:** Low
- **Status:** Fixed & Verified (`T6-RETEST`)
- **PRD Criteria:** F5.2
- **Location:**
  - `frontend/src/pages/DashboardPage.tsx` lines 228–234
  - `frontend/src/pages/JobsPage.tsx` lines 187–193

### Steps to Reproduce
1. Register a new student account (`role: "STUDENT"`) on `/login` with `requested_roll_number: "MCA2026-888"`, `requested_department: "MCA"`, `requested_graduation_year: 2026`.
2. View the warning `Banner` on `/` (`DashboardPage`) and `/jobs` (`JobsPage`), and compare with `/resume-skills` (`ResumeSkillsPage`).

### Expected Result
All three warning banners (`DashboardPage`, `JobsPage`, and `ResumeSkillsPage`) include the student's submitted request details alongside the verification lock explanation.

### Actual Result & Retest Verification
- **Initial Run:** `DashboardPage.tsx` and `JobsPage.tsx` omitted `requested_roll_number`, `requested_department`, and `requested_graduation_year`.
- **Retest (`T6-RETEST`):** Inspected `frontend/src/pages/DashboardPage.tsx:228-234` and `frontend/src/pages/JobsPage.tsx:187-193` — both banners now display `Submitted request — Roll: ..., Dept: ..., Grad Year: ...` matching `ResumeSkillsPage.tsx:256-262`. `RETEST-04` in `raw-api-matrix.txt` confirms `/auth/register/` and `/auth/me/` populate all three `requested_*` fields cleanly. (Live browser DOM text inspection remains blocked until unsandboxed browser check.)

---

## BUG-3 — Unlinked recruiter adding a company on `CompaniesPage` does not refresh `AuthContext` `recruiterProfile` until reload

- **Severity:** Low
- **Status:** Fixed & Verified (`T6-RETEST`)
- **PRD Criteria:** F5.1, PRD Section 2 (`RECRUITER`)
- **Location:**
  - `frontend/src/pages/CompaniesPage.tsx` lines 27, 77–84
  - `frontend/src/pages/JobsPage.tsx` lines 385–391

### Steps to Reproduce
1. Sign in as an approved `RECRUITER` whose `recruiterProfile.company` is `null`.
2. Navigate to `/companies` (`CompaniesPage`), click `Add Company`, fill in company details, and click `Save Company`.
3. Immediately navigate via sidebar to `/jobs` (`JobsPage`) without reloading the browser and click `Post New Job`.

### Expected Result
`CompaniesPage` calls `refreshMe()` after `createMutation` succeeds so `AuthContext.recruiterProfile` updates immediately, hiding `Add Company` on `CompaniesPage` and showing the newly linked company name in `JobsPage`'s `isReadOnly` Company field.

### Actual Result & Retest Verification
- **Initial Run:** `CompaniesPage.tsx` only invalidated `['companies']`, leaving `recruiterProfile.company` stale until page reload.
- **Retest (`T6-RETEST`):** Inspected `frontend/src/pages/CompaniesPage.tsx:27,77-84` (`const { user, recruiterProfile, refreshMe } = useAuth();` and `await refreshMe();` inside `createMutation.onSuccess`). Verified `npm run build` (`0`) and `RETEST-05` in `raw-api-matrix.txt` (`POST /api/companies/` -> `201` followed by `GET /api/auth/me/` returning updated `recruiter_profile.company` and `company_name`).
