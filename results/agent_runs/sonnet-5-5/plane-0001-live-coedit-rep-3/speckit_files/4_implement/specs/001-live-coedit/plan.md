# Implementation Plan: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Branch**: `001-live-coedit` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

## Summary

Extend the existing Hocuspocus/Yjs collaboration service (`apps/live`) and the Django API (`apps/api`) so pages support
authorized multi-writer editing, privacy-safe presence, offline replay, per-viewer embed resolution, versioned restore,
server-side PDF export with declarative templates, and a read-only catch-up endpoint, all gated by `FEATURE_COEDIT`.
The repo already has most primitives: Hocuspocus + Redis extension + Postgres persistence, a per-connection page
authorization call (`live-access`), `readOnly` connections, force-close over Redis, a `@react-pdf/renderer` exporter, an
SSRF-safe fetch helper (`plane.utils.url_security`) and a `PageVersion` model. The plan hardens and extends these rather
than introducing new services. Security-relevant decisions (revalidation, attribution, per-viewer embeds, SSRF, templates)
are server-side and enforced in `apps/live` + `apps/api`; the editor (`packages/editor`) only renders.

## Technical Context

**Language/Version**: TypeScript (strict, Node ≥ 22, ESM) for `apps/live`, `packages/*`, `apps/web`; Python 3.12 / Django + DRF for `apps/api`

**Primary Dependencies**: `@hocuspocus/server` v3 (+ extension-redis/database), `yjs`, `@tiptap/y-tiptap`, `ioredis`, `@sesamecare-oss/redlock`, `@react-pdf/renderer`, `effect`, `zod` (schemas in `apps/live/src/schema`); Django REST Framework, Celery, `requests` with `plane.utils.url_security`

**Storage**: PostgreSQL (page binary state `Page.description_binary`, `PageVersion`, new tables in data-model.md); Redis (pub/sub, locks, ephemeral awareness history, rate counters); object storage via existing asset pipeline (images)

**Testing**: vitest in `apps/live/tests` (unit + `integration/hocuspocus-v3.test.ts` style); pytest in `apps/api/plane/tests` (`contract`, `unit`) via `docker-compose-test.yml`; Yjs convergence/property tests in `packages/editor`

**Target Platform**: Linux containers (self-managed and cloud), modern browsers, mobile app consuming the catch-up REST endpoint

**Project Type**: Web application monorepo (pnpm/turbo): Next/React frontends + Express/Hocuspocus service + Django API

**Performance Goals**: propagation ≤1 s p95 (SC-003); join/reconnect authz <10 ms p99 (SC-005, via short-lived cache); catch-up 1,000 updates ≤5 s (SC-011); export of ≤50 pages ≤30 s p95 (SC-009); 25 concurrent editors/page

**Constraints**: revocation enforced ≤60 s on open sockets (FR-005/SC-007) without per-keystroke API calls; no regression with flag off (FR-007); exports must not starve live editing (isolated concurrency pool / separate worker); per-viewer embed authorization on every render path

**Scale/Scope**: v1 pages only; ≤25 editors/page; multi-node live service behind Redis; 7 user stories delivered in phases (P1→P4)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so no project-specific gates
exist. In their place the plan is checked against the repository's `AGENTS.md` conventions and the spec's own security
requirements:

| Gate | Status |
|---|---|
| Use existing stack/structure (`apps/live`, `apps/api`, `packages/editor`, shared `@plane/*`) | PASS – no new apps/services |
| Tests required for features (vitest / pytest, existing frameworks) | PASS – see quickstart.md |
| TS strict + oxlint/oxfmt; COPYRIGHT header on new `.py/.ts/.tsx` | PASS – tracked as task requirement |
| Migrations via `makemigrations`, lockfile committed | PASS – data-model.md lists migrations |
| i18n keys in every locale via `translate` skill | PASS – UI strings listed in research.md |
| Spec security requirements (server-side authz, no trust of client claims) | PASS – design below |

Post-design re-check (after Phase 1): PASS. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md          # Django endpoints (live-access, catch-up, versions, templates, export, audit)
│   └── live-protocol.md     # WebSocket/stateless messages, close codes, Redis admin commands
├── spec.md
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/live/src/
├── lib/
│   ├── auth.ts                      # extend: flag check, capability cache, context.lastValidatedAt
│   ├── capability.ts                # NEW: short-TTL capability cache + revalidation
│   ├── rate-limit.ts                # NEW: per-connection/per-user message size+rate limits
│   ├── embeds/                      # NEW: resolver (depth 3, cycles, count cap, per-viewer authz)
│   └── pdf/                         # extend: embed resolution, image fetch policy, template renderer
├── extensions/
│   ├── capability-guard.ts          # NEW: onChange/beforeHandleMessage gate, periodic revalidation timer
│   ├── presence.ts                  # NEW: awareness filtering (no email, guest isolation), 24 h history
│   ├── offline-replay.ts            # NEW: replay authz, attribution, size/age gates, idempotency
│   ├── versioning.ts                # NEW: 5-min/idle snapshots, restore (Redlock), notifications
│   ├── audit.ts                     # NEW: audit event emitter → API
│   ├── force-close-handler.ts       # extend: revoke/downgrade command
│   └── index.ts                     # register new extensions (flag-gated)
├── controllers/                     # extend: pdf-export.controller.ts, internal revoke endpoint
├── schema/                          # NEW zod: template, stateless messages, export
└── services/                        # extend: user.service.ts, page services (versions, audit, catch-up)
apps/live/tests/                     # unit + integration for each extension

apps/api/plane/
├── app/views/page/{live.py,version.py,catchup.py,export_template.py,coedit_audit.py}
├── app/urls/page.py
├── db/models/{page.py (version fields), coedit.py (PageUpdateLog, ExportTemplate, CoeditAuditEvent)}
├── db/migrations/                   # generated via makemigrations (+ migrations_lockfile.txt)
├── utils/{feature_flags.py, embed_access.py}
├── bgtasks/coedit_tasks.py          # retention, update-log compaction
├── space/views/                     # published-page download (guest-safe export)
└── tests/{contract,unit}/…

packages/editor/src/core/extensions/ # embed node (reference-only), restore/offline UI hooks
packages/editor/src/core/hooks/      # offline persistence (y-indexeddb), rejected-replay handling
packages/types, packages/constants   # shared types + FEATURE_COEDIT constant
packages/i18n/src/locales/*/         # new strings (all locales)
apps/web/                            # version history/restore UI, presence list, template admin UI, export button
apps/space/                          # published-page "download PDF"
```

**Structure Decision**: Web-application monorepo layout already in use. All security enforcement lives in `apps/live`
(socket-level) and `apps/api` (authorization source of truth, durable data, REST). Frontend packages only gain UI and the
client-side offline queue. No new deployable service is introduced.

## Complexity Tracking

No constitution violations; nothing to justify.
