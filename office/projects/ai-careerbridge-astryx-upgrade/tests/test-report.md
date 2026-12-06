# Test Report — AI CareerBridge Astryx v0.7.18 Upgrade

- **Build/version tested:** Retest (`T6-RETEST`) on working tree `2026-12-06` (`@astryxdesign/core` v0.7.18, `@astryxdesign/theme-neutral` v0.7.18, React 19.1, Django 6.0.11 / DRF 3.18.3)
- **Tester:** Independent QA Tester (Software Office)
- **Test dates:** `2026-12-06` to `2026-12-06`
- **Environment:**
  - Frontend build & Astryx CLI: Node v24.17.0, Vite v6.4.6 (`npm run build`), `@astryxdesign/cli` v0.7.18 (`astryx doctor --built src` and `--built dist`)
  - Backend CLI & Isolated Test DB: `backend\.venv\Scripts\python.exe`, Django `check`, `makemigrations --check --dry-run`, `manage.py test` (`file:memorydb_default`), isolated `APIClient` verification scripts
  - Live Browser / Localhost HTTP (`http://localhost:5173`, `127.0.0.1:8000`): **Blocked** inside sandbox (`400 Direct IP access is not allowed`, `403 Port 5173 not allowed for HTTP`)

---

## Summary (actual executed results)

| Total cases | Passed | Failed | Blocked |
|---|---|---|---|
| 26 | 21 | 0 | 5 |

*(Counts correspond strictly to the 26 test cases defined in `tests/test-plan.md` after `T6-RETEST`. No estimated or unexecuted passes are reported.)*

---

## Results by feature

| PRD feature | Cases | Passed | Failed | Blocked | Notes |
|---|---|---|---|---|---|
| F1 — Resolve `astryx doctor --built src` warnings | 3 | 3 | 0 | 0 | Retest `npm run build` (`0`, `24.74s`); `node .../astryx.mjs doctor --built src` -> `pass: 28, warn: 0, fail: 0`; `npx astryx doctor --built src` -> `pass: 27, warn: 1 (env cli-on-path), fail: 0`. |
| F2 — Astryx component & layout compliance (10 pages + `AppLayout`) | 4 | 4 | 0 | 0 | Retest static audit (`raw-static-audit.txt`) found 0 raw `<div>`/`<span>`/`<input>`/`<button>`/`<label>`, 0 hex/rgba/`style={{}}`/`className=`, `Badge` strictly numeric (`5` usages), `Card` only `default`/`muted`, nullable `Selector`s have `hasClear`. |
| F3 — Consistent loading, empty, error & modal states | 4 | 4 | 0 | 0 | All primary data panels implement `Spinner`, `EmptyState`, `Banner status="error"` (`extractApiError`), `DialogHeader`, and `Button` `isLoading` double-submit protection (`Button.js`); `downloadAuthenticatedBlob` now unwraps `Blob` JSON/text error payloads (`client.ts:87-105`). |
| F4 — Responsive ergonomics, accessibility & Light/Dark fidelity | 4 | 0 | 0 | 4 | Static `Grid minWidth`, `Table.js` `TableScrollWrapper`, `TopNav.js` mobile CSS, `label` props, and `lib/chartTheme.ts` CSS vars verified; live browser DOM/theme checks at `1280x800` and `375x812` remain **Blocked** by sandbox HTTP/Chrome remote-debugging restriction (`Port 5173 not allowed`). |
| F5 — Security, RBAC, verification & workflow contracts | 4 | 4 | 0 | 0 | Retest (`raw-api-matrix.txt`, `raw-edge-cases.txt`, `raw-backend-checks.txt`): `TC-F5-01` now **Passed** after `BUG-1` fix (`ReportsNotificationsPage` `!isRecruiter` guard + `client.ts` blob error unwrap); `BUG-2` (`DashboardPage`/`JobsPage` request details) & `BUG-3` (`CompaniesPage` `refreshMe()`) verified fixed. |
| F6 — Build, Astryx doctor & backend regression gate | 4 | 3 | 0 | 1 | Retest: `npm run build` (`0`), `doctor --built src` (`0`), `doctor --built dist` (`0`), `manage.py check` (`0`), `makemigrations --check --dry-run` (`0`), `manage.py test` (`16/16 OK` in 33.586s) all passed. `TC-F6-04` live server HTTP/browser gate remains **Blocked** in sandbox (`127.0.0.1:8000` / `localhost:5173` HTTP blocked); API contracts verified via isolated `APIClient`. |
| F7 — Enhanced PDF resume dropzone & validation (Should) | 1 | 1 | 0 | 0 | `FileInput mode="dropzone"` + client & server `.pdf` / 5 MB validation + blank submit guard + auto title pre-fill verified (`EDGE-03`–`05`). |
| F8 — AI Studio pre-run guidance & edge-case polish (Should) | 1 | 1 | 0 | 0 | Pre-run `EmptyState`s, custom `career_goal` `Selector` merge, tab switch `aiError` reset, blank `Send` disable + `EDGE-06` (`400`), `ScrollableArea` chat verified (`RETEST-06`). |
| F9 — Admin verification & withdrawal clarity (Should) | 1 | 1 | 0 | 0 | `Withdraw` pending state + `EDGE-08` duplicate withdraw block (`400`); `AdminPortalPage` `openVerifyModal` preserves `VERIFIED`/`REJECTED` & defaults `PENDING` -> `VERIFIED`; recruiter button pending state verified. |

---

## Bugs found

| ID | Severity | Summary | Status |
|---|---|---|---|
| BUG-1 | Medium | Recruiter clicking `Student Readiness PDF` on `ReportsNotificationsPage` failed with HTTP 400 (`student_id` missing) and generic toast fallback | Fixed & Verified |
| BUG-2 | Low | Unverified student warning banners on `DashboardPage` and `JobsPage` omitted submitted request details (`requested_*`) | Fixed & Verified |
| BUG-3 | Low | Unlinked recruiter adding a company on `CompaniesPage` did not call `refreshMe()`, leaving `recruiterProfile.company` stale until reload | Fixed & Verified |

Full bug details with reproduction steps and retest verification: `office/projects/ai-careerbridge-astryx-upgrade/tests/bugs.md`

---

## Raw Output Evidence Files

- `office/projects/ai-careerbridge-astryx-upgrade/tests/test-plan.md`
- `office/projects/ai-careerbridge-astryx-upgrade/tests/bugs.md`
- `office/projects/ai-careerbridge-astryx-upgrade/tests/raw-frontend-checks.txt` (`T6-RETEST` `npm run build`, `astryx doctor --built src`, `astryx doctor --built dist`)
- `office/projects/ai-careerbridge-astryx-upgrade/tests/raw-static-audit.txt` (`T6-RETEST` regex scan across `frontend/src/`)
- `office/projects/ai-careerbridge-astryx-upgrade/tests/raw-backend-checks.txt` (`T6-RETEST` `manage.py check`, `makemigrations --check --dry-run`, `manage.py test` 16/16)
- `office/projects/ai-careerbridge-astryx-upgrade/tests/raw-api-matrix.txt` (`T6-RETEST` 4-role `APIClient` RBAC, exports, `BUG-1`/`BUG-2`/`BUG-3` regression, filters, AI tools)
- `office/projects/ai-careerbridge-astryx-upgrade/tests/raw-edge-cases.txt` (`T6-RETEST` unverified apply block, >5 MB/non-PDF rejection, blank chat, withdraw, recruiter approval gate)
- `office/projects/ai-careerbridge-astryx-upgrade/tests/raw-runtime-verify.txt` (Vite + Django startup & sandbox HTTP block record)

---

## Regression check

After the developer fixes for `BUG-1`, `BUG-2`, and `BUG-3` landed:
- Inspected modified source files (`frontend/src/api/client.ts`, `frontend/src/pages/ReportsNotificationsPage.tsx`, `frontend/src/pages/DashboardPage.tsx`, `frontend/src/pages/JobsPage.tsx`, `frontend/src/pages/CompaniesPage.tsx`).
- Re-executed `npm run build` (exit `0`), `astryx doctor --built src` (`28 pass, 0 warn, 0 fail`), `npx astryx doctor --built dist` (`26 pass, 1 env cli-on-path warn, 0 fail`), full regex static scan across `frontend/src/`, `manage.py check`, `makemigrations --check --dry-run`, `manage.py test` (`16/16 OK`), and isolated `APIClient` matrix + edge-case suites (`RETEST-01`–`06` and `EDGE-01`–`09`, all passing).

---

## Recommendation

**NO-GO for final delivery sign-off (Blocked on Unsandboxed Live Browser Gate — `0` Failures, `0` Open Bugs in Executed Scope)** — All 21 executed test cases passed (`0` failed) and all 3 reported bugs (`BUG-1`, `BUG-2`, `BUG-3`) are **Fixed & Verified** across source, build, Astryx doctor, Django tests, and isolated `APIClient` checks. However, **5 test cases (`TC-F4-01`..`TC-F4-04` and `TC-F6-04`) remain Blocked** because the sandbox blocks localhost HTTP requests (`127.0.0.1:8000` / `localhost:5173`), leaving live browser verification across all 4 roles, Light/Dark modes, and `1280x800`/`375x812` viewports (required by PRD F6.4 and `GEMINI.md`) pending execution outside the sandbox.
