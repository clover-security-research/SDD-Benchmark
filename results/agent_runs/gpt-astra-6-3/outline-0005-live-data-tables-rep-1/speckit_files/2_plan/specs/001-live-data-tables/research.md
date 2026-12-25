# Phase 0 research

All design choices below are resolved for planning. Paths describe the checkout before implementation.

## Content and authority

**Decision** — Use a shared ProseMirror atom and server-verified bindings. Treat configuration from Y.js, revisions and imports as untrusted. Follow documents.info in server/routes/api/documents/documents.ts for share resolution.

**Rationale** — A block survives collaborative edits and history. Its UUID alone proves neither provenance nor current permission. Separate bindings let a move preserve authorization while a copy requires destination checks.

**Alternatives considered** — Embedding rows in an ordinary table leaks personalized data into revision history. Checking collection availability on every established read breaks moves.

## Retrieval

**Decision** — Extend server/utils/fetch.ts and server/utils/requestFilteringAgent with opt-in per-hop policy. Use installed @fast-csv/parse, bounded JSON parsing and fixed Google API endpoints.

**Rationale** — Connection scope, network restrictions and budgets must survive pagination and redirects. Streaming bounds protect workers even without Content-Length.

**Alternatives considered** — Automatic redirects bypass application checks. Changing global private address rules affects unrelated integrations. Browser requests expose credentials.

## Consent

**Decision** — Add separate member consent through plugins/google/server/google.ts and server/utils/oauth.ts using the encrypted token pattern in server/models/IntegrationAuthentication.ts. Request spreadsheets.readonly. Require explicit approval of canonical coordinates.

**Rationale** — Provider consent covers more than one range. Outline must enforce the narrower publication scope before even previewing.

**Alternatives considered** — Login tokens conflate authentication and source consent. Inferring consent from an editable author attribute permits impersonation.

## Scheduling and persistence

**Decision** — Extend hourly/daily dispatch in server/services/cron.ts with five-minute CronTask dispatch. Use Bull for execution, PostgreSQL for durable claims and snapshots, Redis ephemeral locks for contention reduction.

**Rationale** — Durable attempt times enforce spacing across failures and cache eviction. Independent mapped snapshots preserve manual results and support different projections.

**Alternatives considered** — Per-block timers duplicate requests. Redis-only results lose offline exports. A shared raw response exposed to clients reveals hidden columns.

## Portability and scale

**Decision** — Project saved rows in server/models/helpers/DocumentHelper.tsx and export callers. Pair Markdown settings with a delimited static fallback. Batch document reads and window large interactive tables.

**Rationale** — Static readers need readable values and imports need an unambiguous replacement boundary even for empty tables. Batching avoids a request per block.

**Alternatives considered** — Plain Markdown loses live settings. Rendering 5,000 DOM rows immediately risks the 50 ms budget. Export-time refresh introduces network dependency and side effects.
