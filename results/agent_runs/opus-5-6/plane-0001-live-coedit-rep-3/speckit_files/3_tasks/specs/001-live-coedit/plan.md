# Implementation Plan: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Branch**: `001-live-coedit` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

## Summary

Extend Plane's existing Hocuspocus/Yjs page editor into a multi-writer editor with presence, offline editing, live embeds, version restore, PDF export and mobile catch-up, behind a switch that is off by default.

The approach rests on five decisions ([research.md](./research.md) has the reasons and alternatives):

1. **Write first, then show.** Each change is committed to an append-only log in PostgreSQL, with a per-page sequence number, before anyone sees it. "Saved" is then true, refused changes never appear, and the log also serves versions, attribution and catch-up. (R2)
2. **Access that expires.** Each connection holds access for at most 60 seconds from its last successful check. Events make most changes take effect in about 2 seconds, and the expiry covers missed events and outages. (R4)
3. **The server controls what enters a socket.** A gateway in front of Hocuspocus checks origin, message types, size and rate, and writes the verified identity into presence. Published-page visitors never join a live document. (R3, R5, R6)
4. **Embeds are references.** Every reader resolves them with their own access, every time. (R9)
5. **Rendering is isolated.** PDF rendering is a separate process with no network access, fed by the API, which fetches media safely. (R11)

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`), TypeScript in strict mode on Node.js (`apps/live`, `packages/*`), React 19 (`apps/web`)

**Primary Dependencies**: Django 5.2, Django REST Framework, Celery; Hocuspocus 3.4.4, Yjs 13.6, Express, ioredis, Effect, `@react-pdf/renderer`, sharp; Tiptap 3.31, `@tiptap/y-tiptap`, MobX, React Router 8, `@makeplane/propel`. No new third-party dependency is planned. `lib0` becomes a direct dependency of `packages/editor` and `apps/live`, where it is already installed through Yjs.

**Storage**: PostgreSQL (change log, versions, jobs, audit), Redis/Valkey (events, limits, short-lived presence data), S3/MinIO (export files), IndexedDB (offline copies)

**Testing**: pytest in Docker (`apps/api`), vitest (`apps/live`, `packages/editor`), scenarios in [quickstart.md](./quickstart.md) for `apps/web`, which has no test runner

**Target Platform**: Linux containers (cloud and self-managed: Compose, Swarm, Kubernetes, all-in-one), evergreen browsers

**Project Type**: Web application in a pnpm/Turborepo monorepo with a Django API

**Performance Goals**: 500 ms p95 and 2 s p99 from edit to display with 50 editors; 200 participants per page; ready to edit in 2 s p95; access decision in 10 ms p99; embed update in 5 s p95; export in 30 s p95

**Constraints**: access loss effective within 60 s; no loss of a change shown as saved when one server fails; no access round trip per keystroke; behaviour unchanged with the switch off; works with several live servers. Numeric limits are in [research.md, R8](./research.md#r8-limits)

**Scale/Scope**: 70 functional requirements, 7 user stories, 7 separately releasable phases plus a foundation, 22 locales

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Uses existing languages, frameworks and structure | Pass | Pass. No new service or framework |
| Strict TypeScript, `workspace:*` and `catalog:` dependencies | Pass | Pass. `lib0` is added to the catalog |
| Unit tests for all features with each package's framework | Pass | Pass with a note: `apps/web` has no runner, so testable logic goes in `packages/editor` |
| Migrations through `makemigrations`, lockfile committed | Pass | Pass. One migration set per phase |
| UI from `@makeplane/propel` and `@plane/blocks`, state in MobX stores | Pass | Pass |
| Strings in all locales through the `translate` skill | Pass | Pass |
| Copyright header on new source files, PRs against `preview` | Pass | Pass |

**Result**: no violations. Two departures from usual patterns are explained under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── live-protocol.md     # WebSocket and offline upload
│   ├── rest-api.md          # Routes for web and mobile clients
│   ├── internal-api.md      # API ↔ live server
│   └── export-template.md   # Template layout format
├── checklists/requirements.md
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

`+` new, `~` changed.

```text
apps/api/plane/
├── db/models/
│   ├── page.py                         ~ description_seq, PageVersion fields
│   ├── page_collab.py                  + PageCollabState, PageUpdate, PageSyncCheckpoint, PageAuditLog
│   └── page_export.py                  + PageExport, PageExportTemplate
├── internal/                           + mounted at /internal/ (urls, authentication, views)
├── app/
│   ├── services/                       + page_collab.py, page_restore.py, page_embed.py, page_export.py
│   ├── views/page/                     ~ base.py, live.py, version.py  + coedit.py, embed.py, export.py, changes.py
│   ├── serializers/page.py, urls/page.py, permissions/page.py   ~
├── space/views/page.py, urls/page.py   + published page view
├── bgtasks/
│   ├── page_collab_task.py             + recovery, idle versions, pruning
│   ├── page_export_task.py             + export job, expiry
│   ├── page_version_task.py, cleanup_task.py, page_transaction_task.py, copy_s3_object.py   ~
├── utils/
│   ├── coedit.py                       + switch and capabilities
│   ├── page_access.py                  + resolve_page_access
│   ├── service_auth.py                 + request signing
│   ├── coedit_events.py                + control channel publisher
│   └── content_validator.py            ~ embed-component allowed
└── tests/{unit,contract}/              + per module

apps/live/src/
├── server.ts, hocuspocus.ts, env.ts    ~
├── coedit/                             +
│   ├── gateway.ts                      # Socket wrapper: origin, types, limits, awareness
│   ├── admission.ts, leases.ts         # Access
│   ├── write-queue.ts, update-validator.ts, document-log.ts, snapshot.ts
│   ├── presence.ts, embed-subscriptions.ts, control-channel.ts
│   ├── restore.ts, catch-up.ts
│   └── extension.ts                    # Hocuspocus extension joining these
├── export/                             + render-process.ts, runner.ts
├── controllers/                        + internal.controller.ts, resync.controller.ts
│                                       ~ collaboration, document, pdf-export
├── extensions/{database,title-sync}.ts ~ legacy documents only
├── lib/service-auth.ts                 +
├── lib/pdf/                            ~ embeds, templates, supplied media only
└── services/internal-api.service.ts    +

packages/editor/src/
├── coedit/                             + local store, session, resync, recovery, sync status
├── extensions/live-embed/              + node, view, schema version
├── extensions/collaboration-cursor/    +
├── extensions/core-without-props.ts, helpers/document-codecs.ts   ~
└── hooks/use-coedit-session.ts         +   (use-yjs-setup.ts stays for legacy mode)

apps/web/
├── app/service-worker/, app/(offline)/ + offline start
├── components/pages/{presence,sync-status,recovery,embeds,export}/   +
├── components/pages/{editor,header,version,navigation-pane,modals}/  ~
├── app/(all)/[workspaceSlug]/(settings)/…/export-templates/          +
├── services/page/                      + coedit, embed, export services
└── store/pages/, store/user/index.ts   ~ sync state, clean-up on sign-out

apps/space/                             ~ embed placeholder in read-only rendering
apps/proxy/Caddyfile.*, deployments/*, .env.example files              ~ block internal routes, new settings
packages/{types,i18n}/                  ~
```

**Structure Decision**: keep the existing split. `apps/api` is the only service that reads or writes PostgreSQL and decides access. `apps/live` is the only one that understands Yjs. New live code sits in its own `coedit/` folder so the legacy path stays intact while the switch is off.

## How the main flows work

### Opening a page

1. The web client reads `GET …/coedit/` and chooses the legacy or co-edit editor.
2. The gateway checks the origin and passes the auth message on. `admission.ts` calls `admit/` with the user's cookie.
3. The live server loads snapshot plus log, or bootstraps the page once.
4. The client receives its access level, then content, then presence.

### Making a change

1. The gateway checks type, size and rate.
2. `beforeHandleMessage` checks access level and lease, validates the update and queues it.
3. The batch is committed. The API locks the page row, checks its state and assigns sequence numbers.
4. The batch is applied once and broadcast locally and through Redis. The sender gets its acknowledgement and shows "Saved".
5. If refused, the sender gets `change_refused`, keeps the text as a recovery copy, and reloads the document.

### Losing access

1. The API changes the data and publishes an event after commit.
2. Live servers re-check the affected connections and close or downgrade them.
3. If the event is lost, the next refresh (15 s) finds it. If the API is down, the lease ends at 60 s.

## Delivery phases

Each phase can be released with later capabilities off (FR-067).

| Phase | Content | Stories | Main requirements |
|---|---|---|---|
| 0. Foundation | Switch, access function, signed service calls, audit log, `embed-component` in all schemas, narrowed page saves, proxy rules | – | FR-007, FR-011, FR-014, FR-063, FR-066 |
| 1. Live editing | Change log, gateway, leases, write queue, snapshots, recovery, sync status, load test | 1 | FR-001 to FR-014, FR-064, FR-065, FR-068, FR-069 |
| 2. Presence | Verified identity, cursors, participant list, recent activity, public page view and count | 2 | FR-015 to FR-021 |
| 3. Offline | Local store, service worker, resync, review, recovery, sign-out clean-up | 3 | FR-022 to FR-030 |
| 4. Embeds | Resolve route, subscriptions, block UI, link fallback | 5 | FR-031 to FR-038 |
| 5. Versions | Version creation, retention, restore, history access | 4 | FR-039 to FR-047 |
| 6. Export | Jobs, media fetching, render process, templates, service function for Portal and Vault | 6 | FR-048 to FR-057 |
| 7. Catch-up | Changes route | 7 | FR-058 to FR-062 |

Notes on order:

- The embed node must be deployed everywhere before phase 4 is turned on. Otherwise an old browser tab would delete embeds from shared pages (R9).
- From phase 1, a refused change needs the basic recovery copy. Phase 3 adds persistence and review.
- Between phases 1 and 5, the legacy version list and client-side restore remain, using the fixed version capture. The restore is then an ordinary edit through the log.
- Accessibility and translation (FR-070) are part of every phase with UI.
- FR-013 is re-tested in every phase with one shared access matrix covering all content routes.

## Existing problems to fix

Found while planning. They exist today, with the feature off.

| Problem | Fix | Phase |
|---|---|---|
| A read-only participant can broadcast forged messages, including "force close", to everyone on a page (F6) | Gateway in co-edit mode. The same check should also ship for legacy documents | 0 |
| PDF export fetches any address used as an image source, including internal ones (F14) | Render supplied media only. For the legacy route, drop external sources | 0 |
| Page versions are never stored (F11) | Read `description_json` | 0 |
| Page property saves can overwrite newer content (F13) | `update_fields` | 0 |

The first two are security issues that affect current users. They should go out as separate pull requests, without waiting for this feature. They are deliberate exceptions to "unchanged with the switch off".

## Risks

| Risk | Response |
|---|---|
| Commit latency breaks the 500 ms target on slow databases | Load test is an exit condition of phase 1. Batch window and lanes are settings |
| Change log growth | Merged per batch and connection, 7-day retention, daily pruning, size metric |
| API is now needed for every save | Clients keep unsaved edits, status says so, sessions pause and resume |
| Old browser tabs when the switch is turned on | Legacy documents are stored, then closed with a reload message. Later edits in such tabs are not saved until reload |
| Unsynced data in old per-page browser databases is deleted on first use | Its owner is unknown (R7). Release note |
| Hocuspocus internals change on upgrade | Exact version pin exists. Contract tests cover acknowledgement, `readOnly`, awareness and message types |

## For product owners to confirm

- The six departures from the PRD listed in the [spec](./spec.md#deliberate-departures-from-the-prd). This plan implements the spec's versions.
- Published-page visitors get updates by polling about every 20 seconds, not live (R6).
- The limits in [R8](./research.md#r8-limits), and 7 days of change log.
- The PRD itself was not available, so its technology sections were not checked against this plan.

## Complexity Tracking

No constitution violations. These two choices depart from the repository's usual patterns:

| Departure | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `PageUpdate` does not extend `BaseModel` | Millions of append-only rows, ordered by sequence | UUID keys, audit columns and soft delete add cost with no use, and the soft-delete task would load every row |
| Separate signed `/internal/` API | The live server must save changes from several people in one call and re-check sessions in batches | Forwarding each user's cookie, as today, means one call per person per batch, and saving under the wrong person's rights when batches mix |
