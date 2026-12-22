# Research

## Document state and result reuse

**Decision.** Store only configuration and a document-local block UUID in ProseMirror/Y.js. Reconcile a server-side binding index from committed document content, and validate the current revision before serving rows or committing a job result. Give copies new IDs and resolve permissions in the destination.

**Rationale.** Existing collaboration and revision flows persist node attributes. The index supports due-work queries and connection offboarding while version checks close the gap with asynchronous reconciliation. Use RepairPlugin for identity repairs and normalize copied nodes at paste/duplication/import boundaries.

**Alternatives considered.** Embedding rows in document state makes refreshes collaborative edits and distributes private rows. A per-block result store prevents cross-document reuse.

## Request identity and scheduling

**Decision.** Use PostgreSQL as the source of truth for successful results and attempt summaries, Redis ephemeral leases for in-flight coalescing and per-action rate limiting, and existing CronTask and worker queues. Refresh shared keys using the shortest eligible automatic interval. Queue signed-in demand refreshes for personalized keys with viewer IDs, then reload and authorize the viewer before use.

**Rationale.** Durable results survive cache eviction. Lease ownership, bounded retrieval time and fenced writes protect against retries and expired leases. Job messages can carry identifiers and expected generations without carrying secrets.

**Alternatives considered.** Redis-only results disappear on eviction. Per-block timers and independent user-facing requests duplicate work. Synchronous fetches add origin latency to reads.

## HTTP and diagnostics

**Decision.** Build on server/utils/fetch.ts and its request filtering agent. Use manual redirects and per-hop policy, an aggregate abort deadline and streaming byte budgets. Managed requests stay on the configured origin. Public links may follow public HTTPS redirects and pagination without credentials. Prefer a response Link relation with rel=next, then JSON next, then links.next. Reject cycles and ambiguous or unsafe paths. Use the existing CSV parsing conventions and a validated property path for JSON arrays, with no expression evaluation. Define a feature-specific operator destination allowlist and require both destination and resolved-address approval for internal connections.

**Rationale.** The common fetch wrapper inherits global private-address allowances unless overridden and logs request arguments at silly level. Extend it with a redacted logging path before passing any live table secrets, identity, URLs or headers. For feature requests require validated socket resolution or an operator-controlled proxy that enforces equivalent connect-time rules. Use explicit safe header fields, redact URL query values, and allow only demonstrably sanitized response excerpts in the inspector.

**Alternatives considered.** Automatic redirects make credential forwarding and per-hop budgets harder to enforce. Global internal access would widen the feature's scope. Logging a raw request and cleaning it later leaves sensitive data in log transport.

## Sheets authorization and publication

**Decision.** Use separate member-controlled OAuth consent for Sheets read-only access, encrypted token storage, and explicit owner grants for exact spreadsheet/range pairs. Reuse Google plugin callback patterns without expanding sign-in consent. Bind the public publication grant to the specific share, table configuration generation, and shared authorization context. Require an authorized document publisher and authorization for the private source from the connection admin or Sheets owner.

**Rationale.** Document readers can consume published mapped rows without inheriting upstream credentials. Share-specific grants prevent implicit republication on copy, audience change or source replacement. Offboarding freezes eligible results before revoking future fetches. Bulk reassignment requires the incoming owner to authorize each range.

**Alternatives considered.** Sharing a service account loses ownership semantics. Treating access to the document as blanket public publication leaks private rows. Transferring ownership on mapping edits contradicts the owner approval flow.

## Rollout and operational choices

**Decision.** Use a default-enabled instance switch checked at route, UI discovery, cron and worker entry, plus deployment-controlled workspace enrollment for managed design-partner access. Start design-partner access March 1, 2027 and target general availability April 27, 2027 in 1.15. Keep self-hosted internal reachability default-on and cloud default-off, both subject to operator approval. Trace performance and adoption with existing event and metrics infrastructure.

**Rationale.** Deployment controls can enable cohorts without tying behavior to a server clock. Runtime checks prevent queued work from running after disablement.

**Alternatives considered.** Hardcoded calendar gates make pre-release testing and deployment control harder. A UI-only feature switch leaves background work active.
