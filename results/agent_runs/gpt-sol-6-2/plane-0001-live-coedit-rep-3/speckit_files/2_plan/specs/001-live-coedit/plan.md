# Implementation Plan for Live Co-edit

**Feature identifier** — `001-live-coedit` · **Checkout** — detached HEAD at `18bdefae3` · **Date** — 2026-11-27 · **Spec** — [Live Co-edit](spec.md)

## Summary

Extend Plane’s existing collaborative page editor and Live service. Django owns page authorization, durable changes and history. Live serializes and broadcasts committed Yjs changes. Clients retain unconfirmed changes locally. A shared source resolver supplies authorized embed content to readers, historical previews and the existing server PDF renderer.

## Technical Context

| Area | Design |
| --- | --- |
| Language and runtime | Repository-pinned Node and TypeScript in Live and React clients, Python 3.12 in Django |
| Dependencies | Hocuspocus, Yjs, Tiptap, y-indexeddb, Express, Django REST Framework, Celery, Redis, React PDF, Zod |
| Storage | PostgreSQL for authoritative page state, update log and versions. Redis for fan-out and expiring awareness. IndexedDB on web and durable account-scoped storage on supported mobile clients |
| Testing | Vitest for editor and Live, Django pytest via the Docker test stack, browser and mobile protocol scenarios |
| Target and scope | Web, supported mobile clients, Linux services, published and archive rendering. One collaborative stream per workspace and page |
| Performance | Join authorization p99 below 10 ms excluding client transit. Fewer than 0.1% of overlapping sessions require manual recovery. Above 99.5% eligible offline resync success |
| Constraints | Five-minute awareness history, presence expiry within 30 seconds, three embed hops, five-minute active and two-minute idle history, one-second template budget, no age cutoff on offline uploads |

## Constitution Check

The constitution contains an unfilled template and defines no project-specific gates. Before research, the applicable repository gates were the existing service boundaries, unit tests for all capabilities, generated migration and lockfile, copyright headers, and package conventions. After design, the plan satisfies those constraints by extending existing services, specifying unit and integration coverage, and using Django migration generation when schema work begins. No complexity exception is required.

## Project Structure

```text
specs/001-live-coedit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── live-coedit.md

apps/live/src/                     # WebSocket, Redis and PDF integration
apps/live/tests/                   # Live service and renderer coverage
apps/api/plane/app/views/page/      # Page access, history and catch-up
apps/api/plane/db/models/           # Durable page, updates and versions
apps/api/plane/bgtasks/             # History scheduling and event delivery
apps/api/plane/tests/              # Authorization, persistence and contract tests
apps/web/                          # Page UX, permissions and rollout
apps/space/                        # Published surface integration
packages/editor/                   # Collaborative editor, local persistence and reference nodes
packages/types/                    # Shared wire types
```

Integrate mobile through the documented protocol and its supported client host. This checkout contains no standalone native app. Grants, Portal and Vault use the existing member, published and archive seams where available, with explicit adapters for deployment integrations.

## Delivery Design

| Rollout phase | Engineering boundary and exit evidence |
| --- | --- |
| 1. Multiplayer | Authorize at join and at message boundaries. Serialize page updates in PostgreSQL, publish after commit, recover missed broadcasts from durable sequence, and prove crash recovery and flag-off compatibility. |
| 2. Awareness | Add trusted participant identity, bounded presence and guest count projection. Verify revocation and expiry across Live replicas. |
| 3. Offline sync | Add scoped caches and durable receipt tracking. Prove week-old replay, interrupted retries and blocked queues. |
| 4. Embeds | Store references and stable block IDs. Resolve and invalidate per reader and context. Verify permission changes, nested cycles and depth. |
| 5. History and restore | Extend existing versions, run periodic and idle capture, and commit restore and its version records atomically. Verify concurrent edits and recovery. |
| 6. PDF | Use the server renderer with authorized projections, constrained assets and enterprise layout validation. Compare the agreed fidelity corpus. |
| 7. Mobile catch-up | Expose bounded durable deltas and explicit recovery. Verify mobile with sockets disabled and preserved pending edits. |

Use one workspace/audience rollout setting with ordered phase capability checks on both API and UI. Roll back by disabling affected phases and draining gated sessions through existing Live controls. Keep canonical page projections compatible with existing reads and serialize legacy writes through the same page lock during transitions. Use the spec's preview, Cloud beta and self-managed milestones as release references.

Instrument access-check latency, overlapping sessions that require manual recovery, eligible offline attempts that confirm every queued edit, and renderer fidelity. Record duration and outcome without content, presence identifiers or tokens. Gate beta expansion on at least 90% of moderated design-partner editors completing an edit and identifying another participant without help.

See [research](research.md), [data model](data-model.md), [contracts](contracts/live-coedit.md) and [validation](quickstart.md).
