# Implementation Plan: Live Co-editing & Offline Sync

**Branch**: `001-live-coedit` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Deliver the five user stories of the Live Co-edit PRD (rev 8) on top of the editor stack Plane already runs, in the PRD's order: live co-editing, presence, offline sync, page embeds, versioning and restore, PDF export, then mobile catch-up (FR-001..FR-043).

The codebase already provides most of the live core, so the plan extends it instead of replacing it:

- **Live co-editing** runs on Hocuspocus + Yjs in `apps/live`, with Redis fan-out across instances (`apps/live/src/extensions/redis.ts`). Yjs merges concurrent edits without losing either side (FR-002, FR-003).
- **Read-only enforcement** already exists: `apps/live/src/lib/auth.ts` sets `connectionConfig.readOnly` from the API's `apps/api/plane/app/views/page/live.py` (`action=view`). The plan adds server-side rejection tests (FR-008) and re-checks access during a session (FR-011).
- **Offline** persistence already exists in `packages/editor/src/hooks/use-yjs-setup.ts` (`y-indexeddb`). The plan adds per-change status, rejection handling on reconnect, and copy-out (FR-015..FR-019).
- **Versions** already exist: `PageVersion` and `apps/api/plane/bgtasks/page_version_task.py` (`PAGE_VERSION_TASK_TIMEOUT = 600`). The plan adds restore, a pre-restore snapshot, edit-only access, and one-year retention (FR-028..FR-034).
- **Export** already exists: `apps/live/src/controllers/pdf-export.controller.ts` with `apps/live/src/lib/pdf/`. The plan adds an SSRF-safe image loader, resolved embeds, and a declarative workspace template (FR-035..FR-043).
- **Embeds** are new as page embeds. The issue embed in `packages/editor/src/extensions/work-item-embed/` is the pattern to follow (FR-021..FR-027).

All new behaviour sits behind one feature flag (FR-014). See `research.md` for the decisions and their alternatives.

## Technical Context

**Language/Version**: TypeScript 5.x (strict) for `apps/live`, `packages/editor`, `apps/web`, `apps/space`; Python 3.x (Django, DRF) for `apps/api`. Versions follow the existing `pyproject.toml`, `package.json` and the pnpm catalog.

**Primary Dependencies**: Existing: `@hocuspocus/server`, `@hocuspocus/provider`, `@hocuspocus/extension-redis`, `@hocuspocus/extension-database`, `yjs`, `@tiptap/*`, `@tiptap/y-tiptap`, `y-indexeddb`, `@react-pdf/renderer`, `express`, `express-ws`, `ioredis`, `@sesamecare-oss/redlock`, `effect`, `zod` (for `apps/live/src/env.ts`), Django REST Framework, Celery. New: none planned for the live or editor stack. For image fetching, prefer Node's built-in `dns/promises` and `net` (no new dependency). Any new dependency needs `uv add` for Python or a catalog entry for TypeScript.

**Storage**: PostgreSQL via Django models in `apps/api/plane/db/models/` (new: `PageUpdateLog`, `ExportTemplate`; reuse `PageVersion`). Redis for Hocuspocus fan-out, presence and the access-change channel. Page binary state stays in `Page.description_binary`.

**Testing**: API: pytest in `apps/api/plane/tests/` (`contract/`, `unit/`) run through `docker-compose-test.yml`. Live: vitest in `apps/live/tests/`, `pnpm --filter live test`. Editor: vitest in `packages/editor/src/**/__tests__`. Web and space: existing per-package test setup. Migrations: `makemigrations` and `migration-check.yml`.

**Target Platform**: Linux containers (API, live, web, space, admin). Browsers (web and space). Mobile clients use the same HTTP catch-up endpoint (FR-020); no native app code is in scope.

**Project Type**: Web application (monorepo): Django API + Hocuspocus realtime service + React editor and clients.

**Performance Goals**: Typed change visible to other editors within 1 s for 95% (SC-001). Opening a page for editing under 2 s for 99% (SC-006). Embed refresh within 5 s for 95% of changes (SC-009). Export completes or fails within 2 minutes (FR-043). Presence visible within 2 s of opening (SC-010).

**Constraints**: Access checks are re-run at least every 60 s for open sessions (FR-011). The Hocuspocus persistence debounce is 10 s (`hocuspocus.ts`), so live freshness must come from the in-memory document, not from the database save. No email addresses in presence payloads (FR-005). Templates are declarative: no code, no network (FR-041). Image fetch: public `http(s)` only, no private, loopback or link-local addresses (FR-038). Feature off must leave existing single-writer-compatible behaviour and lose no data (FR-014). Editing stays on pages only (FR-012). No live editing in public space or portal (FR-013).

**Scale/Scope**: Multi-user pages (typically a few dozen concurrent editors, tests up to ~10). Up to 50 embeds per page (FR-026), embed depth 3 (FR-024). Version retention one year (FR-033).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (all `[PRINCIPLE_*]` and `[SECTION_*]` placeholders remain). It defines no principles, so no gate can be evaluated against it.

The project's binding rules come from `AGENTS.md` instead, and the plan follows them:

- Shared stores in `packages/shared-state` and app stores in each app's `store/`.
- Primitives from `@makeplane/propel`; Plane-specific composites in `@plane/blocks`.
- Every feature needs unit tests.
- New `.py`, `.ts` and `.tsx` files carry the `COPYRIGHT.txt` header.
- Migrations are generated with `makemigrations`, and `migrations_lockfile.txt` is not edited by hand.
- Translations go through `packages/i18n`, with `sync:check`.
- PRs target `preview`.

Gate result: **PASS (no enforceable constitution principles; repository rules satisfied by design)**. Post-design re-check: same result. The unfilled constitution is noted as a follow-up in `research.md`.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── spec.md
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/               # Phase 1 output
│   ├── live-collaboration.md
│   ├── page-versions-restore.md
│   ├── embeds.md
│   └── export.md
├── checklists/
│   └── requirements.md
└── tasks.md                 # Phase 2 output (/speckit-tasks, NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing paths are marked (existing); new paths are marked (new). Only the paths this feature touches are listed.

```text
apps/api/                                            # Django REST API
├── plane/
│   ├── db/models/page.py                            (existing: Page, PageVersion; add PageUpdateLog, ExportTemplate)
│   ├── db/models/__init__.py                        (existing; export new models)
│   ├── db/migrations/                               (new migration for PageUpdateLog, ExportTemplate, flag-independent)
│   ├── app/views/page/live.py                       (existing: access check; add access-change publish, 'edit' rules)
│   ├── app/views/page/version.py                    (existing PageVersionEndpoint; add restore, edit-only gate)
│   ├── app/urls/page.py                             (existing; add restore, updates, embed resolve routes)
│   ├── app/views/page/embed.py                      (new: resolve embeds with the viewer's access)
│   ├── app/views/page/updates.py                    (new: ordered update log for mobile catch-up)
│   ├── app/views/workspace/export_template.py       (new: admin-only get/put template)
│   ├── bgtasks/page_version_task.py                 (existing; enforce last-editor-leaves snapshot, pre-restore snapshot)
│   ├── bgtasks/page_access_publish.py               (new: publish access changes to Redis)
│   ├── settings/common.py                           (existing; add LIVE_COEDIT_ENABLED flag)
│   └── tests/                                       (new: unit/ and contract/ tests for each endpoint)
└── migrations_lockfile.txt                          (generated by makemigrations)

apps/live/                                           # Hocuspocus realtime and export service
├── src/
│   ├── env.ts                                       (existing zod env; add LIVE_COEDIT_ENABLED, access recheck interval)
│   ├── hocuspocus.ts                                (existing; wire access recheck, update logging)
│   ├── lib/auth.ts                                  (existing; keep per-connection check; add recheck)
│   ├── lib/access-recheck.ts                        (new: 60 s sweep + Redis access-change subscription)
│   ├── lib/stateless.ts                             (existing; add presence-history and reject messages)
│   ├── lib/presence.ts                              (new: presence payload builder, no email, history ring of 50 / 15 min)
│   ├── extensions/database.ts                       (existing; keep snapshot save; add update-log writer)
│   ├── extensions/update-log.ts                     (new: append ordered updates to API)
│   ├── extensions/embed-invalidation.ts             (new: on in-memory change, notify embedding pages)
│   ├── services/api.service.ts                      (existing; add access-recheck, update-log, embed calls)
│   ├── services/embed/resolve.service.ts            (new: depth/cycle/limit resolution for export and live)
│   ├── services/pdf-export/                         (existing; add template, embed and image steps)
│   ├── lib/pdf/image-loader.ts                      (new: SSRF-safe image fetch with size and time limits)
│   ├── lib/pdf/plane-pdf-exporter.tsx               (existing; render template header/footer/cover)
│   ├── lib/pdf/template.ts                          (new: declarative template schema and renderer input)
│   └── controllers/pdf-export.controller.ts         (existing; add job status and progress)
└── tests/                                           (new vitest files next to each new module)

packages/editor/src/
├── hooks/use-yjs-setup.ts                           (existing; add per-change status and reject handling)
├── hooks/offline-change-set.ts                      (new: change status store over y-indexeddb)
├── extensions/page-embed/                           (new: TipTap node, mirrors work-item-embed)
├── extensions/work-item-embed/                      (existing: reference implementation)
└── types/embed.ts                                   (existing; add page-embed types)

apps/web/
├── components/pages/                                 (existing page UI; add presence bar, offline badge, versions panel)
├── components/pages/versions/                        (new: list + restore UI; hidden for non-editors)
├── components/pages/export/                          (new: progress and error UI)
└── store/pages/                                      (existing MobX page stores; add live and offline status)

apps/space/                                          (read-only published pages: presence and live view only; no editing, FR-009, FR-013)

packages/i18n/src/locales/<lang>/pages.json          (new keys; sync with `pnpm --filter=@plane/i18n sync:check`)
```

**Structure Decision**: Keep the existing three-service split. The API is the authority for access, versions and templates. `apps/live` owns the in-memory document, presence and export. Clients render. Persistent state for new features lives in the API's database (`PageUpdateLog`, `ExportTemplate`). Live-only state (presence, rate limits, recheck timers) stays in `apps/live` and Redis, so it can be lost on restart without data loss. This matches the existing layout and avoids a fourth service.

## Phasing

| Phase | Stories | Delivered by | Gate to next phase |
|---|---|---|---|
| 0 | Research | `research.md` | Decisions recorded, no open questions |
| 1 | Design | `data-model.md`, `contracts/`, `quickstart.md` | Contracts reviewed against FR list |
| 2 (tasks) | US1 live co-editing + presence | `apps/live`, `packages/editor`, `apps/web` | SC-001, SC-004, SC-005, SC-010 pass |
| 3 | US2 offline sync | `use-yjs-setup.ts`, `update-log` | SC-003 measured in tests |
| 4 | US3 embeds | `page-embed`, `embed.py`, `resolve.service.ts` | SC-009 pass |
| 5 | US4 versions and restore | `version.py`, `page_version_task.py` | SC-007 pass |
| 6 | US5 export | `pdf-export`, `image-loader.ts`, template API | SC-008 pass |
| 7 | Mobile catch-up | `updates.py` | FR-020 contract test |

Phases are for `/speckit-tasks` to turn into tasks. This plan does not create `tasks.md`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The constitution is unfilled, so there is nothing to violate. The plan adds two Django models and one feature flag. It does not add a service, a new framework, or a second realtime protocol.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| (none) | | |
