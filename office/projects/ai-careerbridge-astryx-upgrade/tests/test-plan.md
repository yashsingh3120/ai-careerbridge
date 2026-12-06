# Test Plan — AI CareerBridge Astryx v0.7.18 UI/UX Audit & Compliance Upgrade

- **Project:** `ai-careerbridge-astryx-upgrade`
- **PRD Reference:** `office/projects/ai-careerbridge-astryx-upgrade/prd.md` (v1.0, 2026-12-06)
- **Author:** Independent QA Tester
- **Date:** 2026-12-06
- **Status:** Ready for Execution

---

## 1. Scope & Verification Strategy

### In-Scope
1. **Astryx v0.7.18 Source & Built-Bundle Compliance (`frontend/`):**
   - `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/lib/*`, `frontend/src/components/AppLayout.tsx`, and all 10 page modules in `frontend/src/pages/`.
   - TypeScript compilation & Vite production build (`npm run build`).
   - `astryx doctor --built src` and `astryx doctor --built dist` validation.
   - Static audit for raw HTML layout/form tags (`<div`, `<span`, `<input`), hardcoded hex/rgba colors, inline `style={{...}}`, non-token Tailwind overrides, `Badge` misuse, `Card` invalid variants, `Selector` `hasClear` compliance, `Icon` prop compliance, and `Table<T>` `type` alias compliance.
2. **UI/UX States, Accessibility & Responsive Design:**
   - Loading, empty (including 0-match filters/searches), error (`Banner status="error"`, `extractApiError`, mutation toast errors), and modal dialog (`DialogHeader` + `isLoading` + blank/double-submit guards) verification across all 10 pages.
   - Desktop (`1280x800`+) and Mobile (`375x812`) responsive layout structure, horizontal scroll containment on tables, accessible labels (`label` / `isLabelHidden`), and Light/Dark theme token support including Recharts axes/tooltips/grids.
3. **Security, RBAC, Verification Gates & Backend Regression (`backend/`):**
   - `manage.py check`, `manage.py makemigrations --check --dry-run`, `manage.py test`.
   - End-to-end API / HTTP verification across all 4 roles (`STUDENT`, `RECRUITER`, `PLACEMENT_OFFICER`, `SUPER_ADMIN`): login, invalid token rejection, RBAC route/endpoint protection, unverified student job apply rejection, recruiter approval gate, company IDOR isolation, PDF upload validation (>5 MB and non-PDF rejection), and Should-have enhancements (`F7`–`F9`).

### Out-of-Scope
- Backend architecture rewrites, schema migrations, Google OAuth UI, live SMTP email delivery, live `GEMINI_API_KEY` external calls, or PostgreSQL/Docker runtime migration (per PRD Section 4).

---

## 2. Environments & Preconditions

| Environment | Tooling / Configuration | Purpose |
|---|---|---|
| Frontend Build & CLI | Node.js / Vite (`npm run build`), `@astryxdesign/cli` (`astryx doctor --built src`, `astryx doctor --built dist`) | Build verification & Astryx purity audit |
| Backend CLI & Test Runner | `backend\.venv\Scripts\python.exe` with `backend\.env` (`DB_ENGINE=sqlite`) | Django checks, migration drift check, DRF unit/integration suite |
| Live API / HTTP Smoke | Django `runserver 127.0.0.1:8000` + Vite `npm run dev` (`http://localhost:5173`) and/or DRF `APIClient` | Real HTTP proxy, auth, RBAC, upload validation, and role flows |
| Viewport & Theme Matrix | Light & Dark Astryx themes; Desktop (`1280x800`) & Mobile (`375x812`) | Visual/structural responsive & theme compliance inspection |

---

## 3. Pass / Fail Criteria

- **GO Gate:**
  - `100%` of **Must** features (`F1`–`F6`) pass all acceptance criteria with `0` Critical and `0` High bugs open.
  - `npm run build`, `astryx doctor --built src`, `astryx doctor --built dist`, `manage.py check`, `manage.py makemigrations --check --dry-run`, and `manage.py test` all exit `0` with `0` avoidable purity warnings.
  - All Should features (`F7`–`F9`) are verified and any Medium/Low gaps are documented accurately.
- **NO-GO Gate:**
  - Any Critical or High defect open, any Must acceptance criterion failing, any build/doctor/backend check failing, or any RBAC/verification/upload-security regression.

---

## 4. Test Cases Mapped to PRD Acceptance Criteria

### Feature F1 — Resolve `astryx doctor --built src` Purity Warnings
| Test ID | PRD Criterion | Test Description & Steps | Expected Result |
|---|---|---|---|
| **TC-F1-01** | F1.1 | Inspect `ResumeSkillsPage.tsx` file upload control and validation logic; test oversized (>5 MB) and non-PDF selection behavior. | Raw `<input type="file">` replaced with `@astryxdesign/core` `FileInput` controlled via `value`/`onChange`, `accept=".pdf"`, 5 MB guard with inline feedback. |
| **TC-F1-02** | F1.2 | Inspect `main.tsx` stylesheet imports and check `globals.css` removal/replacement, theme provider setup, and `AppShell height="fill"` root sizing. | Uses Astryx entry imports (`@astryxdesign/core/reset.css`, `@astryxdesign/core/astryx.css`, theme imports); no `./globals.css` purity warning; viewport height & Light/Dark themes intact. |
| **TC-F1-03** | F1.3 | Run `astryx doctor --built src` inside `frontend/`. | Command exits `0` with `0` failures and `0` built-purity source warnings (`main.tsx` and `ResumeSkillsPage.tsx` findings gone). |

### Feature F2 — Astryx Component & Layout Compliance Audit (All 10 Pages + `AppLayout`)
| Test ID | PRD Criterion | Test Description & Steps | Expected Result |
|---|---|---|---|
| **TC-F2-01** | F2.1 | Run regex/static scan and manual inspection across `AppLayout.tsx` and all 10 `pages/*.tsx` for `<div`, `<span`, `<input`, `<button`, `<label`. | Zero raw `<div>`, `<span>`, or `<input>` layout/form hacks where Astryx primitives belong. |
| **TC-F2-02** | F2.2 | Inspect all `Badge` usages across `frontend/src/` and verify `Token` is used for status/tier/category/match labels. | `Badge` used strictly for numeric counts; non-numeric status/category/tier/match pills use `Token`. |
| **TC-F2-03** | F2.3 | Inspect all `Card` variants, `Selector` nullability/`hasClear`, `Icon` usage in `Button`/`IconButton`/`SideNavItem`, `Table<T>` row models (`type` vs `interface`), and `useToast()` usage. | `Card` uses only `"default"` or `"muted"`; nullable `Selector` passes `hasClear`; `Button`/`IconButton` use `<Icon icon={...} size="sm" />`; `SideNavItem` receives icon reference; `Table` models use `type`. |
| **TC-F2-04** | F2.4 | Scan `frontend/src/` for `style={{`, hardcoded hex colors (`#[0-9a-fA-F]`), `rgba(`, and arbitrary `className=` overrides (`p-[`, `bg-[#`, etc.). | No inline layout `style={{...}}` hacks or hardcoded hex/px overrides in React components; theme/CSS token variables used throughout. |

### Feature F3 — Consistent Loading, Empty, Error & Modal Interaction States
| Test ID | PRD Criterion | Test Description & Steps | Expected Result |
|---|---|---|---|
| **TC-F3-01** | F3.1 | Inspect loading states for all primary data queries in `DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage` (pipeline & interviews), `ResumeSkillsPage` (skills & resumes), `ReportsNotificationsPage` (analytics & inbox), and `AdminPortalPage` (students, recruiters, users). | Every primary view displays Astryx `Spinner` or structured loading feedback while initial queries are fetching. |
| **TC-F3-02** | F3.2 | Inspect zero-record and zero-filter-match states across lists, grids, tables, skills, resumes, notifications, and chart datasets. | Renders Astryx `EmptyState` (or explicit empty state in chart containers) with clear message and relevant action (e.g., reset filter / upload resume). |
| **TC-F3-03** | F3.3 | Inspect error handling for every query (`isError` + `Banner status="error"` + `extractApiError`) and secondary mutations (`removeSkill`, `setPrimaryMutation`, `markRead`, `markAllRead`, `downloadAuthenticatedBlob`). | Query errors render `Banner status="error"` with `extractApiError`; secondary mutations show toast/banner error feedback on failure. |
| **TC-F3-04** | F3.4 | Inspect all modal dialogs (`JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `AdminPortalPage`) for `DialogHeader` (title + close button), `isLoading` on submit, required field guards, and `LoginPage` demo button guards while `submitting`. | Every modal uses `DialogHeader` with title & close; submit actions show `isLoading` and block blank/duplicate submits; demo login buttons disabled during submission. |

### Feature F4 — Responsive Ergonomics, Accessibility & Light/Dark Mode Fidelity
| Test ID | PRD Criterion | Test Description & Steps | Expected Result |
|---|---|---|---|
| **TC-F4-01** | F4.1 | Audit responsive layout breakpoints, `Grid` `minWidth` and fixed `columns`, `TopNav` end controls, modal sizes, and `AppShell` mobile drawer at `1280x800` and `375x812`. | No fixed multi-column overflow at `375px`; `Grid` `minWidth` fits narrow screens; `TopNav` controls stay contained; mobile drawer opens and navigates permitted routes. |
| **TC-F4-02** | F4.2 | Audit multi-column `Table` containers in `DashboardPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `AdminPortalPage`. | Tables sit in horizontally scrollable/contained regions without pushing page width past viewport. |
| **TC-F4-03** | F4.3 | Audit every form input, `Selector`, and `IconButton` for `label` (or `isLabelHidden`), keyboard focusability, and `Dialog` focus trapping. | Every input/selector/`IconButton` has meaningful accessible label; dialogs use Astryx `Dialog`. |
| **TC-F4-04** | F4.4 | Audit theme toggle (`AppLayout`), `lib/chartTheme.ts`, and Recharts components in `DashboardPage` & `ReportsNotificationsPage` for Light/Dark contrast. | Theme toggles cleanly between Light & Dark; Recharts axes, grid lines, and tooltips bind to Astryx CSS tokens (`var(--color-...)`) with readable contrast. |

### Feature F5 — Preserve All Security, RBAC, Verification & Workflow Contracts
| Test ID | PRD Criterion | Test Description & Steps | Expected Result |
|---|---|---|---|
| **TC-F5-01** | F5.1 | Verify `App.tsx` `RoleRoute` and page controls + backend API permissions across `STUDENT`, `RECRUITER`, `PLACEMENT_OFFICER`, `SUPER_ADMIN`, plus unauthenticated/invalid token access. | Invalid token returns `401`; `STUDENT` blocked from `AdminPortalPage`, job creation, drive scheduling, officer exports; `RECRUITER` company is `isReadOnly` & isolated; `PLACEMENT_OFFICER`/`SUPER_ADMIN` retain admin/export access. |
| **TC-F5-02** | F5.2 | Verify `ResumeSkillsPage` academic fields (`isReadOnly`), unverified student banners on `DashboardPage`/`JobsPage`/`ResumeSkillsPage`, disabled `Apply Now`, and backend rejection when an unverified student attempts `POST /api/applications/`. | Read-only academic fields enforced in UI; warning banners display request details; UI disables apply and backend rejects unverified student apply (`403`/`400`). |
| **TC-F5-03** | F5.3 | Verify `LoginPage` student registration unverified warning and recruiter "Approval Required" info `Banner`, plus backend rejection of unapproved recruiter login. | Warnings displayed accurately; newly registered unapproved recruiter cannot sign in until approved. |
| **TC-F5-04** | F5.4 | Verify `AdminPortalPage` student `Verify`/`Edit` modal displays requested academic values and submits to `/auth/students/{id}/verify_academic/`. | Requested metrics shown for comparison; verified official values persist via API and unblock student eligibility. |

### Feature F6 — Full Build, Astryx Doctor & Backend Regression Verification Gate
| Test ID | PRD Criterion | Test Description & Steps | Expected Result |
|---|---|---|---|
| **TC-F6-01** | F6.1 | Execute `npm run build` (`tsc -b && vite build`) in `frontend/`. | Exits `0` with clean `dist/` output and zero TypeScript/Vite errors. |
| **TC-F6-02** | F6.2 | Execute `astryx doctor --built src` and `astryx doctor --built dist` in `frontend/`. | Both exit `0` with `0` failures and `0` avoidable source warnings. |
| **TC-F6-03** | F6.3 | Execute `backend\.venv\Scripts\python.exe manage.py check`, `makemigrations --check --dry-run`, and `manage.py test` in `backend/`. | All three commands exit `0` with zero errors/drift and all tests passing. |
| **TC-F6-04** | F6.4 | Verify live servers (`runserver` + Vite `npm run dev` / API smoke test) across all 4 roles, error/edge payloads (invalid token, unverified apply, oversized/non-PDF upload, blank search/filter). | Live HTTP/API smoke tests confirm all role logins, proxy routing, RBAC, and validation guards work end-to-end (browser rendering checks noted honestly if headless browser is unavailable). |

### Should-Have Features (`F7`–`F9`) & Edge Cases
| Test ID | PRD Criterion | Test Description & Steps | Expected Result |
|---|---|---|---|
| **TC-F7-01** | F7.1–F7.3 | Test `ResumeSkillsPage` `FileInput` (`mode="dropzone"`, `accept=".pdf"`, `maxSize={5*1024*1024}`), auto title pre-fill, empty submit guard (no file & no text), and backend >5 MB / non-PDF upload rejection. | Dropzone configured properly; title pre-fills cleanly; blank submit shows inline validation; backend rejects non-PDF and >5 MB files. |
| **TC-F8-01** | F8.1–F8.3 | Test `AIStudioPage` pre-run `EmptyState` on Job Matching / Skill Gap / Interview Prep, zero recommendation `EmptyState`, custom `career_goal` fallback in `Selector`, tab switch clearing stale `aiError`, whitespace-only `Send` disable, and scrollable chat box. | All 3 tabs show pre-run `EmptyState`; custom `career_goal` does not orphan `Selector`; switching tabs clears `aiError`; blank `Send` disabled; chat thread bounded/scrollable. |
| **TC-F9-01** | F9.1–F9.2 | Test `ApplicationsPage` `Withdraw` pending/busy state (preventing double withdraw) and `AdminPortalPage` `openVerifyModal` initial status preservation + recruiter `Approve`/`Revoke` busy indicator. | Active `Withdraw` shows loading/disabled guard; `openVerifyModal` preserves `VERIFIED`/`REJECTED` status (and defaults `PENDING` -> `VERIFIED`); recruiter action shows busy state. |
