# Research: Live Data Tables

## Decisions

### 1. Keep live-table configuration in document content; keep fetched results in PostgreSQL

**Decision**: Add a distinct ProseMirror `dataTable` block node with versioned JSON attributes for source type/reference, request or sheet locator, selected columns and labels, refresh interval, and optional Sheets author. Store normalized row results and last-fetch/parse/inspector status in a server-side `DataTableResult` record. Maintain a server-side `DataTableUse` index reconciled from the saved document content to support refresh scheduling and finding tables by source/author.

**Rationale**: Content attributes are included in revisions, copy/duplicate/template flows and structured exports. Durable results are needed for shared-page visitors, offline/source failures, static exports and reuse across equivalent tables. A usage index avoids scanning every document to schedule refreshes or reassign affected tables; it is a derived index, not the authoritative table configuration.

**Alternatives considered**: Store results in the ProseMirror node (would create revision churn and duplicate large row payloads); Redis-only results (ephemeral and unsuitable for 30-day retention or exports); scan documents on every refresh tick (unbounded cost).

### 2. Cache by canonical source request and reader context; serve stale while refreshing

**Decision**: Compute a stable result key from workspace, source identity, normalized request/range, selected JSON path and reader context. Keep selected display columns and refresh interval outside this key so equivalent source requests can reuse fetched rows. Use a transaction-safe lock/coalescing key to ensure one in-flight fetch per result key. Read paths return the latest result immediately; stale/missing scheduled or user-triggered refreshes execute asynchronously. Calculate the next scheduled refresh from the shortest interval among active `DataTableUse` rows sharing the result key. Manual-only uses do not schedule refreshes unless another use requires it.

**Rationale**: Meets result reuse and latency requirements while preventing one identity's personalized rows from crossing to another. Background work prevents opening a document from waiting for remote sources. Persist the last good rows on refresh failure and attach failure status for editors.

**Alternatives considered**: Fetch during document reads (slow, repeated calls and makes share reads dangerous); browser-side fetch (leaks source credentials and requires source access for readers); one cache per block (fails equivalent-query reuse).

### 3. Reuse Outline outbound fetch filtering and bound all response processing

**Decision**: Route HTTP requests through `server/utils/fetch.ts`, passing the workspace private-address allowance only after checking both workspace and instance settings. Disable automatic redirect behavior in the source client and follow at most five redirects explicitly, validating each target and protocol before each hop. Restrict to HTTP(S), reject unsafe URL forms, bound body consumption at 10 MiB, parser output to 5,000 rows and pagination to 20 pages. Use a short timeout. Do not treat public-link input as proof that a URL is safe.

**Rationale**: The repository already has DNS/IP-aware request filtering, proxy handling and redirect-aware agents. Reusing it avoids weaker ad-hoc URL checks and protects against private-network access, redirect bypasses and unbounded response bodies.

**Alternatives considered**: Browser fetch (does not protect stored connection secrets and has CORS limitations); plain `fetch`/`node-fetch` (bypasses Outline's network filtering); validate only the initial hostname (redirect and DNS rebinding risks).

### 4. Use Outline's linked-account integration authentication for Google Sheets

**Decision**: Add a Google Sheets linked-account service using existing `Integration` / `IntegrationAuthentication` conventions, encrypted token fields (`@Encrypted`), owner policy and OAuth callback handling. Request read-only Sheets scope only. Store the author integration reference on the table block and in the derived use index. Editors may update table settings without changing author; an explicit “use my account” action changes ownership. On unlink, pause source refresh and leave cached results readable. On user departure, retain/reassign through a 30-day admin workflow.

**Rationale**: Existing linked-account integration policy is explicitly owner-scoped, and tokens already use encrypted database columns. This avoids a parallel credential store and aligns with existing OAuth settings.

**Alternatives considered**: Store OAuth access tokens in document JSON (would expose secrets to readers and revisions); add an unrelated credential model (duplicates OAuth/token-refresh behavior); require a workspace-wide Google account (does not preserve per-table member authorization).

### 5. Follow the existing RPC route, schema, policy, presenter and Redis rate-limit pattern

**Decision**: Add `dataConnections.*` and `dataTables.*` API methods using Koa routers, Zod schemas, authorization policies, presenters and Redis-backed rate limiting. Member-facing connection listings return only safe metadata. All source fetching and result serialization stay server-side. Use the existing document/share authorization resolution before reading a result; a public share can only get non-personalized cached data and never invoke refresh.

**Rationale**: These are established server patterns for Outline APIs. Keeping authorization at the server boundary supports readers, guests and shares without exposing credentials.

**Alternatives considered**: A separate REST service (unnecessary new infrastructure); direct client access to source APIs (violates credential isolation and public-share restrictions).

### 6. Extend the shared editor's node and serializer pipeline; keep exports static

**Decision**: Register the node through the shared editor node/extension setup. Treat the configuration as structured ProseMirror content for collaboration and JSON import/export. For HTML, Markdown, PDF and clipboard/static render paths, resolve only cached results and render ordinary static table markup; missing results render an explicit unloaded state where supported. Add an Outline-specific Markdown representation that preserves full table configuration on Markdown round-trip while common Markdown export emits result rows as a normal table.

**Rationale**: Existing table nodes, node views, Markdown serializers and document helper export paths are in `shared/editor` and `server/models/helpers/DocumentHelper.tsx`. One node representation maintains collaboration and revision behavior while export adapters provide readable static output.

**Alternatives considered**: Serialize only the live configuration in all exports (not readable in static exports); make each fetched result a normal table edit (causes collaborative writes/revision noise and loses source configuration).

### 7. Use workspace preferences and an instance environment switch for rollout/network policy

**Decision**: Add workspace preferences for data-table availability and private-network source access, with private access defaulting on for self-hosted and off for cloud workspaces. Add an instance `ENABLE_DATA_TABLES` operator switch. The effective availability is the conjunction of instance and workspace settings. Preserve the existing `ALLOWED_PRIVATE_IP_ADDRESSES` allowlist as an additional self-hosted network boundary.

**Rationale**: Matches the spec's two rollout controls and deployment-specific default while fitting `TeamPreference`, team update schema and `server/env.ts` patterns.

**Alternatives considered**: Instance-only control (does not allow workspace administration); implicit access based on URL type (cannot represent cloud/private-network policy safely).

## Repository Findings

- Existing standard tables are defined in `shared/editor/nodes/Table.ts` with table querying and Markdown rules under `shared/editor`; use these as extension patterns rather than replacing ordinary tables.
- Document content, JSON state and Markdown are managed by `server/models/Document.ts` and `server/models/helpers/DocumentHelper.tsx`.
- Koa RPC endpoints are registered under `server/routes/api/`, with schemas, policy authorization and presenter responses.
- `server/utils/fetch.ts` and `server/utils/requestFilteringAgent/` enforce private-address checks and redirect-aware outbound agents; request timeouts apply through body consumption.
- `server/models/IntegrationAuthentication.ts` encrypts OAuth token fields; linked-account authorization is expressed by `server/policies/integration.ts`.
- Rate limiting uses `server/middlewares/rateLimiter.ts` and Redis-backed `server/utils/RateLimiter.ts`.
- Recurring and queued work follows `server/queues/tasks/base/CronTask.ts` and `BaseTask.ts`.
- CSV parsing dependency `@fast-csv/parse` is already in the package manifest.
