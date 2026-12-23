# Implementation Plan: Live Co-edit

**Branch**: `001-live-coedit` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-live-coedit/spec.md`

## Summary

Extend Plane's existing page collaboration stack to support reliable concurrent editing and presence, durable offline sync and catch-up, permission-aware page and issue embeds, version restore, and complete PDF/download rendering. Reuse the existing Hocuspocus/Yjs service, Tiptap editor, IndexedDB persistence, Django page permissions and version records, and React PDF renderer. Add server-side authorization on every sync, embed, restore, and export path; preserve local updates when a user loses write access; retain versions for 90 days; and deliver the work in the rollout order in the specification.

## Technical Context

**Language/Version**: TypeScript/Node.js (Node >=22.22.0) for `apps/live`, web and editor; Python 3.12 for `apps/api`.

**Primary Dependencies**: Hocuspocus, Yjs, `y-indexeddb`, Tiptap/ProseMirror, Express, Redis, Django REST Framework, PostgreSQL, React PDF (`@react-pdf/renderer`), Vitest, and the repository's Django/pytest suite.

**Storage**: PostgreSQL page content and `PageVersion` records; Redis for live-service distribution and ephemeral collaboration coordination; browser IndexedDB for offline Yjs documents and pending local edits. Presence remains ephemeral and is not added to durable page data.

**Testing**: Vitest in `apps/live` and `packages/editor`; Django/pytest in `apps/api`; focused WebSocket/API and rendered PDF integration coverage following existing package conventions.

**Target Platform**: Plane web application, its responsive page editor, Django API, and Node live service. There is no native mobile app in this repository; mobile catch-up is implemented as an authenticated API capability and responsive web-client flow.

**Project Type**: Existing monorepo web application with Django API and separate TypeScript realtime/PDF service.

**Performance Goals**: At least 95% of collaborators receive edits within one second on stable connections; the live server must recheck active authorization often enough to stop page delivery and accepted writes within five minutes. PDF and sync outcomes follow the measurable targets in `spec.md`.

**Constraints**: Preserve CRDT updates across simultaneous/offline editing; deny reads before document synchronization; do not publish queued edits after edit access is revoked; enforce source-page/issue access independently when rendering embeds; cap embed traversal at five levels; limit export templates to allow-listed declarative fields; preserve existing API and editor formats where possible.

**Scale/Scope**: Page documents only in the first release. Structured issue-field co-edit and public portal co-edit remain out of scope. No new numeric concurrency or throughput target is given in the PRD; keep the existing horizontally distributed Hocuspocus/Redis architecture and establish capacity figures during implementation sizing.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the untouched template placeholders and has no ratified principles or gates. No constitution-specific violations can be assessed. The plan follows the repository's `AGENTS.md` requirements: use existing packages and conventions, keep Python dependencies under `uv`, add focused tests for behavior changes, and use current component/service/model boundaries.

**Pre-Phase 0 gate**: PASS against the available project guidance. Authorization, content privacy, and CRDT-preservation requirements are carried as design constraints below.

**Post-Phase 1 gate**: PASS. The design extends existing services and models, defines permission-checked interfaces, and avoids a parallel editor, renderer, or synchronization store. No constitution text exists that would require a justified exception.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── page-collaboration.md
└── tasks.md              # Phase 2 output; not created by this command
```

### Source Code (repository root)

```text
apps/api/
├── plane/db/models/page.py                   # PageVersion retention/layout data as needed
├── plane/app/views/page/                     # access, version restore, embed and catch-up endpoints
├── plane/app/urls/page.py                    # page endpoint routes
├── plane/serializers/page.py                 # page/version/embed response shapes
├── plane/bgtasks/page_version_task.py        # snapshot policy and retention
└── plane/tests/{unit,contract}/app/          # permission, version, sync and embed coverage

apps/live/src/
├── lib/auth.ts                               # per-connection and active-access rechecks
├── extensions/database.ts                    # Yjs document persistence/conversion
├── extensions/                               # awareness/presence and revocation coordination
├── services/page/                             # permission-scoped page operations
├── services/pdf-export/                       # accessible embed resolution and layout application
├── lib/pdf/                                   # page renderers and template styling
└── controllers/                               # collaboration and PDF HTTP/WebSocket entry points

apps/live/tests/                               # Vitest service, protocol and PDF integration coverage
apps/web/
├── services/page/                             # version, restore, embed and catch-up clients
├── components/pages/editor/                   # collaborative editor and sync/presence UI
├── components/pages/version/                  # review and restore flow
└── components/pages/modals/                   # page export flow

packages/editor/src/
├── hooks/use-yjs-setup.ts                     # IndexedDB durability and reconnect state
├── hooks/use-collaborative-editor.ts          # Yjs editor and awareness integration
└── extensions/                               # page embed node/view

packages/types/                                # shared page, presence, sync and export types
```

**Structure Decision**: Keep feature ownership in existing app boundaries. Django owns page authorization, durable snapshots, restore and permission-checked embed/catch-up APIs. `apps/live` owns Hocuspocus connections, ephemeral presence, Yjs persistence and PDF generation. `packages/editor` owns reusable editor behaviors and page embed nodes. `apps/web` wires page-specific UI and services; published-page download/render integration belongs in the existing page surface that serves that audience.

## Complexity Tracking

No constitution violations or new standalone projects are proposed.
