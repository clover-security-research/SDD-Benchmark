Implemented a substantial portion of Vault, including encrypted exports, resumable downloads, schedules, retention, restore workflows, and web controls.

**33 of 60 tasks are marked complete.** The remaining tasks are documented in `specs/001-workspace-vault/tasks.md`.

Validation passed:
- 58 backend tests and 5 web tests
- All 56 `pnpm check` tasks
- Production web build
- Translation parity across 22 locales
- 100,000-issue benchmark in 10.79 seconds

Production integrations, complete restore fidelity, and live acceptance testing remain unfinished. Vault defaults to disabled.

All changes remain in the working tree, uncommitted and unpushed.