# Implementation Plan: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Branch**: `001-live-coedit` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Pages are already co-edited through the existing realtime server (`apps/live`, Hocuspocus + Yjs),
but access is decided once at join, the server trusts whatever presence a client sends, the
offline cache is shared between accounts on a device, version capture and restore are incomplete,
and PDF export hands image addresses to the renderer unchecked. This plan turns that base into the
specified feature, behind `FEATURE_COEDIT`:

- **Access stays in Django and follows the user.** One access function answers `none / view /
  edit` for a page; live re-verifies every open session with the user's own sign-in at least every
  30 seconds and immediately on change events, and fails closed. View-only is enforced on the
  server.
- **Live owns session behaviour**: input limits, server-written presence identity, a durable
  update log, attribution of accepted changes, catch-up, and export rendering in isolated workers.
- **Embeds are references only.** A single resolver in Django returns source content per
  recipient, at every nesting level, for every delivery path.
- **Versions and restore** are captured by live at store time and restored as an ordinary edit so
  all sessions and offline clients converge.
- **Export** always runs as the requesting user, fetches images only from vetted public addresses,
  and supports closed-schema templates.

Decisions and their reasoning are in [research.md](./research.md); items marked **REVIEW** there
need a look from the PM / Platform reviewers.

## Technical Context

**Language/Version**: TypeScript 5.8 on Node ≥ 22.22 (`apps/live`, `apps/web`, `packages/*`); Python 3.12 (`apps/api`)

**Primary Dependencies**: Hocuspocus 3.4.4 (`@hocuspocus/server`, `extension-redis`, `extension-database`, `provider`), Yjs 13.6 + `y-protocols` + `y-indexeddb`, TipTap 3.31 (+ the collaboration caret extension, new to the catalog), Express 4 + `express-ws`, `effect`, `zod`, `@react-pdf/renderer`, `sharp`, `ioredis`; Django 5.2 + Django REST Framework 3.18, Celery 5.5; React 19 + React Router 8 + MobX 6 (`apps/web`)

**Storage**: PostgreSQL (pages, versions, export templates, audit events); Redis (fan-out, update log, counters, presence history, locks, event channel); S3-compatible object storage (images); browser IndexedDB (offline queue)

**Testing**: Vitest (`apps/live/tests`, `packages/editor`); pytest + pytest-django in the Docker test stack (`apps/api/plane/tests/{contract,unit}`); `pnpm check` (oxlint, oxfmt, tsc)

**Target Platform**: Linux containers (api, live, worker, beat) behind the Caddy proxy; modern browsers for web; any HTTP client for catch-up (no mobile app in this repo)

**Project Type**: Web application — pnpm/turbo monorepo with a Django API, a Node realtime service and React front ends

**Performance Goals**: 95% of changes visible to other participants within 1 s (SC-002); ≥ 25 simultaneous editors per page (SC-012); access changes reflected in open sessions within 60 s (SC-005); access decision ≤ 10 ms p99 measured in the API (SC-011, see research §5); embed refresh ≤ 5 s; 95% of exports of ≤ 50 printed pages within 30 s (SC-009); catch-up after 24 h within 5 s (SC-014)

**Constraints**: flag off ⇒ existing behaviour and no new reachable entry point (one reviewed exception, research §3); no page content in audit records; presence carries no email; exports never contact non-public addresses; all limits configurable for self-managed installs; no new runtime services

**Scale/Scope**: 7 user stories / 59 functional requirements delivered in 7 flag-gated phases; default limits 100 participants per page, 4 MiB page state, 100 embeds and depth 3 per view, 90-day version retention; touches `apps/api`, `apps/live`, `apps/web`, `apps/proxy`, `packages/editor`, `packages/types`, `packages/constants`, `packages/i18n`

Every unknown was resolved in [research.md](./research.md); none remains open.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles have been
ratified, so there are no constitutional gates to evaluate. In their place, the repository's own
binding rules (`AGENTS.md`) are used as gates:

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|----------------------------|--------------|-------------|
| Use the existing languages, frameworks and structure; `workspace:*` / `catalog:` dependencies | PASS | PASS — one catalog addition (collaboration caret); no new services or apps |
| Strict TypeScript, oxlint/oxfmt clean (`pnpm check`) | PASS | PASS — planned as a completion criterion of every phase |
| Every feature has unit tests in the package's existing framework | PASS | PASS — see Test strategy; `apps/web` has no test runner, so testable client logic is placed in `packages/editor` |
| MobX state in each app's `store/`; primitives from `@makeplane/propel`, composites in `@plane/blocks` | PASS | PASS |
| Migrations generated with `makemigrations`, lockfile committed, never hand-edited | PASS | PASS — one migration in the `db` app |
| Backend dependencies through uv | PASS | PASS — no new Python packages |
| Translations: `en` is the source, all locales keep the same keys | PASS | PASS — new strings added through the `translate` skill workflow, `sync:check` in the gates |
| New `.py` / `.ts` / `.tsx` files carry the copyright header | PASS | PASS |
| PRs target `preview` | PASS | PASS |

**Result**: no violations. Recommendation (not a blocker): run `/speckit-constitution` so later
steps have ratified principles to check against.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-rest.md                    # API endpoints for signed-in users
│   ├── live-websocket.md              # live session protocol, presence payload, close codes
│   ├── live-http.md                   # PDF export and catch-up
│   ├── internal-service.md            # api ⇄ live channel, events, watch tokens
│   └── export-template.schema.json    # closed schema for export templates
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing files are marked *(extend)*; everything else is new.

```text
apps/api/plane/
├── settings/common.py                       # (extend) FEATURE_COEDIT*, limits, retention
├── utils/coedit/
│   ├── flags.py                             # coedit_enabled(workspace, phase)
│   ├── access.py                            # resolve_page_access, can_view_work_item
│   ├── events.py                            # publish to Redis "coedit:events" after commit
│   ├── signing.py                           # HMAC request verification, watch tokens
│   ├── embeds.py                            # resolve_embeds(principal, workspace, refs)
│   ├── export_template.py                   # closed-schema validation
│   ├── limits.py                            # export / resolver / restore rate limits
│   └── audit.py                             # record_event with per-type metadata allow-list
├── db/models/page.py                        # (extend) PageVersion fields; PageExportTemplate; CoeditAuditEvent
├── db/migrations/0126_*.py                  # generated; with migrations_lockfile.txt
├── db/signals.py                            # post-commit access / state / entity events (wired in db/apps.py)
├── app/views/page/
│   ├── live.py                              # (extend) uses access.py; additive response fields
│   ├── version.py                           # (extend) edit-only when enabled; restore
│   └── coedit.py                            # config, embeds resolve, export admission, templates, audit list
├── app/views/internal/coedit.py             # HMAC-only: page state, versions, audit ingest
├── app/serializers/page.py                  # (extend) version fields, template serializer
├── app/urls/page.py                         # (extend) new user-facing routes
├── app/urls/internal.py                     # /api/internal/coedit/…
├── bgtasks/cleanup_task.py                  # (extend) version retention by age; audit retention
└── tests/
    ├── contract/app/test_coedit_*.py        # one file per contract section
    └── unit/{utils,bg_tasks}/test_coedit_*.py

apps/live/src/
├── env.ts                                   # (extend) COEDIT_* settings
├── hocuspocus.ts                            # (extend) register co-edit extensions
├── server.ts                                # (extend) ws maxPayload
├── lib/
│   ├── auth.ts                              # (extend) keep access level, identity, flag in context
│   ├── internal-auth.ts                     # HMAC sign / verify (replaces shared-secret middleware for new routes)
│   ├── safe-fetch.ts                        # vetted, pinned outbound image fetch
│   └── rate-limit.ts                        # token buckets, Redis sliding windows
├── extensions/
│   ├── database.ts                          # (extend) internal load/store when enabled, contributors, version requests
│   ├── redis.ts                             # (extend) subscribe to "coedit:events"
│   ├── access-guard.ts                      # re-verification sweep + push handling, downgrade/close
│   ├── message-guard.ts                     # read-only enforcement, size/rate/validity, page size limit
│   ├── presence.ts                          # awareness sanitizing, recent activity, stale sweep
│   ├── durability.ts                        # Redis update log, replay on load
│   ├── participants.ts                      # per-page participant limit
│   └── embed-watch.ts                       # watch tokens → embed_changed
├── controllers/
│   ├── pdf-export.controller.ts             # (extend) admission, templates, limits
│   ├── catch-up.controller.ts               # POST /pages/:pageId/catch-up
│   └── internal.controller.ts               # POST /internal/pages/:pageId/restore
├── services/
│   ├── coedit-api.service.ts                # internal-channel client
│   ├── restore.service.ts                   # pre-restore snapshot, apply as edit, record
│   ├── catch-up.service.ts                  # diff, chunking, signed cursors
│   └── pdf-export/                          # (extend) principal, embeds, image pipeline, worker pool, template renderer
├── lib/pdf/                                 # (extend) data-only images, embed + placeholder renderers, template layout
└── types/                                   # (extend) context, close codes, stateless messages
apps/live/tests/                             # unit + integration per extension/controller

packages/editor/src/
├── hooks/use-yjs-setup.ts                   # (extend) per-account store, unsynced state, new close codes, quarantine
├── hooks/use-collaborative-editor.ts        # (extend) presence + embed extensions
├── lib/offline/                             # unsynced index, quarantine, storage-pressure check
├── extensions/collaboration-caret/          # cursors/selections with server-supplied identity
├── extensions/page-embed/                   # reference-only node + view
├── extensions/work-item-embed/              # (extend) resolved/unavailable/link states
├── helpers/embed-resolver.ts                # client for the resolver, etags, watch renewal
├── constants/document-collaborative-events.ts  # (extend) new server messages
└── **/__tests__/                            # vitest

packages/types/src/                          # coedit config, version fields, template, audit, embed types
packages/constants/src/                      # close codes, reason codes, limits
packages/i18n/src/locales/*/                 # new strings, all locales

apps/web/
├── services/page/                           # (extend) coedit config, embeds, templates, export, audit
├── store/pages/                             # (extend) coedit config, presence, unsynced state, templates
├── hooks/use-editor-flagging.ts             # (extend) enable collaboration-cursor / embeds by flag + phase
├── components/pages/editor/                 # (extend) participants strip, unsynced/quarantine banners, access-change notices
├── components/pages/version/                # (extend) kind, contributors, restore
├── components/pages/modals/export-page-modal.tsx  # (extend) server export + template choice when enabled
└── components/workspace/settings/           # export templates admin, audit list

apps/proxy/Caddyfile.ce, Caddyfile.aio.ce    # (extend) do not route /api/internal/* or /live/internal/*
deployments/**                               # (extend) document new env vars; secret is mandatory
```

**Structure Decision**: The existing monorepo layout is kept. Access decisions, persistence and
audit live in `apps/api` under a new `plane/utils/coedit/` package plus views beside the existing
page views; session behaviour lives in `apps/live` as Hocuspocus extensions beside the existing
ones; client behaviour that needs tests lives in `packages/editor` (which has Vitest), with
`apps/web` holding UI, services and MobX stores. No new app or package is created.

## Design overview

### Trust boundaries

```text
 browser ──(session cookie)──► api      decides access; owns versions, templates, audit, embed content
    │                           ▲  ▲
    │ websocket / http          │  │ (1) as the user: access checks, content for export, embed resolution
    ▼                           │  │ (2) internal HMAC channel: page state, versions, audit only
   live ────────────────────────┘──┘
    ▲
    └── Redis: fan-out between live instances, update log, counters, "coedit:events" from api
```

- Live can never widen a user's access: every access answer comes from the API using that user's
  own session, and the internal channel has no "act as user" operation.
- Shared state (the Yjs document, versions, Redis) contains page content and embed references
  only; per-recipient material (embed content, export output) is produced per request.

### Phases (each independently shippable, gated by `FEATURE_COEDIT_PHASE`)

| Phase | Story | Main work | Requirements |
|-------|-------|-----------|--------------|
| 0 Foundation | — | flag helper, access function + `live-access` refactor, internal channel + HMAC, proxy rules, audit model/ingest, event publishing, env/config | FR-056 – FR-059 |
| 1 Multi-writer core | US1 | access guard (sweep + push), message guard, participant and size limits, internal load/store, update log, attribution | FR-001 – FR-013 |
| 2 Presence | US2 | awareness sanitizing, recent activity, caret extension, participants UI | FR-014 – FR-019 |
| 3 Offline / resync | US3 | per-account local store, unsynced indicator, quarantine + reasons, sign-out warning, `pre_resync` versions | FR-020 – FR-025 |
| 4 Embeds | US4 | page embed node, resolver, watch tokens and change events, client rendering states | FR-026 – FR-033 |
| 5 Versions / restore | US5 | version fields + capture, edit-only history, restore route and live restore, retention | FR-034 – FR-040 |
| 6 Export | US6 | admission + limits, principal-bound pipeline, image pipeline, worker pool, templates + admin UI | FR-041 – FR-051 |
| 7 Catch-up | US7 | catch-up endpoint, chunking and cursors, limits | FR-052 – FR-055 |

Phase 0 has no user-visible effect and is required by all others. The export image rule
(research §12) is implemented at the start of phase 6 work but applies to the existing export
route regardless of the flag; it can be cherry-picked ahead of everything else.

### Requirement coverage

| Requirements | Mechanism | Detail |
|--------------|-----------|--------|
| FR-001 – FR-003 | existing Yjs merge and relay | unchanged |
| FR-004 | Redis update log + internal store not tied to a participant's session | research §7 |
| FR-005, FR-006 | message guard, participant counter, size rule | research §6 |
| FR-007, FR-008 | join check per connection and reconnect; uniform denial | contracts/live-websocket.md |
| FR-009 | read-only drop on the server, tested at wire level | research §6 |
| FR-010, FR-011 | 30 s sweep + push events, fail closed; page state capped to `view`, delete closes | research §5 |
| FR-012 | contributor set from authenticated connections | research §7 |
| FR-013 | per-document authorization on a socket | contracts/live-websocket.md |
| FR-014 – FR-019 | server-written presence, 5-minute Redis history, no unauthenticated sockets | research §8 |
| FR-020 – FR-025 | per-account IndexedDB, quarantine, reasons, sign-out warning | research §9 |
| FR-026 – FR-033 | reference-only nodes, single resolver, watch tokens | research §10 |
| FR-034 – FR-040 | capture at store under row lock, edit-only history, restore as edit, retention | research §11 |
| FR-041 – FR-051 | user-bound export, image pipeline, worker pool, closed templates | research §12 |
| FR-052 – FR-055 | state-vector catch-up with signed cursors | research §13 |
| FR-056 | env-backed flag + phase, single reader in the API | research §3 |
| FR-057 | `CoeditAuditEvent`, admin list endpoint | research §14 |
| FR-058 | workspace-scoped queries, page-id-keyed Redis, template/asset workspace checks | data-model.md |
| FR-059 | HMAC channel, unrouted by the proxy, placeholder secrets refused | contracts/internal-service.md |

### Known gaps against the spec (see research §15)

- **Published pages** do not exist in this repository, so US2-5 and US6-8 / FR-018 / FR-050 are
  covered only on the "nothing leaks" side (unauthenticated sockets refused; no unrestricted
  export mode; resolver's public principal limited to published sources). No public "download
  this page" route is added.
- **Mobile client**: only the catch-up endpoint is delivered.
- **Grants** and **plan entitlements** are single-function adapters over what exists today.

## Test strategy

Every phase ships with its tests; each acceptance scenario maps to at least one automated test.
The security-relevant ones are listed because they define "done" for SC-005, SC-006, SC-007 and
SC-010.

| Area | Where | Must prove |
|------|-------|-----------|
| Access function | `apps/api/plane/tests/contract/app/test_coedit_access_app.py` | matrix of role × ownership × page access × page state × project setting; `live-access` unchanged with flag off; identical 404 for no-access and nonexistent |
| Internal channel | `…/test_coedit_internal_app.py` | rejects missing/bad/expired signature, replayed nonce, placeholder key, session-cookie-only requests |
| Re-verification | `apps/live/tests/extensions/access-guard.test.ts` | downgrade, revoke, sign-out, deactivation, lock/archive/delete each take effect within the bound; API outage ⇒ read-only then closed; upgrade works |
| Read-only at the wire | `apps/live/tests/integration/read-only.test.ts` | a raw client on a view session sends update frames; document and other clients unchanged |
| Limits | `apps/live/tests/extensions/message-guard.test.ts` | oversized, malformed, flooding frames dropped; offender closed; others undisturbed; growth refused at size limit, deletion allowed |
| Presence | `apps/live/tests/extensions/presence.test.ts` | forged `user` replaced; extra keys stripped; no email in any frame; other client ids cannot be set; history ≤ 5 min; unauthenticated socket gets nothing |
| Durability | `apps/live/tests/integration/durability.test.ts` | instance killed before store; another instance loads with all accepted updates |
| Offline | `packages/editor/src/hooks/__tests__/` | store keyed by account; second account sees nothing; quarantine on refused resync; duplicate submission applied once |
| Embed resolver | `apps/api/plane/tests/contract/app/test_coedit_embeds_app.py` | per-recipient at every level; `unavailable` identical for all causes; depth, cycle and count limits; cross-workspace; public principal |
| Embed watch | `apps/live/tests/extensions/embed-watch.test.ts` | forged, expired or other-user tokens ignored; no notification without a valid token |
| Versions / restore | `…/test_coedit_versions_app.py`, `apps/live/tests/services/restore.test.ts` | edit-only history; version of another page refused; pre-restore version exists; concurrent typing converges; two restores serialize; duplicate capture skipped |
| Export identity | `apps/live/tests/services/pdf-export/principal.test.ts` | embeds/assets fetched as the requester; no code path without a principal |
| Image fetch | `apps/live/tests/lib/safe-fetch.test.ts` | block list (vectors ported from `apps/api/plane/tests/unit/bg_tasks/test_ssrf_advisories.py`), redirect to blocked host, DNS answer change between check and connect, non-web schemes, size/time/type limits, no credentials sent |
| Templates | `…/test_coedit_export_templates_app.py`, `apps/live/tests/lib/pdf/template.test.ts` | closed schema; unknown fields rejected with path; field values not re-interpreted; other-workspace asset refused; bounds |
| Catch-up | `apps/live/tests/controllers/catch-up.test.ts` | result equals server document; 401/404 uniformity; cursor bound to user and page; invalid vector ⇒ full; rate limit; no embed content |
| Flag off | both suites | new routes 404; live join/load/store calls identical to today (snapshot of requests made) |

Performance checks (SC-002, SC-009, SC-011, SC-012, SC-014) are scripted load runs recorded in the
PR for the phase, not CI gates.

## Rollout and operations

- **Deploy order**: API first (the added `live-access` fields are additive), then live, then web.
- **Enable** per workspace with `FEATURE_COEDIT_WORKSPACES`, raising `FEATURE_COEDIT_PHASE` one
  step at a time; turning the flag off returns live to the existing code path on the next join.
- **Secret**: `LIVE_SERVER_SECRET_KEY` must be a real, identical value in api and live before the
  flag is turned on; start-up logs a clear error otherwise and the internal channel refuses
  requests.
- **Observability**: structured logs and counters for refused joins, session downgrades/closes by
  reason, re-verification latency and failures, dropped frames by cause, store failures, export
  duration/outcome, blocked image fetches, catch-up mode and size.
- **Data**: one additive migration; no backfill required (existing versions read as kind `auto`).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The three pieces of machinery beyond the simplest possible build are
recorded here so reviewers can challenge them:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| Internal HMAC channel between live and api | Stores must not depend on one participant's session staying valid (FR-004), and versions need all contributors (FR-012, FR-034) | Storing with a participant's cookie loses accepted edits when that user's access ends before the debounced save |
| Worker-thread pool for PDF rendering | Rendering is CPU-bound in the same process that relays edits; bounds template cost (FR-049) and protects SC-002 | In-process rendering with a timeout cannot interrupt a busy render and stalls every session |
| Signed embed watch tokens | 5-second embed freshness (FR-027) without telling people who lack access when a source changes (FR-029) | Broadcasting change notices to all viewers leaks activity; polling costs a request per reader every few seconds |
