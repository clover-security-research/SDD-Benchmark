# Live Co-edit research

## Transport and durable commits

- **Decision** — Reuse Tiptap/Yjs and the Hocuspocus WebSocket transport. Gate all incoming document mutations, including sync frames, behind the flagged durable append protocol. Commit a sequenced Yjs update in Django before applying it to the server document, acknowledging it or publishing it via Redis. Repair Redis gaps by periodically comparing the local watermark with the durable head, including when the final notification is lost.
- **Rationale** — The existing database extension bootstraps binary or HTML and the server debounces stores for ten seconds. Provider synchronization and Redis delivery describe transport progress. PostgreSQL commits define confirmation. See `apps/live/src/hocuspocus.ts` and `apps/live/src/extensions/{database,redis}.ts`.
- **Alternatives considered** — Debounced whole-document saves leave a crash window. A separate collaboration service would duplicate the existing editor integration.

## Access and presence

- **Decision** — Extend the existing Django live access decision. Bind the socket to verified session identity and canonical workspace/page, retaining project context where required by grants. Recheck writes at commit under the same ordering boundary as grant mutations. Invalidate sessions via Redis on permission changes and recheck current session and authoritative read grant before protected delivery. Treat access failures as denial. Serialize the delivery authorization decision with grant changes so a subsequent event cannot use stale authorization.
- **Rationale** — Existing `apps/live/src/lib/auth.ts` determines read-only mode at entry. Active enforcement also needs checks on outbound content and presence. Keep a bounded Redis presence history and derive display fields from server identity.
- **Alternatives considered** — Entry-only authorization and TTL-only grant caches leave active revocation gaps. Broadcasting raw awareness to all read contexts would expose identities to published guests.

## Offline and catch-up

- **Decision** — Extend `packages/editor/src/hooks/use-yjs-setup.ts` with an account-scoped baseline and durable submission outbox. Keep Yjs lineage and stable submission IDs across restores and compaction. Use a signed, page-bound confirmed revision token with a seven-day journal retention target and a baseline fallback.
- **Rationale** — The existing page-scoped IndexedDB cache and provider sync callbacks do not identify locally pending work. Journal retention can be bounded independently of offline write admissibility. Retain dedupe receipts and Yjs metadata while the page exists.
- **Alternatives considered** — Using provider synced state as acknowledgment can lose local work. Full snapshots on every catch-up miss the incremental requirement. Importing existing page-only caches risks crossing account boundaries.

## Embeds and history

- **Decision** — Extend the existing work-item embed seam with reference-only nodes and a shared resolver. Use a branch-local visited set, three-hop limit and scoped conditional refetch. Extend the Django PageVersion surface with immutable co-edit versions and the restore action anticipated by the web client.
- **Rationale** — The editor already renders work-item embeds and the API already scopes page version lookups. The legacy task coalesces by author and prunes history. An immutable snapshot keyed to a confirmed revision allows safe concurrent scheduling and pre-restore preservation. Use existing content projections for older versions with no binary state.
- **Alternatives considered** — Copying embed content into pages leaks data when source grants change. Replacing the Yjs document on restore strands older clients.

## Export and external consumers

- **Decision** — Extend `apps/live/src/services/pdf-export` and its React PDF renderer. Mediate asset retrieval through approved storage, normalize authorized images and diagram assets with existing Sharp support, and apply enterprise layouts through a bounded declarative schema. Define adapters for Portal and Vault scopes.
- **Rationale** — The renderer and service already exist. Raw URLs require mediation to enforce source access and resource limits. This checkout includes Space and has no named Vault or native mobile app. External consumers need callable contracts and fixtures.
- **Alternatives considered** — Browser printing cannot provide a shared server-side renderer. Executable template or diagram languages expand the isolation requirements. Initial diagram support uses authorized image/SVG assets rendered as normalized images.
