# Implementation Plan: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Branch**: `001-live-coedit-offline` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-coedit-offline/spec.md`

**Note**: This plan was produced by the `/speckit-plan` workflow. Phase 0 output: [research.md](./research.md). Phase 1 output: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Summary

Plane already runs a real-time collaborative page editor: a Hocuspocus server in `apps/live` stores Yjs documents, the browser editor in `packages/editor` syncs them over `@hocuspocus/provider`, IndexedDB caches them offline, `PageVersion` records history, and `apps/live` already exports PDFs. Live Co-edit extends these pieces instead of replacing them:

- **Multi-writer editing and access (US1)**: Yjs already converges concurrent edits (FR-006). The work is to enforce per-change access (FR-003/FR-004: re-check every 30 s, so a revoked edit stops within 60 s), refuse edits from read-only sessions (FR-002), and add a durable, attributed, ordered change log (FR-007, FR-047).
- **Presence (US2)**: Use the Yjs awareness channel, restricted to an allow-list of fields with no contact details. Guests get only a viewer count. Recent activity lives in Redis (30 min, 200 entries).
- **Offline resync (US3)**: Keep the existing IndexedDB cache as the pending-change store. Reconnect uses Yjs state-vector sync. The server re-checks edit access before accepting any update. Duplicate re-sends are idempotent by update hash.
- **Versions and restore (US4)**: Extend `PageVersion` and `track_page_version` to the 30 s idle / 5 min cadence, 365-day retention, and restore-as-new-version. A restore is applied as one Yjs transaction inside the live server, so it merges with concurrent typing and is all-or-nothing.
- **Embeds (US5)**: New embed node in `packages/editor`, resolved server-side by one Django endpoint that applies the viewer's own read access. Page embeds update through a read-only live connection; issue embeds poll.
- **PDF export (US6)**: Extend the existing `apps/live` PDF pipeline with a server-side SSRF-safe image fetcher, size and time limits, and a declarative export template stored in Django and validated at upload.
- **Catch-up (US7)**: A REST endpoint over the change log, returning ordered changes since version N, or full state when N is too old.

All behavior is behind `FEATURE_COEDIT` (off by default), so existing editing is unchanged when the flag is off.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, Django 5.2, DRF 3.18); TypeScript 5 strict (`apps/live`, `packages/editor`, `apps/web`, `apps/space`, React)

**Primary Dependencies**: Backend: Django, Django REST Framework, Celery (`plane/bgtasks`). Live: `@hocuspocus/server` / `@hocuspocus/provider` / `@hocuspocus/extension-redis` 3.4.4, `yjs` ^13.6, `y-protocols`, `y-indexeddb`, `@tiptap/*`, `@react-pdf/renderer`, `effect`, `ioredis`, `zod`. Frontend: `packages/editor` (Tiptap). No new third-party dependencies are planned; any addition must go through `uv add` or the pnpm catalog as AGENTS.md requires.

**Storage**: PostgreSQL (Django models: new `PageChange`, new `ExportTemplate`, extended `Page` and `PageVersion`). Redis (ephemeral presence, recent activity, per-page locks and snapshot scheduling). Client IndexedDB (offline Yjs updates and pending-change markers).

**Testing**: Live: `vitest` (`apps/live/tests/**`, including `tests/integration/hocuspocus-v3.test.ts`). API: `pytest` with markers `unit` / `contract` / `smoke` (`apps/api/plane/tests/`, run via `docker-compose-test.yml`). Editor and web: `vitest` in `packages/editor` (`src/hooks/__tests__/`). AGENTS.md requires unit tests for every feature.

**Target Platform**: Linux containers (Docker Compose: api, live, web, admin, space, Redis, Postgres). Browsers (web app, space app). The native mobile client is not in this repository (see research.md, R-011).

**Project Type**: Web application (Django API + Node real-time server + React frontends in a pnpm/turbo monorepo).

**Performance Goals**: 95% of changes visible to other editors in ≤1 s, 99% in ≤3 s (SC-001). Access checks ≤10 ms server time at session open (SC-008). Presence visible ≤2 s after joining (SC-008). Embed updates ≤5 s (FR-025). Restore applied to all sessions ≤2 s (FR-034). PDF export ≤60 s, ≤200 pages (FR-041).

**Constraints**: FR-003/FR-004: revoked edit access stops edits within 60 s. FR-012: no email or contact fields in presence. FR-040/FR-041: no requests to private, loopback, link-local, or metadata addresses, including through redirects; 20 MB and 10 s per image. FR-043: declarative templates only. FEATURE_COEDIT off means no change to existing editing. Concurrency: 25 editors per page (spec Assumptions). Offline retention: at least 7 days, no age limit (FR-019, FR-023).

**Scale/Scope**: Pages only, no end-to-end encryption, 25 concurrent editors per page, 365-day version retention, 30-day change-log retention (decision R-006).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it has no ratified principles, sections, or version. No gates can be evaluated against it, so no gate result is claimed. In its place the plan applies the repository rules from `AGENTS.md`, which are binding:

- Use the existing stack and structure, with `workspace:*` and `catalog:` dependency references.
- Backend changes go through migrations, with `makemigrations` regenerating `apps/api/migrations_lockfile.txt`. No hand-edited lockfile.
- Backend dependencies are managed with uv (no new Python packages are planned).
- Every new `.py`, `.ts`, and `.tsx` file gets the `COPYRIGHT.txt` header.
- Every feature has unit tests in the package's existing framework.
- Locale strings (new placeholder and error messages) go to `packages/i18n` with `en` as the source of truth.
- Stores shared across apps go in `packages/shared-state`. App-local MobX stores stay in each app's `store/` folder.

**Result**: No violations identified. Complexity Tracking stays empty.

**Post-design re-check**: Repeated after Phase 1 with the same result. The new services (`PageChange`, `ExportTemplate`, live revocation re-check, embed resolver) each extend an existing module, and none adds a new deployable.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit-offline/
├── spec.md                 # Feature specification (input)
├── plan.md                 # This file (/speckit-plan output)
├── research.md             # Phase 0 output
├── data-model.md           # Phase 1 output
├── quickstart.md           # Phase 1 output
├── contracts/              # Phase 1 output
│   ├── live-collaboration.md
│   ├── page-versions.md
│   ├── page-changes.md
│   ├── embeds.md
│   └── pdf-export-templates.md
├── checklists/
│   └── requirements.md
└── tasks.md                # Phase 2 output (/speckit-tasks, NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing structure reused, with the feature's touch points listed. No new top-level app or package is created.

```text
apps/api/                                  # Django API (Python 3.12)
├── plane/db/models/page.py                # MODIFY: PageVersion (trigger, change_seq); Page (change_seq)
│                                          # NEW model PageChange; NEW model ExportTemplate (see data-model.md)
├── plane/db/migrations/                   # NEW migration(s) for the above; regenerate migrations_lockfile.txt
├── plane/app/urls/page.py                 # ADD routes under workspaces/<slug>/projects/<project_id>/pages/<page_id>/
│                                          #   versions/ (restore), changes/ (catch-up), embeds/resolve/,
│                                          #   and workspace export-templates/ (admin upload)
├── plane/app/views/page/version.py        # MODIFY: add restore action (new version, trigger=restore)
├── plane/app/views/page/live.py           # MODIFY: keep view/edit answers; add a revalidation path for live sessions
├── plane/app/views/page/changes.py        # NEW: catch-up endpoint (FR-047..049)
├── plane/app/views/page/embeds.py         # NEW: embed resolver with depth and cycle limits (FR-024..030)
├── plane/app/views/page/export_template.py# NEW: upload/validate templates (FR-042..044)
├── plane/app/serializers/page.py          # ADD serializers for the new endpoints
├── plane/bgtasks/page_version_task.py     # MODIFY: idle/5-min cadence; restore and forced pre-restore snapshot
├── plane/bgtasks/cleanup_task.py          # MODIFY: replace the 20-version cap with 365-day retention, keep latest
├── plane/bgtasks/page_change_task.py      # NEW: persist ordered change records from the live server
├── plane/settings/common.py               # ADD FEATURE_COEDIT (env, default "0"), pattern as ENABLE_READ_REPLICA
└── plane/tests/unit|contract/...          # NEW tests per endpoint and task

apps/live/                                 # Hocuspocus real-time server (Node, TypeScript)
├── src/env.ts                             # ADD FEATURE_COEDIT (optional, default off)
├── src/hocuspocus.ts                      # MODIFY: awareness allow-list, guest suppression, revalidation timer
├── src/extensions/database.ts             # MODIFY: write ordered change records; idempotency by update hash
├── src/lib/auth.ts                        # MODIFY: per-connection access tracking for revalidation (FR-003/004)
├── src/lib/coedit/                        # NEW: revalidation scheduler, presence allow-list, activity store (Redis)
├── src/lib/restore.ts                     # NEW: apply a version as one Y.Doc transaction (FR-033..037)
├── src/services/page/                     # MODIFY: call the new API endpoints (changes, versions, restore)
├── src/services/pdf-export/               # MODIFY: SSRF-safe image fetcher, 10 s / 20 MB / 60 s / 200 page limits
├── src/lib/pdf/                           # MODIFY: template renderer (declarative fields only), placeholders
├── src/controllers/                       # ADD internal restore/activity routes, if needed (see contracts)
└── tests/                                 # NEW vitest tests per module (lib/coedit, lib/restore, pdf)

packages/editor/                           # Shared editor (Tiptap, Yjs)
├── src/extensions/page-embed/             # NEW: embed node (mirrors extensions/work-item-embed/)
├── src/extensions/index.ts                # REGISTER page-embed; constants/extension.ts add TExtensions entry
├── src/hooks/use-yjs-setup.ts             # MODIFY: pending markers, reconnect status, storage-full warning
├── src/hooks/                             # NEW: use-presence, use-embed-resolution
└── src/hooks/__tests__/                   # NEW tests next to the hooks

packages/services/src/                     # Client API wrappers (indexedDB.service.ts exists)
├── pages/ (or existing page service)      # ADD: versions, restore, changes, embeds, export-templates clients
└── indexedDB.service.ts                   # EXTEND: pending-change store and quota handling

packages/shared-state/src/store/           # Shared MobX stores (presence, pending-change status) if used by >1 app
packages/i18n/src/locales/<lang>/          # NEW strings (en first; other locales via the translate skill)

apps/web/                                  # Page editor UI (presence, version history, restore, offline banner, export)
apps/space/                                # Published-page read-only view (guest viewer count, embeds of published items)
apps/admin/                                # Export template upload screen (workspace admin)
```

**Structure Decision**: Extend the existing modules. Real-time work stays in `apps/live`, which already owns Hocuspocus, the page-access checks, and PDF export. Access decisions and persisted state stay in `apps/api`, which owns the Django permission model (`ProjectPagePermission`, `PageLiveAccessEndpoint`). The browser editor stays in `packages/editor`. Presence and recent activity are ephemeral and use Redis, so they need no migration. The one new service boundary is the live server calling the API (already the pattern used by `services/page/project-page.service.ts`).

## Phase 0: Research

See [research.md](./research.md). It resolves the open questions in Technical Context (none were marked NEEDS CLARIFICATION). It also records the decisions the spec left to planning, and what the existing code gets wrong: no SSRF guard on PDF image fetches, a 20-version cap that conflicts with FR-036, and access that is only checked on connect.

## Phase 1: Design & Contracts

- **Data model**: [data-model.md](./data-model.md). Covers `PageChange` (ordered, attributed change log), `ExportTemplate`, and changes to `Page` and `PageVersion`. Presence, activity, and pending changes are not persisted in Postgres.
- **Contracts**: [contracts/](./contracts/). Five documents cover the live socket protocol, the page-version REST API, the catch-up API, the embed resolver, and PDF export templates.
- **Quickstart**: [quickstart.md](./quickstart.md). Runnable validation scenarios for each user story, using the dev stack.

## Post-Design Constitution Check

No new violations after the design. See the Constitution Check section above.

## Complexity Tracking

No constitution violations to justify. Items the plan adds beyond the minimum, and why each is needed:

| Item | Why needed | Simpler alternative rejected because |
|------|------------|--------------------------------------|
| `PageChange` table | FR-007 attribution, FR-047 ordered catch-up, and FR-048 "too old" detection all need an ordered, attributed record. Yjs updates carry no author. | Storing only snapshots cannot give per-change authorship or replay. |
| Live access revalidation timer | FR-003/FR-004 need a 60 s bound on access staleness. Connect-time checks alone cannot provide it. | Disconnect-on-every-change would make the 25-editor target unusable. |
| Server-side restore as a Yjs transaction | FR-034 and FR-037 require atomic, merged restores. The live server holds the authoritative doc. | Writing the binary directly to Postgres is overwritten by the next Hocuspocus store, and it breaks the merge rule. |
