# Implementation Plan: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Branch**: `001-live-coedit` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

## Summary

Harden and extend the collaboration stack that already exists in this repo (Hocuspocus/Yjs server in `apps/live`, Redis fan-out, per-connection page authorization through Django `live-access`, `PageVersion`, Tiptap editor with IndexedDB persistence, React-PDF export) so it satisfies FR-001..FR-037. The approach is incremental and flag-gated (`FEATURE_COEDIT`), in the spec's phase order:

1. **Core + access**: keep the per-connection `live-access` check, add periodic and event-driven re-authorization (≤60 s), server-side limits (message size, rate, editor cap, page size), verified authorship, audit logging.
2. **Presence**: server-side sanitization/re-encoding of awareness so only name, avatar, cursor/selection, section leave the server; guests get anonymous counts.
3. **Offline**: Yjs updates are idempotent, so replay is safe by construction; add the replay-time authorization semantics, max-offline-age review gate and "rejected, kept locally" client UX.
4. **Embeds**: store embeds as references (`pageEmbed` / `workItemEmbed` nodes), resolved per viewer by a new Django resolver endpoint with depth/cycle/size/time limits.
5. **Versions**: extend `PageVersion` (kind, contributors, restored_from), periodic/idle snapshots from the live server, restore executed inside the live document so all clients converge.
6. **Export**: SSRF-safe image fetching and declarative, validated export templates in the PDF pipeline; resource limits and per-workspace concurrency.
7. **Mobile catch-up**: paged, ordered, permission-checked update log endpoint backed by a per-page update log.

## Technical Context

**Language/Version**: TypeScript (strict, Node ≥ 22 per repo toolchain) for `apps/live`, `packages/editor`, `apps/web`, `packages/i18n`, `packages/types`; Python 3.x / Django + DRF for `apps/api` (uv-managed)

**Primary Dependencies**: `@hocuspocus/server` v3 + `extension-redis`/`extension-database`, `yjs`, `y-protocols`, `@tiptap/y-tiptap`, `y-indexeddb` (already in editor), `@react-pdf/renderer`, `effect`/`zod`, `ioredis`, `sharp`; Django REST Framework, Celery, existing `plane.utils.url_security`. No new runtime dependency is required.

**Storage**: PostgreSQL (existing `Page.description_binary/html/json`, `PageVersion`; new tables below), Redis (Hocuspocus pub/sub, presence history ≤5 min, rate/concurrency counters), browser IndexedDB (offline queue).

**Testing**: `vitest` in `apps/live` and `packages/editor` (add unit + `@hocuspocus/provider` integration tests alongside `tests/integration/hocuspocus-v3.test.ts`); `pytest` (contract/unit markers) in `apps/api` via `docker-compose-test.yml`; i18n `sync:check`.

**Target Platform**: Linux containers (docker-compose / k8s), multiple live-server replicas behind a WebSocket-capable proxy; modern browsers; mobile clients over HTTPS.

**Project Type**: Web application monorepo (pnpm/turbo): `apps/web` + `apps/live` + `apps/api` + shared `packages/*`.

**Performance Goals**: p95 propagation ≤1 s with 50 editors (SC-003); connect-time access check +<10 ms p99 over the existing call (SC-004, achieved by keeping the check a single indexed query and caching nothing past the revocation window); restore visible ≤5 s (SC-008); 95% of ≤50-page PDFs <30 s (SC-006).

**Constraints**: Revocation ≤60 s (re-check every 30 s plus push events); per-update max 1 MiB, ≤100 msgs/s/connection (defaults, env-tunable); 50 editors/page; page-size cap enforced on store; no per-keystroke permission calls; presence/version/snapshot data never contain embedded source content; no page content in logs.

**Scale/Scope**: Pages only (no work-item field co-edit, public portal read-only); up to 50 concurrent editors/page; ~7 phases behind one flag.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template (no ratified principles), so there are no project-specific gates to violate. In its place the plan adheres to the repository's `AGENTS.md` rules, which act as the effective constitution:

| Rule (AGENTS.md) | Status |
|---|---|
| Strict TypeScript, typed files; OxLint/oxfmt | Pass – all new TS follows existing config |
| `workspace:*` / `catalog:` dependency style | Pass – no new deps; any addition goes through the catalog |
| Features require unit tests, existing frameworks | Pass – vitest + pytest plans in quickstart |
| uv for API deps; migrations via `makemigrations` + lockfile | Pass – two migrations, generated not hand-written |
| Translations in `packages/i18n` (all locales same keys) | Pass – FR-037 task uses `translate` skill + `sync:check` |
| COPYRIGHT header on new `.py/.ts/.tsx` | Pass – noted for every new file |
| MobX stores in app `store/` | Pass – UI state for history/presence stays in `apps/web/store` |

Post-design re-check (after Phase 1): still **Pass**; no entries in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md          # Django endpoints (embeds, versions/restore, templates, catch-up, live-access, flag)
│   ├── live-server.md       # WebSocket handshake, close codes, stateless messages, awareness schema, internal HTTP
│   └── export-template.schema.json
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/live/src/
├── env.ts                              # + FEATURE_COEDIT, limits (MAX_UPDATE_BYTES, MAX_MSGS_PER_SEC, MAX_EDITORS, REVOCATION_INTERVAL_MS, ...)
├── lib/
│   ├── auth.ts                         # + flag gate, offline-age handshake, editor cap
│   ├── limits.ts                       # NEW per-connection rate/size/editor caps
│   ├── awareness-sanitizer.ts          # NEW decode/validate/re-encode awareness (FR-012)
│   ├── audit.ts                        # NEW security-event logging without content (FR-035)
│   ├── net/safe-fetch.ts               # NEW DNS-pinned public-only image fetch (FR-024)
│   └── pdf/                            # + template renderer, embed placeholders, image prefetch
├── extensions/
│   ├── permission-recheck.ts           # NEW periodic + pushed re-authorization (FR-006)
│   ├── limits.ts                       # NEW beforeHandleMessage guards
│   ├── presence.ts                     # NEW sanitized awareness + 5-min history
│   ├── update-log.ts                   # NEW append updates for catch-up (FR-029..031)
│   ├── versioning.ts                   # NEW periodic/idle snapshots + contributors
│   └── index.ts                        # register new extensions (flag-gated)
├── controllers/
│   ├── internal-page.controller.ts     # NEW restore / revoke (secret-key protected)
│   └── pdf-export.controller.ts        # + templateId, concurrency/limits
├── services/pdf-export/                # + template load, embed resolution via API
└── services/page/                      # + version, embed, update-log API calls
apps/live/tests/                        # unit + integration tests for each of the above

apps/api/plane/
├── db/models/page.py                   # PageVersion fields; PageUpdate, PageUpdate, ExportTemplate (new models)
├── db/migrations/                      # generated via makemigrations (+ migrations_lockfile.txt)
├── app/views/page/
│   ├── live.py                         # + flag, revocation publish helpers
│   ├── version.py                      # + restore, retention info
│   ├── embed.py                        # NEW resolver endpoint
│   └── catchup.py                      # NEW updates-since endpoint
├── app/views/workspace/export_template.py  # NEW admin-only CRUD
├── app/permissions/page.py (or utils/permissions)  # single permission-evaluation entry point (spec Assumption)
├── bgtasks/page_version_task.py        # snapshot kinds + retention
├── bgtasks/revocation_task.py          # NEW publish revoke events on role/page changes (signals)
├── app/urls/page.py, workspace.py      # route registration
├── settings/common.py                  # FEATURE_COEDIT + limits
└── tests/contract/app/                 # pytest contract tests per endpoint

packages/editor/src/                    # embed nodes, offline queue metadata + review UI hooks, read-only notice, presence labels
packages/types/src/                     # page embed / version / template / presence types
packages/i18n/src/locales/*/            # new strings in all locales (translate skill)
apps/web/                               # history panel, restore dialog, export template picker, admin template UI, offline review dialog
```

**Structure Decision**: Reuse the existing monorepo split. Real-time, in-memory-document and PDF concerns stay in `apps/live` (where Hocuspocus and the React-PDF exporter already live); authorization, persistence, audit and admin CRUD stay in `apps/api` (single source of truth for permissions, called by live with the user's own cookie or a service secret); shared contracts go in `packages/types`; editor behaviour in `packages/editor`; UI in `apps/web`.

## Complexity Tracking

No constitution violations to justify.
