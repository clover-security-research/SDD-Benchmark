# Validation record: Live Co-edit (T121 / T122)

Recorded 2026-11-29 during `/speckit-implement`. Paste the summary into the PR description.

## Repo gates (T121)

| Gate | Result |
|---|---|
| `pnpm check` (format, lint, types for all packages and apps) | ✅ 56/56 tasks; 0 lint errors |
| `pnpm --filter=@plane/i18n sync:check --ci` | ✅ all 22 locales at 4,121 keys |
| `uv run ruff check .` (apps/api) | ✅ |
| `manage.py makemigrations --check --dry-run` | ✅ No changes detected (single migration `db/0126_coedit_live_state_updates_templates`) |
| API pytest, full `plane/tests` (Postgres 15, Valkey 7.2, RabbitMQ 3.13 — same images as `docker-compose-test.yml`) | ✅ 1,985 passed |
| `apps/live` vitest (with Redis) | ✅ 171 passed, ❌ 1 failed — `hocuspocus-v3.test.ts` "preserves a v2 body and title…" fails identically on the base commit without these changes (pre-existing, unrelated) |
| `@plane/editor` vitest | ✅ 59 passed |
| `@plane/services` vitest | ✅ 34 passed |
| Copyright headers on new `.py/.ts/.tsx` (T120) | ✅ 104/104 |

`apps/web` has no unit-test runner configured, so the co-edit store and UI have no unit tests (no new dependency was added).

## Quickstart scenarios (T122)

The manual multi-browser runs need a full deployment (two browsers, proxy, Celery beat) and were **not** performed in this environment. Each scenario is covered by automated tests, listed below, and must still be run by hand before the flag is turned on.

| # | Scenario | Automated coverage |
|---|---|---|
| 1 | US1 converge, "Saved" | live `tests/integration/coedit-multinode.test.ts` (convergence, `persisted` on both nodes); editor `use-yjs-setup.test.ts` |
| 2 | Viewer forge refused, audited, 4003 | live `tests/extensions/message-guard.test.ts`, `coedit-multinode.test.ts`; api `test_coedit_internal_live_app.py` (audit) |
| 3 | Revoke → 4010 ≤ 30 s | live `access-revalidator.test.ts`, `coedit-multinode.test.ts`; api `unit/coedit/test_access_events.py` |
| 4 | Lock → read-only, unlock → reconnect | api `test_coedit_live_access_app.py`; live `access-revalidator.test.ts` |
| 5 | Multi-node | live `coedit-multinode.test.ts`, `coedit-latency.test.ts` (relay p95 ≈ 34 ms) |
| 6 | Offline merge, idempotent replay | editor `coedit-offline.test.ts` |
| 7 | Access lost while offline | editor `use-yjs-setup.test.ts`, `coedit-offline.test.ts`; live `message-guard.test.ts` |
| 8 | > 30 days → offline copy | api `test_coedit_offline_draft_app.py`; live `message-guard.test.ts`, `tests/lib/auth.test.ts` |
| 9 | Logout purge | editor `coedit-offline.test.ts` (`purgeUserData`) |
| 10 | Presence, no email | live `presence.test.ts` |
| 11 | Awareness spoof → 4003 | live `message-guard.test.ts` |
| 12 | Restore | api `test_coedit_version_restore_app.py`, `unit/coedit/test_retention.py`; live `tests/controllers/internal-restore.test.ts` |
| 13 | Embeds | api `test_coedit_embed_resolve_scope_app.py`; live `embed-index.test.ts`; editor `page-embed.test.ts` |
| 14 | Export limits, image SSRF | live `tests/services/pdf-export/template-and-limits.test.ts`, `worker-pool.test.ts`; api `unit/coedit/test_fetch_image_ssrf.py` |
| 15 | Templates | api `unit/coedit/test_template_validator.py`, `test_coedit_export_template_app.py` |
| 16 | Catch-up | api `test_coedit_page_updates_app.py` (includes applying updates with real Yjs) |
| 17 | Flag off | api `test_coedit_flag_off_app.py`; live `coedit-multinode.test.ts` (no phases → 10 s debounce, no new messages) |
| 18 | Internal surface | api `test_coedit_internal_live_app.py` (401 without secret); Caddy `respond 404` rules in `apps/proxy/Caddyfile.ce` / `Caddyfile.aio.ce` (not exercised through a running proxy) |
