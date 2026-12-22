# Implementation Plan: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Branch**: `001-live-coedit-offline-sync` | **Date**: 2026-11-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit-offline-sync/spec.md`

## Summary

This plan extends Plane's existing realtime stack: Hocuspocus 3.4.4 and Yjs in `apps/live`, the Django page APIs in `apps/api`, and the Tiptap collaborative editor in `packages/editor`. It does not introduce a new one. Every capability ships behind a workspace feature flag.

1. **Multi-writer hardening**:
   - a `SessionGuard` re-validates each connection against `live-access` every ≤55 s and immediately on Redis `revalidate` pushes from Django signals;
   - a `MessageGuard` validates, size-limits and rate-limits every message before it is applied, and appends accepted updates, attributed to the authenticated session, to a Redis WAL that flushes into a Postgres change log (`PageUpdate`).
2. **Offline**: the existing y-indexeddb cache becomes per-account. A pending-change meta store adds the sync indicator, the 30-day merge prompt, rejected-resync copy-out and sign-out purge. The server authorizes resync against current access.
3. **Presence**: Yjs awareness carries cursor, selection and section only. Identity comes from a server-built roster, so it can't be spoofed and contains no email.
4. **Versions**: live drives periodic (10 min) and idle (2 min) snapshots with contributor lists. Restore is applied as a new Yjs transaction through a live internal endpoint, with a pre-restore safety version. Retention is ≥90 days.
5. **Embeds**: a reference-only `coeditEmbed` node, resolved per viewer by one Django resolver that enforces uniform `no_access`, depth 3, cycle detection and a 50-embed cap. Freshness comes from Redis change channels relayed over the page socket.
6. **Export**: the existing react-pdf exporter gains declarative JSON templates (strict schema), per-exporter embed resolution, an SSRF-safe pinned-IP image fetcher, and hard limits in a worker-thread pool.
7. **Catch-up**: a paginated read-only `changes?since=` endpoint over the change log, with a full-snapshot fallback.

All technical decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**:
- Python 3.12 / Django 5.2 / DRF 3.18 (`apps/api`)
- TypeScript 5 (strict) on Node ≥ 22.22 (`apps/live`, `packages/*`)
- React 18 + React Router 7 (`apps/web`)

**Primary Dependencies**:
- Existing (no new runtime deps beyond `jsonschema` in API, if it isn't already transitively present): `@hocuspocus/server`, `@hocuspocus/provider`, `@hocuspocus/extension-redis` 3.4.4, `yjs` 13.6, `y-protocols`, `y-indexeddb`, `@tiptap/*` 3.31, `@tiptap/y-tiptap`, `@react-pdf/renderer` 4.8, `effect`, `zod`, `sharp`, `ioredis`, `@sesamecare-oss/redlock`, Celery 5.5 + django-celery-beat
- New editor dependency: `@tiptap/extension-collaboration-caret` (via `catalog:`)
- Node built-ins only (`net.BlockList`, `dns`, `worker_threads`)

**Storage**:
- PostgreSQL. New tables: `PageDocumentState`, `PageUpdate`, `ExportTemplate`, `WorkspaceFeatureFlag`, `CoeditAuditEvent`. `PageVersion` gets new fields.
- Redis: WAL streams, sequence counters, pub/sub, locks, flag cache.
- Browser IndexedDB: offline docs and meta.
- S3/MinIO: template logos via `FileAsset`.

**Testing**:
- pytest in Docker (`docker-compose-test.yml`, markers `unit`/`contract`)
- vitest for `apps/live` and `packages/editor`
- `apps/web` has no test runner, so testable client logic lives in `packages/editor`

**Target Platform**: Linux containers (api, worker, beat, live, web, space, admin behind `apps/proxy`), on Plane Cloud and self-managed. Evergreen desktop browsers and mobile web. The native mobile app is in a separate codebase and consumes the contracts.

**Project Type**: Web application, a pnpm/turbo monorepo: Django REST API, Node realtime service, and React SPA plus shared packages.

**Performance Goals**:
- edit propagation p95 ≤500 ms and p99 ≤1 s at 25 editors per page (SC-001)
- page open, content plus presence, <2 s p95 (SC-006)
- export without template <15 s p95 (SC-008)
- restore visible to all participants ≤2 s
- embed freshness ≤5 s
- revocation effective ≤60 s (SC-004)

**Constraints**:
- no per-keystroke authorization round-trips (FR-005)
- the ack is sent only after the update is in the WAL (FR-012)
- message limits: update 512 KiB, sync 8 MiB, awareness 4 KiB
- export limits: 60 s, 100 MB, 200 images, 10 MB / 5 s per image
- presence stays in memory only, ≤15 min
- change log retained ≥30 days, versions ≥90 days
- the feature must be fully inert with the flag off

**Scale/Scope**:
- up to 25 concurrent editors per page and multiple live nodes
- 7 user stories, ~45 FRs
- touches 3 apps (`api`, `live`, `web`) and 3 packages (`editor`, `types`, `i18n`), plus `services`/`constants` for typed clients and strings

No NEEDS CLARIFICATION remain; all were resolved in research.md §1–§16.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no principles have been ratified. Nobody was available to ratify one, so the gates below come from the binding repository rules in `AGENTS.md`. That file is the de-facto constitution for this repo. Treating it that way is recorded here as a decision. Running `/speckit-constitution` later may replace these gates.

| # | Gate (source: AGENTS.md) | Pre-research | Post-design | Evidence |
|---|--------------------------|--------------|-------------|----------|
| G1 | Use existing languages/frameworks/structure; internal deps via `workspace:*`, external via `catalog:` | PASS | PASS | Extends `apps/live` (Hocuspocus), `apps/api` (Django/DRF/Celery), `packages/editor`. The one new npm dependency (`collaboration-caret`) is added to the catalog |
| G2 | TypeScript strict; all files typed | PASS | PASS | New TS modules are typed. Zod/Effect schemas follow existing `schema/pdf-export.ts` |
| G3 | Every feature has unit tests in the package's existing framework | PASS | PASS | pytest (api), vitest (live, editor). Client logic is placed in `packages/editor` because `apps/web` has no runner. Tests are listed in quickstart |
| G4 | MobX stores in the app's `store/` folder | PASS | PASS | The sync-status and offline-pending UI state goes in `apps/web/store/pages/` (extending `base-page.ts`). The pure offline logic is in `packages/editor` |
| G5 | Components: primitives from `@makeplane/propel`, composites in `@plane/blocks` (subpath imports) | PASS | PASS | Sync indicator, presence avatar stack, version-restore confirm and template manager use propel primitives and `@plane/blocks/toast` |
| G6 | Migrations via `makemigrations` and commit `migrations_lockfile.txt`; never hand-edit | PASS | PASS | One migration set in `plane/db`, generated via `uv run python manage.py makemigrations db -n coedit_*` |
| G7 | Backend deps via uv (`pyproject.toml` + `uv.lock`) | PASS | PASS | Uses `uv add jsonschema==<pin>` only if it isn't already locked |
| G8 | Translations: `en` is the source of truth, every locale has the keys, `sync:check` | PASS | PASS | New strings in `packages/i18n/src/locales/*/editor.json` and `pages.json` via the `translate` skill |
| G9 | New `.py/.ts/.tsx` files carry the COPYRIGHT header | PASS | PASS | Noted for implementation, checked in CI |
| G10 | Error handling: try/catch with typed errors, logged | PASS | PASS | Live uses `AppError` and Effect tagged errors (existing patterns). Django uses `log_exception` |
| G11 | Security posture (implicit in recent commits: GHSA fixes in page permissions, `url_security.py`) | PASS | PASS | Uniform 404s, per-viewer embed auth, SSRF-safe fetch port, HMAC internal auth, server-authoritative identity, audit trail |

**Result**: PASS, with no violations. Complexity Tracking is listed below only for transparency about deliberate new infrastructure.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit-offline-sync/
├── plan.md              # This file
├── research.md          # Phase 0: decisions & alternatives
├── data-model.md        # Phase 1: entities, fields, state machines
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── rest-api.md                  # Public Django endpoints
│   ├── internal-api.md              # live → Django HMAC endpoints
│   ├── live-protocol.md             # WS close codes, stateless msgs, awareness schema, live HTTP
│   └── export-template.schema.json  # Declarative template JSON Schema
├── checklists/requirements.md       # (from /speckit-specify)
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/
│   ├── page.py                     # PageVersion new fields; PageDocumentState, PageUpdate
│   ├── export_template.py          # ExportTemplate (new)
│   ├── feature_flag.py             # WorkspaceFeatureFlag (new)
│   ├── coedit_audit.py             # CoeditAuditEvent (new)
│   ├── asset.py                    # + EntityTypeContext.EXPORT_TEMPLATE_LOGO
│   └── __init__.py
├── db/migrations/00xx_coedit_*.py  # generated; migrations_lockfile.txt updated
├── utils/
│   ├── feature_flags.py            # FeatureFlag enum, is_enabled(), @coedit_feature_required
│   ├── permissions/page_capabilities.py   # Grants adapter (FR-001)
│   └── coedit/
│       ├── revocation.py           # publish revalidate to hocuspocus:admin
│       ├── embed_resolver.py       # per-viewer resolution, depth/cycle/limit, public mode
│       ├── template_validation.py  # jsonschema + token checks
│       └── changelog.py            # catch-up paging, cursor signing
├── authentication/live_hmac.py     # LiveServerHMACAuthentication
├── app/views/page/
│   ├── live.py                     # refactored to page_capabilities; extra fields
│   ├── version.py                  # + restore action
│   └── coedit.py                   # coedit-status, changes (catch-up), export-context
├── app/views/coedit/internal.py    # updates, versions, state, audit, flags (HMAC)
├── app/views/coedit/embeds.py      # resolve
├── app/views/workspace/export_template.py
├── app/views/workspace/feature_flag.py
├── app/serializers/{page.py, export_template.py}
├── app/urls/{page.py, workspace.py, coedit_internal.py}
├── space/views/page_coedit.py      # public resolve + download (DeployBoard-gated)
├── signals/coedit_revocation.py    # member/page/user/logout hooks → revocation.publish
├── bgtasks/
│   ├── page_version_task.py        # skip when flag on
│   ├── coedit_compaction_task.py   # PageUpdate compaction (30 d)
│   └── coedit_version_prune_task.py# version retention (≥90 d)
├── settings/common.py              # LIVE_SERVER_SECRET_KEY, COEDIT_* settings, beat schedule
└── tests/
    ├── unit/coedit/                # adapter, resolver, template validation, flags, tasks
    └── contract/app/test_coedit_*.py  # endpoints, uniform 404s, HMAC, revocation publish

apps/live/src/
├── env.ts                          # COEDIT_* limits, PDF_EXPORT_* limits
├── hocuspocus.ts                   # register beforeHandleMessage/onAwarenessUpdate via extensions
├── extensions/
│   ├── index.ts                    # + SessionGuard, MessageGuard, Presence, ChangeLog, VersionSnapshotter, EmbedWatch
│   ├── session-guard.ts            # periodic + push re-validation, downgrade/close
│   ├── message-guard.ts            # decode, size, schema, token buckets, WAL append
│   ├── presence-roster.ts          # roster, clientID binding, cross-node deltas
│   ├── change-log.ts               # WAL → Django flusher; replay on load
│   ├── version-snapshotter.ts      # 10-min / 2-min-idle snapshots with contributors
│   ├── embed-watch.ts              # coedit.embed.watch / changed relay
│   ├── database.ts                 # replay PageUpdate+WAL after snapshot on fetch
│   └── redis.ts                    # + REVALIDATE handling, change channels
├── lib/
│   ├── coedit/{limits.ts, token-bucket.ts, awareness-schema.ts, restore.ts, hmac.ts}
│   ├── net/safe-fetch.ts           # SSRF-safe pinned fetch (port of url_security.py)
│   └── auth.ts                     # store identity/features in context
├── controllers/
│   ├── pdf-export.controller.ts    # templateId, audience, new error mappings, preview
│   └── coedit-internal.controller.ts # restore, flush (requireSecretKey)
├── services/
│   ├── coedit/internal-api.service.ts # HMAC client for /api/internal/coedit/*
│   └── pdf-export/{pdf-export.service.ts, template.ts, embeds.ts, worker/}
├── schema/export-template.ts       # zod mirror of contracts/export-template.schema.json
├── lib/pdf/{node-renderers.tsx, template-renderer.tsx}
└── types/{index.ts, admin-commands.ts} # context fields, REVALIDATE, close codes 4005–4007
apps/live/tests/
├── extensions/{session-guard, message-guard, presence-roster, change-log, version-snapshotter}.test.ts
├── lib/net/safe-fetch.test.ts
├── services/pdf-export/{template, limits, embeds}.test.ts
└── integration/{coedit-multiwriter, coedit-revocation, coedit-restore, coedit-load}.test.ts

packages/editor/src/
├── hooks/use-yjs-setup.ts          # namespaced IndexedDB, pending tracking, 4000–4099, coedit-v1 param
├── core/coedit/
│   ├── offline/{meta-store.ts, sync-state.ts, purge.ts, quota.ts}
│   ├── presence/{presence-extension.ts, roster-store.ts}
│   └── stateless.ts                # typed coedit.* messages
├── core/extensions/coedit-embed/   # node, node-view (read-only), resolver client hook
└── **/__tests__/*.test.ts

packages/types/src/coedit/          # shared TS types (roster, stateless msgs, resolver, catch-up, templates)
packages/services/src/page/         # typed API clients (versions restore, resolve, templates, flags, coedit-status)
packages/i18n/src/locales/*/        # new strings

apps/web/
├── store/pages/base-page.ts        # sync status, restore action, embed flag
├── store/workspace/feature-flags.store.ts  # flags per workspace
├── core/components/pages/editor/   # sync indicator, presence stack, offline dialogs (copy-out, 30-day)
├── core/components/pages/version/  # contributors, restore confirm
├── core/components/pages/modals/export-modal.tsx   # template picker
├── core/components/settings/workspace/export-templates/  # admin CRUD + preview
└── store/user/ (sign-out)          # warn + purge offline data
```

**Structure Decision**: Use the existing monorepo layout. Server authority stays split as it is today:
- **Django** is the source of truth for access, persistence, versions, templates, flags and audit.
- **apps/live** enforces session-level guards, relays changes, holds the WAL and ephemeral presence, and renders PDFs.
- **packages/editor** holds reusable, tested client logic.
- **apps/web** holds UI and MobX state.

No new app or service is introduced. Export isolation uses worker threads inside `apps/live` (research §9).

## Phasing (maps to FR-081)

Each phase is shippable on its own behind its sub-flag:

| Phase | Scope | Flag |
|-------|-------|------|
| P0 | Flags, capabilities adapter, audit model, HMAC internal auth, close codes | `FEATURE_COEDIT` |
| P1 | SessionGuard, MessageGuard, WAL + change log, attribution (US1) | `FEATURE_COEDIT` |
| P2 | Presence roster + caret (US3) | `_PRESENCE` |
| P3 | Offline meta, indicator, rejection, 30-day rule, purge (US2) | `_OFFLINE` |
| P4 | Embeds: node, resolver, watch (US5) | `_EMBEDS` |
| P5 | Snapshotter, restore, retention (US4) | `_VERSIONS` |
| P6 | Export: limits, safe-fetch, worker pool, embeds, templates (US6) | `_EXPORT_TEMPLATES` (hardening ships ungated) |
| P7 | Catch-up endpoint (US7) | `_CATCHUP` |

## Risks

- **Hocuspocus internals**: `Connection.readOnly` mutation, and `beforeHandleMessage` being awaited before the ack, must hold in 3.4.4. The integration tests pin this behavior, and a version bump must re-run them.
- **Redis durability**: if Redis runs without AOF, the guarantee degrades to a window of about 1 s. This is documented in deployment notes.
- **Restore content conversion**: converting from Yjs to ProseMirror and back must preserve unique ids and marks. It is covered by round-trip tests on the editor fixture corpus.
- **Re-validation load**: about 1 req/45 s per connection, coalesced per (user, page). The internal `live-access` endpoint is indexed and served from the primary database.

## Complexity Tracking

There are no constitution violations. The deliberate additions are recorded below for reviewers:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|--------------------------------------|
| Redis WAL + Postgres change log | FR-012 durability before ack; FR-070 catch-up needs ordered, attributed updates | Debounced snapshot-only persistence loses up to 10 s of acknowledged edits; a synchronous Postgres write per update hurts SC-001 |
| Server roster for presence identity | FR-031: identity can't be client-supplied | Hocuspocus can't rewrite awareness payloads in flight |
| Worker-thread export pool | FR-063: export must not degrade live editing | Rendering on the Hocuspocus event loop blocks every socket on that node |
| Generic `WorkspaceFeatureFlag` table | FR-080/081: per-workspace, per-phase gating, and no flag system exists | Env-only flags can't target workspaces or Cloud beta cohorts |
| Live→Django HMAC internal API | Change-log, versions and audit writes have no user cookie and carry trusted actor ids | Reusing user cookies can't batch across users, and the shared static header is weaker (existing TODO) |
