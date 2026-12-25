# Implementation Plan: Live Co-edit

**Branch**: `001-live-coedit` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

## Summary

Plane already merges concurrent page edits through Hocuspocus and Yjs. This plan adds what multi-writer editing
needs to be safe and dependable: access that follows the person while a page is open, edits reported as saved only
when they are durable, presence without identity leaks, offline editing, per-reader embeds, real version history with
restore, isolated PDF export and catch-up for mobile clients.

The approach in brief:

- **Access**: one resolver in the API; the live server holds a 30-second lease per connection ([R3](research.md#r3-one-access-decision-held-as-a-short-lease)).
- **Durability**: an append-only change log in Postgres. "Saved" means committed ([R5](research.md#r5-durability-through-an-append-only-change-log)).
- **Validation**: every update is checked against the editor schema before it is applied or broadcast.
- **Presence**: cursors in awareness, verified identity in a message built per recipient.
- **Embeds**: references only in the document; content resolved as the reader.
- **Rollout**: a per-workspace stage from 0 to 7, one per user story.

## Technical Context

**Language/Version**: TypeScript (strict) on Node ≥ 22.22; Python 3.12

**Primary Dependencies**: Hocuspocus 3.4.4, Yjs 13.6, TipTap 3.31, `@tiptap/y-tiptap` 3.0.9, Express 4, Effect, `@react-pdf/renderer` 4, `sharp`, redlock 1.4; Django 5.2, DRF 3.18, Celery 5.5; React 19, React Router, MobX. No new runtime dependencies. `y-indexeddb` stays for pages without the flag

**Storage**: PostgreSQL 15 (snapshots, change log, versions, templates, audit); Valkey/Redis 7.2 (relay, presence, limits, locks); IndexedDB (offline)

**Testing**: pytest unit and contract tests in Docker; vitest in `apps/live` and `packages/editor`; load scripts in `apps/live/tests/load`

**Target Platform**: Linux containers (Docker, Kubernetes, Swarm, all-in-one); current evergreen browsers

**Project Type**: Web application in a monorepo (API, collaboration service, web client, shared packages)

**Performance Goals**: propagation p95 500 ms and p99 2 s with 25 editors; page open p95 2 s at 20,000 words; embed refresh p95 5 s; 50-page export p95 30 s; access query p99 under 10 ms

**Constraints**: access changes effective in 60 s (5 minutes during an outage); no loss of saved edits when one server fails; no identity or restricted content sent to people not entitled to it; flag-off behaviour unchanged

**Scale/Scope**: 25 concurrent editors per page, 55 requirements, 7 user stories, 22 locales

No open clarifications; decisions are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Existing languages, frameworks and folders | Pass | Pass: no new service or dependency |
| Internal packages `workspace:*`, external `catalog:` | Pass | Pass |
| Unit tests for all features with the package's framework | Pass | Pass: co-edit client logic sits in `packages/editor`, because `apps/web` has no test runner |
| UI from `@makeplane/propel` and `@plane/blocks`; MobX stores in `store/` | Pass | Pass |
| Migrations by `makemigrations`, lockfile committed | Pass | Pass: additive only |
| Every string in every locale, using the `translate` skill | Pass | Pass: `page.json`, `editor.json`, `workspace-settings.json` |
| Copyright header on new source files; PRs to `preview` | Pass | Pass |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── collaboration-protocol.md
│   ├── rest-api.md
│   ├── internal-live-api.md
│   └── export-template.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; the rest are changed.

```text
apps/api/plane/
├── db/models/page.py                         # PageVersion fields
├── db/models/page_collab.py                + # PageCollabState, PageUpdate, PageAuditEvent
├── db/models/page_export_template.py       +
├── db/models/coedit_setting.py             +
├── db/management/commands/coedit_stage.py  +
├── utils/page_access.py                    + # the only page access rule
├── utils/coedit/                           + # log, versions, embeds, stage, audit, notify
├── utils/content_validator.py                # allow embed references
├── authentication/live_service.py          + # request signature, both directions
├── app/views/page/{base,live,version}.py     # update_fields, resolver, restore
├── app/views/page/{catch_up,embed,export_template}.py  +
├── app/views/live_internal/                +
├── app/urls/{page,live_internal}.py
├── bgtasks/{page_version_task,cleanup_task}.py
├── bgtasks/coedit_task.py                  + # idle versions, pruning
└── tests/{unit,contract/app}/

apps/live/src/
├── hocuspocus.ts, server.ts, env.ts
├── controllers/{collaboration,pdf-export}.controller.ts
├── controllers/internal.controller.ts      +
├── lib/auth.ts, lib/auth-middleware.ts       # resolver, signature check
├── coedit/                                 +
│   ├── access-lease.ts                       # renewal, expiry, mode changes
│   ├── message-guard.ts                      # serial queue, limits, validation
│   ├── change-log.ts                         # batching, append, coedit.saved
│   ├── snapshotter.ts
│   ├── presence.ts                           # roster, history, audience filter
│   ├── embed-watch.ts
│   ├── restore.ts, edit-recovery.ts
│   └── metrics.ts
├── extensions/{database,title-sync}.ts       # legacy path when the stage is 0
├── services/coedit-api.service.ts          + # signed client
├── services/pdf-export/                      # embeds, images, child process, limits
└── lib/pdf/                                  # data URIs only, embeds, templates

packages/editor/src/
├── coedit/                                 +
│   ├── content-policy.ts                     # shared with apps/live
│   ├── provider.ts                           # CoeditProvider
│   ├── offline-store.ts
│   ├── messages.ts                           # protocol types and parsers
│   └── sync-state.ts                         # state machine behind the status badge
├── hooks/use-coedit-setup.ts               + # chosen instead of use-yjs-setup by stage
├── extensions/{page-embed,collaboration-cursor}/  +
├── extensions/work-item-embed/               # rendering and reference checks
└── extensions/core-without-props.ts

apps/web/
├── public/sw.js                              # replaced: app shell only
├── hooks/use-page-fallback.ts                # disabled from stage 1
├── store/pages/, store/user/                 # stage, access mode, sign-out cleanup
├── components/pages/{header,editor,version,navigation-pane,modals}/
├── components/pages/{presence,offline,embeds}/  +
└── components/workspace/settings/page-export-templates/  +  (with its settings route)

packages/types, packages/i18n                 # shared types, strings in 22 locales
apps/proxy/, deployments/                     # block internal routes, pass the key and flag
```

**Structure Decision**: The existing monorepo layout is kept. The API owns decisions and storage, `apps/live` owns
documents in memory, and `packages/editor` owns everything that depends on the document schema, so that the browser
and the live server share one content policy.

## Design

### Flow of an edit

```text
browser ── store on device ──▶ send ──▶ guard: size → rate → lease → content policy
                                           │ rejected: nothing applied, client keeps its copy
                                           ▼
                                 apply to document ──▶ broadcast (local, and other replicas by Redis)
                                           │
                                           ▼  up to 100 ms batch, per connection
                                 append to page_updates (commit)
                                           │
              "Saved" ◀── coedit.saved ────┤
                                           ▼  2 s after last change, at most every 10 s
                                 snapshot → Page.description_* → versions, search, embed signal
```

### Security controls

| Risk | Control |
|---|---|
| Access outlives revocation | 30 s lease with push renewal; a fail-closed 5 minute limit |
| Forged edits or authorship | Mode checked per frame by the server; actor taken from the session; causally incomplete updates refused |
| Forged or leaked identity | No identity in awareness; roster built per recipient, email added only for roles above guest |
| Unsafe content reaching other clients | Schema policy before apply; `nh3` on rendered HTML |
| Restricted embeds leaking | References only in stored data; every level authorized as the reader; one response for all denials |
| Page existence disclosed | Same body and reason for missing and forbidden |
| Cross-site WebSocket or export | `Origin` check on both; export accepts JSON only |
| Internal routes abused | Signature, freshness window, idempotency keys, proxy block, refusal without a key |
| Server-side requests from images | Pinned fetcher for external images; renderer receives data URIs only |
| Resource exhaustion | Limits on frames, connections and pre-auth data; exports in a killable child process |
| Data left on shared devices | One database per account, removed at sign-out and on loss of access |
| Sensitive data in logs | Cookies, session keys, tokens, content and presence excluded; audit detail keys allowlisted |

### Phases

Each phase can be released and is off by default. Stages follow the stories.

| Phase | Stage | Content | Exit check ([quickstart](quickstart.md)) |
|---|---|---|---|
| 0. Prerequisites | – | Fixes A1, A3, A15, A17; models; flag; resolver; signed calls. A15 and A17 are defects today and ship without the flag | Scenario 0 |
| 1. Live editing (US1) | 1 | Lease, guard, content policy, change log, snapshots, status display, fallback disabled | Scenario 1, load test |
| 2. Presence (US2) | 2 | Roster, history, cursors, avatars | Scenario 2 |
| 3. Offline (US3) | 3 | Offline store, provider, app shell, rejected-edit dialog, sign-out | Scenario 3 |
| 4. Embeds (US4) | 4 | Page embed, resolver, watches, existing work item embeds | Scenario 4 |
| 5. Versions (US5) | 5 | Version creation and retention, restore, recovery | Scenario 5 |
| 6. Export (US6) | 6 | Pipeline, isolation, templates and settings | Scenario 6 |
| 7. Catch-up (US7) | 7 | Endpoint and limits | Scenario 7 |
| 8. Rollout | – | Flag-off test, load and failure tests, deployment notes | Scenario 8 |

**Ordering notes**

- Late merges (phase 3) save versions, so version creation and the retention rule for `PageCollabState` pages are built in
  phase 0 and used from phase 1. Phase 5 adds the interface, restore and recovery. This keeps history safe before the interface ships.
- The existing single-socket browser cache keeps working in stages 1 and 2, but in the account-scoped store, so that FR-024 holds from the
  first co-edit release. Stage 3 adds offline opening and the queue interface.
- Embeds in version previews and exports use the phase 4 resolver. No interim rendering is built.

### Rollout and compatibility

1. Deploy the API and migrations, then live, then web, all with `FEATURE_COEDIT` off.
2. Raise stages per workspace only when every live replica runs the new version: an old replica would save through the
   legacy route, which the API refuses for co-edit pages.
3. On first load a page gets its `PageCollabState` from the existing binary, or from HTML when there is none. No user action or bulk
   conversion is needed.
4. To lower a stage below 1, the command flushes open pages first, then switches, then disconnects sessions so that they reopen in the legacy mode.

### Risks

| Risk | Response |
|---|---|
| Change log write rate on busy pages | Batching; load test measures it before beta; batch interval is configurable |
| Content policy refuses legitimate old content | Policy applies to new updates only; a report-only mode runs in phase 1 on internal workspaces first |
| `updateYFragment` on very different versions | Falls back to replacing the changed blocks; covered by property tests on convergence |
| Hocuspocus upgrade changes internals relied on here (A6 to A10) | Exact version pin already in place; integration tests assert each behaviour |
| Service worker serves an outdated app | Network first for the document, cache only when offline |
| Lease polling load | One batched request per replica; query measured against 10 ms p99 |

## Complexity Tracking

No constitution violations to justify.
