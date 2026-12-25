# Implementation Plan: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Branch**: `001-live-coedit` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

## Summary

Plane pages already sync live through Yjs and Hocuspocus. This plan makes that safe for many writers, then adds presence, offline editing, embeds, history, export and mobile catch-up on top.

The central change is a **durable change log**. When `FEATURE_COEDIT` is on, the live server sends each change to the API, which checks the author's access and stores it before anyone else sees it. "Saved" then means saved, every change has a real author, and catch-up and history have a reliable source.

Four other choices shape the work ([research.md](./research.md) has the reasons):

- **Access is decided by the API**: at connect, on every commit, and every 20 seconds for open sessions.
- **The browser keeps unsent edits apart from synced content**, so edits can be sent in parts, refused, copied out or discarded.
- **Embeds are references only**, resolved separately for each reader.
- **PDF rendering runs in its own process** with no network use.

## Technical Context

**Language/Version**: Python 3.12 (API); TypeScript strict, Node.js ≥ 22.22 (live server, web, packages)

**Primary Dependencies**: Django 5.2 + DRF 3.18, Celery 5.5; Hocuspocus 3.4.4, Yjs 13.6, Express, ioredis, Effect, `@react-pdf/renderer` 4.8, sharp; React, MobX, Tiptap 3.31, y-indexeddb 9. No new runtime packages.

**Storage**: PostgreSQL (pages, change log, versions, templates); Redis/Valkey (presence, limits, messages between nodes; safe to lose); S3/MinIO (images); IndexedDB (offline content and queue)

**Testing**: pytest in Docker (API); Vitest (live server, `packages/editor`). `apps/web` has no test runner, so testable client logic goes in `packages/editor`

**Target Platform**: Linux containers, Cloud and self-managed; current desktop and mobile browsers. Native clients use the same server interfaces

**Project Type**: Web application in a pnpm/Turborepo monorepo with a Django API

**Performance Goals**: 95% of changes visible within 1 s with 50 people and 20 editors (SC-001); 95% of typical pages editable within 2 s (SC-004); embed updates within 5 s (SC-008); 95% of exports within 30 s (SC-011). Access check under 10 ms at the 99th percentile is a design target

**Constraints**: Lost access takes effect within 60 s; no acknowledged edit lost when one node fails; flag-off behaviour unchanged apart from the two fixes below; each phase can be released alone; works with several live server nodes

**Scale/Scope**: 65 functional requirements in 7 phases. Limits are in [data-model.md](./data-model.md#6-limits): 200 connections per page, 10 MiB per page, 100 embeds per view

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: passed before Phase 0 research and again after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to check. The gates below come from `AGENTS.md`, which is binding in this repository.

| Gate | Before research | After design |
|---|---|---|
| Use existing apps, packages and frameworks | Pass | Pass. No new app, package or runtime dependency |
| All features have unit tests in the existing framework | Pass | Pass. Client logic is in `packages/editor` because the web app has no runner |
| Strict TypeScript, typed files, copyright headers | Pass | Pass |
| MobX stores in the app's `store/` folder; UI from propel and `@plane/blocks` | Pass | Pass |
| Migrations generated with `makemigrations`, lockfile committed | Pass | Pass. One migration in Phase 0 and one in Phase 5 |
| Strings in all locales, using the `translate` skill | Pass | Pass |
| PRs target `preview` | Pass | Pass |

The spec's own security requirements were treated as gates too. The design meets each one on the server and not only in the interface.

## Architecture

### How a change travels

```text
 Browser                       Live server                     API + PostgreSQL
 ───────                       ───────────                     ────────────────
 edit → editor document
      → queue (IndexedDB)
      → send one batch ──────> size, rate, structure checks
                               per-page queue ───────────────> lock page state
                                                               check session + write access
                                                               check locked / archived
                               <───────────── seq or refusal ─ append to change log
                               apply → send to everyone
                               here and on other nodes
 delete from queue <────────── change.accepted
                               later: save a snapshot ───────> page content, search text,
                                                               version if one is due
```

### Where each rule is enforced

| Rule | Enforced by |
|---|---|
| Who can read or write a page | `page_access.py` in the API, used by every route |
| Viewers cannot change anything | Live server read-only flag **and** the commit check; old write routes return 409 |
| Who made a change | The session behind the connection, plus client ID ownership |
| What presence each person sees | Live server, when building each recipient's message |
| What an embed shows | API, per reference and per reader |
| Which addresses an export may contact | `safe-fetch.ts`; the renderer process never fetches |
| Whether the feature is on | API. The live server and web client follow it |

## Delivery phases

Each phase can be released alone, in this order (FR-062).

### Before Phase 0: two separate fixes, not behind the flag

1. **Version capture is broken today.** `track_page_version` reads a field that does not exist, and the error is swallowed. Use `description_json`.
2. **PDF export can be made to call internal addresses today.** The live PDF renderer fetches any image address found in a page. Add `safe-fetch.ts` and use it there.

These are exceptions to "nothing changes when the flag is off" (FR-060). Each is its own change and can be dropped in review ([research R14](./research.md#r14-two-existing-defects-to-fix-outside-the-flag)).

### Phase 0: live editing (FR-001 to FR-013, FR-060 to FR-065)

- **API**: flag and secret check; `page_access.py`; change log models and migration, including the new `PageVersion` columns; internal endpoints for access checks, state, initialize, changes and snapshot; 409 on old write routes; version creation and retention; recovery and log clean-up tasks; audit log.
- **Live server**: `coedit/` module with message gate, commit queue, sessions and re-checks, loader and snapshots. `TitleSync` and the old store path are skipped for co-edit pages.
- **Editor package**: two-document client with an in-memory queue; `contentEmbed` in the schema, shown as a placeholder; owner tag for old local stores.
- **Web**: use co-edit mode when the page says so; turn off the HTTP fallback and title PATCH in that mode; show read-only reasons.
- **Proxy and deployment**: block internal paths; pass the flag and secret to the API.
- **Why versions are here**: with the flag on, the old save path no longer runs, so history would stop until Phase 4.

### Phase 1: presence (FR-014 to FR-019)

Presence service in Redis, a view per recipient, cursors with name labels, a participant list that works with keyboard and screen reader, and recent activity.

### Phase 2: offline (FR-020 to FR-028)

Queue and content in IndexedDB per account; sync status; sending a backlog in parts; the 30-day rule; copying or discarding refused edits; sign-out warning and clean-up. **Until this phase ships, co-edit mode keeps no page content on the device.**

### Phase 3: embeds (FR-029 to FR-037)

Resolve endpoint; insert menu; nested rendering with limits; change notices and re-checks. The browser export and markdown export show embeds as a link.

### Phase 4: history (FR-038 to FR-044)

Restore endpoint and live server restore; history list with reasons and contributors; preview with embeds resolved for the current reader.

### Phase 5: export (FR-045 to FR-055)

Child process renderer; asset and embed resolution; limits; templates with admin settings page and preview. The web export dialog switches to the server for PDF.

### Phase 6: mobile catch-up (FR-056 to FR-059)

One read-only endpoint over the change log, with paging and a rate limit.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── spec.md
├── plan.md                            # This file
├── research.md                        # Findings and decisions
├── data-model.md                      # Tables, Redis keys, browser storage, limits
├── quickstart.md                      # How to validate each phase
├── contracts/
│   ├── live-protocol.md               # Client ↔ live server
│   ├── internal-api.md                # Live server ↔ API
│   ├── app-api.md                     # Browser and mobile ↔ API, export
│   └── export-template.schema.json
├── checklists/requirements.md
└── tasks.md                           # Created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; others are changed.

```text
apps/api/plane/
├── settings/common.py                       # FEATURE_COEDIT, LIVE_SERVER_SECRET_KEY
├── urls.py                                  # api/internal/live/
├── celery.py                                # recovery and log clean-up schedule
├── db/models/page.py                        # PageVersion columns
├── db/models/page_collab.py               + # PageCollabState, PageChange, PageChangeClient
├── db/models/export_template.py           + # Phase 5
├── db/models/asset.py                       # EXPORT_TEMPLATE_ASSET
├── utils/page_access.py                   + # the one page access rule
├── utils/work_item_access.py              + # work item rule for embeds
├── utils/coedit/                          + # flag, limits, audit, commit, snapshot, versions, live client
├── utils/content_validator.py               # content-embed-component
├── throttles/page_changes.py              + # Phase 6
├── app/permissions/live_server.py         + # secret check
├── app/views/internal/                    + # internal endpoints
├── app/views/page/{base,live,version}.py    # 409s, coedit fields, restore
├── app/views/page/changes.py              + # Phase 6
├── app/views/embed/                       + # Phase 3
├── app/views/export_template/             + # Phase 5
├── app/{serializers,urls}/                  # matching additions
├── bgtasks/page_version_task.py             # field fix; keep rows that have a reason
├── bgtasks/cleanup_task.py                  # new retention rule
├── bgtasks/copy_s3_object.py                # replace asset IDs through the live server
├── bgtasks/page_collab_task.py            + # recover tails, trim the log
└── tests/{unit,contract/app}/             + # test_page_access, test_coedit_*, test_embed_*, …

apps/live/
├── tsdown.config.ts                         # second entry for the PDF process
└── src/
    ├── hocuspocus.ts, server.ts             # message gate, frame limit
    ├── controllers/internal.controller.ts + # restore, compact, initialize, replace-assets
    ├── controllers/pdf-export.controller.ts # templates, limits, re-check
    ├── extensions/{database,title-sync}.ts  # skip co-edit pages
    ├── lib/{auth,auth-middleware,errors}.ts # reasons, origin check, constant-time secret
    ├── lib/safe-fetch.ts                  + # guarded fetch and blocked addresses
    ├── lib/pdf/                             # embeds, templates, supplied images only
    ├── coedit/                            +
    │   ├── limits.ts
    │   ├── message-gate.ts                  # allowlist, decoding, size and rate
    │   ├── commit-queue.ts                  # ordered batches to the API
    │   ├── document-state.ts                # load, fill gaps, snapshot
    │   ├── session-registry.ts              # capability and 20 s re-check
    │   ├── presence.ts                      # Phase 1
    │   ├── embed-watch.ts                   # Phase 3
    │   └── restore.ts                       # Phase 4
    ├── services/coedit.service.ts         + # internal API client
    └── services/pdf-export/                 # audience, worker process, concurrency

packages/editor/src/
├── coedit/                                + # client, queue, local store, sync status, presence, digest
├── hooks/use-coedit-setup.ts              + # co-edit version of use-yjs-setup
├── contexts/collaboration-context.tsx       # choose the mode
├── extensions/content-embed/              + # node config, node view, slash command
├── extensions/presence-cursors.ts         +
└── extensions/core/without-props.ts         # register the node for the server

packages/types/src/page/                     # version, embed, presence and template types
packages/i18n/src/locales/*/{page,editor,workspace-settings}.json

apps/web/
├── components/pages/editor/                 # mode choice, participants, sync status, refused edits
├── components/pages/version/, navigation-pane/tab-panels/version-history.tsx
├── components/pages/modals/export-page-modal.tsx
├── components/editor/embeds/content/      +
├── hooks/use-page-fallback.ts               # off in co-edit mode
├── hooks/use-sign-out.ts                  + # one warning shared by all sign-out buttons
├── store/pages/base-page.ts, store/user/index.ts
├── store/export-template.store.ts         +
├── services/{embed,export-template}.service.ts +
└── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/   # template management

apps/proxy/Caddyfile.ce, Caddyfile.aio.ce    # 404 for internal paths
deployments/, docker-compose*.yml, .env.example files
```

**Structure Decision**: Keep the current split. The API owns rules and storage, `apps/live` owns live sessions and rendering, `packages/editor` owns client editing logic, and `apps/web` owns screens. New live server code goes in one `coedit/` folder so the old path stays readable and can be removed later.

## Testing approach

| Area | What must be proven |
|---|---|
| Access | One table-driven test for each role, page state and route, including that "no access" and "does not exist" give identical responses |
| Flag | Existing suites pass with the flag off; new endpoints return 404 |
| Durability | Stop a node after it acknowledges a change; the change is there on reload |
| Several nodes | Two real nodes with Redis: convergence, simultaneous first load, message loss, compaction |
| Hostile client | Wrong message types, oversized and malformed updates, borrowed client IDs, false identity in presence, writes from a viewer |
| Offline | Resend, partial send, restart, lost write access, lost read access, API outage (must **not** delete local data), account switch |
| Embeds | Scan everything each client receives, on every surface, for marker text from sources they cannot read |
| Export | Shared address test vectors with the API, redirects to private addresses, DNS that changes between checks, large and disguised images, time and memory limits |
| Load | SC-001 at the end of Phase 0, and again while exports run in Phase 5 |

## Risks

| Risk | Response |
|---|---|
| Waiting for the log makes typing feel slow for others | The author never waits. Changes are batched. Load test before Phase 0 is released |
| The API becomes necessary for live editing, not only for joining | Accepted for durability. During an outage people keep typing locally and edits are sent afterwards. Before Phase 2, unsent edits are lost if the tab is closed, so the page warns before closing |
| The change log grows quickly | Batching, 30-day retention, and an index on page and number only |
| An older app version deletes embed blocks it does not know | The node is in the schema from Phase 0. Do not roll back to a release older than Phase 0 once embeds are in use |
| Known default secret in self-managed installs | Co-edit refuses to turn on. Document how to set a secret |
| CI does not run these test suites | Run them for each PR, or extend CI |

## Complexity Tracking

The constitution is not filled in, so there are no principle violations. These are the places where the design is more complex than it first seems to need, or departs from the spec's wording.

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Change log in addition to the stored page | FR-003, FR-013, FR-044, FR-056 | Saving the whole page more often still loses acknowledged edits and records no author per change |
| Two Yjs documents in the browser | FR-023, FR-025, FR-026 | With one document, the backlog is sent before access is known, and refused edits cannot be separated |
| Custom presence messages | FR-016, FR-017 | Built-in awareness sends the same client-supplied data to everyone |
| Separate process for PDF rendering | FR-053, SC-011 | Rendering in the live server blocks everyone's editing while it runs |
| Two fixes outside the flag | One is an open security hole; the other leaves history empty | Waiting for the flag leaves both in place for every current user |
