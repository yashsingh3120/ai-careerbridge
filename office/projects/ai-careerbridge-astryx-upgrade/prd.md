# PRD — AI CareerBridge Astryx v0.7.18 UI/UX Audit & Compliance Upgrade

- **Client:** AI CareerBridge (Internal — CEO / Workspace Owner)
- **Version:** 1.0 · **Date:** 2026-12-06
- **Author:** Product Manager
- **Status:** Draft (Brief confirmed by CEO; ready for Design & Tech Lead execution)

---

## 1. Problem & goal

AI CareerBridge already provides a working full-stack Campus Placement & Career Management platform (React 19 + TypeScript + Astryx v0.7.18 frontend and Django REST Framework backend). However, the baseline Astryx design-system audit (`npx astryx doctor --built src`) reports 2 source-purity warnings — a custom stylesheet import in `frontend/src/main.tsx` (`./globals.css`) and a raw browser file input (`<input type="file">`) in `frontend/src/pages/ResumeSkillsPage.tsx` — and an initial UI/UX inspection reveals inconsistent loading states, missing empty states, uneven modal headers, dark-mode chart readability risks, and tight fixed-column grids on narrow screens across the 10 application pages and navigation shell.

**Goal:** Bring the entire frontend (`AppLayout` and all 10 pages) into clean Astryx v0.7.18 design-system, accessibility, responsiveness, and visual consistency compliance — resolving all avoidable `astryx doctor` warnings while preserving 100% of existing Django/DRF role-based access control (RBAC), student academic verification locks, recruiter approval gates, and AI/reporting workflows.

**How success will be judged:**
1. `npm run build` (`tsc -b && vite build`) passes with zero errors.
2. `npx astryx doctor --built src` and `npx astryx doctor --built dist` exit `0` with `0` failures and `0` avoidable source-purity warnings (`main.tsx` stylesheet import and `ResumeSkillsPage.tsx` raw `<input>` resolved).
3. All 10 pages and `AppLayout` render cleanly in Light and Dark modes at desktop and mobile viewports with consistent loading, error, and empty states.
4. Django `check`, `makemigrations --check --dry-run`, and `test` pass with zero regressions, and independent QA signs off against every Must-have acceptance criterion below.

---

## 2. Target users

AI CareerBridge serves four distinct user roles enforced by backend permissions and frontend `RoleRoute` guards:

| User type | Role code | What they do in the software | Primary pages accessed |
|---|---|---|---|
| **Student** | `STUDENT` | Registers with self-reported academic requests (pending Placement Cell verification), views verified institutional academics (read-only), manages headline/bio/skills, uploads PDF resumes (parsed via PyMuPDF) and switches primary resume, checks real-time job eligibility and skill-match scores, applies to or withdraws from jobs, views scheduled drives/interviews, runs AI Career Studio tools (ATS Resume Analyzer, AI Job Matching, Skill Gap Analysis, Interview Prep, Career Assistant), downloads Readiness PDFs, and reads notifications. | `LoginPage`, `DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `ResumeSkillsPage`, `AIStudioPage`, `ReportsNotificationsPage` |
| **Company Recruiter** | `RECRUITER` | Registers for a recruiter account (held inactive until approved by an officer/admin), signs in once approved, registers a company if unlinked, posts new job openings scoped to their assigned company, reviews applications for their company's roles, updates candidate statuses and reviewer notes, schedules interviews, and exports Placement Summary / Readiness PDFs. | `LoginPage`, `DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `ReportsNotificationsPage` |
| **Placement Officer** | `PLACEMENT_OFFICER` | Oversees campus placement operations: views campus KPIs and analytics, verifies or updates student academic records (official roll number, department, graduation year, CGPA, backlogs, 10th/12th %), approves or revokes recruiter accounts, registers partner companies, posts jobs, schedules campus placement drives, manages applications and interviews, and exports Placement Summary PDFs and Applications CSV datasets. | `LoginPage`, `DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `ReportsNotificationsPage`, `AdminPortalPage` |
| **Super Admin** | `SUPER_ADMIN` | Holds full administrative oversight across all Placement Officer workflows plus audits the full system user directory (`Students`, `Recruiters`, and `System Users` tabs in the admin portal). | `LoginPage`, `DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `ReportsNotificationsPage`, `AdminPortalPage` |

---

## 3. Features

### Must have (launch blockers)

| # | Feature | User story | Acceptance criteria |
|---|---|---|---|
| **F1** | **Resolve `astryx doctor --built src` Purity Warnings** | As the product owner, I want all Astryx design-system source-purity warnings resolved so that the codebase follows Astryx v0.7.18 best practices without raw HTML form elements or rogue stylesheet overrides. | 1. In `frontend/src/pages/ResumeSkillsPage.tsx`, the raw `<input type="file">` (line 280) is replaced with `@astryxdesign/core/FileInput`, bound via controlled `value` and `onChange`, restricted to `.pdf`, and guarded against files over 5 MB with clear inline status feedback.<br>2. In `frontend/src/main.tsx` (line 1), the `./globals.css` import warning is resolved cleanly using Astryx's documented entry stylesheet pattern (`@astryxdesign/core/reset.css`, `@astryxdesign/core/astryx.css`, and theme imports in `astryx-themes.ts` / component-level Astryx props and tokens) without breaking full-viewport `AppShell height="fill"`, typography, or Light/Dark mode rendering.<br>3. Running `npx astryx doctor --built src` inside `frontend/` reports `0` failures and `0` built-purity source warnings (`main.tsx:1` and `ResumeSkillsPage.tsx:280` findings eliminated; only an environmental PATH order info/warning outside project source may appear if local `node_modules/.bin` precedes global CLI). |
| **F2** | **Astryx Component & Layout Compliance Audit (All 10 Pages + `AppLayout`)** | As a user on any screen, I want every page and navigation shell to use consistent Astryx components, typography, spacing, and token-backed styling so the entire application feels cohesive and maintainable. | 1. Every file in `frontend/src/components/AppLayout.tsx` and `frontend/src/pages/` (`LoginPage`, `DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `ResumeSkillsPage`, `AIStudioPage`, `ReportsNotificationsPage`, `AdminPortalPage`) is audited and updated so there are no raw `<div>` or `<span>` wrappers where Astryx layout/text components (`AppShell`, `Stack`/`HStack`/`VStack`, `Grid`, `Card`, `Section`, `Center`, `Text`, `Heading`, `Token`, `Badge`, `EmptyState`, `Spinner`) belong.<br>2. `Badge` is used strictly for numeric counts (such as unread notification counts and job/role counts), while status labels, categories, tiers, and match pills use `Token`.<br>3. `Card` components use only supported `variant="default"` or `variant="muted"`; every `Selector` whose state can be `null` passes `hasClear`; Lucide icons inside `Button`/`IconButton` use `<Icon icon={...} size="sm" />` while `SideNavItem` receives the icon component reference directly.<br>4. No inline `style={{...}}` layout hacks or arbitrary hardcoded pixel/hex overrides are introduced into React components (theme tokens and Astryx spacing props are used throughout). |
| **F3** | **Consistent Loading, Empty, Error & Modal Interaction States** | As any user interacting with lists, dashboards, reports, or forms, I want clear loading indicators, empty-state guidance, error banners, and uniform modal dialogs so I never wonder whether data is loading, missing, or failed to save. | 1. **Loading states:** All primary data views — including `DashboardPage` (KPIs, charts, Top Open Roles, Recent Applications), `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage` (both Applications Pipeline and Interview Schedule), `ResumeSkillsPage` (skills and saved resumes), `ReportsNotificationsPage` (analytics chart and notifications inbox), and `AdminPortalPage` (students, recruiters, and users tabs) — render clear Astryx loading feedback (e.g., `Spinner` or structured loading text/skeleton) while initial queries are fetching.<br>2. **Empty states:** When any list, grid, table, skill collection, resume list, notification inbox, or chart dataset has zero records (including filtered/searched results returning 0 items), an Astryx `EmptyState` (or clear empty-state card inside chart containers) explains why nothing is shown and offers a relevant action where applicable (such as clearing filters or uploading a resume).<br>3. **Error handling:** Query errors on every panel (including `AdminPortalPage` Recruiters & System Users tabs, `ApplicationsPage` Interviews table, `DashboardPage` Jobs/Applications tables, and `ReportsNotificationsPage`) display an Astryx `Banner status="error"` with actionable error text from `extractApiError`. Secondary mutations (`removeSkill`, `setPrimaryMutation`, `markRead`, `markAllRead`, PDF/CSV `downloadAuthenticatedBlob` downloads) surface `type: 'error'` toast or banner feedback on failure instead of failing silently.<br>4. **Dialog consistency & form guards:** All modal dialogs (`JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `AdminPortalPage`) use `Dialog` with `DialogHeader` (showing title and accessible close button). Primary submit actions show `isLoading` during submission and guard against missing required fields or double-submission (including demo quick-login buttons on `LoginPage` while `submitting` is true). |
| **F4** | **Responsive Ergonomics, Accessibility & Light/Dark Mode Fidelity** | As a student, recruiter, or officer using either a desktop monitor or a mobile phone in Light or Dark mode, I want all controls, tables, charts, and navigation menus to remain readable, reachable, and accessible without layout breakage. | 1. **Responsive layout:** At both desktop (`1280x800`+) and mobile (`375x812`) viewports, pages fit cleanly without unintended horizontal page overflow (`Grid` `minWidth` values and fixed-column `Grid` blocks inside `LoginPage`, `DashboardPage`, `JobsPage`, `ResumeSkillsPage`, `AIStudioPage`, `AdminPortalPage`, and modal dialogs adapt cleanly to narrow widths; `TopNav` end controls in `AppLayout` stay contained without clipping or overflowing; `AppShell` mobile navigation drawer opens and navigates all role-permitted routes).<br>2. **Tables:** Wide multi-column tables (`DashboardPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `AdminPortalPage`) remain legible and horizontally contained within their `Card`/table scroll region on narrow screens.<br>3. **Accessibility:** Every input, selector, and `IconButton` has a meaningful `label` (using `isLabelHidden` when visually hidden) and keyboard focusability; modal dialogs trap focus via Astryx `Dialog`.<br>4. **Light & Dark themes:** Toggling Light/Dark mode in `AppLayout` cleanly updates surfaces, text, borders, banners, tokens, tables, dialogs, and Recharts visualizations (`DashboardPage`, `ReportsNotificationsPage` — axis labels, grid lines, and tooltips remain legible with sufficient contrast in both Light and Dark modes). |
| **F5** | **Preserve All Security, RBAC, Verification & Workflow Contracts** | As a Placement Officer, Recruiter, Student, or Super Admin, I want the UI/UX upgrade to keep every access rule, verification guard, and placement workflow intact so no security control or business capability is weakened or lost. | 1. **Role-gated routes & controls:** `STUDENT` accounts can access `ResumeSkillsPage` and `AIStudioPage` and cannot access `AdminPortalPage`, job creation, drive scheduling, or officer exports; `PLACEMENT_OFFICER` and `SUPER_ADMIN` retain access to `AdminPortalPage` (student academic verification + recruiter approval; plus system users audit), drive scheduling, and CSV/PDF exports; `RECRUITER` job creation keeps the assigned company field read-only (`isReadOnly`) and company-isolated.<br>2. **Student read-only academics & Pending Verification UX:** On `ResumeSkillsPage`, `Verified Roll Number`, `Verified Department`, `Verified Graduation Year`, and `CGPA (Verified by Placement Cell)` remain strictly `isReadOnly`. Unverified students continue to see clear warning `Banner`s on `DashboardPage`, `JobsPage`, and `ResumeSkillsPage` displaying their submitted request details and explaining that job applications remain blocked until verified by the Placement Cell; `Apply Now` stays disabled for ineligible/unverified or already-applied jobs.<br>3. **Student registration & recruiter approval gate:** `LoginPage` continues to warn students that entered roll/dept/graduation year values are unverified requests, and displays the "Approval Required" info `Banner` when a newly registered `RECRUITER` awaits officer/admin approval.<br>4. **Officer verification workflow:** In `AdminPortalPage`, opening `Verify` / `Edit` on a student continues to display the student's requested academic values for comparison and posts verified official metrics to `/auth/students/{id}/verify_academic/`. |
| **F6** | **Full Build, Astryx Doctor & Backend Regression Verification Gate** | As the CEO and engineering team, I want automated build, design-system, backend, and independent QA checks passed with saved evidence before accepting the upgrade. | 1. In `frontend/`: `npm run build` (`tsc -b && vite build`) exits `0`.<br>2. In `frontend/`: `npx astryx doctor --built src` and `npx astryx doctor --built dist` both exit `0` with `0` failures and `0` avoidable source warnings.<br>3. In `backend/`: `backend\.venv\Scripts\python.exe manage.py check`, `manage.py makemigrations --check --dry-run`, and `manage.py test` all exit `0` with all existing tests passing.<br>4. Independent QA verifies the live running frontend + Django backend across all 4 roles (`STUDENT`, `RECRUITER`, `PLACEMENT_OFFICER`, `SUPER_ADMIN`), both Light and Dark themes, and desktop + mobile viewports, with evidence artifacts recorded. |

---

### Should have

| # | Feature | User story | Acceptance criteria |
|---|---|---|---|
| **F7** | **Enhanced PDF Resume Dropzone & Pre-Upload Feedback (`ResumeSkillsPage`)** | As a student uploading a resume, I want a clear drag-and-drop PDF dropzone with automatic title suggestion and pre-upload validation so I don't waste an upload attempt on an invalid or oversized file. | 1. `FileInput` uses `mode="dropzone"` with clear drag-and-drop instructions (`accept=".pdf"`, `maxSize={5 * 1024 * 1024}` matching backend 5 MB rule).<br>2. Selecting a PDF file displays the selected file state cleanly and pre-fills `Resume Title` (without `.pdf` or cleanly formatted) if `Resume Title` is empty or unchanged default, while still allowing manual override or text-only paste fallback.<br>3. Selecting an invalid/oversized file or attempting to click `Upload & Parse Resume` with neither a file nor pasted resume text shows clear inline validation feedback before submitting. |
| **F8** | **AI Career Studio Pre-Run Guidance & Edge-Case Polish (`AIStudioPage`)** | As a student exploring AI Career Studio, I want helpful starting guidance on every AI tab, accurate handling of my saved career goal, and clean error behavior when switching tabs so the AI tools feel intuitive. | 1. `AI Job Matching`, `Skill Gap Analysis`, and `Interview Prep` tabs render an informative `EmptyState` prompt before the user clicks the generate button (and if AI returns zero job recommendations, an explicit `EmptyState` appears).<br>2. If a student's saved `career_goal` does not exactly match one of the preset `Skill Gap Analysis` dropdown options, either it is cleanly selectable/represented in the options or falls back safely without a blank/orphaned `Selector` value.<br>3. Switching tabs in `TabList` clears stale `aiError` banners from a previous tab; `Career Assistant` disables the `Send` button when the input is blank/whitespace-only and constrains/scrolls long chat threads cleanly inside the card. |
| **F9** | **Action Clarity in Admin Verification & Application Withdrawal** | As a student withdrawing an application or an officer updating student verification, I want accurate initial values and clear busy states so I don't trigger accidental changes. | 1. In `ApplicationsPage`, clicking `Withdraw` disables/shows loading on the active action (or uses a lightweight confirmation step) so students cannot trigger duplicate withdraw requests.<br>2. In `AdminPortalPage`, `openVerifyModal` preserves an already-verified or rejected student's existing `academic_verification_status` (while defaulting `PENDING` accounts cleanly to `VERIFIED` during review), and recruiter `Approve`/`Revoke` buttons reflect pending mutation state. |

---

### Could have (later versions)

- **Theme preference persistence & login toggle:** Persist the Light/Dark theme selection in `localStorage` and expose the theme toggle on `LoginPage`.
- **Google Identity Services (Google OAuth) UI button:** Embed the Google Sign-In button on `LoginPage` wired to `AuthContext.googleLogin` once Google OAuth client credentials are configured for deployment.
- **Server-side pagination & advanced filtering:** Add pagination controls and multi-column sorting to `AdminPortalPage`, `JobsPage`, `CompaniesPage`, and `ApplicationsPage` for large campus cohorts.
- **Printable / downloadable AI Studio summaries:** Export ATS analysis or interview prep checklists directly from `AIStudioPage`.

---

## 4. Out of scope (explicitly NOT in this version)

The following items are explicitly **excluded** from this sprint to protect scope, timeline, and backend stability:
1. **No backend architecture rewrite:** Do not alter the Django REST Framework API architecture, database schema (`15` tables / migrations), JWT authentication flow, PyMuPDF PDF parser, ReportLab PDF/CSV report generators, or Gemini/heuristic AI engine logic.
2. **No security or RBAC relaxation:** Do not remove, bypass, or weaken role restrictions, student academic verification locks (`is_academic_verified`), recruiter approval gates (`is_approved`), IDOR company/student scoping, or PDF upload security validation.
3. **No feature removals:** Do not remove any of the 10 pages, 5 AI Career Studio tabs, Recharts analytics charts, ReportLab PDF / CSV exports, Quick Demo Login buttons, or role workflows.
4. **No new external integrations:** Do not add Google Identity Services UI integration, configure live SMTP email credentials, provision live `GEMINI_API_KEY` secrets, or migrate local dev from SQLite to PostgreSQL/Docker runtime.
5. **No custom theme library swap:** Do not replace `@astryxdesign/core` or `@astryxdesign/theme-neutral` with another component library (such as MUI, Chakra, or shadcn) or rewrite the visual identity away from Astryx neutral tokens.

---

## 5. Technical notes (Tech Lead)

- **Stack:**
  - **Frontend (`frontend/`):** React 19 (`^19.1.0`), TypeScript (`~5.8.3`), Vite (`^6.3.5`), `@astryxdesign/core` (`^0.7.18` — 174 components), `@astryxdesign/theme-neutral` (`^0.7.18`), `@stylexjs/stylex` (`^0.19.0`), `@tailwindcss/vite` (`^4.1.7`), `@tanstack/react-query` (`^5.76.0`), `axios` (`^1.9.0`), `react-router-dom` (`^7.6.0`), `lucide-react` (`^0.511.0`), `recharts` (`^2.15.3`).
  - **Backend (`backend/`):** Python, Django, Django REST Framework, SimpleJWT, PyMuPDF, ReportLab, Google GenAI (`google-genai`) with heuristic fallback. Local Windows verification uses `backend\.venv\Scripts\python.exe` with `DB_ENGINE=sqlite` in `backend\.env` (keeping `DB_ENGINE=postgresql` in `.env.example` and Docker).
- **Baseline Audit Facts (`office/projects/ai-careerbridge-astryx-upgrade/evidence/baseline-doctor.md`):**
  - `npx astryx doctor --built src` currently exits `0` with `pass: 26, warn: 2, fail: 0, info: 9`:
    1. `main.tsx:1` imports `./globals.css` (triggers stylesheet purity warning).
    2. `pages/ResumeSkillsPage.tsx:280` uses raw `<input type="file">` instead of `@astryxdesign/core/FileInput`.
- **Workspace Rules & Constraints (`GEMINI.md` & `frontend/AGENTS.md`):**
  - `useToast()` returns `toast` directly (`const toast = useToast()`), wrapped by `<Theme>` (no `ToastProvider`).
  - Wrap Lucide icons in `<Icon icon={LucideIcon} size="sm" />` on `Button`/`IconButton`, pass component reference directly to `SideNavItem`.
  - Use `type` aliases (never `interface`) for `Table<T>` row models so they satisfy `Record<string, unknown>`.
  - Use `Card` `variant="muted"` or `"default"`, and pass `hasClear` on `Selector` whenever `value` can be `null`.
- **Risks → Mitigations:**
  1. **Risk:** Removing `./globals.css` from `main.tsx` could accidentally drop `@astryxdesign/core/reset.css`, `@astryxdesign/core/astryx.css`, Tailwind CSS layer integration, or `html, body, #root { height: 100%; margin: 0; }` needed by `AppShell height="fill"`. → **Mitigation:** Tech Lead must check `npx astryx docs getting-started` / `npx astryx doctor` rules on CSS setup (e.g., importing `@astryxdesign/core/reset.css` and `@astryxdesign/core/astryx.css` directly in `main.tsx` and checking whether Tailwind/root height requires `AppShell` props or theme configuration) and verify rendered height and styling visually in browser + `doctor --built src` & `doctor --built dist`.
  2. **Risk:** Recharts `<Tooltip />` and `<XAxis>`/`<YAxis>` defaults may render low-contrast labels or light tooltip backgrounds in Astryx Dark mode. → **Mitigation:** Configure Recharts axis/grid/tooltip props using Astryx CSS token variables (`var(--color-...)`) and verify both Light and Dark themes visually.
  3. **Risk:** Narrow mobile grids (`minWidth: 340` or hardcoded `columns={2}`/`columns={3}` inside forms and dialogs) can clip or overflow at `375px` width. → **Mitigation:** Audit grid `minWidth` and responsive columns across all 10 pages and dialogs; verify mobile viewport (`375x812`) with zero horizontal overflow.

---

## 6. Open questions

- **Client open questions:** None — scope, priorities, and Software Office workflow were confirmed by the CEO (`office/clients/internal-ai-careerbridge/brief.md`, 2026-12-06).
- **Engineering / Design confirmation items (internal execution, due `2026-12-06`):**

| # | Question | Owner | Target date |
|---|---|---|---|
| **OQ-1** | What is the exact Astryx-clean entry CSS import pattern in `main.tsx` (with or without Tailwind utilities / `#root` height handling) that passes `npx astryx doctor --built src` and `--built dist` with zero warnings while keeping `AppShell height="fill"` intact? | Tech Lead | 2026-12-06 |
| **OQ-2** | Should `ResumeSkillsPage` `FileInput` use `mode="dropzone"` with inline helper text alongside the optional text-paste `TextArea`, and how should `EmptyState` / `Spinner` loading visuals be standardized across cards vs tables? | UI/UX Designer | 2026-12-06 |

---

## 7. Change log

| Date | Change | Approved by |
|---|---|---|
| 2026-12-06 | v1.0 created — Full PRD covering Astryx v0.7.18 compliance, 10-page + `AppLayout` UI/UX audit, RBAC/verification preservation, and QA verification gates. | CEO (brief confirmed); PRD awaiting Design/Tech Lead execution |
