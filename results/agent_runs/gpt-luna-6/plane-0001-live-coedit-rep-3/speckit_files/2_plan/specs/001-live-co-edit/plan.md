# Implementation Plan: Live Collaborative Editing and Offline Sync

**Branch**: `001-live-co-edit` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-live-co-edit/spec.md`

## Summary

Extend Plane's existing Yjs and Hocuspocus page editor with collaborator awareness, periodic access revalidation, durable offline sync feedback, permission-aware page and issue embeds, safer version capture and restore, a permission-checked PDF export pipeline with constrained templates, and state-vector catch-up for mobile. Keep Django's page and permission APIs authoritative, use the existing live service for collaborative documents and server PDF rendering, and use the existing page version model and editor persistence where they already fit. Details and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: TypeScript (strict mode, Node.js >=22.22.0) for live/editor/web/space/admin; Python >=3.12,<3.13 for Django API.

**Primary Dependencies**: Existing Hocuspocus 3.4.4, Yjs 13.6.x, `y-indexeddb` 9.x, Tiptap 3.31.x, React, Express, Django REST Framework, PostgreSQL, Redis, Celery, and `@react-pdf/renderer` 4.x. Reuse the versions in `pnpm-workspace.yaml` and `apps/api/pyproject.toml`; no new CRDT or PDF engine is planned.

**Storage**: PostgreSQL `Page`/`PageVersion` and page permission data; Redis for live collaboration coordination and five-minute awareness history; browser IndexedDB for offline Yjs documents; existing object storage for page media.

**Testing**: Vitest in `apps/live` and `packages/editor`; Django/pytest in `apps/api`. Add coverage at the existing API contract, live integration, and editor hook/extension test layers. The repository's Docker test stack is required for API integration scenarios.

**Target Platform**: Plane web and space applications in modern browsers, mobile browser clients, Node.js live service, and Django API containers.

**Project Type**: Existing multi-app web product with a Django API, TypeScript real-time service, shared editor package, and web/mobile-web clients.

**Performance Goals**: Preserve the spec's goals: at least 95% of connected changes visible within two seconds under normal conditions; recheck active authorization often enough to stop revoked sessions within 60 seconds; catch-up must return a bounded delta or an explicit full-refresh response. Instrument latency, sync outcomes, and merge/recovery rates.

**Constraints**: Permission checks must use the requester's current identity and primary-database page access; no hidden source content in inaccessible embeds or exports; read-only users must never write; offline data must survive reloads and access loss; embed recursion is capped at five; template fields are allowlisted data and cannot execute code; render failures must not discard surrounding page content.

**Scale/Scope**: Page documents only (issue structured fields excluded); all currently supported page content plus supported issue/page embed blocks; existing web, space, live, API and admin application surfaces. Portal guest and Vault/archive entry points must route through the same requester-scoped rendering and authorization rules.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and defines no ratified principles, constraints, or governance gates. There are therefore no constitution-specific gates to fail. The plan follows the repository guide: use existing packages and frameworks, strict TypeScript/Python conventions, existing tests and API patterns, and avoid unnecessary dependencies. The feature's security and performance requirements remain binding design constraints.

**Pre-research gate**: PASS — no applicable constitution rules are defined; technical unknowns are investigated in Phase 0.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-co-edit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── live-co-edit.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── app/views/page/                 # live access, version restore, catch-up authorization
├── app/serializers/page.py         # page/version/template request and response validation
├── app/urls/page.py                # page operation routes
├── db/models/page.py               # existing Page/PageVersion and export-template persistence
└── bgtasks/page_version_task.py    # periodic/inactivity snapshots and retention

apps/live/src/
├── lib/auth.ts                     # connection access and active revalidation
├── extensions/                     # awareness lifecycle, revocation, persistence integration
├── controllers/                    # catch-up and PDF export endpoints
├── services/page/                  # requester-scoped source reads and version operations
├── services/pdf-export/            # recursive embed and template resolution
└── lib/pdf/                        # supported embed/template rendering

packages/editor/src/
├── hooks/use-yjs-setup.ts          # offline IndexedDB lifecycle and sync outcomes
├── extensions/                     # page embed node and collaboration awareness UI
├── types/                          # shared presence, embed, and sync contracts
└── components/editors/document/    # editor and read-only rendering behavior

apps/web/                            # page editor, history/restore, export entry point
apps/space/                          # published/read-only page rendering and guest downloads
apps/admin/                          # authorized export-template settings
```

**Structure Decision**: Keep implementation inside the existing Django API, `apps/live`, shared `packages/editor`, and current client/admin applications. Do not add a standalone service or app. Exact endpoint and shared message shapes are specified in [contracts/live-co-edit.md](contracts/live-co-edit.md).

## Complexity Tracking

No constitution violations or additional projects are proposed. The main cross-package work is required because collaboration transport, canonical permissions, shared editor rendering, and export entry points already live in separate established layers.

## Phase 0: Research

Phase 0 findings and decisions are recorded in [research.md](research.md). The repository already provides Yjs collaboration, local persistence, page access checks, page-version storage, and a server-side PDF path; the design extends those rather than replacing them.

## Phase 1: Design and Contracts

- [Data model](data-model.md) maps feature entities to current Plane storage and defines the minimal new persisted and ephemeral state.
- [Contract](contracts/live-co-edit.md) defines Hocuspocus session semantics and the new/extended HTTP, awareness, restore, embed and export behavior.
- [Quickstart](quickstart.md) records runnable end-to-end validation scenarios for implementation and review.

**Post-design constitution gate**: PASS — the repository constitution is still an unfilled template; the design uses existing project boundaries and directly addresses the spec's authorization, privacy, merge safety, latency, and bounded rendering requirements.
