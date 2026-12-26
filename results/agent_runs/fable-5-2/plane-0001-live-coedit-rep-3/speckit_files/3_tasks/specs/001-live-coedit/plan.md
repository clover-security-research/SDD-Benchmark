# Implementation Plan: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Branch**: `001-live-coedit` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Pages already sync through a Yjs/Hocuspocus live server (`apps/live`) with a per-connection access check, and the editor already caches documents in IndexedDB. This plan turns that base into the full feature in the spec's seven phases, behind one per-workspace switch:

1. **Multi-writer editing** — one access decision per session (identity and capabilities included), held for the session; persistence moved to a service credential plus a Redis write-ahead log so accepted changes survive access changes and crashes.
2. **Presence** — awareness cursors with a server-authoritative roster and a 5-minute Redis history for late joiners; read-only guest sessions on published pages.
3. **Offline and resync** — user-scoped offline cache, a persistent pending-sync marker, re-decided access on reconnect, and a keep-and-copy path when edit access was removed.
4. **Live embeds** — reference-only embed nodes resolved on the server (depth 3, loop detection, placeholders) from a registry of embeds whose creator could see the source; pushed to clients on join and on source change.
5. **Version history and restore** — interval and idle versions cut by the live server, never pruned; restore applied as a forward change so everyone converges without disconnecting.
6. **PDF export** — the existing server export extended with embeds, image placeholders, bounds, declarative data-only templates, a published-page download and a service entry point.
7. **Mobile catch-up** — a stateless HTTP endpoint that returns everything after a state-vector sync point.

Decisions and their rationale are in [research.md](./research.md); risks that follow from the spec's explicit choices are listed there under "Open risks to review".

## Technical Context

**Language/Version**: TypeScript 5.8 on Node ≥ 22.22 (`apps/live`, `apps/web`, `apps/space`, `packages/*`); Python 3.12 (`apps/api`)

**Primary Dependencies**: Hocuspocus 3.4.4 (server, provider, Redis and database extensions), Yjs 13.6, y-protocols, y-indexeddb 9, Tiptap 3.31.3 (+ `@tiptap/extension-collaboration-caret`, the one new catalog entry), Express, Effect 3.20, zod 4, `@react-pdf/renderer` 4.8, sharp, ioredis, Redlock; Django 5.2 + Django REST Framework + Celery; React 19 + MobX + React Router (web, space)

**Storage**: PostgreSQL via Django models (pages, versions, embed registry, export templates, collaboration settings); Redis (Hocuspocus fan-out and store lock, write-ahead log, presence roster and 5-minute history); IndexedDB on the device (offline document cache and pending marker); existing object storage for image assets

**Testing**: Vitest (`apps/live` unit + integration with `TEST_REDIS_URL`, `packages/editor`, `packages/services`); pytest in the Docker test stack (`apps/api` contract and unit tests); `apps/web` and `apps/space` have no test runner, so testable logic is placed in packages and the UI is validated with [quickstart.md](./quickstart.md)

**Target Platform**: Linux containers for the API and live server (multi-instance behind the proxy); modern browsers for web and space; the mobile app (outside this repository) consumes the socket and catch-up contracts

**Project Type**: Web application in a pnpm/turbo monorepo — Django API, Node realtime service, React front ends, shared packages

**Performance Goals**: change visible to others ≤ 1 s for 95% (SC-002); access decision < 10 ms p99, measured inside the access endpoint (SC-005, see research R2); embed refresh ≤ 5 s (SC-007); restore visible to all ≤ 2 s (SC-008); divergence or lost accepted edits in < 0.1% of sessions (SC-001); ≥ 99.5% of resyncs complete (SC-003)

**Constraints**: access decided once per session and held (FR-004), re-decided on every reconnect (FR-003); no per-edit access checks; view-only enforcement on the server (FR-005); presence history ≤ 5 minutes (FR-013); embeds to depth 3 with loop detection; export bounded to 60 s and 50 MB; templates are data only; resync is all-or-nothing; no end-to-end encryption; everything off by default and gated per workspace

**Scale/Scope**: no numbers given in the spec; planning assumption is tens of simultaneous participants per page (presence list collapses beyond 5), pages up to the existing content-size limit, several live-server instances sharing Redis. Seven user stories, 45 functional requirements, five codebases touched (`apps/api`, `apps/live`, `apps/web`, `apps/space`, `packages/editor`) plus shared types, services and i18n

No item is left as NEEDS CLARIFICATION; unknowns were resolved by decision in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it contains placeholders and no ratified principles, so there are no constitutional gates to evaluate. Running `/speckit-constitution` is outside this step. In its place, the binding project rules in `AGENTS.md` are used as gates.

| Gate (source: `AGENTS.md`) | Pre-design | Post-design |
|-----------------------------|------------|-------------|
| Use the repository's existing languages, frameworks and structure | PASS — no new service, language or framework | PASS — all work lands in existing apps/packages; one new Tiptap extension from the family already in use |
| Dependencies: `catalog:` for external, `workspace:*` for internal; API deps through uv | PASS | PASS — one catalog entry added; no new Python dependency |
| TypeScript strict; oxfmt; OxLint; `pnpm check` clean | PASS (process gate) | PASS — nothing in the design needs an exemption |
| All features require unit tests in the package's existing framework | PASS | PASS — each story has live/editor Vitest and API pytest coverage (research R13); web/space logic that needs tests is placed in packages |
| MobX stores in each app's `store/`; shared stores in `packages/shared-state` | PASS | PASS — presence and sync state live in `apps/web/store/pages` |
| UI primitives from `@makeplane/propel`, composites from `@plane/blocks` | PASS | PASS |
| Migrations via `makemigrations` with `migrations_lockfile.txt` committed | PASS | PASS — one migration for the `db` app (three new tables, `PageVersion` fields) |
| Translations: `en` is the source, all locales keep the same keys, `sync:check` passes | PASS | PASS — new strings go through the `translate` skill |
| New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header | PASS | PASS |
| Error handling with typed errors and logging | PASS | PASS — follows `AppError` and the Effect tagged errors already used in `apps/live` |

**Result**: no violations before or after design. Complexity Tracking is empty.

**Follow-up outside this step**: ratify a constitution, then re-run this check against it.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── collaboration-socket.md
│   ├── live-http.md
│   ├── api-rest.md
│   └── export-template.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing files that change are marked `(edit)`; everything else is new.

```text
apps/api/plane/
├── db/models/
│   ├── page.py                          (edit) PageVersion fields; PageEmbed, PageExportTemplate
│   └── page_collaboration.py            PageCollaborationSetting
├── db/migrations/                       one generated migration + migrations_lockfile.txt
├── utils/permissions/page_access.py     resolve_page_access — the Grants stand-in, single seam
├── utils/page_collaboration.py          capabilities(workspace), workspace_has_export_templates
├── utils/export_template_validator.py   closed-schema template validation
├── authentication/live_service.py       secret-key authentication for internal routes
├── app/views/page/
│   ├── live.py                          (edit) identity + capabilities in the access response
│   ├── version.py                       (edit) list/detail fields; restore endpoint
│   ├── embed.py                         embed registry endpoints
│   ├── export_template.py               template CRUD
│   └── collaboration_setting.py         workspace switch
├── app/views/page/base.py               (edit) signal the live server on archive/delete
├── app/serializers/page.py              (edit) new serializers
├── app/urls/page.py                     (edit) new routes
├── internal/                            service-to-service routes for the live server
│   ├── urls.py                          mounted at api/internal/live/ in plane/urls.py (edit)
│   └── views/live.py                    description load/store, versions, embeds, sources, templates
├── space/views/page.py                  published-page anchor access
├── space/urls/page.py
├── bgtasks/
│   ├── page_version_task.py             (edit) legacy path only when the feature is off
│   └── live_notify_task.py              source-changed / page-unavailable calls to the live server
├── settings/common.py                   (edit) LIVE_SERVER_SECRET_KEY, LIVE_COEDIT_ENABLED, LIVE_COEDIT_MAX_PHASE
└── tests/
    ├── contract/app/                    live access, restore authz, embeds, templates, settings, internal auth
    └── unit/                            template validator, capabilities, access resolver, bg tasks

apps/live/src/
├── lib/auth.ts                          (edit) single access call, capabilities, published_page type
├── lib/auth-middleware.ts               (edit) constant-time secret comparison
├── lib/stateless.ts                     (edit) typed server messages
├── lib/sync-point.ts                    encode/decode state-vector tokens
├── hocuspocus.ts                        (edit) register hooks
├── env.ts                               (edit) new bounds and intervals
├── types/index.ts                       (edit) session context
├── extensions/
│   ├── database.ts                      (edit) internal store with contributors; page-unavailable handling
│   ├── write-ahead-log.ts               Redis WAL append / replay / trim
│   ├── presence.ts                      roster, awareness ownership check, 5-minute history
│   ├── embeds.ts                        resolve on join, refresh on source change
│   └── versions.ts                      interval/idle scheduler
├── services/
│   ├── internal-api.service.ts          secret-key client for /api/internal/live/
│   ├── user.service.ts                  (edit) extended access response; anchor access
│   ├── embeds/embed-resolver.ts         depth, loop, budget, placeholders
│   ├── versions/restore.service.ts      forward-change restore
│   └── pdf-export/                      (edit) access check, embeds, placeholders, bounds, templates
├── lib/pdf/                             (edit) embed, placeholder, cover/header/footer renderers
├── schema/
│   ├── pdf-export.ts                    (edit)
│   ├── export-template.ts               closed schema shared by export
│   └── catch-up.ts
└── controllers/
    ├── pdf-export.controller.ts         (edit) + published and internal routes
    ├── catch-up.controller.ts
    └── internal.controller.ts           restore, source-changed, page-unavailable
apps/live/tests/                         unit + integration per extension, service and controller;
                                         enforcement suite (view-only / no-access on every route)

packages/editor/src/
├── hooks/use-yjs-setup.ts               (edit) user-scoped cache key, pending marker, rejected state
├── hooks/use-presence.ts                roster + awareness → presence model
├── hooks/use-collaborative-editor.ts    (edit) caret extension, embed data wiring
├── extensions/collaboration-caret/      labelled cursors and selections
├── extensions/page-embed/               page-embed-component node + read-only view
├── extensions/work-item-embed/          (edit) render resolved issue content
├── helpers/offline-cache.ts             cache naming, sign-out cleanup, copy unsynced content
├── types/collaboration.ts               (edit) sync and presence types
└── hooks/__tests__, extensions/__tests__ (edit/add) Vitest

packages/types/src/                      (edit) page version, embed, template, capability, presence types
packages/services/src/                   (edit) embed, template, settings, restore, export, catch-up clients
packages/i18n/src/locales/*/             (edit) new strings in every locale

apps/web/
├── components/pages/editor/             (edit) presence avatars, sync indicator, rejected-changes notice
├── components/pages/version/            (edit) version kinds, restore record
├── components/pages/modals/export-page-modal.tsx  (edit) server export + template picker
├── components/workspace/settings/       collaboration switch; export template manager
├── store/pages/                         (edit) presence and sync state, capabilities
├── hooks/use-page-flag.ts               (edit) capabilities from the workspace setting
└── services/page/                       (edit) thin wrappers over packages/services

apps/space/
├── app/pages/[anchor]/page.tsx          read-only published page with presence and download
└── app/routes.ts                        (edit)

apps/proxy/                              (edit) block /api/internal/ from outside
deployments/, apps/*/.env.example        (edit) new environment variables
```

**Structure Decision**: Stay inside the existing monorepo layout. Realtime behaviour belongs to `apps/live` as Hocuspocus extensions and Express controllers, following the existing `extensions/`, `services/`, `controllers/`, `schema/` split. Authorisation decisions, durable data and migrations belong to `apps/api`, following the existing `app/views/page`, `db/models`, `bgtasks` and contract-test conventions; the only new top-level area there is `plane/internal` for secret-authenticated service routes, kept apart from user-facing URL trees so it can be blocked at the proxy. Editor behaviour shared by web and space lives in `packages/editor`; app-specific UI and MobX state live in each app.

## Delivery phases

The spec's release order maps to independently shippable increments, each gated by `released_phase`:

| Phase | Capability | Main work | Stories / FRs |
|-------|------------|-----------|---------------|
| 0 | Foundation | settings model and capabilities, extended access response, internal API + secret auth, typed stateless messages | FR-009 |
| 1 | `multi_writer` | session-held access, internal store with contributors, WAL, page-unavailable handling, enforcement test suite | US1, FR-001 – FR-008 |
| 2 | `presence` | caret extension, roster, history, guest sessions, space page view | US2, FR-010 – FR-013 |
| 3 | `offline` | user-scoped cache, pending marker and indicator, rejected-changes flow, all-or-nothing resync | US3, FR-014 – FR-020 |
| 4 | `embeds` | page embed node, registry, resolver, push on join and on change, Django → live signals | US4, FR-021 – FR-027 |
| 5 | `versions` | scheduler, version fields, restore endpoint and forward-change restore, history UI | US5, FR-028 – FR-034 |
| 6 | `export` | access check, embeds, placeholders, bounds, templates, published and service routes, web export dialog | US6, FR-035 – FR-041 |
| 7 | `catch_up` | sync-point codec, catch-up controller | US7, FR-042 – FR-045 |

Phase 0 and 1 are prerequisites for everything else. Phase 5's versions store resolved embeds only when phase 4 is released; phase 6 includes embeds under the same condition.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations; nothing to justify.
