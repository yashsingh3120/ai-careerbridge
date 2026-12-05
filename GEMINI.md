# AI CareerBridge — Workspace Guidelines

## Backend & Local Dev (Windows)
- Always run backend commands with `backend\.venv\Scripts\python.exe` (do not rely on `python` on `PATH`, which resolves to the WindowsApps stub).
- Ensure `backend\.env` exists before starting `runserver` (use `DB_ENGINE=sqlite` when PostgreSQL is not running locally; keep `DB_ENGINE=postgresql` in `.env.example` and Docker).
- Start browser-facing dev servers (`manage.py runserver 127.0.0.1:8000` and `npm run dev`) outside the sandbox as daemon processes, and verify `http://localhost:5173/api/auth/login/` succeeds.

## Frontend (Astryx v0.7.18 + TypeScript)
- `useToast()` returns the `toast` function directly (`const toast = useToast()`), and `<Theme>` provides toast support (no `ToastProvider` export).
- Wrap Lucide icons in `<Icon icon={LucideIcon} size="sm" />` when passing to `Button` or `IconButton` `icon` props; pass the component reference directly to `SideNavItem`.
- Use `type` aliases (not `interface`) for `Table<T>` row models so they satisfy `Record<string, unknown>`.
- Use `Card` `variant="muted"` or `"default"` (never `"wash"` or `"section"`), and pass `hasClear` on `Selector` whenever `value` can be `null`.
