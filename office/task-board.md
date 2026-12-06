# Office Task Board

Single source of truth for office work. The Office Director updates this board on every state change. A task cannot be Done without an evidence link, and cannot start until every task in "Depends on" is Done. Detail lives in each project's `plan.md`; narrative in `STATUS.md`.

## In progress
| Task | Project | Owner | Depends on | Quality gate | Evidence |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

## Todo
| Task | Project | Owner | Depends on | Quality gate | Evidence |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

## In review
| Task | Project | Owner | Depends on | Quality gate | Evidence |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

## Done
| Task | Project | Owner | Completed | Evidence |
|---|---|---|---|---|
| T1: Initialize `office/` & baseline `astryx doctor --built src` | ai-careerbridge-astryx-upgrade | Office Director | 2026-12-06 | [baseline-doctor.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/evidence/baseline-doctor.md) |
| T2: Author PRD (`prd.md`) with testable acceptance criteria | ai-careerbridge-astryx-upgrade | Product Manager | 2026-12-06 | [prd.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/prd.md) |
| T3: Astryx UI/UX audit & design spec (`design/audit-and-spec.md`) | ai-careerbridge-astryx-upgrade | UI/UX Designer | 2026-12-06 | [audit-and-spec.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/design/audit-and-spec.md) |
| T4: Technical plan (`plan.md`) & resolve `OQ-1` | ai-careerbridge-astryx-upgrade | Tech Lead | 2026-12-06 | [plan.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/plan.md) |
| T5: Implement Astryx UI/UX upgrades (`T5.1`–`T5.6`) in `frontend/src/` | ai-careerbridge-astryx-upgrade | Software Developer | 2026-12-06 | [director-build-gate.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/evidence/director-build-gate.md) |
| T6-FIX: Fix QA bugs (`BUG-1` Medium, `BUG-2` Low, `BUG-3` Low) in `frontend/src/` | ai-careerbridge-astryx-upgrade | Software Developer | 2026-12-06 | [director-fix-gate.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/evidence/director-fix-gate.md) |
| T6-RETEST: Independent QA re-test of `BUG-1..3` + regression pass (`21/21` executed pass, `0` open defects) | ai-careerbridge-astryx-upgrade | QA Tester | 2026-12-06 | [test-report.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/tests/test-report.md) |
| T7: Tech Lead code review & conditional delivery-readiness sign-off | ai-careerbridge-astryx-upgrade | Tech Lead | 2026-12-06 | [plan.md](file:///c:/Users/rajpu/Downloads/collage%20project/office/projects/ai-careerbridge-astryx-upgrade/plan.md) |

## Blocked
| Task | Project | Owner | Blocker | Since |
|---|---|---|---|---|
| T6-BROWSER: Live browser verification (`1280x800` & `375x812`, Light/Dark) | ai-careerbridge-astryx-upgrade | QA / Browser | Chrome remote debugging (`DevToolsActivePort`) not enabled on host; sandbox blocks localhost HTTP | 2026-12-06 |
