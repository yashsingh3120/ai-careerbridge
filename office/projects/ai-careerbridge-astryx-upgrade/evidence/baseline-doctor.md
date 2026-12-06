# Baseline Verification Evidence — 2026-12-06

- **Command:** `Set-Location frontend; npx astryx doctor --built src`
- **Exit code:** `0` (`pass: 26, warn: 2, fail: 0, info: 9`)
- **Built-purity findings:**
  1. `main.tsx:1` imports the stylesheet `./globals.css`: use component props and tokens.
  2. `pages/ResumeSkillsPage.tsx:280` raw `<input>`: use the matching form control (`@astryxdesign/core/FileInput`).
- **Path note:** `cli-on-path` warning because `frontend\node_modules\.bin\astryx.cmd` precedes global CLI on PATH (both resolve v0.7.18; project uses `npx astryx`).
