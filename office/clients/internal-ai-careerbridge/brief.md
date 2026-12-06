# Client Brief — AI CareerBridge (Internal Upgrade)

- **Date:** 2026-12-06
- **Taken by:** [Office Director / BDE]
- **Client contact:** CEO (Workspace Owner) — internal product
- **Business type:** Campus Placement & Career Readiness SaaS (`AI CareerBridge`, MCA Final Year Project)
- **Status:** Brief confirmed by CEO

## What the client wants
Full Software Office + Astryx UI/UX audit and upgrade of the existing `AI CareerBridge` full-stack application (`frontend/` built on React 19 + TypeScript + Astryx v0.7.18 + Django DRF `backend/`), resolving all Astryx compliance warnings, fixing any UI/UX consistency/accessibility/responsive rough edges across all pages, and validating the complete build and backend/frontend regression tests with independent QA.

## Must-have features (CEO-confirmed scope)
1. Fix all `npx astryx doctor --built src` warnings/findings (including replacing raw `<input type="file">` on `ResumeSkillsPage.tsx:280` with `@astryxdesign/core/FileInput` and addressing the `main.tsx` stylesheet purity finding cleanly without breaking Tailwind/Astryx styles).
2. Complete UI/UX and Astryx purity audit across all 10 pages (`LoginPage`, `DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `ResumeSkillsPage`, `AIStudioPage`, `ReportsNotificationsPage`, `AdminPortalPage`) and `AppLayout`, verifying responsive layouts, loading/error/empty states, dark/light mode tokens, and component consistency.
3. Preserve all existing security hardening (RBAC, academic verification banners & read-only institutional fields, recruiter approval gate) and API integrations cleanly.
4. Full verification: `npm run build`, `npx astryx doctor --built dist`, `npx astryx doctor --built src`, Django `check` / `makemigrations --check --dry-run` / `test`, and independent QA sign-off with saved evidence artifacts.

## Nice-to-have features
1. Improve drag-and-drop PDF resume feedback (`FileInput` `mode="dropzone"` or validation status) and empty-state clarity where helpful.

## Deadline
2026-12-06 (current sprint)

## Budget
Internal product sprint (no external billing)

## Existing assets
- Repository at `c:\Users\rajpu\Downloads\collage project` (`backend/`, `frontend/`, `README.md`, `GEMINI.md`)
- `@astryxdesign/core` v0.7.18, `@astryxdesign/theme-neutral` v0.7.18, `@astryxdesign/cli` v0.7.18

## Open questions for the client
- None (scope and Software Office workflow confirmed by CEO via prompt answers A1 & A2 on 2026-12-06).

## Next step
Product Manager to write `office/projects/ai-careerbridge-astryx-upgrade/prd.md` with testable acceptance criteria.
