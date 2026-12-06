# Project Plan — AI CareerBridge Astryx v0.7.18 UI/UX Audit & Compliance Upgrade

- **Client:** AI CareerBridge (Internal — CEO / Workspace Owner)
- **Tech Lead:** Tech Lead
- **Start date:** 2026-12-06 · **Target delivery:** 2026-12-06
- **Stack:** React 19 + TypeScript + Vite 6 + `@astryxdesign/core` v0.7.18 + `@astryxdesign/theme-neutral` v0.7.18 + `@stylexjs/stylex` + TanStack React Query + Recharts (frontend) / Python + Django + Django REST Framework + SimpleJWT + PyMuPDF + ReportLab + `google-genai` (backend) / SQLite local dev (`DB_ENGINE=sqlite` in `backend\.env`, keeping `DB_ENGINE=postgresql` in `.env.example` and Docker) / Local Windows full-stack runtime (no production deployment in this sprint)

---

## Milestones

| # | Milestone | Target date | Status |
|---|---|---|---|
| M1 | Requirements (`prd.md`), UI/UX spec (`design/audit-and-spec.md`), and Technical Plan (`plan.md` + `OQ-1` resolution) approved | 2026-12-06 | Done (`T1`–`T4` completed) |
| M2 | Core Astryx purity fixes (`OQ-1`, `FileInput`), shared chart tokens, `AppLayout`, and all 10 pages built & passing `npm run build` + `astryx doctor` | 2026-12-06 | Done (`T5.1`–`T5.6` + `BUG-1`..`3` fixes verified) |
| M3 | Independent QA sign-off (`tests/test-report.md`) across all 4 roles, Light/Dark themes, Desktop (`1280x800`) + Mobile (`375x812`), and Django regression suite | 2026-12-06 | Partial / Blocked on Chrome remote debugging (21/21 automated/API cases Pass, `BUG-1`..`3` Fixed & Verified, 5 live browser cases Blocked) |
| M4 | Tech Lead delivery-readiness call & Director/CEO delivery acceptance | 2026-12-06 | Pending (awaiting `M3` live Chrome verification + CEO delivery approval) |

---

## Tasks

> Note: Task IDs `T1`–`T6` mirror `office/task-board.md`; `T5.1`–`T5.6` decompose implementation task `T5` by disjoint file sets and acceptance gates for `Developer 1` (single owner per task; estimates include coding, TypeScript compilation, `astryx doctor` checks, and manual verification).

| # | Task | PRD feature | Owner | Estimate (incl. test & verify) | Deadline | Depends on | Exact file scope | Quality gate | Status |
|---|---|---|---|---|---|---|---|---|---|
| T1 | Initialize `office/` workspace & capture baseline `npx astryx doctor --built src` evidence | F6 | Office Director | 0.25h | 2026-12-06 | — | `office/projects/ai-careerbridge-astryx-upgrade/evidence/baseline-doctor.md` | Baseline warning count (`26 pass, 2 warn, 0 fail`) recorded verbatim | Done |
| T2 | Author PRD (`prd.md`) with testable Must/Should acceptance criteria | F1–F9 | Product Manager | 0.5h | 2026-12-06 | T1 | `office/projects/ai-careerbridge-astryx-upgrade/prd.md` | Every Must (`F1`–`F6`) & Should (`F7`–`F9`) feature has verifiable criteria; out-of-scope & RBAC locks locked | Done |
| T3 | UI/UX audit & component specification (`design/audit-and-spec.md`), resolve `OQ-2` | F1–F5, F7–F9 | UI/UX Designer | 1.0h | 2026-12-06 | T2 | `office/projects/ai-careerbridge-astryx-upgrade/design/audit-and-spec.md` | All props verified against `@astryxdesign/core@0.7.18` `.d.ts`; `AppLayout` + all 10 pages + Light/Dark Recharts + `375px` mobile specs complete | Done |
| T4 | Technical investigation of `OQ-1` & author `plan.md` | F1–F9 | Tech Lead | 0.75h | 2026-12-06 | T2, T3 | `office/projects/ai-careerbridge-astryx-upgrade/plan.md` | `OQ-1` proven against `@astryxdesign/cli` doctor checks & Core CSS; all `F1`–`F9` mapped to files, owners, dates, and verification gates | Done |
| T5.1 | Resolve `OQ-1` entry CSS setup + verify `index.html` & `vite.config.ts` compatibility | F1 (`F1.2`, `F1.3`), F6 | Developer 1 | 0.5h (0.2h code + 0.3h doctor/build/height verify) | 2026-12-06 | T4 | Edit `frontend/src/main.tsx`; delete `frontend/src/globals.css`; inspect-only `frontend/index.html`, `frontend/astryx-themes.ts`, `frontend/vite.config.ts` | `main.tsx` imports `@astryxdesign/core/reset.css` & `@astryxdesign/core/astryx.css` directly; `globals.css` removed; `npm run build` exits `0`; `main.tsx:1` warning eliminated; `AppShell height="fill"` (`100dvh`) intact | Done |
| T5.2 | Extract token-only Recharts theme module & upgrade `App.tsx` + `AppLayout.tsx` shell | F2, F3 (`F3.1`), F4 (`F4.1`, `F4.3`, `F4.4`), F5 (`F5.1`) | Developer 1 | 1.0h (0.6h code + 0.4h build & desktop/mobile shell test) | 2026-12-06 | T5.1 | Create `frontend/src/lib/chartTheme.ts`; edit `frontend/src/App.tsx`, `frontend/src/components/AppLayout.tsx` | Zero raw hex/`rgba` in `chartTheme.ts`; `App.tsx` loading guards show full-height `<Spinner>`; `AppLayout` uses `contentPadding={4}`, compact `TopNav` `endContent` (Bell + count `Badge`, Theme toggle, `Logout`), `<SideNav footer>` showing user name + role `Token` (collapsing cleanly via `useSideNavCollapse` + `useSideNavRenderMode` + `Avatar`), and controlled `mobileNav` closing on route navigation | Done |
| T5.3 | Upgrade Auth & Analytics/Reporting pages (`LoginPage`, `DashboardPage`, `ReportsNotificationsPage`) | F2, F3, F4, F5 (`F5.1`–`F5.3`) | Developer 1 | 1.5h (1.0h code + 0.5h dual-theme/mobile/export verify) | 2026-12-06 | T5.2 | Edit `frontend/src/pages/LoginPage.tsx`, `frontend/src/pages/DashboardPage.tsx`, `frontend/src/pages/ReportsNotificationsPage.tsx` | `LoginPage`: `minHeight="100dvh"`, non-clearable `Account Role` `Selector`, responsive `Grid`s, tab change clears stale banners, demo quick-login `isDisabled={submitting}`; `DashboardPage`: `minWidth: 280`, chart/table `Spinner`/`EmptyState`/`Banner` states, `chartTheme` in Light/Dark, `try/catch` + `isLoading` + `useToast` on PDF downloads, `Table` wrapped cleanly inside `Card`; `ReportsNotificationsPage`: `analytics` `Spinner`/`EmptyState`, `chartTheme`, `markRead`/`markAllRead` `onError` + busy/disabled guards, `try/catch` + busy state on PDF/CSV exports | Done |
| T5.4 | Upgrade Placement Operations pages (`JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`) | F2, F3, F4, F5 (`F5.1`, `F5.2`), F9 (`F9.1`) | Developer 1 | 1.5h (1.0h code + 0.5h modal/filter/RBAC verify) | 2026-12-06 | T5.2 | Edit `frontend/src/pages/JobsPage.tsx`, `frontend/src/pages/DrivesPage.tsx`, `frontend/src/pages/CompaniesPage.tsx`, `frontend/src/pages/ApplicationsPage.tsx` | Clearable filter `Selector`s initialized to `null`; `Spinner` + `EmptyState` (with `Clear Filters` / create CTA where allowed); `DrivesPage` & `CompaniesPage` dialogs add `DialogHeader` (`hasDivider`, close disabled when `isPending`); responsive `Grid`s inside `JobsPage` & dialogs (`minWidth: 140`/`180`/`280`); blank-field submit guards & `Cancel` disabled while `isPending`; `JobsPage` Apply modal preselects primary resume; `ApplicationsPage` exposes `interviews` `isLoading`/`isError`/`EmptyState` and per-row `Withdraw` pending state (`F9.1`); Recruiter read-only `Company` & eligibility locks preserved | Done |
| T5.5 | Upgrade Student Resume & AI Studio pages (`ResumeSkillsPage`, `AIStudioPage`) | F1 (`F1.1`, `F1.3`), F2, F3, F4, F5 (`F5.2`), F7, F8 | Developer 1 | 1.5h (1.0h code + 0.5h PDF/AI/doctor verify) | 2026-12-06 | T5.2 | Edit `frontend/src/pages/ResumeSkillsPage.tsx`, `frontend/src/pages/AIStudioPage.tsx` | `ResumeSkillsPage`: raw `<input>` replaced by `@astryxdesign/core/FileInput` (`mode="dropzone"`, `accept=".pdf"`, `maxSize={5 * 1024 * 1024}`, controlled `value`/`onChange`, `statusVariant="detached"`, auto title suggestion, pre-submit guard, error `Banner`), `resumesError` `Banner`, `addSkill`/`removeSkill`/`setPrimaryMutation` `type: 'error'` toasts & pending states, responsive `Grid`s, `EmptyState` for skills & resumes, read-only academic fields preserved (`F5.2`); `AIStudioPage`: tab switch clears `aiError`, responsive `Grid`s (`minWidth: 280`), pre-run & 0-match `EmptyState` + `Spinner` per tool, dynamic `career_goal` option merge in `Skill Gap Analysis`, `ScrollableArea` (`height={380}`) + blank-send guard in `Career Assistant` | Done |
| T5.6 | Upgrade `AdminPortalPage` + run full Developer build, `astryx doctor`, and Django regression gate | F1–F6, F9 (`F9.2`) | Developer 1 | 1.0h (0.5h code + 0.5h full CLI verification) | 2026-12-06 | T5.3, T5.4, T5.5 | Edit `frontend/src/pages/AdminPortalPage.tsx` | `errStudents`/`errRecruiters`/`errUsers` `Banner`s; `openVerifyModal` preserves `VERIFIED`/`REJECTED` (`F9.2`); Recruiter `Approve`/`Revoke` busy & disabled state; `Spinner` + `EmptyState` across all 3 tabs; responsive filters & modal `Grid`s (`minWidth: 140`/`180`); blank `verRoll`/`verDept` guard; full `npm run build`, `npx astryx doctor --built src`, `npx astryx doctor --built dist`, and Django `check` / `makemigrations --check --dry-run` / `test` pass with `0` failures and `0` built-purity source warnings | Done |
| T6 | Independent QA verification across all 4 roles, Light/Dark themes, Desktop (`1280x800`) + Mobile (`375x812`), and backend tests | F1–F9 | QA Tester | 1.5h | 2026-12-06 | T5.6 (and Director build re-run) | Create `office/projects/ai-careerbridge-astryx-upgrade/tests/test-report.md` (+ evidence logs/screenshots under `evidence/` or `tests/`) | Independent pass of all automated gates + live UI walkthrough of `STUDENT`, `RECRUITER`, `PLACEMENT_OFFICER`, `SUPER_ADMIN` in Light & Dark modes at Desktop & Mobile viewports with `0` Critical/High open bugs and `0` RBAC/verification regressions | Blocked |
| T7 | Tech Lead code review & delivery-readiness sign-off | F1–F9 | Tech Lead | 0.5h | 2026-12-06 | T6 | Update `office/projects/ai-careerbridge-astryx-upgrade/plan.md` review notes / report to Director | Inspect final diff, Director re-run outputs, and QA `test-report.md`; confirm all `F1`–`F9` acceptance criteria satisfied before CEO delivery gate | Done |

---

## Dependencies & risks

| Risk | Impact | Mitigation |
|---|---|---|
| **Removing `src/globals.css` (`OQ-1`) could break full-viewport height or base CSS cascade** | High — `AppShell height="fill"` or `LoginPage` centering could collapse or lose `body { margin: 0 }`. | Verified in Core v0.7.18 source: `reset.css` sets `:where(body) { margin: 0 }`, `AppShell` `height="fill"` uses `height: 100dvh`, `<Theme>` uses `display: contents`, and `LoginPage`/`App.tsx` use `minHeight="100dvh"`. All three CSS bundles declare `@layer reset, astryx-base, astryx-theme;`. Developer 1 & QA visually inspect `1280x800` and `375x812` viewport height and scroll behavior after building. |
| **Tailwind v4 `@tailwindcss/vite` plugin still enabled in `vite.config.ts`** | Low — Could warn or emit unexpected CSS if any residual Tailwind import remained. | Verified `0` Tailwind utility classes or `className` props exist anywhere in `frontend/src/`. Deleting `src/globals.css` leaves `@tailwindcss/vite` dormant; if `npm run build` surfaces any Vite plugin warning, contingency is removing `tailwindcss()` from `vite.config.ts` (keeping `package.json` lockfile clean). |
| **Recharts SVG axes/tooltips/labels unreadable in Dark mode** | Medium — Low-contrast tick text, gridlines, or white tooltip backgrounds when toggling Dark mode. | Centralize all Recharts colors/styles in `src/lib/chartTheme.ts` using pure CSS custom properties (`var(--color-*)`, `var(--radius-element)`, `var(--shadow-med)`) verified in `@astryxdesign/core/astryx.css` & `@astryxdesign/theme-neutral/dist/theme.css` (`light-dark(...)` pairs). Visually inspect both `DashboardPage` and `ReportsNotificationsPage` in Dark mode. |
| **Wide `Table` inside `Grid`/`Card` or crowded `TopNav` overflowing `375x812` mobile viewport** | High — Page-level horizontal scrollbar or clipped buttons on mobile phones. | Verified `Card` applies `min-width: 0; overflow: clip` and `Table` owns an internal `TableScrollWrapper` (`overflow-x: auto`). Do **not** wrap `<Table>` in an extra `<ScrollableArea>` (would break `Table`'s own scroll region/focus ring per `Table.js`). Lower `Grid` `minWidth` from `340`/`320` to `280` (or `300`), convert fixed `columns={2}`/`{3}` in forms/dialogs to responsive `{ minWidth: 180|140, repeat: 'fit' }`, keep `TopNav` `endContent` concise, and assert `document.documentElement.scrollWidth <= window.innerWidth` at `375x812` during QA. |
| **Mobile `AppShell` drawer stays open after clicking a `SideNavItem` route** | Medium — Poor mobile navigation ergonomics when switching pages. | Drive `AppShell` `mobileNav={{ isOpen: mobileNavOpen, onOpenChange: setMobileNavOpen }}` in `AppLayout.tsx` and close the drawer on route navigation inside `navigateTo(path)`. |
| **Astryx v0.7.18 TypeScript strictness (`Selector`, `Table<T>`, `Card`, `Icon`, `useToast`)** | Medium — Build failures (`tsc -b`) if `Selector` `hasClear`/`value`, `Table<T>` `interface` vs `type`, `Card variant`, or `Icon` wrapping rules are violated. | Enforce all `GEMINI.md` rules and `.d.ts`-verified prop contracts documented in Section "Developer Guardrails" below; `npm run build` (`tsc -b && vite build`) is a mandatory gate on every implementation step. |
| **Global vs project `astryx` CLI on Windows `PATH` (`cli-on-path` check)** | Low (noise) — Running via `npx astryx` prepends `frontend\node_modules\.bin`, causing `cli-on-path` to warn on `.cmd` shim even though source purity is 0 warnings. | Document in `plan.md` & `test-report.md` that `npx astryx doctor --built src` is verified by inspecting `built-astryx-usage`, `built-astryx-styles`, and `built-astryx-purity` (`0` source findings) and optionally cross-checking with global `astryx doctor --built src` (`cli-on-path: [ok]`). |
| **Local Windows backend runtime requires `backend\.venv\Scripts\python.exe` & `DB_ENGINE=sqlite`** | Medium — Using `python` on Windows PATH hits Microsoft Store stub or fails without PostgreSQL. | Always invoke `backend\.venv\Scripts\python.exe` with existing `backend\.env` (`DB_ENGINE=sqlite`); verify `manage.py check`, `makemigrations --check --dry-run`, and `manage.py test` (16 tests baseline verified passing). |

---

## Notes

### 1. Stack Decision & Rationale
- **Decision:** Retain the existing full-stack architecture — React 19 + TypeScript + Vite 6 + `@astryxdesign/core` v0.7.18 + `@astryxdesign/theme-neutral` v0.7.18 + Recharts on the frontend, and Django + DRF + SimpleJWT + PyMuPDF + ReportLab + `google-genai` on the backend — and perform a targeted, zero-regression Astryx compliance and UI/UX upgrade strictly inside `frontend/`.
- **Rationale:**
  - `backend/` already passes `manage.py check`, `makemigrations --check --dry-run`, and all 16 automated tests cleanly, and PRD Section 4 explicitly excludes backend schema/RBAC/API changes to protect security and sprint timeline (`2026-12-06`).
  - `@astryxdesign/core@0.7.18` (`174` components) + `@astryxdesign/theme-neutral@0.7.18` already provide every required primitive (`FileInput`, `Spinner`, `EmptyState`, `Banner`, `DialogHeader`, `ScrollableArea`, `Avatar`, `Token`, `Badge`, `Grid`, `Table`), so zero third-party UI dependencies are needed.

### 2. Concrete Resolution of `OQ-1` (Verified Against `@astryxdesign/cli@0.7.18` & `@astryxdesign/core@0.7.18`)
- **Root cause of `main.tsx:1` warning:**
  - In `@astryxdesign/cli/api/doctor/built-checks.mjs` (`scanBuilt`, lines 783–808), relative CSS imports trigger a `built-astryx-purity` warning (`Styling`) unless the file is a theme stylesheet (`wiring.has(...)`) or `isSetupSheet(spec, rel)` (lines 668–688) returns `true`.
  - `isSetupSheet` calls `doctorStylesheetOnlyLoads(raw)` (`_adapter.mjs:1090-1108`), which rejects any stylesheet containing CSS rules (`html, body, #root { height: 100%; margin: 0; }`) or non-`@astryxdesign/*` `@import`s (`tailwindcss/theme.css`, `tailwindcss/preflight.css`, `tailwindcss/utilities.css`).
- **Repository CSS & Tailwind audit:**
  - Scanning all 16 files under `frontend/src/` confirms **zero `className` props**, **zero Tailwind utility classes**, and **zero references to `globals.css`** outside `src/main.tsx:1` (note: `built-checks.mjs:643` also prohibits `className=` in Astryx source).
  - Inspecting compiled Core CSS confirms `html, body, #root { height: 100%; margin: 0; }` is redundant:
    - `@astryxdesign/core/src/reset.css` (lines 98–103) sets `:where(body) { margin: 0; ... }` and maps `html[data-theme="light"|"dark"]` to `color-scheme`.
    - `AppShell` (`height="fill"`, `AppShell.js:149-152`, `astryx.css:2268`) sets `height: 100dvh` directly on the shell root.
    - `<Theme>` (`Theme.js:108`, `astryx.css:1207`) applies `display: contents`, and `App.tsx` / `LoginPage.tsx` full-page wrappers use `minHeight="100dvh"`.
- **Implementation specification for `T5.1`:**
  1. Update `frontend/src/main.tsx` to import Astryx core stylesheets directly (matching `frontend/AGENTS.md` lines 9–11):
     ```ts
     import '@astryxdesign/core/reset.css';
     import '@astryxdesign/core/astryx.css';
     ```
  2. Delete `frontend/src/globals.css`.
  3. Leave `frontend/index.html` and `frontend/astryx-themes.ts` unchanged (`astryx-themes.ts` already imports `@astryxdesign/theme-neutral/theme.css` and `@astryxdesign/theme-neutral/fonts.css`, and all CSS files declare `@layer reset, astryx-base, astryx-theme;`).
  4. Outcome verified against `built-checks.mjs` & `doctor.mjs`: `checkCoreStylesheets` (`[ok]`), `built-astryx-styles` (`[ok]` for both `src` and `dist`), and `built-astryx-purity` (`0` stylesheet warnings on `main.tsx`).

### 3. Developer Guardrails (`GEMINI.md` & Verified `@astryxdesign/core@0.7.18` Contracts)
Developer 1 **must** adhere to every rule below to avoid TypeScript (`tsc -b`), `astryx doctor`, or runtime regressions:
1. **`useToast()` & `<Theme>`:** `useToast()` returns `toast` directly (`const toast = useToast()`). `<Theme>` already provides toast support — never import `ToastProvider`. Always pass `type: 'error'` on error toasts (fix `ResumeSkillsPage.tsx:92` and add error toasts to `removeSkill`, `setPrimaryMutation`, `markRead`, `markAllRead`, and `downloadAuthenticatedBlob` handlers in `DashboardPage` & `ReportsNotificationsPage`).
2. **Icons (`Icon` vs `SideNavItem`):** Wrap Lucide icons in `<Icon icon={LucideIcon} size="sm" />` when passing to `Button`, `IconButton`, `EmptyState`, or `Banner`; pass the Lucide component reference directly (`icon={LayoutDashboard}`) to `SideNavItem`. Never render raw `<LucideIcon />` or raw `<svg>`.
3. **`Table<T>` row models:** Always use `type` aliases (never `interface`) for any row model passed to `Table<T>` so it satisfies `Record<string, unknown>`. Existing `src/types/index.ts` models already use `type`. Never wrap `<Table>` in `<ScrollableArea>` (breaks `Table`'s own `TableScrollWrapper`); `<Card>` (`min-width: 0; overflow: clip`) + `<Table>` handles horizontal scroll natively.
4. **`Card` variants:** Only `variant="default"` (or omitted) and `variant="muted"` are permitted in this app (never `"wash"` or `"section"`).
5. **`Selector` `hasClear` contract:**
   - Pass `hasClear` whenever `value` is `string | null` and initialize cleared filter states to `null` (`JobsPage`, `CompaniesPage`, `ApplicationsPage`, `AdminPortalPage`), never `''`.
   - Omit `hasClear` when `value` is required non-nullable `string` (specifically `LoginPage` `Account Role`, typed `value={regRole}` and `onChange={setRegRole}`).
   - In `AIStudioPage` `Skill Gap Analysis`, include `studentProfile?.career_goal` in `options` if non-empty and not in the 5 preset roles so the `Selector` never displays an orphaned blank value.
6. **`FileInput` (`ResumeSkillsPage.tsx`):** Replace raw `<input type="file">` with `@astryxdesign/core/FileInput` (`mode="dropzone"`, `accept=".pdf"`, `maxSize={5 * 1024 * 1024}`, `isOptional`, `width="100%"`, `statusVariant="detached"`), normalizing `onChange` (`Array.isArray(files) ? (files[0] ?? null) : files`), rejecting non-PDF or >5 MB files inline via `status={{ type: 'error', message: ... }}`, auto-filling `Resume Title` (`file.name.replace(/\.pdf$/i, '')`) when empty or unchanged `'MCA_2026_Resume'`, and guarding submit when neither file nor pasted text is present.
7. **`Dialog` & `DialogHeader`:** Every modal (`JobsPage` x2, `DrivesPage` x1, `CompaniesPage` x1, `ApplicationsPage` x2, `AdminPortalPage` x1) must render `<DialogHeader title="..." onOpenChange={...} hasDivider />` and guard `onOpenChange` / `Cancel` button while `mutation.isPending` (`isDisabled={mutation.isPending}`).
8. **`ScrollableArea` (`AIStudioPage` chat):** Use `height={380}` (`ScrollableArea` accepts `height` and `minHeight`, **not** `maxHeight`) with `axis="block"`, `overscroll="contain"`, `label="Career Assistant conversation"`.
9. **No raw HTML / custom CSS / `className` / `style={{...}}`:** Use Astryx layout & text primitives (`VStack`, `HStack`, `Grid`, `Center`, `Card`, `Text`, `Heading`, `Token`, `Badge`, `EmptyState`, `Spinner`, `Banner`) and CSS custom properties (`var(--color-*)` inside `src/lib/chartTheme.ts` for Recharts). `Badge` is strictly for numeric counts; `Token` is for status/role/tier/match labels.
10. **RBAC & Academic Verification Preservation (`F5`):** Do not relax any `RoleRoute`, `!isStudent`, `isOfficer`, `isRecruiter` `isReadOnly` company lock, student read-only academic fields (`isReadOnly`), `Apply Now` eligibility disable condition, or officer `/verify_academic/` comparison details.

### 4. Required Verification Commands (Pre-QA & QA Gates)
1. **Frontend TypeScript + Production Bundle (`frontend/`):**
   - `npm run build` (`tsc -b && vite build`) — must exit `0` with `0` TypeScript/Vite errors.
2. **Astryx Design-System Compliance (`frontend/`):**
   - `npx astryx doctor --built src` — must exit `0` with `0` failures and `0` `built-astryx-purity` findings (`built-astryx-usage`: `[ok]`, `built-astryx-styles`: `[ok]`, `built-astryx-purity`: `[ok]`). *(Cross-check with `astryx doctor --built src` if verifying `cli-on-path: [ok]` outside `npx` PATH shim.)*
   - `npx astryx doctor --built dist` — must exit `0` with `0` failures (`built-astryx-usage`: `[ok]`, `built-astryx-styles`: `[ok]`).
3. **Backend Regression Gate (`backend/`):**
   - `backend\.venv\Scripts\python.exe manage.py check` — must exit `0` (`System check identified no issues`).
   - `backend\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run` — must exit `0` (`No changes detected`).
   - `backend\.venv\Scripts\python.exe manage.py test` — must exit `0` with all 16 tests passing.
4. **Live Full-Stack Functional, Dual-Theme & Responsive QA (QA Tester — `T6`):**
   - Start Django backend (`backend\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000`) and Vite frontend (`npm run dev`), verify `/api/auth/login/` proxy health via `http://localhost:5173/api/auth/login/`.
   - Exercise all 4 roles (`STUDENT`, `RECRUITER`, `PLACEMENT_OFFICER`, `SUPER_ADMIN`) across all permitted pages in both **Light** and **Dark** themes at **Desktop (`1280x800`)** and **Mobile (`375x812`)**, verifying `0` console/page errors, `0` horizontal overflow (`scrollWidth <= innerWidth`), loading/empty/error states, `FileInput` PDF validation/upload, Recharts readability, modal focus/headers, and intact RBAC/academic verification locks.

---

## Tech Lead Review & Sign-Off (T7)

- **Review Date:** 2026-12-06 · **Reviewer:** Tech Lead
- **Reviewed Scope (`git diff --stat` + Line-by-Line Inspection):**
  - **Core entry & shared infrastructure:**
    - `frontend/src/main.tsx` (direct `@astryxdesign/core/reset.css` and `@astryxdesign/core/astryx.css` imports; `frontend/src/globals.css` deleted cleanly per `OQ-1`).
    - `frontend/src/lib/chartTheme.ts` (new pure CSS custom-property Recharts styling module; zero raw hex or `rgba(...)`).
    - `frontend/src/api/client.ts` (`downloadAuthenticatedBlob` updated to unwrap `Blob` JSON/plain-text error payloads before rethrowing so `extractApiError` shows real backend errors).
    - `frontend/src/App.tsx` (full-height `<Spinner>` loading states in `ProtectedRoutes` and `PublicOnlyRoute`; `RoleRoute` guards preserved).
    - `frontend/src/components/AppLayout.tsx` (`contentPadding={4}`, controlled `mobileNav` closing on route navigation, compact `TopNav` `endContent`, `SideNavUserFooter` using `useSideNavCollapse` + `useSideNavRenderMode` + `Avatar` + `Card variant="muted"` + `Token`).
  - **All 10 Application Pages (`frontend/src/pages/`):**
    - `LoginPage.tsx` (`minHeight="100dvh"`, non-clearable `Account Role` `Selector`, responsive `Grid`s, tab-switch banner reset, quick-login `isDisabled={submitting}`).
    - `DashboardPage.tsx` (`chartTheme` Light/Dark tokens, `minWidth: 280` grids, `Spinner`/`EmptyState`/`Banner` states on analytics/jobs/apps, PDF download busy state & `useToast` error handling, `BUG-2` `requested_*` verification banner details restored).
    - `ReportsNotificationsPage.tsx` (`analytics` `Spinner`/`EmptyState`, `chartTheme`, `markRead`/`markAllRead` `onError` + busy/disabled guards, `try/catch` + `isLoading` on exports, `BUG-1` `!isRecruiter` guard on parameterless `Student Readiness PDF`).
    - `JobsPage.tsx` (`typeFilter` initialized to `null`, `Spinner`/`EmptyState` with `Clear Filters`, `minWidth: 280` grid, `DialogHeader hasDivider`, primary resume preselection in Apply modal, responsive modal grids, `BUG-2` `requested_*` verification details, Recruiter `isReadOnly` company preserved).
    - `DrivesPage.tsx` (`Spinner`/`EmptyState` with Officer CTA, `DialogHeader hasDivider`, responsive modal grids, required-field submit guard, numeric `<Badge>` preserved).
    - `CompaniesPage.tsx` (`tierFilter` initialized to `null`, `Spinner`/`EmptyState`, `DialogHeader hasDivider`, responsive modal grids, `BUG-3` `await refreshMe()` on company creation).
    - `ApplicationsPage.tsx` (`statusFilter` initialized to `null`, `Spinner`/`EmptyState`/`Banner` on both Applications and Interviews panels, per-row `Withdraw` pending state, `DialogHeader hasDivider` + responsive interview modal grid + required-field guards).
    - `ResumeSkillsPage.tsx` (`FileInput mode="dropzone"` replacing raw `<input type="file">`, `.pdf` / 5 MB validation + inline `statusVariant="detached"`, auto title suggestion, `skillsError`/`resumesError` `Banner`s, `type: 'error'` toasts across `addSkill`/`removeSkill`/`setPrimaryMutation`, `EmptyState`s, read-only institutional academic fields preserved).
    - `AIStudioPage.tsx` (tab-switch `aiError` reset, `Spinner` + pre-run/0-match `EmptyState`s, dynamic `career_goal` merge into `Skill Gap Analysis` `Selector`, `ScrollableArea height={380}` + blank-send guard in `Career Assistant`).
    - `AdminPortalPage.tsx` (`errStudents`/`errRecruiters`/`errUsers` `Banner`s, `openVerifyModal` preserving `VERIFIED`/`REJECTED` while defaulting `PENDING` -> `VERIFIED`, Recruiter `Approve`/`Revoke` busy state, `Spinner`/`EmptyState` on all 3 tabs, responsive filter/modal grids, required-field guard).
- **Code Quality & `GEMINI.md` Compliance Assessment:**
  - `useToast()` returns `toast` directly (`<Theme>` provides toast support; zero `ToastProvider` imports; all error paths pass `type: 'error'`).
  - Icons wrapped in `<Icon icon={...} size="..." />` on `Button`, `IconButton`, and `EmptyState`; Lucide component references passed directly to `SideNavItem`.
  - All `Table<T>` row models in `frontend/src/types/index.ts` use `type` aliases (no `interface` passed to `Table<T>`); `<Table>` uses its native `TableScrollWrapper` inside `<Card>` (`min-width: 0`) rather than wrapping in `<ScrollableArea>`.
  - `Card` uses strictly `variant="default"` (or omitted) and `variant="muted"`; nullable `Selector`s pass `hasClear` (and non-nullable `LoginPage` `Account Role` omits it); `Badge` is strictly numeric (`5` usages across the codebase).
  - Independent Tech Lead re-check (`node .\node_modules\@astryxdesign\cli\clients\cli\bin\astryx.mjs doctor --built src`) confirmed `pass: 28, warn: 0, fail: 0, info: 9` (`186` Core imports across `13` files, `686` component uses, `1850` Core props checked, `0` source-purity findings).
  - QA artifacts (`tests/bugs.md`, `tests/test-report.md`, `tests/raw-*.txt`) and Director fix gate (`evidence/director-fix-gate.md`) confirm `BUG-1`, `BUG-2`, and `BUG-3` are **Fixed & Verified** with `21/21` executed checks passing (`npm run build` exit `0`, `doctor --built src` `0` warnings, `doctor --built dist` exit `0`, Django `check`/`makemigrations --check --dry-run`/`test` `16/16 OK`, and full isolated 4-role `APIClient` + edge-case matrices).
- **Delivery-Readiness Call (`T7`):**
  - **Code & Automated Scope Verdict:** **Accepted (`T5.1`–`T5.6` and `BUG-1`–`BUG-3` fixes accepted)**.
  - **Final Delivery Readiness Verdict:** **CONDITIONAL HOLD / NOT READY FOR FINAL DELIVERY SIGN-OFF UNTIL LIVE CHROME BROWSER GATE COMPLETES** — `21/21` automated/build/Astryx/API checks pass with `0` open defects, while `5/26` live browser cases (`TC-F4-01`..`TC-F4-04` and `TC-F6-04`: Light/Dark visual contrast, Recharts rendering, `1280x800` & `375x812` mobile overflow/drawer/focus checks, and live HTTP browser flow across all 4 roles) remain **Blocked** pending CEO/Chrome remote-debugging enablement outside the sandbox (`M3` -> `M4`).
