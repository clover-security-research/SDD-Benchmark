# Implementation Plan: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Branch**: `001-live-coedit-offline-sync` | **Date**: 2026-11-27 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit-offline-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The work extends Plane's existing realtime stack instead of replacing it. That stack is the Hocuspocus 3 + Yjs collaboration server in `apps/live`, the `y-indexeddb`-backed collaborative editor in `packages/editor`, and the page/version models in `apps/api`. Together they deliver the spec's goals of secure multi-writer editing, presence, offline resync, restorable versions, live embeds, hardened PDF export with templates, and a catch-up endpoint, all under the access model.

The core technical moves are:

1. A new **`AccessGuard`** live extension enforces access per message. It caches access, re-validates it every ≤ 30 s, and reacts at once to **access-change events** that the API publishes on Redis (research R1–R2).
2. A server-side **presence sanitizer** rewrites awareness identity and strips contact data, and awareness is hidden from portal guests (R4–R5).
3. Offline edits that can no longer be applied are **quarantined on the client**, never silently merged or lost (R6).
4. The API owns **version capture with row-lock de-duplication** and a new **restore** flow driven through the restoring user's live connection (R8–R9).
5. A **signed change log** (`PageChange`) supports catch-up sync (R10).
6. **Per-viewer embed resolution**: page embeds use authorized read-only subscriptions, and work-item embeds and server-side paths use an access-checked resolve endpoint (R11).
7. **PDF export** renders in a worker pool, uses an SSRF-safe image fetcher, and supports declarative templates (R12).

User-facing capabilities are gated by `FEATURE_COEDIT` and `COEDIT_PHASES`. Security hardening is always on (R7).

## Technical Context

**Language/Version**:
- TypeScript 5.x in strict mode (`apps/live`, `apps/web`, `apps/space`, `packages/*`), running on Node.js (repo-pinned LTS).
- Python 3.12 (`apps/api`, Django 5.2.17).

**Primary Dependencies**:
- Live server: `@hocuspocus/server` and its extensions 3.4.4, `yjs` 13.6, `y-protocols`, `@tiptap/y-tiptap` 3.0.9 (`updateYFragment`), `@react-pdf/renderer` 4.x, `sharp`, `effect`, `zod`, `ioredis`.
- Editor: Tiptap 3.31.3, `@hocuspocus/provider` 3.4.4, `y-indexeddb`, and new `@tiptap/extension-collaboration-caret` 3.31.3 (added through `catalog:`).
- API: Django REST Framework, Celery 5.5 + beat, `redis` 5.0.4, and `jsonschema` 4.26.0 (already in `uv.lock` as a transitive dependency, promoted to a direct dependency with `uv add`).
- Web: React, MobX 6 stores, and `@makeplane/propel`/`@plane/blocks` components.
- Built-in only: `node:worker_threads` and `node:net` `BlockList`. No new packages are needed for these.

**Storage**:
- PostgreSQL: `Page` gets `change_seq`. `PageVersion` gets `kind`, `capture_reason`, `content_hash`, `contributors` and `restored_from`. New tables: `PageChange`, `PageActivity`, `PageExportTemplate`.
- Redis (existing): Hocuspocus pub/sub, the new `plane:live:access` channel, idle-capture tokens, contributor sets with 1-day TTL, and DRF throttle cache.
- Object storage (existing): image assets.
- Browser IndexedDB: the existing `y-indexeddb` stores and a new `plane-coedit-quarantine` store.

**Testing**:
- pytest through `docker-compose-test.yml` (contract tests in `plane/tests/contract/app/*_app.py`, unit tests in `plane/tests/unit/`).
- vitest in `apps/live` (unit tests, plus integration tests with real `@hocuspocus/provider` clients) and in `packages/editor`.
- Repo gates: `pnpm check` and `pnpm --filter=@plane/i18n sync:check`.

**Target Platform**:
- Linux containers: API, Celery worker/beat, live nodes (≥ 2 behind a load balancer), Redis, Postgres.
- Evergreen desktop browsers for `apps/web` and `apps/space`. Native mobile clients are out of scope (spec Assumption 10) and use only the REST and WebSocket contracts.

**Project Type**: Web application in a pnpm/turbo monorepo: Django API + Node realtime server + React web/space apps + shared packages.

**Performance Goals**:
- p95 change propagation under 1 s across nodes (SC-001).
- At least 50 participants and 20 editors per page.
- Presence updates p95 under 1 s.
- Embed refresh under 5 s.
- PDF export of 50 printed pages in under 30 s at p95.
- Per-keystroke authorization costs no network round-trip (served from the cached `AccessState`).

**Constraints**:
- Revocation takes effect within 30 s on all nodes.
- Limits: 2 MiB per message, 10 MiB per page, 100 msgs/s per connection, 10 MiB / 40 MP per image, 1 MiB per template, 200 pages / 100 images / 60 s per export. All are configurable by the operator.
- Embeds, versions, catch-up, presence and export never disclose content the recipient cannot read.
- The server never contacts internal networks during export.
- Logs contain no page content.

**Scale/Scope**:
- 7 user stories and 46 functional requirements.
- About 4 apps and 3 packages touched.
- 4 phased migrations.
- Rollout in 7 phases, as listed in FR-044.

All of the above were resolved in [research.md](./research.md). No `NEEDS CLARIFICATION` items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` has not been ratified; it is still the unfilled template with no principles. The binding project rules in `AGENTS.md` are therefore used as the gates:

| # | Gate (source: `AGENTS.md`) | Plan compliance | Pre-research | Post-design |
|---|---|---|---|---|
| G1 | Internal deps use `workspace:*`, external deps use `catalog:` | New `@tiptap/extension-collaboration-caret` is added to the `pnpm-workspace.yaml` catalog at 3.31.3 and referenced with `catalog:`. No other new JS deps (worker threads and `BlockList` are built in). | PASS | PASS |
| G2 | TypeScript strict, all files typed | All new TS modules are typed. Wire messages are described by zod schemas and TS unions ([live-websocket-protocol.md](./contracts/live-websocket-protocol.md)). | PASS | PASS |
| G3 | oxfmt / OxLint pass (`pnpm check`) | Included in the quickstart automated checks. `apps/live` must stay under `--max-warnings=119`. | PASS | PASS |
| G4 | MobX stores in each app's `store/` | `syncStatus`, presence and quarantine state live in `apps/web/store/pages/base-page.ts` / `page-editor-info.ts`. The export-template store goes in `apps/web/store/`. | PASS | PASS |
| G5 | All features need unit tests with the package's framework | pytest for the API and vitest for live/editor (research R14). Each FR group maps to tests in quickstart. | PASS | PASS |
| G6 | Primitives from `@makeplane/propel`, composites from `@plane/blocks` | The presence strip, sync badge (extends the existing `offline-badge.tsx`/`syncing-badge.tsx`), restore confirm, quarantine banner, and template settings form use propel/blocks. | PASS | PASS |
| G7 | Backend deps via uv (`pyproject.toml` + `uv.lock` committed) | `uv add jsonschema==4.26.0`. Both files are committed. | PASS | PASS |
| G8 | Migrations via `makemigrations`, commit `migrations_lockfile.txt`, never hand-edit | One migration per phase (`versions`, `catchup`, `export`, `activity`). Each is generated with `uv run python manage.py makemigrations db -n <name>`. | PASS | PASS |
| G9 | i18n: `en` source of truth, all locales same keys, `translate` skill, `sync:check` | New strings go in the `packages/i18n/src/locales/*/` page namespaces. The `translate` skill is used during implementation. | PASS | PASS |
| G10 | New `.py/.ts/.tsx` files carry the `COPYRIGHT.txt` header; PRs target `preview` | Required for every new file listed under Project Structure. | PASS | PASS |
| G11 | Error handling: try/catch with typed errors, logged | Live uses `AppError` and Effect tagged errors. The API returns typed `error_code`s. Audit events are emitted on a dedicated logger (R13). | PASS | PASS |

**Result**: no violations, so Complexity Tracking is empty. One scope decision needs mention, though it is not a gate violation: security hardening is deliberately **not** behind `FEATURE_COEDIT` (R7). The reason is that FR-044's "behavior unchanged" refers to what authorized users see, and those controls are invisible to them.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit-offline-sync/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── live-websocket-protocol.md
│   ├── rest-api.md
│   ├── access-events.md
│   └── export-template.schema.json
├── checklists/requirements.md   # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

In the tree below, `+` marks a new file and `~` a modified one.

```text
apps/api/plane/
├── db/models/page.py                     ~ Page.change_seq; PageVersion fields; + PageChange, PageActivity
├── db/models/page_export_template.py     + PageExportTemplate (exported via db/models/__init__.py ~)
├── db/migrations/0126_…0129_*.py         + generated per phase (with migrations_lockfile.txt ~)
├── app/views/page/live.py                ~ is_locked/is_archived/role; read_only on lock/archive
├── app/views/page/base.py                ~ signed live fields on description PATCH; X-Page-Seq; publish access events
├── app/views/page/version.py             ~ new fields; + PageVersionRestoreEndpoint
├── app/views/page/changes.py             + PageChangesEndpoint (catch-up) + PageChangesThrottle
├── app/views/page/activity.py            + PageActivityEndpoint
├── app/views/page/embed.py               + EmbedResolveEndpoint
├── app/views/workspace/export_template.py + PageExportTemplateViewSet (admin writes)
├── app/serializers/page.py               ~ version/activity/template serializers
├── app/urls/page.py, app/urls/workspace.py ~ routes
├── space/views/page.py, space/urls/page.py + public anchor live-access + public embeds resolve + public page content
├── app/views/project/member.py, workspace/member.py, user/*, authentication/views/*/signout ~ publish access events
├── utils/live_events.py                  + publish_access_event (on_commit, Redis)
├── utils/live_signature.py               + HMAC verify for X-Plane-Live-Signature
├── utils/security_log.py                 + `plane.security` audit logger helpers
├── bgtasks/page_version_task.py          ~ capture_page_version (active/idle, lock, hash, contributors)
├── bgtasks/page_retention_task.py        + prune_page_versions / prune_page_changes (beat)
├── settings/common.py                    ~ LIVE_SERVER_SECRET_KEY, FEATURE_COEDIT, retention settings, beat schedule
├── license/… instance config             ~ is_coedit_enabled, coedit_phases
└── tests/contract/app/test_page_*_app.py, tests/unit/bgtasks/test_page_version_capture.py  +

apps/live/src/
├── env.ts                                ~ FEATURE_COEDIT, limits, LIVE_ASSET_ORIGINS, export pool settings
├── server.ts                             ~ express-ws wsOptions.maxPayload
├── hocuspocus.ts                         ~ register AccessGuard, presence hooks
├── controllers/collaboration.controller.ts ~ guest socket awareness-frame filter
├── controllers/pdf-export.controller.ts  ~ templateId, limits, public route
├── extensions/access-guard.ts            + AccessState, revalidation timer, Redis access events, rate/size limits
├── extensions/presence.ts                + awareness sanitizer, recent-activity, viewer counts
├── extensions/restore.ts                 + coedit.restore stateless handler (flush → API → updateYFragment)
├── extensions/database.ts                ~ change_update + contributors + signature on store
├── extensions/index.ts                   ~ ordering
├── lib/auth.ts                           ~ profile capture, published_page type, AccessState init
├── lib/stateless.ts                      ~ route coedit.* messages
├── lib/live-signature.ts                 + HMAC signing
├── lib/safe-fetch.ts                     + SSRF-safe image fetcher (BlockList, pinned lookup, redirects, caps)
├── lib/pdf/template.ts                   + zod template schema + literal placeholder fill
├── lib/pdf/embed-renderer.tsx            + restricted placeholder / nested depth+cycle
├── services/pdf-export/worker-pool.ts    + worker_threads pool, queue, 60 s terminate
├── services/pdf-export/render.worker.ts  + rendering entry for workers
├── services/pdf-export/pdf-export.service.ts ~ limits, buffers-only images, embeds, templates
├── services/user.service.ts              ~ extended live-access typing, public anchor access
├── types/admin-commands.ts, types/index.ts ~ close codes 4004–4006, context fields
└── (tests) apps/live/tests/{extensions,lib,services,integration}/…  +

packages/editor/src/
├── hooks/use-yjs-setup.ts                ~ sync status, quarantine on reject/4004/4001, coedit.* handling
├── core/sync/sync-status.ts              + SyncStatusManager
├── core/sync/quarantine.ts               + IndexedDB quarantine store + HTML/MD export
├── extensions/collaboration-caret.ts     + caret/selection rendering, section tracking
├── extensions/page-embed/                + node, view, depth/cycle resolver, read-only multiplexed provider
├── extensions/work-item-embed/           ~ restricted placeholder, polling resolve
└── types/config.ts                       ~ TUserDetails += avatar (client value is display-only)

packages/types/src/      ~ instance config flag, page version/activity/change/template/embed types
packages/services/src/   ~ page version restore, activity, embeds resolve, export templates clients
packages/i18n/src/locales/*/  ~ new strings (all locales)

apps/web/
├── store/pages/base-page.ts, page-editor-info.ts ~ syncStatus, presence, quarantine, restore actions
├── store/workspace/export-template.store.ts      + admin template store
├── components/pages/header/{offline-badge,syncing-badge}.tsx ~ four-state sync indicator
├── components/pages/header/presence-strip.tsx    + avatar strip + guest count
├── components/pages/editor/quarantine-banner.tsx + copy/download unsynced
├── components/pages/version/*                     ~ contributors, restore confirm
├── components/pages/navigation-pane/tab-panels/activity.tsx + restore activity
├── components/pages/modals/export-*              ~ template selection
└── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/templates/ + admin template settings

apps/space/
├── app/[workspaceSlug]/pages/[anchor]/  + read-only published page viewer (live, guest awareness-free)
└── core/store/published-page.store.ts   + viewer count, PDF download
```

**Structure Decision**: The existing monorepo layout is used as it is. Server rules go where the matching responsibility already lives:
- **authorization data and persistence** → `apps/api` (Django). This is the single source of truth for access, versions, the change log and templates.
- **realtime enforcement, presence and rendering** → `apps/live`, as Hocuspocus extensions next to the existing `database`, `redis` and `force-close-handler` extensions.
- **editor and offline behavior** → `packages/editor`.
- **UI and state** → `apps/web` / `apps/space`, with stores in each app's `store/`.

No new app or package is introduced.

## Rollout phases (FR-044)

| Phase | Ships | Gate |
|---|---|---|
| 0 | Hardening: AccessGuard, revalidation and events, lock/archive read-only, size/flood limits, presence identity rewrite (server), export SSRF guard and worker pool | always on |
| 1 | Live editing UX (access-changed messaging, edit-rejected resync) | `FEATURE_COEDIT` |
| 2 | Presence UI (caret, strip, recent activity, guest count) | `+presence` |
| 3 | Offline UX (4-state indicator, quarantine and download) | `+offline` |
| 4 | Embeds (page-embed node, resolve endpoints) | `+embeds` |
| 5 | Versions (capture policy, retention, restore, activity) | `+versions` |
| 6 | Export (templates, embeds in PDF, portal download) | `+export` |
| 7 | Catch-up (`PageChange`, `/changes/`, `X-Page-Seq`) | `+catchup` |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations; nothing to justify.
