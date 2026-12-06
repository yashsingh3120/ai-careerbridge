# UI/UX Design Audit & Specification — AI CareerBridge Astryx v0.7.18 Upgrade

- **Project:** `ai-careerbridge-astryx-upgrade`
- **Role:** UI/UX Designer (Task `T3`)
- **Date:** 2026-12-06
- **Inputs Reviewed:**
  - `office/projects/ai-careerbridge-astryx-upgrade/prd.md` (`F1`–`F9`, `OQ-2`)
  - `office/projects/ai-careerbridge-astryx-upgrade/evidence/baseline-doctor.md`
  - `frontend/AGENTS.md`, `GEMINI.md`, `frontend/astryx-themes.ts`, `frontend/package.json`
  - `frontend/src/main.tsx`, `frontend/src/globals.css`, `frontend/src/App.tsx`, `frontend/src/components/AppLayout.tsx`
  - All 10 pages under `frontend/src/pages/`
  - `@astryxdesign/core@0.7.18` type contracts under `frontend/node_modules/@astryxdesign/core/dist/` and `@astryxdesign/theme-neutral@0.7.18` CSS tokens (`dist/theme.css`, `dist/astryx.css`).

> **Labeling Note:** This document is a pre-build UI/UX audit and component specification (`design/` artifact) — not a built product. All component prop names and CSS token references below are verified directly against `@astryxdesign/core@0.7.18` `.d.ts` contracts and compiled CSS.

---

## 1. Resolution of Open Question `OQ-2` & Standardized UI Patterns

### 1.1 `OQ-2` Decision: `ResumeSkillsPage` PDF Dropzone + Text-Paste Fallback
**Decision:** Replace the raw `<input type="file" accept=".pdf" onChange={handleFileChange} />` (`frontend/src/pages/ResumeSkillsPage.tsx:280`) with `@astryxdesign/core/FileInput` configured in **`mode="dropzone"`**, paired with inline helper text (`description`), client-side 5 MB / `.pdf` validation (`maxSize={5 * 1024 * 1024}`, `accept=".pdf"`), automatic `Resume Title` suggestion, and the existing optional `TextArea` paste fallback directly below it inside the `<VStack gap={4}>` card body.

**Exact `@astryxdesign/core/FileInput` Prop Contract (`dist/FileInput/FileInput.d.ts`):**
- `label="Upload Resume PDF"`
- `value={resumeFile}` (`File | null`)
- `onChange={handleFileChange}` — normalizes `(files: File | File[] | null) => void` via `const file = Array.isArray(files) ? (files[0] ?? null) : files;`
- `mode="dropzone"`
- `accept=".pdf"`
- `maxSize={5 * 1024 * 1024}` (5 MB, matching backend PDF limit)
- `isOptional` (because text-only paste fallback via `TextArea` remains supported)
- `isLoading={uploadResume.isPending}`
- `width="100%"`
- `description="Drag and drop a PDF file here or click to browse (max 5 MB). Parsed automatically via PyMuPDF."`
- `placeholder="Drop your PDF resume here, or click to select (.pdf, max 5 MB)"`
- `status={fileInputStatus}` (`{ type: 'error', message: string } | undefined`)
- `statusVariant="detached"` (dropzone default; renders validation message cleanly below the dashed surface)

**Interaction & Validation Flow (`F1.1`, `F7.1`–`F7.3`):**
1. **Default state:** `FileInput` (`mode="dropzone"`) renders above `TextArea` (`label="Or Paste Resume Text Directly"`). `Resume Title` starts as `'MCA_2026_Resume'` (or student's edited value).
2. **File selection / drop:**
   - Reject non-PDF extension (if `file && !file.name.toLowerCase().endsWith('.pdf')`) or oversized file (`file.size > 5 * 1024 * 1024`) immediately: clear `resumeFile` to `null` and set `fileInputStatus` to `{ type: 'error', message: 'Only PDF files up to 5 MB are allowed.' }`.
   - On valid PDF selection: clear `fileInputStatus` and `uploadError`; set `resumeFile(file)`; if `!resumeTitle.trim() || resumeTitle === 'MCA_2026_Resume'`, auto-fill `resumeTitle` with `file.name.replace(/\.pdf$/i, '')` so the title is readable while remaining editable.
3. **Pre-submit guard on `Upload & Parse Resume` (`Button`):**
   - If `!resumeTitle.trim()`: set `uploadError('Please provide a resume title.')` and do not call `uploadResume.mutate()`.
   - If `!resumeFile && !resumeText.trim()`: set `uploadError('Select a PDF resume file or paste resume text before uploading.')` and set `fileInputStatus({ type: 'error', message: 'Select a PDF file or paste text below.' })` without firing a failing API call.
4. **Pending & Success/Error states:**
   - While `uploadResume.isPending`: `FileInput` shows `isLoading`, submit `Button` shows `isLoading={uploadResume.isPending}` (`Upload & Parse Resume`).
   - On success: reset `resumeFile(null)`, `resumeText('')`, `uploadError(null)`, `fileInputStatus(undefined)`, refresh `my-resumes`, and show success toast.
   - On API error: render `<Banner status="error" role="alert" title="Upload Validation Failed" description={uploadError} />` plus error toast.

---

### 1.2 Standardized Loading (`Spinner`), Empty (`EmptyState`), Error (`Banner`), and Modal (`DialogHeader`) Specs

| Pattern | When to Use | Exact Astryx Component & Props (Verified `.d.ts`) | Placement / Rules |
|---|---|---|---|
| **Loading — Page / Full Viewport** | `App.tsx` session check (`ProtectedRoutes`, `PublicOnlyRoute`) | `<Center minHeight="100dvh" padding={8}><Spinner size="lg" label="Loading AI CareerBridge workspace..." /></Center>` | Replaces bare `<Text>` or `null` flash during auth bootstrap. |
| **Loading — Card / Table / Grid** | Primary queries (`DashboardPage`, `JobsPage`, `DrivesPage`, `CompaniesPage`, `ApplicationsPage`, `ResumeSkillsPage`, `ReportsNotificationsPage`, `AdminPortalPage`, `AIStudioPage` pending runs) | `<Center padding={6}><Spinner size="md" label="Loading <entity>..." /></Center>` (or `size="lg"` in full-width page lists like `JobsPage`) | Inside `Card` (for table/list panels) or full-width container (for card grids). For fixed-height chart boxes (`250px`/`260px`), use `<Center height={250}><Spinner size="md" label="Loading chart data..." /></Center>`. |
| **Empty — List / Table / Grid** | `data.length === 0` after load completes without error (both unfiltered and filtered/searched 0 results) | `<EmptyState icon={<Icon icon={ContextIcon} size="lg" />} title="..." description="..." headingLevel={4} actions={...} />` | If search/filter is active, `actions` MUST include `<Button label="Clear Filters" variant="secondary" size="sm" onClick={clearFilters} />`. If user can create (e.g. Officer on `DrivesPage`), include primary CTA when unfiltered. |
| **Empty — Compact Card / Chart / Inbox** | Constrained regions (Recharts containers, `Saved Resumes`, `Notifications Inbox`, `Technical Skills`, `AIStudioPage` pre-run & 0-match cards) | `<EmptyState icon={<Icon icon={ContextIcon} size="md" />} title="..." description="..." headingLevel={4} isCompact actions={...} />` | `isCompact` reduces vertical footprint and stacks actions cleanly on narrow cards. |
| **Error — Query Failure** | Any `isError` state on any query (including secondary tabs/tables like `Interviews`, `Recruiters`, `System Users`, `Dashboard` jobs/apps, `Resumes`) | `<Banner status="error" role="alert" title="Unable to load <entity>" description={extractApiError(err, fallback)} endContent={<Button label="Retry" variant="ghost" size="sm" onClick={() => refetch()} />} />` | Place at top of section/card or page alert region; never silently swallow query failures. |
| **Error — Secondary Mutation / Download** | `removeSkill`, `setPrimaryMutation`, `markRead`, `markAllRead`, `addSkill`, `downloadAuthenticatedBlob` | `toast({ type: 'error', body: extractApiError(err, fallback), uniqueID: '...' })` | Never omit `type: 'error'` (fix `ResumeSkillsPage:92`!), and wrap `downloadAuthenticatedBlob` in `try/catch` with button busy state. |
| **Modal Dialogs** | All 7 dialogs (`JobsPage` x2, `DrivesPage` x1, `CompaniesPage` x1, `ApplicationsPage` x2, `AdminPortalPage` x1) | `<Dialog isOpen={...} onOpenChange={handleClose} width={480 \| 520 \| 540} purpose="form"><DialogHeader title="..." subtitle="..." onOpenChange={handleClose} hasDivider /><VStack gap={4} padding={4}>...</VStack></Dialog>` | `DialogHeader` provides `h2` autofocus + `aria-labelledby` + accessible close `IconButton`. Never use raw `<Heading level={3}>` as a substitute for `DialogHeader`. Disable submit when required fields are blank and show `isLoading={mutation.isPending}`; disable `Cancel` / block close while `isPending` or prevent duplicate submits. |

> **Verified Astryx Component Contract Notes (No Invented Props):**
> - `Spinner`: `size?: 'sm' | 'md' | 'lg' | 'xl'`, `shade?: 'default' | 'onMedia' | 'subtle' | 'inherit'`, `label?: ReactNode`.
> - `EmptyState`: `title: string`, `description?: string`, `icon?: ReactNode`, `actions?: ReactNode`, `headingLevel?: 1|2|3|4|5|6`, `isCompact?: boolean`.
> - `Banner`: `status: 'info' | 'warning' | 'error' | 'success'`, `title: ReactNode`, `description?: ReactNode`, `endContent?: ReactNode`, `role="alert"` (supported via `BaseProps`).
> - `DialogHeader`: `title: ReactNode`, `subtitle?: ReactNode`, `onOpenChange?: (isOpen: boolean) => unknown`, `hasDivider?: boolean`.
> - `ScrollableArea`: `axis?: 'block' | 'inline' | 'both'`, `label: string`, `height?: SizeValue`, `minHeight?: SizeValue`, `maxWidth?: SizeValue`, `overscroll?: 'allow' | 'contain' | 'none'`, `padding?: SpacingStep` (Note: `ScrollableArea` has `height` and `minHeight`, **not** `maxHeight`).
> - `Selector`: When `hasClear` is `true`, `value` is `string | null` and `onChange` is `(value: string | null) => void`. When a field is required and cannot be cleared to `null` (e.g. `LoginPage` `Account Role`), omit `hasClear` and type `value` as `string`.

---

## 2. Page-by-Page Audit Matrix (`AppLayout`, Entry Shell, and All 10 Pages)

### 2.0 Entry Shell & Navigation (`main.tsx`, `globals.css`, `App.tsx`, `AppLayout.tsx`)

| File & Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `frontend/src/main.tsx:1` & `globals.css:1-16` | `F1.2`, `F1.3` | Imports `./globals.css`, triggering `astryx doctor --built src` stylesheet purity warning (`main.tsx:1`). | Tech Lead resolves `OQ-1` entry CSS import pattern in `main.tsx` while preserving `@astryxdesign/core/reset.css`, `@astryxdesign/core/astryx.css`, `@astryxdesign/theme-neutral/theme.css`, and full-viewport `100%`/`100dvh` height so `AppShell height="fill"` never collapses or double-scrolls. |
| `frontend/src/App.tsx:54-60` | `F3.1` | `ProtectedRoutes` loading renders bare `<Center padding={10}><Text type="body">Loading AI CareerBridge workspace...</Text></Center>`. | Render `<Center minHeight="100dvh" padding={10}><Spinner size="lg" label="Loading AI CareerBridge workspace..." /></Center>`. |
| `frontend/src/App.tsx:107-109` | `F3.1` | `PublicOnlyRoute` returns `null` while `isLoading`, causing a blank screen flash on hard reload of `/login`. | Render `<Center minHeight="100dvh" padding={10}><Spinner size="lg" label="Checking session..." /></Center>`. |
| `frontend/src/components/AppLayout.tsx:66-68` | `F4.1` | `contentPadding={6}` (`24px` inset) leaves only `327px` on `375px` mobile, tightening nested `Card` forms. | Keep `AppShell height="fill"` and change `contentPadding={4}` (`16px`, matching Astryx `AppShell.d.ts` guidance for forms/pages) — or keep `6` only if all inner cards/grids adapt cleanly; `contentPadding={4}` yields `343px` usable width on `375px` mobile. |
| `frontend/src/components/AppLayout.tsx:78-109` | `F4.1`, `F4.3` | `TopNav` `endContent` packs 6 elements (`Token` role, Bell `IconButton`, `Badge`, Theme `IconButton`, `Text` full name, `Button` Logout) in a single non-wrapping `HStack gap={2}`. At `375px` mobile alongside the mobile menu toggle and `"AI CareerBridge"` heading, this overflows/clips horizontally. | Keep `TopNav` `endContent` compact across viewports: (1) Keep Bell `IconButton` (`label="Notifications"`), unread `<Badge label={unreadCount} variant="info" />` (numeric count only — `F2.2`), Theme `IconButton`, and `Logout` `<Button size="sm" ... />` (or `IconButton` on compact/wrap); (2) Render full `user?.full_name \|\| user?.username` + role `<Token label={role.replace('_', ' ')} size="sm" />` inside `<SideNav footer={...}>` (or hide full name below `md` via token-safe layout / `Text maxLines={1}` + `wrap="wrap"` on `HStack`) so `TopNav` never clips or causes horizontal overflow at `375x812`. |
| `frontend/src/components/AppLayout.tsx:113-181` | `F4.1`, `F5.1` | `SideNav collapsible` + `SideNavSection` + `SideNavItem` passes Lucide component references directly (`icon={LayoutDashboard}`) and `endContent={<Badge label={unreadCount} />}`. | **Compliant — preserve.** Verify `AppShell` auto-generated mobile drawer opens cleanly at `375x812` and displays all role-permitted routes. Add `<SideNav>` `footer` user summary card/stack showing user name + role `Token` so mobile & collapsed-rail users always see active identity/role. |

---

### 2.1 `LoginPage.tsx` (`frontend/src/pages/LoginPage.tsx`, 303 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `127` | `F4.1` | `<Center padding={6} role="main">` has no `minHeight`, leaving the card pinned near top on `1280x800` desktop. | Add `minHeight="100dvh"` to `<Center padding={4} minHeight="100dvh" role="main">` (aligns both vertically and horizontally while scrolling cleanly if registration form grows on `375x812`). |
| `141-144` | `F3.4`, `F8.3` | `<TabList value={mode} onChange={setMode} layout="fill">` does not clear stale `error` / `infoNotice` banners when switching between `Sign In` and `Create Account`. | Use `onChange={nextMode => { setMode(nextMode); setError(null); setInfoNotice(null); }}`. |
| `184`, `227`, `280` | `F4.1` | Fixed `<Grid columns={2} gap={3}>` (name fields, requested roll/dept) and `<Grid columns={2} gap={2}>` (4 demo login buttons) stay 2-column even inside a `~295px` mobile card, causing tight inputs and wrapped/clipped button labels (`Placement Officer`, `Recruiter (Razorpay)`). | Replace fixed `columns={2}` with responsive `<Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>` (and `minWidth: 160` for demo buttons). Renders 2 columns on desktop `480px` container and stacks to 1 column cleanly on `375px` mobile. |
| `210-219` | `F2.3`, `F3.4` | `<Selector label="Account Role" value={regRole} onChange={v => setRegRole(v ?? 'STUDENT')} hasClear ... />` uses `hasClear` on a required non-nullable role field (`regRole: string`). | Remove `hasClear` so `Account Role` uses `SelectorPropsNonClearable` (`value={regRole}`, `onChange={setRegRole}`), preventing an accidental empty/cleared selection state. |
| `157-179`, `185-267`, `281-289` | `F3.4` | Demo quick-login buttons (`lines 281-289`) do not pass `isDisabled={submitting}`; rapid clicks during sign-in can trigger concurrent login requests. | Add `isDisabled={submitting}` on every demo quick-login `<Button>` and keep `isLoading={submitting}` on active submit buttons; guard `handleLogin`/`handleQuickLogin`/`handleRegister` with `if (submitting) return;`. |
| `150-152`, `222-226` | `F5.3` | Student academic verification warning banner & Recruiter "Approval Required" info banner. | **Preserve verbatim.** |

---

### 2.2 `DashboardPage.tsx` (`frontend/src/pages/DashboardPage.tsx`, 352 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `32-38`, `273-309` | `F2.4`, `F4.4` | `CHART_COLORS` and `CartesianGrid` include raw hex fallbacks (`#0171E3`, `rgba(5, 54, 89, 0.12)`). Recharts `<XAxis>`, `<YAxis>`, `<Tooltip>`, and `<Pie label>` use unstyled defaults that fail Dark mode contrast. | Remove all raw hexes; use pure Astryx CSS tokens (`var(--color-data-categorical-blue)`, etc.) and apply full Light/Dark Recharts theming spec (Section 3). |
| `55-63`, `321-348` | `F3.1`, `F3.2`, `F3.3` | `jobs` and `applications` queries omit `isLoading`, `isError`, `error`, and `refetch`. Empty datasets render bare empty `<Table>` headers without `<EmptyState>`. | Destructure loading/error states for both queries; inside `Top Open Roles` and `Recent Applications` `Card`s, show `<Center padding={5}><Spinner size="md" label="..." /></Center>` when loading, `<Banner status="error" role="alert" ... />` on error, and `<EmptyState isCompact ... />` when empty. |
| `169-173` | `F3.1` | `loadingAnalytics` renders plain `<Text>` (`Loading dashboard metrics...`) instead of `<Spinner>`. | Replace with `<Center padding={4}><Spinner size="md" label="Loading dashboard metrics..." /></Center>`. |
| `146-156`, `188-200` | `F3.3` | `downloadAuthenticatedBlob` buttons (`Download Placement PDF`, `Readiness PDF`) have no `try/catch` error toast or busy state. | Wrap downloads in async handler with `downloadingKey` (`isLoading`) and `catch (err)` -> `toast({ type: 'error', body: extractApiError(err, 'Failed to download PDF report.'), uniqueID: 'dash-pdf-err' })`. |
| `268-312` | `F3.1`, `F3.2`, `F4.1` | Charts render blank SVG when `loadingAnalytics` or when `department_stats` / `application_pipeline` is empty (`[]`). Also `minWidth: 340` on `Grid` can feel tight on `375px` mobile (`327px`/`343px`). | Use `minWidth: 280` on both `Grid`s (`lines 268, 314`). Inside chart cards, show `<Center height={250}><Spinner size="md" label="Loading chart..." /></Center>` while loading and `<EmptyState isCompact ... />` when data length is `0`. |
| `321-326`, `341-346` | `F4.2` | Wide `<Table>` inside `Grid` `Card` on `375px` mobile can push grid track beyond viewport if grid item `min-width` isn't bounded. | Ensure table `Card` wraps `<Table>` inside `<ScrollableArea axis="inline" label="Top open roles table">` (or verify `Table`'s internal scroll wrapper does not expand parent `Grid` track past `100%`; see Section 4). |
| `175-202` | `F5.2` | Unverified Student warning `Banner` (`!studentProfile.is_academic_verified`) and Student `Placement Status` info `Banner` with `Readiness PDF`. | **Preserve completely.** |

---

### 2.3 `JobsPage.tsx` (`frontend/src/pages/JobsPage.tsx`, 379 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `31` | `F2.3` | `typeFilter` initialized as `''` instead of `null` while `Selector` uses `hasClear`. | Initialize `useState<string | null>(null)` so cleared and initial states match `SelectorPropsClearable`. |
| `200-204` | `F3.1` | `loadingJobs` renders plain `<Text>` (`Loading job openings...`). | Replace with `<Center padding={8}><Spinner size="lg" label="Loading job openings..." /></Center>`. |
| `204-263` | `F3.2` | When `jobs.length === 0` (initial or filtered), renders an empty `<Grid>` (blank white/dark void). | Render `<Card padding={6}><EmptyState icon={<Icon icon={Briefcase} size="lg" />} title="No matching job openings" description={search \|\| typeFilter ? 'Try adjusting or clearing your search and job type filters.' : 'No open campus roles are available right now.'} actions={search \|\| typeFilter ? <Button label="Clear Filters" variant="secondary" onClick={() => { setSearch(''); setTypeFilter(null); }} /> : undefined} /></Card>`. |
| `205` | `F4.1` | `minWidth: 340` in `<Grid columns={{ minWidth: 340, max: 2, repeat: 'fit' }}>` is slightly wider than `375px` inner container (`343px`/`327px`). | Change to `minWidth: 280` (`columns={{ minWidth: 280, max: 2, repeat: 'fit' }}`). |
| `265-308` | `F3.4` | Apply `Dialog` has `DialogHeader`, good! However, `selectedResumeId` is not initialized to primary resume on open, and `Cancel` is not disabled while `applyMutation.isPending`. | When opening Apply dialog, preselect primary resume if available (`resumes.find(r => r.is_primary)?.id`) or reset cleanly on close; disable `Cancel` during `applyMutation.isPending`. |
| `310-376` | `F3.4`, `F4.1`, `F5.1` | Create Job `Dialog` uses fixed `<Grid columns={2}>` (`314, 355`) and `<Grid columns={3}>` (`343`) — `columns={3}` crushes 3 `NumberInput`s on `375px` mobile! Also `Publish Job` has no client-side guard for missing `title` or `companyId` (for non-recruiters). | Replace `columns={2}` with `columns={{ minWidth: 180, max: 2, repeat: 'fit' }}` and `columns={3}` with `columns={{ minWidth: 140, max: 3, repeat: 'fit' }}`. Guard `Publish Job` with `isDisabled={!title.trim() \|\| (!isRecruiter && !companyId) \|\| createJobMutation.isPending}`. Keep `isRecruiter` company `TextInput` strictly `isReadOnly` (`line 320`, `F5.1`). |
| `161-167`, `229-258` | `F5.2` | Pending verification warning `Banner`, per-job `Eligibility Check` `Banner`, and `Apply Now` `isDisabled={job.has_applied \|\| !job.eligibility?.is_eligible}`. | **Preserve completely.** |

---

### 2.4 `DrivesPage.tsx` (`frontend/src/pages/DrivesPage.tsx`, 204 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `145-151` | `F3.1` | `loadingDrives` renders plain `<Text>`. | Replace with `<Center padding={6}><Spinner size="md" label="Loading placement drives..." /></Center>`. |
| `150` | `F3.2` | Empty `drives` array renders empty `<Table>` with no `<EmptyState>`. | Render `<EmptyState icon={<Icon icon={CalendarClock} size="lg" />} title="No placement drives scheduled" description={isOfficer ? 'Schedule a campus placement drive to notify eligible students.' : 'No upcoming campus drives have been published yet.'} actions={isOfficer ? <Button label="Schedule Drive" variant="primary" icon={<Icon icon={Plus} size="sm" />} onClick={() => setDialogOpen(true)} /> : undefined} />`. |
| `154-201` | `F3.4` | **Missing `DialogHeader`!** Line 156 uses raw `<Heading level={3}>Schedule Placement Drive</Heading>` without an accessible close button or `Dialog` `aria-labelledby` link. | Import `DialogHeader` from `@astryxdesign/core/Dialog` and add `<DialogHeader title="Schedule Placement Drive" onOpenChange={open => !createDrive.isPending && setDialogOpen(open)} hasDivider />`. |
| `165`, `179` | `F4.1` | Fixed `<Grid columns={2} gap={3}>` inside modal. | Replace with `<Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>`. |
| `193-199` | `F3.4` | `Publish Drive` allows submit when `title` is empty or `companyId` is `null` (`Number(null)` -> `0`). | Add `isDisabled={!title.trim() \|\| !companyId \|\| !driveDate.trim() \|\| createDrive.isPending}` and disable `Cancel` while `createDrive.isPending`. |
| `104`, `126-133` | `F2.2`, `F5.1` | `<Badge label={row.jobs_count} />` (numeric count) and `isOfficer` gating on `Schedule Drive`. | **Preserve completely.** |

---

### 2.5 `CompaniesPage.tsx` (`frontend/src/pages/CompaniesPage.tsx`, 206 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `33` | `F2.3` | `tierFilter` initialized as `''` instead of `null`. | Initialize `useState<string | null>(null)`. |
| `156-162` | `F3.1` | `loadingCompanies` renders plain `<Text>`. | Replace with `<Center padding={6}><Spinner size="md" label="Loading companies..." /></Center>`. |
| `161` | `F3.2` | Empty `companies` array renders empty `<Table>` with no `<EmptyState>`. | Render `<EmptyState icon={<Icon icon={Building2} size="lg" />} title="No partner companies found" description={search \|\| tierFilter ? 'Try clearing your search or tier filter.' : 'Register a campus hiring partner to begin posting roles.'} actions={search \|\| tierFilter ? <Button label="Clear Filters" variant="secondary" onClick={() => { setSearch(''); setTierFilter(null); }} /> : canManage ? <Button label="Add Company" variant="primary" onClick={() => setDialogOpen(true)} /> : undefined} />`. |
| `165-203` | `F3.4` | **Missing `DialogHeader`!** Line 167 uses raw `<Heading level={3}>Register Hiring Partner</Heading>` without an accessible close button or `DialogHeader`. | Import `DialogHeader` from `@astryxdesign/core/Dialog` and add `<DialogHeader title="Register Hiring Partner" onOpenChange={open => !createMutation.isPending && setDialogOpen(open)} hasDivider />`. |
| `169`, `173` | `F4.1` | Fixed `<Grid columns={2} gap={3}>` inside modal. | Replace with `<Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>`. |
| `195-201` | `F3.4` | `Save Company` allows submit when `name` is empty. | Add `isDisabled={!name.trim() \|\| createMutation.isPending}` and disable `Cancel` while `createMutation.isPending`. |
| `27-30`, `98` | `F2.2`, `F5.1` | `canManage` role/unlinked-recruiter check and `<Badge label={row.open_jobs_count} />`. | **Preserve completely.** |

---

### 2.6 `ApplicationsPage.tsx` (`frontend/src/pages/ApplicationsPage.tsx`, 369 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `39` | `F2.3` | `statusFilter` initialized as `''` instead of `null`. | Initialize `useState<string | null>(null)`. |
| `65-68`, `269-277` | `F3.1`, `F3.2`, `F3.3` | `interviews` query omits `isLoading`, `isError`, `error`, and `refetch`; card shows blank table on load/error/empty. | Destructure `isLoading: loadingInterviews`, `isError: interviewsError`, `error: interviewsErrObj`; render `<Banner status="error" role="alert" ... />` on error, `<Center padding={5}><Spinner size="md" label="Loading interviews..." /></Center>` while loading, and `<EmptyState isCompact icon={<Icon icon={Calendar} size="md" />} title="No interviews scheduled" description="Scheduled interview rounds will appear here." />` when `interviews.length === 0`. |
| `259-265` | `F3.1`, `F3.2` | `loadingApps` uses plain `<Text>`, and empty `applications` renders blank `<Table>`. | Show `<Center padding={5}><Spinner size="md" label="Loading applications..." /></Center>` while loading, and `<EmptyState isCompact icon={<Icon icon={UserCheck} size="md" />} title="No applications found" description={statusFilter ? 'No applications match the selected status.' : 'Applications will appear here once submitted.'} actions={statusFilter ? <Button label="Clear Filter" variant="secondary" size="sm" onClick={() => setStatusFilter(null)} /> : undefined} />` when empty. |
| `188-193` | `F9.1`, `F3.4` | `Withdraw` button has no busy/disabled state during `withdrawMutation`, allowing duplicate withdraw calls. | Add `isLoading={withdrawMutation.isPending && withdrawMutation.variables === row.id}` and `isDisabled={withdrawMutation.isPending}` on the `Withdraw` `<Button>`. |
| `238-245` | `F4.1` | `Selector width={220}` in header `HStack` works with `wrap="wrap"`, though on `375px` mobile full-width feels cleaner. | Use `width={240}` (fits within `343px` mobile width cleanly with `wrap="wrap"`). |
| `279-366` | `F3.4`, `F4.1` | Both dialogs already use `DialogHeader`! However, `Schedule Interview` dialog (`line 339`) uses fixed `<Grid columns={2}>` and `Save Status` / `Schedule Interview` buttons lack blank-field guards (`nextStatus`, `scheduledAt`, `venueOrLink`, `interviewer`). | Change `columns={2}` (`line 339`) to `columns={{ minWidth: 180, max: 2, repeat: 'fit' }}`. Add `isDisabled={!nextStatus \|\| updateStatusMutation.isPending}` on `Save Status`, and `isDisabled={!scheduledAt.trim() \|\| !venueOrLink.trim() \|\| !interviewer.trim() \|\| scheduleInterviewMutation.isPending}` on `Schedule Interview`. |

---

### 2.7 `ResumeSkillsPage.tsx` (`frontend/src/pages/ResumeSkillsPage.tsx`, 347 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `1`, `144-150`, `280` | `F1.1`, `F7.1`–`F7.3`, `OQ-2` | Raw `<input type="file" accept=".pdf" onChange={handleFileChange} />` triggers `astryx doctor --built src` purity warning (`ResumeSkillsPage.tsx:280`). No 5 MB / `.pdf` pre-upload feedback or empty-payload guard. | Remove `ChangeEvent` import; replace `<input>` with `@astryxdesign/core/FileInput` (`mode="dropzone"`, `accept=".pdf"`, `maxSize={5 * 1024 * 1024}`, controlled `value`/`onChange`, `status`, `statusVariant="detached"`, `isLoading`, `isOptional`, `width="100%"`) per Section 1.1. |
| `49-57` | `F3.3` | `resumes` query omits `isError` / `error`. | Destructure `isError: resumesError`, `error: resumesErrObj`; display `<Banner status="error" role="alert" title="Unable to load resumes" description={extractApiError(resumesErrObj, 'Failed to fetch saved resumes.')} />`. |
| `91-93`, `96-102`, `136-142` | `F3.3` | `addSkill.onError` omits `type: 'error'`. `removeSkill` and `setPrimaryMutation` have NO `onError` handlers and fail silently. | Add `type: 'error'` to `addSkill.onError`. Add `onError` handlers with `toast({ type: 'error', body: extractApiError(err, ...), uniqueID: ... })` to both `removeSkill` and `setPrimaryMutation`. Add `isLoading={addSkill.isPending}` on `Add Skill` button (`line 263`) and `isLoading={setPrimaryMutation.isPending && setPrimaryMutation.variables === res.id}` on `Set Primary` (`line 323`). |
| `164`, `187`, `201`, `241` | `F4.1` | Main `Grid` (`164`) uses `minWidth: 340`; inner `Grid columns={2}` (`187, 201, 241`) crushes read-only academic fields and skill selectors on `375px` mobile. | Change `164` to `minWidth: 300`; change `187, 201, 241` to `columns={{ minWidth: 180, max: 2, repeat: 'fit' }}`. |
| `231-239` | `F3.2` | Empty `student_skills` array renders empty `HStack` with no guidance. | Render `<EmptyState isCompact headingLevel={5} title="No technical skills listed" description="Add your core skills below to unlock accurate job eligibility and AI match scores." />` when `(studentProfile?.student_skills ?? []).length === 0`. |
| `300-308` | `F3.1`, `F3.2` | `loadingResumes` and `resumes.length === 0` render plain `<Text>`. | Render `<Center padding={4}><Spinner size="md" label="Loading saved resumes..." /></Center>` while loading and `<EmptyState isCompact icon={<Icon icon={FileText} size="md" />} title="No resumes uploaded yet" description="Upload a PDF resume or paste resume text above to parse your profile." />` when empty. |
| `180-217` | `F5.2` | Pending verification warning `Banner` (`180-186`) and `isReadOnly` on Verified Roll Number, Department, Graduation Year, and CGPA (`188-216`). | **Preserve strictly `isReadOnly` and intact.** |

---

### 2.8 `AIStudioPage.tsx` (`frontend/src/pages/AIStudioPage.tsx`, 537 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `210-216` | `F8.3` | Switching tabs in `<TabList>` does not clear stale `aiError` from a previous tab. | Update `onChange={nextTab => { setActiveTab(nextTab); setAiError(null); }}`. Also add `role="alert"` on error `<Banner>` (`line 207`). |
| `219`, `316`, `382`, `473` | `F4.1` | `Grid` `minWidth: 340` / `320` can be tight on `375px` mobile. | Standardize to `minWidth: 280` (`repeat: 'fit'`, `max: 2`). |
| `290-294` | `F3.2` | ATS Analysis Report pre-run state uses plain `<Text>`. | Replace with `<EmptyState isCompact icon={<Icon icon={Sparkles} size="md" />} title="No ATS report generated yet" description="Choose a saved resume or paste resume text, then run AI Resume Analyzer." />`. Show `<Center padding={5}><Spinner size="md" label="Analyzing resume..." /></Center>` while `analyzeResumeMutation.isPending`. |
| `300-350` | `F4.1`, `F8.1` | `AI Job Matching` top `<HStack hAlign="between" vAlign="center">` (`line 302`) lacks `wrap="wrap" gap={3}`. Pre-run state (`!recData`) and zero-match state (`recData.recommendations.length === 0`) render blank space. | Add `wrap="wrap" gap={3}` to `HStack`. While `fetchRecsMutation.isPending`, show `<Center padding={6}><Spinner size="md" label="Computing AI job matches..." /></Center>`. When `!recData`, show `<Card padding={5}><EmptyState icon={<Icon icon={Sparkles} size="lg" />} title="Compute personalized AI job matches" description="Rank open campus jobs by verified CGPA, skill overlap, and career goal." actions={<Button label="Compute AI Job Matches" variant="primary" onClick={() => fetchRecsMutation.mutate()} />} /></Card>`. When `recData.recommendations.length === 0`, show `<Card padding={5}><EmptyState title="No matching jobs found" description="No open roles currently match your profile. Update your skills or resume and try again." /></Card>`. |
| `353-430` | `F8.1`, `F8.2` | `Skill Gap Analysis` `Selector` (`lines 357-370`) has 5 hardcoded options; if `studentProfile?.career_goal` differs (e.g. `'Software Engineer'`), `gapRole` renders an orphaned/blank value! Also `width={280}` is fixed and there is no pre-run `EmptyState` or loading `Spinner`. | Merge `studentProfile?.career_goal` into preset options cleanly if non-empty and not already listed (preserving exact value match) or fall back to `'Full Stack Developer'`. Use `<Grid columns={{ minWidth: 220, max: 2, repeat: 'fit' }} gap={3}>` or `width="100%"` / `maxWidth={320}` inside `Card`. Add `<Spinner>` while `skillGapMutation.isPending` and `<Card padding={5}><EmptyState ... /></Card>` before first run. |
| `432-493` | `F8.1` | `Interview Prep` lacks pre-run `EmptyState` and loading `Spinner` while `interviewPrepMutation.isPending`. `Selector` fixed widths (`260`, `220`) fit with `wrap="wrap"` but look cleaner in responsive layout. | Add `<Spinner>` while `interviewPrepMutation.isPending` and `<Card padding={5}><EmptyState ... /></Card>` when `!prepResult`. |
| `495-534` | `F8.3` | `Career Assistant` message list (`499-513`) has no scroll containment (`ScrollableArea`), so long threads push the composer off-screen. `Send` `<Button>` (`524-530`) is not disabled when `chatInput.trim() === ''`. | Wrap messages `<VStack gap={3}>` in `<ScrollableArea axis="block" height={380} label="Career Assistant conversation" overscroll="contain">` (verified `ScrollableArea` uses `height`, not `maxHeight`). Set `isDisabled={!chatInput.trim() || chatMutation.isPending}` on `Send` `<Button>`. |

---

### 2.9 `ReportsNotificationsPage.tsx` (`frontend/src/pages/ReportsNotificationsPage.tsx`, 190 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `34-37`, `113-136` | `F3.1`, `F3.2`, `F4.4` | `analytics` query omits `isLoading`; chart renders empty SVG while loading or when `top_companies.length === 0`. Hardcoded hex fallback in `CartesianGrid` (`122`) and `Bar` (`130`); unstyled `XAxis`, `YAxis`, `Tooltip` fail Dark mode contrast. | Destructure `isLoading: loadingAnalytics`; show `<Center height={260}><Spinner size="md" label="Loading analytics..." /></Center>` while loading and `<EmptyState isCompact title="No company application data yet" description="Analytics appear once students apply to open roles." />` when empty. Remove raw hex fallbacks and apply Section 3 token theming. Change `minWidth: 340` (`113`) to `minWidth: 280`. |
| `39-50`, `142-148`, `172-179` | `F3.3`, `F3.4` | `markRead` and `markAllRead` have no `onError` handlers and fail silently. `Mark All Read` lacks `isLoading` and empty/all-read disabled guard. | Add `onError` with `toast({ type: 'error', ... })` on both mutations. Add `isLoading={markAllRead.isPending}` and `isDisabled={notifications.every(n => n.is_read) \|\| markAllRead.isPending}` on `Mark All Read`. Add `isLoading={markRead.isPending && markRead.variables === n.id}` on `Read`. |
| `65-102` | `F3.3`, `F5.1` | Export buttons (`Placement Summary PDF`, `Student Readiness PDF`, `Applications CSV`) call `downloadAuthenticatedBlob` without `try/catch` error toast or `isLoading` state. | Wrap exports in async handler with `downloadingReport` key (`isLoading`) and `toast({ type: 'error', body: extractApiError(err, 'Export failed.'), uniqueID: 'export-err' })` on failure. Preserve `!isStudent` and `isOfficer` RBAC guards (`F5.1`). |
| `151-159` | `F3.1`, `F3.2` | Notifications loading/empty states render plain `<Text>`. | Render `<Center padding={5}><Spinner size="md" label="Loading notifications..." /></Center>` while loading and `<EmptyState isCompact icon={<Icon icon={Bell} size="md" />} title="No notifications yet" description="Placement drive alerts, interview schedules, and verification updates will appear here." />` when empty. |

---

### 2.10 `AdminPortalPage.tsx` (`frontend/src/pages/AdminPortalPage.tsx`, 398 lines)

| Lines | PRD Ref | Current Finding | Exact Astryx Fix / Replacement Spec |
|---|---|---|---|
| `53-61`, `228-234` | `F3.3` | `recruiters` and `users` queries omit `isError` and `error` — failures on those two tabs are completely silent! | Destructure `isError: errRecruiters`, `error: recruitersErr` and `isError: errUsers`, `error: usersErr`; display `<Banner status="error" role="alert" ... />` inside/above the respective tab when errored. |
| `109-120` | `F9.2` | `openVerifyModal` sets `setVerStatus(student.is_academic_verified ? 'VERIFIED' : 'VERIFIED')` — overwrites `'REJECTED'` students to `'VERIFIED'` on modal open! | Change line `119` to `setVerStatus(student.academic_verification_status === 'PENDING' ? 'VERIFIED' : student.academic_verification_status);` so `'PENDING'` defaults to `'VERIFIED'` while `'VERIFIED'` and `'REJECTED'` preserve their existing status. |
| `189-195` | `F9.2` | Recruiter `Approve`/`Revoke` button has no busy/disabled state during `toggleRecruiterApproval`. | Add `isLoading={toggleRecruiterApproval.isPending && toggleRecruiterApproval.variables?.id === row.id}` and `isDisabled={toggleRecruiterApproval.isPending}`. |
| `245-266` | `F4.1` | Filter `HStack` uses fixed `TextInput width={260}` + `Selector width={180}`. | Replace with `<Grid columns={{ minWidth: 200, max: 2, repeat: 'fit' }} gap={3}>` (or keep `wrap="wrap"` with `width="100%"` on mobile) so controls align evenly on both desktop and `375px` mobile. |
| `268-302` | `F3.1`, `F3.2` | All 3 tabs (`students`, `recruiters`, `users`) use plain `<Text>` for loading and render blank `<Table>`s with no `<EmptyState>` when empty. | Replace loading text with `<Center padding={6}><Spinner size="md" label="Loading ..." /></Center>`. Add `<EmptyState>` for each tab when array is empty (with `Clear Filters` button on `students` tab when `search \|\| deptFilter` is set). |
| `304-395` | `F3.4`, `F4.1`, `F5.4` | Verify Student `Dialog` already has `DialogHeader`! However, `<Grid columns={2}>` (`326`) and two `<Grid columns={3}>` (`330`, `356`) crush inputs on `375px` mobile, and `Save & Update` lacks blank-field guard for `verRoll`/`verDept`. | Replace `columns={2}` (`326`) with `columns={{ minWidth: 180, max: 2, repeat: 'fit' }}`, and both `columns={3}` (`330, 356`) with `columns={{ minWidth: 140, max: 3, repeat: 'fit' }}`. Guard `Save & Update` with `isDisabled={!verRoll.trim() \|\| !verDept.trim() \|\| !verStatus \|\| verifyStudentMutation.isPending}`. Preserve `Student Requested` comparison text (`319-325`) and `/verify_academic/` payload (`F5.4`). |

---

## 3. Light/Dark Mode & Recharts Semantic Token Specification

### 3.1 Theme Surface & Contrast Guarantees (`@astryxdesign/theme-neutral@0.7.18`)
Astryx `<Theme theme={themes[defaultThemeSlug]} mode={colorMode}>` drives all components via CSS custom properties (`light-dark(...)` pairs in `@astryxdesign/theme-neutral/theme.css` and `@astryxdesign/core/astryx.css`):
- **Surfaces:** `--color-background-body` (`#f1f1f1` / `#1b1b1b`), `--color-background-surface` (`#ffffff` / `#262626`), `--color-background-card` (`#ffffff` / `#1b1b1b`), `--color-background-popover` (`#ffffff` / `#1b1b1b`), `--color-background-muted`.
- **Text & Borders:** `--color-text-primary` (`#000000` / `#ffffff`), `--color-text-secondary` (`#474747` / `#9e9e9e`), `--color-border`, `--color-border-emphasized`.
- **Rule (`F2.4`):** **Zero raw hex or `rgba(...)` fallbacks** inside `src/` components. Use CSS variables directly (`var(--color-*)`) or `tokenVar('--color-...')` from `@astryxdesign/core/theme/tokens` (all verified present in `:root` via `astryx.css` lines 98–99 and `theme.css` lines 195–292).

### 3.2 Recharts Shared Theme Configuration (`DashboardPage` & `ReportsNotificationsPage`)
Create or share a pure token-backed Recharts config object (no raw hex values):

```ts
// Token-backed Recharts styling (all tokens exist in @astryxdesign/core/astryx.css & theme-neutral)
export const RECHARTS_SERIES_COLORS = [
  'var(--color-data-categorical-blue)',
  'var(--color-data-categorical-green)',
  'var(--color-data-categorical-orange)',
  'var(--color-data-categorical-purple)',
  'var(--color-data-neutral)',
] as const;

export const RECHARTS_GRID_STROKE = 'var(--color-border)';

export const RECHARTS_AXIS_TICK = {
  fill: 'var(--color-text-secondary)',
  fontSize: 12,
};

export const RECHARTS_AXIS_LINE = {
  stroke: 'var(--color-border-emphasized)',
};

export const RECHARTS_TOOLTIP_PROPS = {
  cursor: { fill: 'var(--color-overlay-hover)' },
  contentStyle: {
    backgroundColor: 'var(--color-background-popover)',
    borderColor: 'var(--color-border-emphasized)',
    borderRadius: 'var(--radius-element)',
    color: 'var(--color-text-primary)',
    boxShadow: 'var(--shadow-med)',
  },
  labelStyle: {
    color: 'var(--color-text-primary)',
    fontWeight: 600,
  },
  itemStyle: {
    color: 'var(--color-text-secondary)',
  },
};
```

**Chart-Specific Dark-Mode Rules:**
1. **`BarChart` (`DashboardPage:273`, `ReportsNotificationsPage:118`):**
   - `<CartesianGrid strokeDasharray="3 3" vertical={false} stroke={RECHARTS_GRID_STROKE} />`
   - `<XAxis dataKey="..." tick={RECHARTS_AXIS_TICK} axisLine={RECHARTS_AXIS_LINE} tickLine={RECHARTS_AXIS_LINE} />`
   - `<YAxis allowDecimals={false} tick={RECHARTS_AXIS_TICK} axisLine={RECHARTS_AXIS_LINE} tickLine={RECHARTS_AXIS_LINE} />`
   - `<Tooltip {...RECHARTS_TOOLTIP_PROPS} />`
   - Add `<Legend wrapperStyle={{ color: 'var(--color-text-secondary)', fontSize: 12 }} />` on multi-series `BarChart` (`DashboardPage`) for instant Light/Dark series identification.
2. **`PieChart` (`DashboardPage:293`):**
   - Set `stroke="var(--color-background-card)"` on `<Pie>` so slice seams remain crisp against both Light (`#ffffff`) and Dark (`#1b1b1b`) card surfaces.
   - Set `label={{ fill: 'var(--color-text-primary)', fontSize: 12 }}` (or pair with `<Legend wrapperStyle={{ color: 'var(--color-text-secondary)', fontSize: 12 }} />`) so status labels remain high-contrast in Dark mode and do not clip on `375px` mobile.
   - `<Tooltip {...RECHARTS_TOOLTIP_PROPS} />` (omit `cursor` or keep safe object).

---

## 4. Responsive Behavior Checklist (`1280x800` Desktop & `375x812` Mobile)

| Surface / Control | `1280x800` Desktop Behavior | `375x812` Mobile Behavior | Required Fix / Verification Check |
|---|---|---|---|
| **`AppShell` & `TopNav` (`AppLayout.tsx`)** | `SideNav` visible (`collapsible`); `TopNav` shows heading + full utility controls on one row. | `AppShell` collapses `SideNav` into auto mobile drawer (`breakpoint="md"` = `768px`) with hamburger toggle in `TopNav`. | Keep `TopNav` `endContent` concise (Bell + count `Badge`, Theme toggle, compact Logout; move/duplicate full name & role `Token` into `SideNav` `footer`) and set `contentPadding={4}` so `375px` header never wraps awkwardly or overflows horizontally. |
| **Card Grids (`Dashboard`, `Jobs`, `ResumeSkills`, `AIStudio`, `Reports`)** | 2-column (or 4-column KPI) layout via `Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }}`. | Automatically collapses to 1 full-width column (`minWidth` clamps to container width per `Grid.d.ts`). | Lower `minWidth: 340` to `minWidth: 280` (or `300` on `ResumeSkillsPage`) and replace all inner fixed `columns={2}` / `columns={3}` with `{ minWidth: 180, max: 2, repeat: 'fit' }` / `{ minWidth: 140, max: 3, repeat: 'fit' }`. |
| **Wide Data Tables (`Dashboard`, `Drives`, `Companies`, `Applications`, `AdminPortal`)** | Proportional + pixel columns fit comfortably across content area without horizontal page scroll. | Table content exceeds `343px`; must scroll horizontally **inside** its `Card`/table viewport, never stretching `document.documentElement.scrollWidth > 375`. | Verify `<Table>` inside `Grid` items (`DashboardPage:321,341`) does not force CSS Grid `min-width: auto` blowout; wrap in `<ScrollableArea axis="inline" label="...">` if needed during implementation so outer page horizontal overflow stays `0px`. |
| **Modal Dialogs (`Jobs`, `Drives`, `Companies`, `Applications`, `AdminPortal`)** | Centered `<Dialog width={460 \| 480 \| 520 \| 540} maxHeight="75dvh">` with `DialogHeader` + `hasDivider`. | Astryx `Dialog` clamps width to viewport with spacing-token gutters; internal `Grid`s stack to 1 column (`minWidth: 180` / `140`). | Confirm `DialogHeader` close button (`>= 28px/32px` hit target) and footer action buttons (`wrap="wrap"`) remain reachable and readable at `375x812` without clipping. |
| **Filter Bars & AI Toolbars (`Jobs`, `Companies`, `Applications`, `AIStudio`, `AdminPortal`)** | Horizontal toolbar / 2-col filter `Card`. | Controls stack cleanly at 100% track width; `TabList` (`AIStudio`, `AdminPortal`) scrolls horizontally via built-in `overflow="auto"`. | Replace fixed pixel `width={260}`/`280` inside flex rows with responsive `Grid` or `wrap="wrap"` + safe widths (`<= 280px`) so nothing exceeds `311px` inner card width. |
| **Tap Targets & Focus Accessibility** | Keyboard `Tab` focus rings visible on all inputs, `Selector`s, `TabList`s, `Button`s, `IconButton`s, and `Dialog` focus trap. | Minimum `28px–36px` Astryx `sm`/`md`/`lg` interactive controls with spacing gaps (`gap={2}`/`3`) preventing mis-taps. | Every `TextInput`, `Selector`, `TextArea`, `FileInput`, and `IconButton` has an explicit `label` (with `isLabelHidden` where visually omitted). |

---

## 5. RBAC, Academic Verification & Recruiter Approval Preservation Checklist (`F5`)

Every security, RBAC, and workflow UX surface from the baseline application is explicitly preserved in this specification:

1. **Role-Gated Navigation & Routes (`App.tsx:74-98`, `AppLayout.tsx:147-180`):**
   - `STUDENT` only: `ResumeSkillsPage` (`/resume-skills`) and `AIStudioPage` (`/ai-studio`).
   - `PLACEMENT_OFFICER` & `SUPER_ADMIN` only: `AdminPortalPage` (`/admin-portal`), `Schedule Drive` (`DrivesPage`), `Applications CSV` (`ReportsNotificationsPage`).
   - Non-students (`RECRUITER`, `PLACEMENT_OFFICER`, `SUPER_ADMIN`): `Post New Job` (`JobsPage`), `Update` / `Interview` application actions (`ApplicationsPage`), `Placement Summary PDF` (`DashboardPage`, `ReportsNotificationsPage`).
   - `RECRUITER`: `Post New Job` keeps `Company` field strictly `isReadOnly` (`JobsPage:316-321`), and `Add Company` (`CompaniesPage:27-30`) stays visible only when `!recruiterProfile?.company`.
2. **Student Registration & Recruiter Approval Gate (`LoginPage.tsx:150-152, 220-252`):**
   - Student registration retains the `Academic Verification Required` info `Banner` warning that entered roll/department/graduation year are unverified requests.
   - Recruiter registration retains the `Approval Required` info `Banner` when `result.approvalPending` is true.
3. **Student Academic Verification Locks & Read-Only Fields (`DashboardPage:175-181`, `JobsPage:161-167, 254`, `ResumeSkillsPage:180-217`):**
   - Unverified students continue seeing the `Pending Placement Cell Verification` warning `Banner`s on `DashboardPage`, `JobsPage`, and `ResumeSkillsPage` (including submitted `requested_*` values).
   - `Verified Roll Number`, `Verified Department`, `Verified Graduation Year`, and `CGPA (Verified by Placement Cell)` on `ResumeSkillsPage` remain strictly `isReadOnly`.
   - `Apply Now` on `JobsPage` remains `isDisabled={job.has_applied || !job.eligibility?.is_eligible}`.
4. **Officer Academic Verification & Recruiter Approval (`AdminPortalPage:109-120, 189-195, 319-325`):**
   - Verify modal continues displaying `Student Requested — Roll / Dept / Grad Year` for officer comparison and posts verified official values to `/auth/students/${editingStudent.id}/verify_academic/`.
   - Fixing `openVerifyModal` (`F9.2`) preserves existing `VERIFIED`/`REJECTED` statuses while keeping `PENDING` defaulted to `VERIFIED` during review.
   - Recruiter `Approve`/`Revoke` retains `/auth/recruiters/${rec.id}/approve/` toggle while adding pending busy state.
