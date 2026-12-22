# Implementation Plan for Live Co-edit

**Feature identifier** — `001-live-coedit` (Spec Kit, detached Git HEAD at `18bdefae3`)  
**Date** — 2026-11-27  
**Input** — [Live Co-edit specification](spec.md)

## Summary

Extend the existing Plane page editor and live service with authorized, durable Yjs synchronization. Use Django and PostgreSQL for page-scoped access and confirmed revisions, Redis for cross-instance notifications and short-lived presence, and the existing editor and PDF renderer for page experiences. Publish client contracts for mobile, Portal and Vault.

## Technical Context

| Area | Design |
|---|---|
| Language and runtime | Strict TypeScript on Node >=22.22.0 via pnpm 11.10.0, Python 3.12 via the API's pinned uv |
| Dependencies | Existing React, Tiptap, Yjs, Hocuspocus, Express, Django REST Framework, Celery and React PDF |
| Storage | PostgreSQL checkpoints, journal and saved versions, Redis transient fanout and presence, IndexedDB for web and account-scoped durable storage for mobile |
| Testing | Live Vitest, API Docker pytest, editor tests in existing harness and multi-client validation |
| Platform and project type | Plane monorepo with browser apps, Linux services and client-facing mobile and integration contracts |
| Performance | Entry access p99 <10 ms, divergence or confirmed-loss rate <0.1%, eligible reconnect success >99.5% |
| Constraints | Flag defaults off, current authorization on content and presence, no offline age cutoff, three embed hops, one-second layout evaluation |
| Scope | Rich-text pages, seven ordered rollout stages, published guests read-only |

## Constitution Check

**Before research** — The constitution is an unfilled template. Repository guidance governs stack, module boundaries, tests, migrations, formatting and dependency conventions.

**After design** — The design extends the existing app and shared package boundaries. Plan unit and contract coverage for new behavior and multi-instance integration coverage for durability and permissions. Generate migrations and the lockfile with Django tooling. Use workspace/catalog dependencies, repository headers, existing MobX and component conventions, and locale parity for UI strings. No gate exceptions identified.

## Project Structure

```text
specs/001-live-coedit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/interfaces.md

apps/
├── api/plane/
│   ├── app/urls/page.py
│   ├── app/views/page/
│   ├── db/{models,migrations}/
│   ├── bgtasks/
│   └── tests/
├── live/{src,tests}/
├── web/{components/pages,store/pages}/
└── space/
packages/
├── editor/
├── services/
└── i18n/
```

Django owns grants, durability and history. The live service owns WebSocket sessions and rendering. The editor package owns rich-text behavior and shared synchronization state. Web and Space own authenticated and published UI respectively. Mobile and Vault client code have no first-party app directory in this checkout. Provide server contracts, conformance fixtures and integration handoff for those consumers.

## Implementation and rollout

1. **Multi-writer (FR-001–003).** Wire `FEATURE_COEDIT` through page capabilities and server routes. Seed existing pages from their saved content under a page transaction. Fence legacy body writes for upgraded pages and keep compatible projections for legacy reads and flag rollback. Require durable commit before applying and broadcasting a confirmed update. Reconnect and repair Redis notification gaps from the journal.
2. **Presence (FR-004).** Add server-authored identity, scoped awareness fanout, expirations and bounded recent activity. Serve published aggregate counts through the published read surface.
3. **Offline (FR-005).** Persist a local baseline and pending envelopes before showing them as retained. Retry using stable update IDs and current grants. Provide pending and failed UI plus account-local recovery. Publish equivalent mobile persistence and sync behavior.
4. **Embeds (FR-006).** Register page and issue reference nodes in the shared editor schema. Resolve on the server with current scoped access at every hop. Refresh active views using authorized conditional refetch.
5. **History (FR-007).** Extend version endpoints and jobs. Save dirty revisions after one minute idle and every five minutes during activity. Serialize restore and edits through the same revision stream.
6. **PDF (FR-008–009).** Render from a pinned confirmed revision through the existing PDF service and shared resolver. Validate enterprise layouts and mediate all media retrieval. Integrate published downloads and scoped archive rendering.
7. **Mobile catch-up (FR-010).** Expose a bounded incremental read endpoint with a snapshot fallback and page-bound resume tokens. Share the WebSocket update format and merge fixtures.

## Verification gates

Use [quickstart scenarios](quickstart.md) as rollout gates in the order above. Record aggregate latency, reconnect outcomes and convergence failures without page payloads or participant identity in telemetry. Compare clients at the same confirmed revision after queues drain. Measure access latency from request receipt through decision. Run the four export fixture classes and first-attempt design-partner exercises against SC-003 and SC-005. Treat source release dates as historical targets.
