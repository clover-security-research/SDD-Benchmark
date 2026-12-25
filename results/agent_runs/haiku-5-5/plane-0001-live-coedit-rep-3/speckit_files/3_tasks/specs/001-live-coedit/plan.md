# Implementation Plan: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Branch**: `001-live-coedit` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

**Research**: [research.md](./research.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/) | **Quickstart**: [quickstart.md](./quickstart.md)

## Summary

Live Co-edit turns the existing editor into a multi-writer collaborative editor with presence, offline sync, version restore, embeds, PDF export with templates, and a catch-up API. The repository already runs the realtime core this needs: Hocuspocus 3.4.4 over Yjs in `apps/live`, Redis fan-out, a per-connection page access check (`PageLiveAccessEndpoint`), IndexedDB persistence in the editor, page versions, and a react-pdf exporter. The plan builds on these rather than replacing them. The work is: a 5-minute access re-check, server-controlled presence and a 30-minute activity history, offline "waiting to sync" state, a page embed node with a server-side resolver that decides access per viewer, version retention and restore changes, a catch-up update log, and export templates with embed resolution. All delivery is gated by an environment flag and a per-workspace flag so the existing single-writer editor keeps working unchanged when off.

## Technical Context

**Language/Version**: TypeScript 5.x on Node `>=22.22.0` (`apps/live`, `packages/editor`, `apps/web`); Python 3.12 on Django 5.2.17 (`apps/api`)

**Primary Dependencies**: `@hocuspocus/server` / `@hocuspocus/provider` 3.4.4, `yjs`, `y-indexeddb`, `@tiptap/core` 3.31.3 and `@tiptap/y-tiptap`, `ioredis`, `@react-pdf/renderer` ^4.8.1, `sharp`, `effect`, Express, Django REST Framework, Celery

**Storage**: PostgreSQL via Django models (`pages`, `page_versions`, plus new `page_update_logs`, `export_templates`, `export_jobs`, `workspace_feature_flags`); Redis for the activity history (30 min, 200 entries) and Hocuspocus fan-out; browser IndexedDB for offline edits

**Testing**: vitest in `apps/live` (`apps/live/tests/`) and `packages/editor`; pytest in the Docker test stack for `apps/api` (`docker-compose-test.yml`, `apps/api/plane/tests/`)

**Target Platform**: Linux containers (Docker images for `apps/api`, `apps/live`, `apps/web`); modern browsers for the editor

**Project Type**: Web application (Django API, Express/Hocuspocus realtime service, React web client, shared TypeScript packages)

**Performance Goals**: Changes visible to other sessions within 1 second for 95% of changes at 2 to 5 editors (SC-001); presence visible within 2 seconds (SC-008); restore visible within 5 seconds (SC-009); 20-page export under 30 seconds in 95% of cases, hard limit 60 seconds (SC-011, FR-031)

**Constraints**: Access re-checked at least every 5 minutes (FR-010); up to 50 editors per page (FR-011); no end-to-end encryption, the service must read content (FR-038); activity history at most 30 minutes and 200 entries (FR-016); version retention at least 1 year (FR-026); templates are declarative with no code execution and no network access (FR-031); feature flag off must leave single-writer editing unchanged (FR-039)

**Scale/Scope**: Per page up to 50 concurrent editors; per workspace one export template; seven user stories and 39 functional requirements. Sizing of concurrent pages and storage per workspace is not in the spec and is measured during rollout (see Risks)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (its principles are placeholders such as `[PRINCIPLE_1_NAME]`). There are no ratified principles to check against, so no gates are evaluated and none fail. The plan still follows the repository's own rules in `AGENTS.md`: TypeScript strict mode, existing test frameworks per package, uv for Python dependencies with a committed lockfile, `makemigrations` with `migrations_lockfile.txt` for schema changes, COPYRIGHT headers on new `.py`, `.ts`, and `.tsx` files, translations in `packages/i18n` for any new UI strings, and PRs against `preview`.

**Re-check after Phase 1 design**: no change. The design adds no new service and no new external dependency. Two new Python-side tables and one editor node are the only additions in shared code. Recorded for the constitution owner: the constitution should be ratified with `/speckit-constitution` before the next feature so future plans can be gated.

**Result**: PASS (no gates defined).

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R1-R11 and open verification items
├── data-model.md            # Phase 1 output: entities, fields, rules, state transitions
├── quickstart.md            # Phase 1 output: runnable validation guide per user story
├── contracts/
│   ├── realtime.md          # Hocuspocus socket: access re-check, presence, offline, close codes
│   └── http-api.md          # Django endpoints: embeds resolve, versions restore, catch-up, export, template, flag
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Phase 2 output (/speckit-tasks), not created by /speckit-plan
```

### Source Code (repository root)

The feature extends existing packages. Paths below are the ones that change or are added.

```text
apps/api/                                   # Django API (Python 3.12, Django 5.2)
├── plane/db/models/
│   ├── page.py                             # PageVersion: retention, recording fields; new PageUpdateLog
│   ├── export.py                           # NEW: ExportTemplate, ExportJob
│   ├── workspace.py                        # or NEW feature-flag module: WorkspaceFeatureFlag
│   └── __init__.py                         # export the new models
├── plane/bgtasks/
│   ├── page_version_task.py                # per-page throttling, 5-min / 60-s idle recording
│   └── cleanup_task.py                     # remove the 20-version cap for live-coedit pages
├── plane/app/views/page/
│   ├── version.py                          # restore endpoint
│   ├── live.py                             # unchanged access rules (reused)
│   ├── updates.py                          # NEW: catch-up GET and POST
│   └── embed.py                            # NEW: embeds resolve (or plane/app/views/embed/)
├── plane/app/views/export/                 # NEW: export template GET and PUT
├── plane/app/views/feature.py              # NEW: feature flag read
├── plane/app/urls/page.py                  # new routes
├── plane/app/urls/workspace.py             # embeds/resolve, export-template, features
├── plane/utils/export_template.py          # NEW: template allowlist and validator
├── plane/migrations/                       # new migrations; migrations_lockfile.txt updated by makemigrations
└── plane/tests/
    ├── unit/                               # validator, retention, embed decision logic
    └── contract/                           # access and restore authorization, catch-up 410, resolve rules

apps/live/                                  # Hocuspocus realtime service (Node, Express)
├── src/lib/auth.ts                         # keep connect-time check; set context for re-check
├── src/lib/access-recheck.ts               # NEW: 4-minute re-check timer per connection
├── src/extensions/database.ts              # keep Yjs persistence; append to page_update_logs via API; checkpoint for versions
├── src/extensions/presence.ts              # NEW: server-set awareness identity, activity history in Redis
├── src/lib/restore.ts                      # NEW: apply a restored version as a CRDT change
├── src/controllers/collaboration.controller.ts  # existing; restore and activity routes if needed
├── src/services/pdf-export/                # extend: embed resolution, image resize via sharp, template, deadline
├── src/lib/pdf/                            # extend: template renderer, placeholders, missing-image report
└── tests/
    ├── lib/access-recheck.test.ts          # NEW
    ├── extensions/presence.test.ts         # NEW
    ├── integration/coedit-convergence.test.ts  # NEW: two providers converge (SC-001, SC-002)
    └── services/pdf-export/                # extend

packages/editor/                            # shared TipTap editor
├── src/extensions/page-embed/              # NEW: page embed node (reference only)
├── src/extensions/index.ts                 # register page-embed
├── src/constants/extension.ts              # add PAGE_EMBED name
├── src/hooks/use-yjs-setup.ts              # offline "waiting" state and blocked_by_access status
├── src/hooks/__tests__/                    # tests for the new state
└── src/extensions/work-item-embed/         # existing; resolver output rendered here

apps/web/                                   # web client
├── core/...                                # editor header: waiting-to-sync, presence list, version history UI, restore button, embed placeholders
└── store/                                  # MobX store for feature flag and presence (per AGENTS.md)

packages/i18n/src/locales/<lang>/           # new UI strings (en first; sync:check must pass)
```

**Structure Decision**: Extend the existing structure. The realtime core, the page access endpoint, the PDF exporter, and the version model stay where they are. The API owns authorization decisions (embeds, restore, catch-up, template validation) because the access rules are already there, and the live server calls the API rather than re-implementing them. New Python modules follow the existing `plane/app/views/page/` layout. Paths marked NEW are targets for `/speckit-tasks`; exact file names are confirmed in tasks.

## Phases

### Phase A: Foundation and gates (P1 prerequisites)

- Feature flags: environment flag `LIVE_COEDIT_ENABLED` and workspace row `live_coedit` (research R2). Both read by the live server and the API.
- Access re-check: 4-minute timer per connection, closing or downgrading on denial (R3, FR-010).
- Presence: server-controlled awareness identity, no email, guest rules (R5, FR-015, FR-009).

Delivers User Story 1 and User Story 2 behind the flag.

### Phase B: Offline sync (P2)

- Acknowledged-state-vector tracking, "waiting to sync" state, and `blocked_by_access` handling in `packages/editor` (R4, FR-012–FR-014).
- Activity history in Redis with 30-minute expiry and 200-entry cap (R5, FR-016).

Delivers User Story 3 and the late-joiner part of User Story 2.

### Phase C: Version history and restore (P2)

- Recording throttle per page: 5 minutes of active editing and a 60-second idle snapshot (R7, FR-022).
- Retention: remove the 20-version cap for these pages; keep at least 1 year (FR-026).
- Restore endpoint and CRDT application, with the replaced version kept (R7, FR-024, FR-025).

Delivers User Story 4.

### Phase D: Embeds (P3)

- `page-embed` node and the resolver endpoint with per-viewer access, depth 3, cycle detection, unavailable states (R6, FR-008, FR-017–FR-021).
- Client refresh every 5 seconds while the page is visible.

Delivers User Story 5.

### Phase E: Export (P3)

- Embed resolution in export, image resize with `sharp`, missing-image report (R9, FR-027, FR-028).
- Export template model, validator, and application with version pinning (FR-029–FR-032).
- 60-second deadline (FR-031).

Delivers User Story 6.

### Phase F: Catch-up (P3, last)

- `page_update_logs` table written from the live server, `since_seq` read API with 410 for out-of-retention requests, and a write path with the same rules as offline sync (R8, FR-033–FR-035).

Delivers User Story 7. Ships last and can be deferred without blocking Phases A–E.

Phases are suggestions for task ordering. `/speckit-tasks` turns them into dependency-ordered work.

## Complexity Tracking

> No constitution gates exist to violate. The entries below record the decisions that add the most moving parts, so reviewers can challenge them.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New `page_update_logs` table and write path from the live server (R8) | Catch-up needs "every change after N, in order", which snapshots cannot give | Diffing 5-minute snapshots loses order and authorship |
| Server-side embed resolver in the API with per-viewer decisions (R6) | Access must be decided per viewer and per source (FR-008), and redacted content must never reach the client | Resolving in the live server would duplicate access rules; one shared Y document cannot carry per-viewer redaction |
| Two gates for rollout (environment and workspace flag) (R2) | FR-039 asks for per-environment and per-workspace control | Environment only fails the per-workspace requirement |
| Polling for embed refresh every 5 seconds (R6) | Meets "within a few seconds" without a new push channel | A push channel per source adds a new cross-service contract; recommended as a later step |

## Assumptions and risks

- **Grants model**: the spec assumes an existing Grants model. In this repository, access is `ProjectPage` links, project membership roles, and the page's owner and access fields, checked by `ProjectPagePermission` and `PageLiveAccessEndpoint`. The plan uses these rules. Platform (authz) reviewers named in the spec must confirm the mapping before Phase A ships.
- **Version retention conflict**: `apps/api/plane/bgtasks/cleanup_task.py` deletes page versions beyond 20 per page today. This must change for FR-026. Risk: storage growth at 1-year retention with 5-minute snapshots. Mitigation: record only when content changed, measure `description_binary` sizes during rollout, then tune.
- **Hocuspocus API details**: whether a per-connection `readOnly` can be changed and a single connection closed on an open session (R3a), and whether awareness states can be rewritten server-side (R5a), must be confirmed from the installed package. `node_modules` is not present in this checkout. Risk: if awareness cannot be rewritten, the server must drop mismatched updates instead.
- **Existing single-writer claim**: the spec describes editing as single-writer with coarse locking. The repo already has Yjs-based merging. Phase A must confirm what the web client currently does before tasks are cut, so that the flag-off path is the existing behaviour.
- **Schedule**: the spec defers dates to planning. The PRD's beta date (2026-07-14) is before today's date (2026-12-24), so the schedule must be confirmed with the PRD owner. This plan does not set dates.
- **Work-item embeds**: the existing `work-item-embed` node holds a reference and the resolver must cover it. Its current content source is not verified; confirm in Phase D.
- **Mobile client**: out of scope. The spec states that the mobile offline client is a separate workstream; this plan covers only the behaviour the server must provide (catch-up API, sync rules).
