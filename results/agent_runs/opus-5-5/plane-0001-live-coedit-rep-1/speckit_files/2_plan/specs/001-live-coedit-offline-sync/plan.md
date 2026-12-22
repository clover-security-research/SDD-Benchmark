# Implementation Plan: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Branch**: `001-live-coedit-offline-sync` | **Date**: 2026-11-29 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-live-coedit-offline-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature extends Plane's existing Hocuspocus/Yjs live server (`apps/live`), page storage (`apps/api`), editor package (`packages/editor`) and pages UI (`apps/web`). It does not replace them. Its goal is to make multi-writer page editing secure, durable and observable, and to add presence, offline resync, version restore, live embeds, templated PDF export and a mobile catch-up API. Every part is gated by the phased `FEATURE_COEDIT` instance flag.

The core technical moves are:

1. **Access**: live caches access per connection and checks write access on every message. It re-validates every ≤ 60 s and reacts to Redis `access_changed` events that Django publishes from `on_commit` hooks.
2. **Durability**: live persists through a new secret-authenticated internal Django endpoint. In one row-locked transaction that endpoint appends an incremental Yjs update to a per-page sequenced log (`PageUpdate`) and captures versions.
3. **Restore**: restores are applied as Yjs operations on the live document, so concurrent edits and offline caches stay consistent.
4. **Embeds and export**: embeds and exports always resolve through one Django endpoint that authorizes each embedded entity for the requesting user. PDF rendering moves to a worker-thread pool. External images are fetched only through Django's existing SSRF-safe `pinned_fetch_following_redirects`.
5. **Presence identity**: the live server assigns identity, and clients may only send their own cursor, selection and section.

The full rationale is in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.8 on Node ≥ 22.22 (`apps/live`, `apps/web`, `packages/*`), Python 3.12 with Django 5.2 and DRF 3.18 (`apps/api`)

**Primary Dependencies**: All of these are already in the repo; **no new runtime dependencies**.
- Live server: `@hocuspocus/server` and its extensions (database, redis) 3.4.4, `yjs` 13.6, `y-protocols`, `@react-pdf/renderer`, `effect`, `ioredis`, `@sesamecare-oss/redlock`, Express plus `express-ws`, and `node:worker_threads`.
- Editor and client: `@hocuspocus/provider`, `y-indexeddb`, `@tiptap/*` 3.31 including the `yCursorPlugin` in `@tiptap/y-tiptap`.
- Web: React 19 and MobX.
- API: Celery and django-celery-beat, plus redis-py.

**Storage**: PostgreSQL holds the new tables `PageLiveState`, `PageUpdate`, `PageOfflineDraft`, `PageExportTemplate` and `CoeditAuditEvent`, plus an extended `PageVersion`. Redis carries Hocuspocus fan-out, the `hocuspocus:admin` channel with the new `access_changed` command, the new `coedit:entity-changed` channel, Redlock keys and export rate-limit counters. Browser IndexedDB holds the user-scoped Yjs cache and co-edit metadata. Object storage (existing) holds images and assets.

**Testing**: pytest contract and unit tests in `apps/api/plane/tests/`, run via `docker-compose-test.yml`. Vitest covers `apps/live`, `packages/editor` and `apps/web`. Live integration tests run two Hocuspocus instances against one Redis.

**Target Platform**: Linux containers (api, worker, beat, live), served through the Caddy proxy (`apps/proxy`) on Cloud and self-managed. Clients are evergreen browsers with IndexedDB. Mobile clients use the REST catch-up endpoint.

**Project Type**: A web application in a monorepo with a Django API, a Node live server, React SPAs and shared packages.

**Performance Goals**:
- Edit relay p95 < 1 s (SC-001).
- Cached authorize decision p99 < 10 ms (PRD internal target).
- Page editable < 2 s after open (SC-009).
- Restore visible to all participants < 2 s (SC-008).
- Embed freshness < 5 s (FR-028).
- Typical export < 30 s (SC-007).

**Constraints**:
- Revocation takes effect within ≤ 30 s, with re-validation every ≤ 60 s.
- Frames ≤ 2 MiB, at 60 msgs/s with bursts of 300.
- Awareness state ≤ 4 KiB, and the presence trail is kept in memory for 10 minutes.
- The offline auto-merge window is 30 days.
- Embeds: depth ≤ 3 and ≤ 50 per render.
- Export: ≤ 120 s, ≤ 100 MB, 10 exports per minute per user. Images ≤ 20 MB, fetched in ≤ 10 s.
- Versions: keep everything for 30 days, then one per day for up to 1 year.
- With the flag off, behaviour must be byte-for-byte the current path.

**Scale/Scope**:
- Designed for at least 50 concurrent editors per page and thousands of open documents per live node, across N live nodes.
- 7 user stories and 44 functional requirements.
- Roughly 6 new Django endpoints, 3 internal endpoints, 1 migration, 3 new live extensions, 1 new editor node, plus new web UI for presence, offline/unsynced state, restore, embeds and the template admin.

No items remain marked NEEDS CLARIFICATION. All open points were resolved in [research.md](./research.md) (R1–R15) and recorded there as decisions.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: it has no ratified principles, so it imposes no constitution-level gates. Writing the constitution is a separate Spec Kit step (`/speckit-constitution`) and was out of scope here. As the binding substitute, this plan is gated on the repository's own rules in `AGENTS.md`:

| Gate (source: AGENTS.md) | Pre-design | Post-design | How the plan satisfies it |
|---|---|---|---|
| Use the existing stack and structure (`workspace:*`, `catalog:`, MobX stores in `apps/web/store`, primitives from propel, composites from `@plane/blocks`) | PASS | PASS | No new runtime dependencies. New stores go in `apps/web/store/pages/`. UI uses `@makeplane/propel` and `@plane/blocks/*`. |
| TypeScript strict and all files typed; Python files linted with ruff | PASS | PASS | New types go in `packages/types/src/page/coedit.ts`. Ruff and `pnpm check` are in the quickstart. |
| **All features require unit tests** using the per-package framework | PASS | PASS | Test files for each layer are listed in Project Structure (pytest contract and unit tests, vitest). |
| Migrations via `makemigrations`, with `migrations_lockfile.txt` committed | PASS | PASS | A single `db` migration is generated with the command. The quickstart runs `makemigrations --check`. |
| Backend dependencies through uv (`pyproject.toml` and `uv.lock`) | PASS (none added) | PASS | — |
| Translations: `en` is the source and every locale has the same keys, edited with the `translate` skill | PASS | PASS | New `coedit.*` keys go in `page.json` and `workspace-settings.json`, and `sync:check` runs in CI (R14). |
| COPYRIGHT header on new `.py`, `.ts` and `.tsx` files | PASS | PASS | Applies to every new file below. |
| Error handling with try/catch and proper error types, logged | PASS | PASS | Live uses `AppError` and Effect tagged errors. Django uses DRF responses and `log_exception`. |
| PRs target `preview` | N/A here | N/A | Applies when the PR is opened. |

**Result**: PASS, with no violations, so Complexity Tracking only records deliberate design trade-offs.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit-offline-sync/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R15
├── data-model.md        # Phase 1: entities, constraints, state machines
├── quickstart.md        # Phase 1: run + validation scenarios
├── contracts/
│   ├── live-websocket-protocol.md   # WS params, guards, stateless messages, close codes
│   ├── rest-api.md                  # user-facing Django endpoints
│   ├── internal-live-api.md         # live↔Django secret-key HTTP + Redis channels
│   ├── pdf-export-http.md           # /pdf-export and /pdf-export/public
│   └── export-template-schema.md    # declarative template definition
├── checklists/requirements.md       # (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks, NOT created here)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/
│   ├── page.py                      # + PageLiveState, PageUpdate, PageOfflineDraft; PageVersion fields
│   ├── coedit.py                    # NEW: PageExportTemplate, CoeditAuditEvent
│   └── __init__.py                  # export new models
├── db/migrations/0126_coedit_live_state_updates_templates.py   # generated
├── app/permissions/
│   ├── page_access.py               # NEW: get_page_access() shared helper (R13)
│   └── live_server.py               # NEW: IsLiveServer (constant-time secret check)
├── app/views/page/
│   ├── live.py                      # live-access → helper; + coedit_phases, last_synced_at, lock/archive read_only
│   ├── version.py                   # + restore endpoint, extended serializer fields
│   ├── coedit.py                    # NEW: features, offline-drafts, embeds/resolve, updates (catch-up)
│   └── internal.py                  # NEW: internal store, fetch-image, audit
├── app/views/workspace/export_template.py   # NEW: template CRUD + preview validation
├── app/serializers/page.py          # + version fields; NEW export template serializers (declarative validator)
├── app/urls/page.py, app/urls/workspace.py  # routes
├── space/views/page_export.py       # NEW: public export-content (published-only)
├── space/urls/…                     # route
├── utils/coedit/
│   ├── flags.py                     # NEW: coedit_phases(workspace) from InstanceConfiguration
│   ├── events.py                    # NEW: publish access_changed / entity-changed via on_commit
│   ├── version_token.py             # NEW: signed {page, seq} tokens
│   └── embeds.py                    # NEW: resolver (depth/budget/cycle/same-workspace)
├── bgtasks/
│   ├── page_version_task.py         # flag-aware: legacy path unchanged when off
│   └── coedit_tasks.py              # NEW: capture_idle_page_versions, prune_page_versions, compact_page_updates
├── celery.py                        # beat entries
├── license/…/instance config        # FEATURE_COEDIT, FEATURE_COEDIT_WORKSPACES, COEDIT_EXPORT_IMAGE_HOSTS
├── settings/common.py               # LIVE_SERVER_SECRET_KEY
├── (signals in) app/views/project/member.py, workspace/member.py, page/base.py,
│   authentication/ sign-out, db/models/session.py   # publish access_changed
└── tests/
    ├── contract/app/test_coedit_live_access_app.py
    ├── contract/app/test_coedit_version_restore_app.py
    ├── contract/app/test_coedit_embed_resolve_scope_app.py
    ├── contract/app/test_coedit_page_updates_app.py
    ├── contract/app/test_coedit_offline_draft_app.py
    ├── contract/app/test_coedit_export_template_app.py
    ├── contract/app/test_coedit_internal_live_app.py
    ├── contract/app/test_coedit_public_export_content_app.py
    └── unit/coedit/ (test_flags.py, test_version_token.py, test_template_validator.py,
                      test_retention.py, test_access_events.py, test_fetch_image_ssrf.py)

apps/live/src/
├── hocuspocus.ts                    # flag-aware debounce (2s/5s), new extensions
├── lib/auth.ts                      # store identity (no email), coedit_phases, staleOffline, lastValidatedAt
├── extensions/
│   ├── database.ts                  # store via internal endpoint when multiwriter on; emit `persisted`
│   ├── message-guard.ts             # NEW: size/rate/readOnly/awareness validation, audit refusals
│   ├── access-revalidator.ts        # NEW: periodic + `access_changed` handling, downgrade/close
│   ├── presence.ts                  # NEW: identity map, activity ring buffer, snapshots
│   ├── embed-index.ts               # NEW: per-doc ref index, entity-changed → embed_invalidate
│   └── force-close-handler.ts       # register access_changed handler alongside force_close
├── controllers/
│   ├── internal.controller.ts       # NEW: POST /internal/documents/:id/restore (requireSecretKey)
│   └── pdf-export.controller.ts     # templates, rate limit, /public route, new error codes
├── services/
│   ├── internal-api.service.ts      # NEW: secret-key client for /api/internal/live/*
│   ├── audit.service.ts             # NEW: batched audit sink
│   └── pdf-export/                  # embeds via resolver, image proxy, template layout, worker pool
├── lib/pdf/
│   ├── render-worker.ts             # NEW: worker_threads entry
│   └── template-layout.tsx          # NEW: header/footer/cover/styles from definition
├── schema/export-template.ts        # NEW: Effect Schema mirror of the template contract
├── types/admin-commands.ts          # + ACCESS_CHANGED command, close codes 4010/4011/4013/4029
└── tests/ (extensions/message-guard.test.ts, extensions/access-revalidator.test.ts,
           extensions/presence.test.ts, controllers/internal-restore.test.ts,
           services/pdf-export/template-and-limits.test.ts,
           integration/coedit-multinode.test.ts, integration/coedit-latency.test.ts)

apps/proxy/Caddyfile.ce, Caddyfile.aio.ce   # respond 404 for /api/internal/* and /live/internal/*

packages/
├── editor/src/
│   ├── hooks/use-yjs-setup.ts       # user-scoped IDB name, lastSyncedSeq param, persisted/access/merge handling
│   ├── helpers/coedit-offline.ts    # NEW: meta store, pending snapshot, batch split, logout purge
│   ├── extensions/page-embed/       # NEW: page-embed atom node (refs only)
│   ├── extensions/presence/         # NEW: yCursorPlugin wiring with server identity map
│   └── hooks/__tests__/ (coedit-offline.test.ts, page-embed.test.ts)
├── types/src/page/coedit.ts         # NEW: phases, stateless message, resolve, template, catch-up types
├── services/src/page/coedit.service.ts      # NEW: features, restore, drafts, resolve, templates, updates
├── i18n/src/locales/*/page.json, workspace-settings.json   # coedit.* keys (all locales)
└── constants/src/coedit.ts          # NEW: phase names, limits shared by web/live

apps/web/
├── store/pages/coedit.store.ts      # NEW: phases, presence, sync status, unsynced drafts (MobX)
├── store/user/index.ts              # signOut → purge user IndexedDB
├── components/pages/
│   ├── header/ (offline-badge.tsx, syncing-badge.tsx → unsynced count, presence-avatars.tsx NEW)
│   ├── editor/coedit-banners.tsx    # NEW: access lost / manual merge / restored banners
│   ├── editor/embeds/page-embed-card.tsx    # NEW: ok / restricted / unavailable / link
│   ├── version/ (root.tsx, main-content.tsx → contributors + Restore with confirm)
│   └── modals/export-page-modal.tsx # template picker, new errors
└── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/export-templates/   # NEW admin UI

apps/admin/app/(all)/(dashboard)/general/   # FEATURE_COEDIT*, COEDIT_EXPORT_IMAGE_HOSTS fields
```

**Structure Decision**: The feature uses the existing monorepo layout and touches no new apps or packages:
- `apps/api` holds all authorization, persistence, the flag and audit.
- `apps/live` holds real-time transport, message guards, presence and PDF rendering.
- `packages/editor` holds the client-side Yjs, offline and node work.
- `packages/types`, `packages/services`, `packages/constants` and `packages/i18n` hold shared contracts and strings.
- `apps/web` holds the UI and MobX state.
- `apps/admin` holds the instance flag configuration.
- `apps/space` gets **no** UI changes in this feature, because the portal has no page rendering. Only its server-side endpoint is added (see research R11).

## Phase Rollout Mapping (FR-042)

| Phase flag | Server pieces | Client pieces |
|---|---|---|
| `multiwriter` | Internal store, PageUpdate/seq, `persisted`, MessageGuard, AccessRevalidator, `access_changed` events, lock/archive read-only | Saved indicator, access banners, new close codes |
| `presence` | Presence extension, awareness validation | Avatars, carets, activity trail |
| `offline` | `lastSyncedSeq`/`staleOffline`, offline-drafts endpoint | User-scoped IDB, unsynced count, export of blocked edits, logout purge |
| `embeds` | Resolver, embed index, entity-changed channel | page-embed node, embed cards, picker |
| `versions` | Auto/idle capture, retention, restore endpoint, live restore | Contributors list, Restore UI |
| `export` | Worker pool, rate limit, templates, image proxy, public export | Template picker, template admin |
| `catchup` | `/updates/` endpoint, version tokens, compaction | — (mobile pod) |

Dependencies: `presence`, `offline`, `embeds`, `versions` and `catchup` require `multiwriter`, because the seq log, `persisted` acknowledgements and version tokens are all produced by the `multiwriter` internal store path. `export` works on its own. The `coedit_phases()` helper drops any phase whose prerequisite is disabled.

## Risks & Mitigations

- **More frequent stores (2 s instead of 10 s) raise Django write load.** Mitigations: one row-locked transaction per store, incremental updates are small, and the debounce is configurable through `COEDIT_STORE_DEBOUNCE_MS` and `COEDIT_STORE_MAX_DEBOUNCE_MS`.
- **The internal endpoints are a new trust boundary.** Mitigations: the shared secret is compared in constant time, the proxy blocks the routes, contract tests cover a missing or wrong secret, and the endpoint never accepts user identity except the server-derived `actor_ids`.
- **A client could lie about `lastSyncedSeq` (30-day rule).** This is accepted as a merge-quality risk, not an access risk (see research R5).
- **The portal has no page UI.** FR-036 is enforced server-side, and the UI is a follow-up (research R11).

## Complexity Tracking

There are no constitution violations. These are deliberate trade-offs, recorded for reviewers:

| Decision | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Internal secret-key Django endpoints (store, fetch-image, audit) | Stores must survive the triggering user's revocation, and contributors and the update log must not be forgeable through the public PATCH | Cookie-authenticated stores fail after revocation and let users forge `actor_ids` |
| Restore applied inside live as Yjs operations | Clients with IndexedDB caches would otherwise re-merge pre-restore content, and concurrent edits must survive | Overwriting `description_binary` in Django is reverted by the next sync |
| Worker-thread PDF rendering | Rendering on the main loop blocks keystroke relay for everyone on that node | Keeping the main-loop render violates "no other users affected" (FR-035) |
| Image fetch delegated to Django | Reuses the vetted SSRF guard (`url_security.py`) | A second SSRF implementation in Node duplicates tricky IP and redirect edge cases |
