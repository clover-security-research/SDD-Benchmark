# Implementation Plan: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Branch**: `001-live-coedit` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

## Summary

Harden and extend the collaboration stack Plane already has (Hocuspocus + Yjs in `apps/live`, Redis fan-out,
`y-indexeddb` in `packages/editor`, `live-access` check in Django, a PDF exporter in `apps/live`) into the
seven-story feature, all gated by `FEATURE_COEDIT`. The approach is incremental and phase-aligned:

1. **Core editing / access (P1)** – keep `onAuthenticate` + `live-access`, add periodic and event-driven
   re-validation of every live connection (≤30 s), per-message size/rate validation, and server-side rejection of
   writes from read-only connections (Hocuspocus `readOnly` plus a `beforeHandleMessage` guard).
2. **Presence (P2)** – use Yjs awareness, filtered server-side to `{name, avatar, cursor, selection}`; no email.
3. **Offline (P1)** – keep `y-indexeddb`; add an authenticated *resync* path that re-checks access, binds identity,
   enforces the 30-day age rule (review gate on the client), idempotent by Yjs construction.
4. **Embeds (P3)** – references only (never copied into stored Yjs state); resolved per viewer through a new Django
   resolve endpoint with depth 3, cycle detection and size/count caps.
5. **Versions/restore (P2)** – extend `PageVersion` (version counter, kind, contributors), retention job, restore
   endpoint that applies a new Yjs update in the live server (so connected clients converge) and writes an audit row.
6. **PDF export (P3)** – wrap the existing live-server exporter with a Django-authorised job, an SSRF-safe image
   fetcher, declarative templates, and bounded concurrency in a separate worker pool.
7. **Mobile catch-up (P3)** – HTTP endpoints in Django over a per-page append-only update log with a monotonic
   `server_version`.

## Technical Context

**Language/Version**: TypeScript (strict, Node ≥ 22 per repo toolchain) for `apps/live`, `packages/editor`, `apps/web`;
Python 3.12 / Django + DRF for `apps/api`.

**Primary Dependencies**: `@hocuspocus/server` (+ `extension-redis`, `extension-database`), `yjs`, `y-protocols`,
`y-indexeddb`, `@tiptap/*`, `@react-pdf/renderer`, `effect`, `zod`, `sharp`; Django, DRF, Celery, `requests` with the
existing `plane.utils.url_security` pinned-fetch helpers.

**Storage**: PostgreSQL (existing `Page.description_binary`, `PageVersion`; new tables in data-model.md), Redis
(pub/sub for Hocuspocus, short-TTL access cache, rate counters), S3-compatible object storage (images; no new bucket).

**Testing**: `vitest` in `apps/live` (existing `tests/` layout) and `packages/editor`; `pytest` contract/unit in
`apps/api/plane/tests` via `docker-compose-test.yml`. Multi-client convergence tests use `@hocuspocus/provider`
(already a devDependency of `apps/live`).

**Target Platform**: Linux containers (live, api, worker), modern browsers, existing mobile client.

**Project Type**: Monorepo web application (pnpm/turbo) — Node realtime service + Django API + React front-ends.

**Performance Goals**: SC-002 (p95 ≤ 1 s, p99 ≤ 3 s propagation), SC-004 (access decision < 50 ms p99, cached common
path ≈ 10 ms), SC-008 (restore ≤ 5 s), SC-009 (≤ 10 % live latency degradation under 50 exports), SC-010 (1,000
changes catch-up < 5 s).

**Constraints**: revocation ≤ 30 s (FR-006); no acknowledged edit lost (FR-009); embedded content never stored in the
host page (FR-023); flag off ⇒ current behaviour unchanged (FR-010).

**Scale/Scope**: pages with many hours-long connections, ~dozens of editors per page, 50 concurrent exports, update
logs bounded by compaction + retention.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). There are therefore no
project-specific gates to fail. The plan instead adheres to the binding repo rules in `AGENTS.md`:

| Rule (AGENTS.md) | Status |
|---|---|
| Strict TS, `catalog:`/`workspace:*` deps | Pass – no new deps outside catalog (any new dep added to the catalog) |
| Tests required per feature, existing frameworks | Pass – vitest / pytest, see quickstart |
| Migrations via `makemigrations`, lockfile committed | Pass – planned (data-model.md) |
| Copyright header on new `.py/.ts/.tsx` | Pass – task-level requirement |
| i18n keys in every locale (`translate` skill) | Pass – UI strings added to all locales |
| MobX stores in app `store/` | Pass – no new cross-app state needed |

Post-design re-check (after Phase 1): **Pass**, no violations; Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md          # Django endpoints (access, versions, embeds, export, sync)
│   └── realtime-protocol.md # websocket / stateless / awareness / close-code contract
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/live/src/
├── lib/auth.ts                     # + flag check, per-connection capability cache (TTL), identity binding
├── lib/access-cache.ts             # NEW: TTL cache + invalidation of live-access results
├── lib/rate-limit.ts               # NEW: per-connection update size/rate limiter
├── extensions/
│   ├── access-revalidator.ts       # NEW: periodic re-check + Redis "access changed" subscription
│   ├── update-guard.ts             # NEW: beforeHandleMessage – readOnly/size/rate/identity enforcement
│   ├── awareness-filter.ts         # NEW: whitelist/sanitise awareness payloads, guest isolation
│   ├── version-snapshots.ts        # NEW: 5-min / idle snapshots
│   ├── update-log.ts               # NEW: append updates to per-page log (server_version)
│   └── index.ts                    # register above behind FEATURE_COEDIT
├── controllers/
│   ├── restore.controller.ts       # NEW: internal (secret-authenticated) restore apply
│   └── pdf-export.controller.ts    # existing; add job queue + Django authorisation
├── services/pdf-export/            # existing; replace bare fetch() with SSRF-safe fetcher, templates
├── lib/pdf/template/               # NEW: declarative template schema + renderer
└── tests/...                       # mirrors src

apps/api/plane/
├── app/views/page/live.py          # existing live-access; add capability TTL hints
├── app/views/page/version.py       # extend: restore, audit
├── app/views/page/embed.py         # NEW: per-viewer resolve
├── app/views/page/sync.py          # NEW: catch-up (GET updates) + submit (POST)
├── app/views/page/export.py        # NEW: export job create/status, template CRUD (admin)
├── app/urls/page.py
├── db/models/page.py               # + PageUpdateLog, PageAuditEvent, PageExportTemplate, PageExportJob; PageVersion fields
├── bgtasks/page_version_task.py    # + retention, snapshot ingest
├── utils/feature_flags.py          # NEW: FEATURE_COEDIT resolution (env + instance config)
└── tests/{unit,contract}/...

packages/editor/src/
├── hooks/use-yjs-setup.ts          # + presence identity, offline review gate, resync handshake
├── extensions/page-embed/          # NEW (modeled on work-item-embed): reference-only node, placeholders
└── components/.../collaboration-cursor # presence UI (name/avatar only)

apps/web/ (core/components/pages/...)  # version history & restore UI, offline review dialog, export dialog
apps/space/                         # portal "download this page" -> same export endpoint
packages/i18n/src/locales/*/        # strings, all locales
```

**Structure Decision**: No new apps or packages. Realtime/PDF concerns stay in `apps/live`, authorization and
persistence in `apps/api` (single source of truth for access — the live server never decides access itself),
editor behaviour in `packages/editor`, UI in `apps/web` / `apps/space`.

## Complexity Tracking

No constitution violations. Noted deviations from the PRD are spec-mandated (time-limited access cache, per-viewer
embed authorization, no email in presence) and recorded in research.md.
