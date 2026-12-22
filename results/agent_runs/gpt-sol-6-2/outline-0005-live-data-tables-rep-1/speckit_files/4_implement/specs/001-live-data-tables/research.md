# Phase 0 research — Live Data Tables

## Document identity and configuration

**Decision** — Register a shared ProseMirror block with opaque configuration version references, an app node view and collaborative ID repair. Resolve references against committed document content, including revision and copy provenance.

**Rationale** — The block menu and node view patterns in `app/editor/`, node registry in `shared/editor/nodes/index.ts`, and `RepairPlugin` support collaborative insertion. Server-side immutable versions keep private configuration out of Yjs while preserving document history.

**Alternatives considered** — Full configuration in node attrs exposes private locators. Mutable sidecar configuration makes historical documents resolve current settings.

## Public reads and portable exports

**Decision** — Batch stored result reads through `server/commands/shareLoader.ts` and document policies, and materialize export views through `server/models/helpers/DocumentHelper.tsx` with explicit export context. Represent portable Markdown as static rows with versioned metadata consumed alongside the table on import.

**Rationale** — Existing share resolution handles domain, scope, ancestry and revocation. Document export and queue paths can share the eligibility/projection function. Metadata preserves mapping even when the source needs rebinding.

**Alternatives considered** — Embedding rows in document presenters would increase document payload and expose private partitions. Live source calls during export would require a viewer context that static artifacts cannot safely represent.

## Retrieval and diagnostics

**Decision** — Create a single outbound read service using `server/utils/requestFilteringAgent.ts` and the transport patterns in `server/utils/fetch.ts`. Use explicit destination filtering and a path with raw request and response logging disabled. Support Link header `rel=next` first, then top-level JSON `next` or `nextPageUrl`, resolved against the current response URL. Stop cycles and signal truncation at caps.

**Rationale** — Connection tests, previews, refreshes and each successive URL need uniform DNS/address and origin controls. The existing fetch helper logs request options and failed response headers. Revalidate at connection time and require equivalent enforcement where an outbound proxy resolves the destination. Build diagnostics from safe allowlisted metadata and omit unstructured or unclassifiable content.

**Alternatives considered** — Automatic redirects hide authorization decisions. Full request replay and raw body previews can disclose credentials or identity.

## Persistence and refresh

**Decision** — Use PostgreSQL for last successful results, versioned bindings and latest attempt. Reuse `server/storage/LockHelper.ts`, ephemeral Redis and existing limiter patterns. Extend `server/services/cron.ts` and the CronTask cadence for five-minute checks. Fence publication with a durable attempt sequence and authorization generation checks.

**Rationale** — Indexed active occurrences support shortest-interval calculation and bounded eligibility scans. Redis coordinates concurrent work. Durable fencing prevents an expired lock holder or a revoked grant from publishing a late response. Cold authenticated reads can queue work and render independently. Scheduled personalized jobs reauthorize the same reader before retrieval.

**Alternatives considered** — Redis alone loses the last result on eviction. Per-table repeating jobs duplicate work for equivalent requests.

## Google grant, rollout and audit

**Decision** — Use a dedicated member OAuth consent flow with Sheets read-only scope and workspace/member-bound state. Follow encrypted token and serialized renewal patterns in `server/models/IntegrationAuthentication.ts`. Add a default-enabled instance gate in `server/env.ts` and a server-evaluated workspace allowlist stage that can transition to general availability. Use Event audit plumbing and `server/logging/Metrics.ts`.

**Rationale** — Google login and Sheets consent have different scopes and revocation lifecycles. Eligibility gates must apply to workers as well as settings and editor entry points. Design-partner selection requires explicit workspace eligibility.

**Alternatives considered** — Sharing Google SSO credentials would couple sign-in to table access. Client-only rollout controls would leave server and worker entry points exposed.
