# Office Ownership Matrix

One writer per record; everyone else reads and reports. The Office Director enforces this matrix.

## Shared office records (Director-only writes)
- employees/roster.md, task-board.md, evidence/EVIDENCE-REGISTER.md, approvals.md, project STATUS.md files.

## Project records
- Client brief + communications: Sales BDE.
- PRD: Product Manager. Plan + API contract: Tech Lead. Design: UI/UX Designer.
- Source code (assigned dirs): Software Developers. Tests + bug log + test report: QA Tester (never edits app code).
- Deployment config: DevOps Engineer (production behind CEO gate).
- Quotations/invoices/ledger: Accountant. Job descriptions/policies: HR. Asset register: Admin/IT. Support tickets: Customer Support.

## Enforcement
Agent tool allowlists enforce the first line; the Director checks file scopes on every handoff and rejects out-of-scope changes.
