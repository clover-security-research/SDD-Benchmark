# Research — Live Co-edit

All design choices below apply only to enabled pages. The checkout has no ratified constitution or native mobile application.

## Authority and delivery

- **Decision** — Extend apps/live/src/lib/auth.ts and Django's app/views/page/live.py with a Grants adapter. Use a fresh colocated decision per join, including warm rooms. Maintain a separate published projection.
- **Rationale** — The existing project_page path derives project and read-only status per connection. Reuse that identity flow and measure the entire access call. Treat Grants, Portal publication and Vault recipient rules as integration ports. Missing decisions deny access.
- **Alternatives considered** — Room-wide rights and stale permission caches cannot enforce reconnect changes. Raw Yjs history can reveal unpublished data to guests.

## Durability and recovery

- **Decision** — Use catalog Yjs and Tiptap with a gated message handler before Hocuspocus applies updates. Serialize commits in PostgreSQL via Django, using Redis for commit notifications. Persist full projections with each commit initially and benchmark write amplification.
- **Rationale** — apps/live/src/extensions/database.ts debounces persistence and can close the room on oversized saves. A separate append boundary allows isolated validation and unambiguous durable receipts.
- **Alternatives considered** — Redis delivery alone leaves gaps after disconnection. Replacing the document on restore severs offline edit ancestry. Retain stable block IDs and apply a structural edit to the common document.

## History and disconnected work

- **Decision** — Extend PageVersion and use independent revision receipts. Scope the existing y-indexeddb integration in packages/editor/src/hooks/use-yjs-setup.ts by account and page. Add a transactional local outbox and mobile browser shell.
- **Rationale** — The current docId key cannot partition accounts. Transport synchronization cannot prove persistence. apps/api/plane/bgtasks/page_version_task.py coalesces and caps versions, unsuitable for immutable checkpoints.
- **Alternatives considered** — A native app would require a new project. Time-limited queues and history-based cursors break long absences. Keep update records and receipts for the page lifetime initially, measure storage separately from history retention.

## References and rendering

- **Decision** — Share an audience-aware resolver between live projections and apps/live/src/services/pdf-export/pdf-export.service.ts. Extend Zod, Sharp and React PDF with bounded declarative layout evaluation.
- **Rationale** — The server already has editor conversion and rendering. Resolve authoritative sources at read time to preserve visibility and freshness.
- **Alternatives considered** — Stored expansions leak across audiences. Browser printing depends on device state. Executable templates introduce unnecessary capabilities. Use a restricted interpreter in an isolated process.
