# Implementation Plan: Live Co-edit

**Branch** `001-live-coedit` (Spec Kit identifier, checkout detached) | **Date** 2026-12-25 | **Spec** [Live Co-edit](spec.md)

**Input** EDIT-1890 revision 8 as captured in specs/001-live-coedit/spec.md

## Summary

Keep one Yjs history per page. Live validates changes and renders recipient-specific views. Django commits edits and canonical page projections together before Live confirms delivery. Clients keep unconfirmed edits through restarts. Reuse the same access checks for history, references, downloads and mobile reads.

## Technical Context

- **Language/Version** Strict TypeScript 5.8.3 on Node ≥22.22, Python 3.12
- **Primary dependencies** React, MobX, Tiptap 3.31.3, Yjs 13, Express/ws, Hocuspocus, Django 5.2.17, DRF, Celery, React PDF, Sharp
- **Storage** PostgreSQL, Redis, IndexedDB, private object storage
- **Testing** Vitest, Docker pytest, multi-browser and multi-Live integration runs
- **Target platform** Linux services, desktop and mobile browsers, external mobile API consumers
- **Project type** pnpm monorepo with Django API and Live service
- **Performance goals** Access p99 below 10 ms, ten-person remote edit and cursor p95 within one second. Track beta reliability per [validation guide](quickstart.md).
- **Constraints** No offline age limit. Deny unknown rights. Five reference hops. Bound layout and media per [contracts](contracts/delivery.md).
- **Scale/scope** Multiple Live replicas per workspace, page-level serialization. Exclude structured issue editing, guest writes and end-to-end encryption.

## Constitution Check

Before research, pass. The constitution is an unratified template with no enforceable articles. Apply AGENTS.md and the feature acceptance criteria. After design, pass. Existing services own all changes, tests cover each boundary and no exceptions are required. Production activation depends on verified authority integrations and measured acceptance results.

Use catalog and workspace dependency references, copyright headers, typed errors and redacted logs. Generate Django migrations and lockfile together via the pinned uv toolchain. Use Propel and Blocks, MobX stores and synchronized translations per AGENTS.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/sync.md
  contracts/delivery.md
  quickstart.md
```

### Source Code (repository root)

```text
apps/api/plane/
  db/models/page.py                 durable changes and versions
  app/views/page/{live,version}.py  decisions, commits and history
  bgtasks/page_version_task.py      snapshot scheduling
  tests/                            transaction and policy tests
apps/live/src/
  controllers/                      socket and PDF entry points
  lib/                              authentication, validation and PDF
  extensions/                       gate legacy database and title sync
  services/                         API, replay, references and export
packages/editor/src/{hooks,extensions}/  provider, recovery and mirror nodes
packages/{types,services}/           shared DTOs and HTTP clients
apps/web/                            editor, history, offline shell and export UI
apps/space/                          published viewer and downloads
packages/i18n/src/locales/           status and recovery messages
```

**Structure decision** Keep authorization and transactions in Django. Keep binary interpretation and rendering in Live. Share browser behavior through the editor package. See [research](research.md) and [state invariants](data-model.md).

## Delivery sequence

Use server-owned workspace FEATURE_COEDIT with a cumulative stage. Negotiate capability before opening a provider. Deploy additive nullable schema first. Enforce stage checks on all entry points.

1. **Shared editing (FR-001–005)** Drain legacy rooms and fence in-flight stores by generation. Initialize from Page binary or convert JSON/HTML once under compare-and-set. Reject legacy writes to enabled documents including title and REST paths. Implement [sync](contracts/sync.md) across replicas. Test simultaneous first opens and crash boundaries.
2. **Presence (FR-006)** Add ephemeral activity and per-recipient projection. Verify disconnect and publication changes across replicas.
3. **Offline (FR-007–008)** Add scoped persistence, cached shell and retry UI. Exercise real browser restarts, quota and blocked recovery.
4. **Mirrors (FR-009–010)** Add atomic read-only nodes and dependency subscriptions per [delivery](contracts/delivery.md). Test mixed audiences and repeated paths.
5. **History (FR-011)** Route timers and restore through the same locked version writer. Test races with other writers and retention.
6. **PDF (FR-012–014)** Integrate audience adapters, limited layout evaluation and media processing. Gate on visual comparisons and isolation tests.
7. **Catch-up (FR-015)** Expose contiguous journal pages. Test pagination under writes, invalid positions and mobile interruption.

On rollback stop admissions, drain commits, bump generation and close sockets. Resume existing behavior from the committed Page projections. Keep outboxes and journal. For previously enabled pages capture subsequent legacy saves as Yjs deltas against the retained head before reactivation, reconciling legacy projections through the editor schema if binary lineage changed. Preserve opaque nodes as inert placeholders. Verify rollback and re-enable with an old pending draft. Untouched disabled workspaces require no conversion.
