# Implementation Plan: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Branch**: `001-live-coedit` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend Plane's existing page collaboration stack — the Hocuspocus/Yjs realtime server in `apps/live`, the TipTap editor in `packages/editor`, the Django API in `apps/api`, and the web app in `apps/web` — into the full Live Co-edit feature: hardened multi-writer editing, server-authoritative presence, account-scoped offline editing, per-viewer live embeds, automatic versions with restore, bounded server-side PDF export with declarative templates, and an HTTP catch-up path, all behind a per-workspace `FEATURE_COEDIT` flag with seven ordered phases.

The repository already ships a multi-writer Yjs document per page, IndexedDB caching, a per-connection access check (`live-access`), page versions, and a PDF export endpoint. The plan therefore adds the missing guarantees rather than a new stack:

- **Access**: one Django capability resolver (`page.read` / `page.write`) used by every surface; the live server re-checks each open session at most every 20 s (plus push invalidation from Django) so access changes land within 60 s without a per-keystroke check; everything fails closed.
- **Presence**: clients send only cursor and section; the live server binds each awareness client id to the authenticated connection and distributes an identity roster built from account data, projected per recipient. Public viewers get a one-way stream with a viewer count and no inbound channel.
- **Embeds**: a reference-only editor node; Django resolves content per viewer (depth 5, cycle detection, cap 100) for the screen, version preview, export, and public audiences alike.
- **Versions/restore**: version boundaries driven by the live server, written by Django under a row lock; restore is a forward CRDT transaction serialised per page, preceded by a pre-restore version.
- **Export**: rendering moved to a bounded worker pool; images only as validated data URIs fetched through an SSRF-safe fetcher; templates are a closed JSON schema with four literal tokens.
- **Catch-up**: an authenticated, rate-limited live-server endpoint that returns a Yjs diff against the client's signed sync token, in bounded pages.

## Technical Context

**Language/Version**: TypeScript 5.8 (Node.js, ESM) for `apps/live`, `apps/web`, `apps/space`, `packages/*`; Python 3.12 for `apps/api`

**Primary Dependencies**: Hocuspocus 3.4.4 (`@hocuspocus/server`, `extension-redis`, `extension-database`, `provider`), Yjs 13.6 + `y-protocols` + `y-indexeddb`, TipTap 3.31 (`@tiptap/core`, `@tiptap/extension-collaboration`, `@tiptap/y-tiptap`), Express 4 + `express-ws`, `ioredis`, `@sesamecare-oss/redlock`, `@react-pdf/renderer` 4.8, `sharp`, `effect` 3.20, `zod` 4, `axios`; Django 5.2 + Django REST Framework 3.18, Celery 5.5, `redis`/`django-redis`; React 19, React Router, MobX, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`. No new runtime dependency is planned (see research R-17).

**Storage**: PostgreSQL (pages, page versions, new co-edit tables); Redis/Valkey (Hocuspocus pub/sub and locks, plus new transient keys for contributors, presence activity, rate limits, catch-up cursors); S3-compatible object storage (page image assets); browser IndexedDB (offline Yjs state)

**Testing**: `vitest` in `apps/live` (`apps/live/tests`), `packages/editor`, `packages/services`; `pytest` in `apps/api` (`plane/tests/unit`, `plane/tests/contract/app`) run through `docker-compose-test.yml`. `apps/web` and `apps/space` have no test runner, so testable client logic is placed in `packages/editor` and covered there.

**Target Platform**: Linux containers (API, live server, web, space, Caddy proxy); evergreen desktop and mobile browsers. No mobile client lives in this repository; Stories 3 and 7 are delivered to it as the contracts in `contracts/`.

**Project Type**: Web application in a pnpm/turbo monorepo — Django API + Node realtime service + React front ends + shared packages

**Performance Goals**: change propagation p95 ≤ 1 s (SC-001); ≥ 25 simultaneous editors and ≥ 100 viewers per page with no perceptible typing delay (SC-004); open-to-editable p95 ≤ 2 s (SC-005); typical PDF export p95 ≤ 30 s (SC-010); day-old catch-up on a typical page < 5 s on a mobile connection (SC-013); embed refresh ≈ 10 s

**Constraints**: access changes applied to open sessions ≤ 60 s with no access check on the keystroke path (FR-011, FR-012); fail closed when access cannot be confirmed (FR-008); presence removal ≤ 30 s; no stored copy of embedded content (FR-031); export must not contact internal addresses (FR-040); flag off ⇒ current behaviour unchanged (FR-049, SC-014); all new strings in all 22 locales (FR-052); new `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header

**Scale/Scope**: 7 user stories, 52 functional requirements, delivered in 7 flag-gated phases; touches 4 apps and 5 shared packages; 3 new database tables, 2 altered tables, ~14 new HTTP endpoints, 1 new one-way stream, 6 new realtime message types

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it contains placeholder tokens only and no ratified principles, so it defines no gates. Running `/speckit-constitution` is outside this step. In its place, the checked-in project rules in `AGENTS.md` are used as the working gates, and the feature's own non-negotiable requirements are added as design gates.

| # | Gate (source) | Pre-research | Post-design |
|---|---------------|--------------|-------------|
| G1 | Use existing languages, frameworks and layout; `workspace:*` / `catalog:` imports (AGENTS.md Code Style) | PASS | PASS — no new app, package or runtime dependency |
| G2 | Strict TypeScript; oxlint/oxfmt clean; `pnpm check` (AGENTS.md) | PASS | PASS — the `apps/live` oxlint warning budget (`--max-warnings=119`) is not raised |
| G3 | Every feature has unit tests in the package's existing framework (AGENTS.md Testing) | PASS | PASS — each phase lists vitest/pytest coverage; web-only logic is moved into `packages/editor` so it is testable |
| G4 | Migrations via `makemigrations` with `migrations_lockfile.txt` committed (AGENTS.md Migrations) | PASS | PASS — one migration per phase that needs one, all in app `db` |
| G5 | Backend dependencies via uv only (AGENTS.md) | PASS | PASS — no Python dependency added |
| G6 | Locale parity across all languages; `translate` skill and `sync:check` (AGENTS.md Translations) | PASS | PASS — strings added per phase, `en` first |
| G7 | MobX stores in `apps/web/store`; primitives from `@makeplane/propel`, composites from `@plane/blocks` (AGENTS.md) | PASS | PASS |
| G8 | PRs against `preview`; copyright header on new source files (AGENTS.md) | PASS | PASS |
| G9 | Fail closed: no surface serves content when identity or access cannot be confirmed (spec FR-008) | PASS | PASS — see research R-02, R-03 |
| G10 | Flag off ⇒ no behaviour change (spec FR-049, SC-014) | PASS | PASS — every new code path is selected by the per-workspace flag returned from the access check; see Complexity Tracking for the one deliberate exception |

No gate fails. One justified deviation is recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md          # Django endpoints (browser-facing and internal)
│   ├── live-http.md         # Live-server HTTP endpoints and the public stream
│   ├── live-websocket.md    # Collaboration socket: handshake, messages, close codes, limits
│   └── editor-schemas.md    # Embed node, export template schema, offline storage keys
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/
│   ├── page.py                      # Page.content_epoch; PageVersion.kind / contributors / restored_from
│   ├── coedit.py                    # NEW: WorkspaceCoeditSetting, PageExportTemplate, PageAuditEvent
│   └── deploy_board.py              # unchanged model; entity_name="page" rows are now created
├── db/migrations/                   # generated; lockfile updated
├── utils/permissions/
│   └── page_capability.py           # NEW: single resolver for page.read / page.write (+ public audience)
├── utils/coedit/                    # NEW
│   ├── flags.py                     # instance + workspace flag and phase lookup
│   ├── embeds.py                    # per-viewer embed resolution (depth, cycles, cap)
│   ├── template_schema.py           # closed export-template validation
│   ├── service_auth.py              # HMAC verification for live → API calls
│   ├── events.py                    # publish access-change events to the live admin channel
│   └── audit.py                     # audit recording with de-duplication
├── app/views/page/
│   ├── live.py                      # live-access: capability, page state, flag, identity
│   ├── version.py                   # list/detail (unchanged routes) + contributors/kind
│   ├── embed.py                     # NEW: resolve / validate embeds
│   ├── export_template.py           # NEW: template CRUD
│   ├── coedit.py                    # NEW: flag read/update, audit event list
│   └── publish.py                   # NEW: publish / unpublish a page
├── app/views/internal/live.py       # NEW: state store, audit ingest, presence identities
├── app/urls/page.py, app/urls/internal.py
├── space/views/page.py, space/urls/page.py   # NEW: public page meta, content, public embed resolution
├── app/serializers/page.py          # version + template serializers
├── bgtasks/page_version_task.py     # kept for the flag-off path only
├── throttles/coedit.py              # NEW: per-account throttles
├── settings/common.py               # FEATURE_COEDIT, LIVE_SERVER_SECRET_KEY, limits
└── tests/
    ├── unit/utils/                  # capability resolver, embeds, template schema, service auth
    ├── unit/models/                 # new models
    └── contract/app/                # live-access, embeds, versions, templates, audit, publish, internal

apps/live/src/
├── hocuspocus.ts                    # register hooks; debounce/maxDebounce/timeout
├── env.ts                           # co-edit limits and intervals
├── lib/
│   ├── auth.ts                      # capability + flag + identity into the connection context
│   ├── stateless.ts                 # typed stateless routing
│   ├── service-auth.ts              # NEW: HMAC signing for API calls
│   ├── safe-fetch.ts                # NEW: SSRF-safe image retrieval
│   ├── rate-limit.ts                # NEW: token bucket (in-process) + Redis window (per account)
│   └── sync-token.ts                # NEW: signed catch-up token
├── extensions/
│   ├── database.ts                  # flag-aware store (service store + version boundary)
│   ├── access-recheck.ts            # NEW: periodic + pushed re-authorisation
│   ├── message-guard.ts             # NEW: size, type and rate checks; read-only enforcement
│   ├── presence.ts                  # NEW: awareness ownership, roster, activity history
│   ├── contributors.ts              # NEW: attribution per document
│   ├── embed-guard.ts               # NEW: refuse embeds the inserting user cannot view
│   ├── page-state.ts                # NEW: lock/archive/delete/move handling
│   └── version-scheduler.ts         # NEW: 10-minute and idle version boundaries
├── controllers/
│   ├── catch-up.controller.ts       # NEW
│   ├── page-version.controller.ts   # NEW: restore
│   ├── published.controller.ts      # NEW: public one-way stream + public export
│   └── pdf-export.controller.ts     # access check, limits, templates, audiences
├── services/
│   ├── internal-api.service.ts      # NEW: signed calls (state, audit, identities)
│   ├── embed.service.ts             # NEW: resolve with the requester's credentials
│   ├── restore.service.ts           # NEW
│   ├── page/core.service.ts         # version + template fetches
│   └── pdf-export/                  # worker pool, image pipeline, template application
├── lib/pdf/                         # embed + placeholder renderers, template layout
├── schema/                          # catch-up, restore, template, pdf-export schemas
└── types/admin-commands.ts          # ACCESS_CHANGED, PAGE_STATE_CHANGED, new close codes
apps/live/tests/                     # mirrors src: lib, extensions, controllers, services, integration

packages/editor/src/
├── extensions/live-embed/           # NEW: reference-only node + node view
├── extensions/collaboration-presence/   # NEW: cursor rendering from the server roster
├── hooks/use-yjs-setup.ts           # account-scoped offline storage, sync/pending state, new close codes
├── hooks/use-offline-sync.ts        # NEW: pending/unsynced state, rejected-resync recovery
├── helpers/catch-up.ts              # NEW: token handling and diff application (shared with mobile contract)
├── constants/document-collaborative-events.ts   # restored, access-changed, page-state events
└── types/                           # collaboration, presence, embed types

packages/types/src/                  # page version, template, audit, embed, coedit flag types
packages/constants/src/              # limits, close codes, phase enum
packages/services/src/               # live-server HTTP client (restore, export, catch-up)
packages/i18n/src/locales/<lang>/    # new strings, all 22 locales

apps/web/
├── store/pages/                     # coedit flag, presence roster, offline state, templates
├── services/page/                   # version restore, embeds, templates, export
├── hooks/use-page-flag.ts, hooks/use-editor-flagging.ts   # read the workspace flag and phase
├── components/pages/
│   ├── editor/                      # presence bar, offline/pending indicator, access-changed banners
│   ├── version/                     # contributors, restore action and confirmation
│   ├── modals/export-page-modal.tsx # server export + template picker (flag on)
│   └── embeds/                      # insert dialog, placeholders
└── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/   # export templates, co-edit audit log

apps/space/
├── app/pages/[anchor]/              # NEW: public page view (one-way stream, viewer count, download)
└── store/, services/                # public page store and service

apps/proxy/Caddyfile.ce, Caddyfile.aio.ce   # refuse /api/internal/* from outside
```

**Structure Decision**: Keep the existing monorepo layout. Realtime, merge, export and catch-up logic stay in `apps/live` because that is where the Yjs document and the TipTap server schema live; identity, access, persistence, versions, templates, flags and audit stay in `apps/api` because Django owns users, memberships and the database; editor behaviour goes in `packages/editor`; UI goes in `apps/web` and, for the public view, `apps/space`. No new app or package is introduced.

## Phased delivery (FR-050)

`WorkspaceCoeditSetting.phase` is an integer 0–7. A capability is reachable only when the instance switch `FEATURE_COEDIT` is on, the workspace setting is enabled, and `phase` is at or above the capability's number.

| Phase | Capability | Main work |
|-------|------------|-----------|
| 1 | Live multi-writer | Capability resolver; flag plumbing; periodic and pushed re-authorisation; message guard and rate limits; server attribution; service-authenticated store; page-state handling; audit |
| 2 | Presence | Awareness ownership; identity roster per recipient; activity history; presence UI; public page view with viewer count |
| 3 | Offline resync | Account-scoped IndexedDB; pending/synced indicators; rejected-resync recovery; sign-out clearing |
| 4 | Live embeds | Embed node; per-viewer resolver; insertion guard; placeholders; refresh |
| 5 | Versioning and restore | Version scheduler; contributors; restore endpoint and UI |
| 6 | Export | Worker pool; safe image fetch; embeds in PDF; templates; public download |
| 7 | Catch-up | Sync token; catch-up endpoint; paging; rate limits |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G10 exception: the safe image fetcher in the existing `/live/pdf-export` endpoint is applied with the flag off as well | The current renderer passes external image URLs from page content straight to the PDF library, which fetches them from the server (`apps/live/src/lib/pdf/node-renderers.tsx`). FR-040 forbids this, and leaving it reachable through the flag-off path would keep the exposure open | Gating the fix behind the flag would leave every workspace without the flag exposed. The visible effect is limited to images at non-permitted locations becoming placeholders |
| New service credential between the live server and the API (HMAC over `LIVE_SERVER_SECRET_KEY`) | Today the live server saves a document with whichever user's cookie triggered the save; if that session has ended, accepted changes from other people cannot be saved (FR-005). Versions also need contributors and a boundary reason, and presence needs account identities | Continuing to save with a user cookie cannot guarantee durability or attribution. The credential is limited to three internal routes, is never used to read content on a viewer's behalf, and the routes are refused at the proxy |
| Public page view added to `apps/space` and `plane/space` | The spec requires guest viewing, guest presence rules, unpublish handling and guest download (FR-017, FR-044); the repository has the `DeployBoard` `page` entity type but no page publish endpoints or public page route | Leaving the public view out would leave five requirements and SC-009 untestable |
