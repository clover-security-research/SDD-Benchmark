# Research: Live Data Tables

## Decisions

### Document configuration and editor representation

**Decision**: Represent each live table as a block atom ProseMirror node registered in `shared/editor/nodes/` and included in `richExtensions`. Store stable table ID, source kind/reference, path or sheet range, query parameters, selected/labeled columns, refresh interval, and Google author ID in node attributes. Keep fetched rows and request diagnostics outside document content. Add a server-side `DataTableReference` projection synchronized from document content for scheduling and owner repair.

**Rationale**: Existing document revisions, collaborative editing, duplication, and movement preserve ProseMirror JSON. Keeping refresh output outside document content avoids generating a document revision for every refresh. The projection enables indexed due-refresh scans and admin repair views without searching every document body.

**Alternatives considered**: Store results in node attributes, which would create revisions and collaboration traffic on refresh; keep no projection and scan all documents on each schedule, which is less efficient and makes owner reassignment harder to enumerate.

**Repository evidence**: `shared/editor/nodes/Video.tsx` demonstrates an atom node with schema, DOM parsing, and node-view behavior; `shared/editor/nodes/index.ts` registers rich extensions. Server schemas and HTML export are configured in `server/editor/index.ts` and `server/models/helpers/ProsemirrorHelper.tsx`. `server/commands/documentDuplicator.ts` preserves document content through ProseMirror JSON.

### Result persistence and request coalescing

**Decision**: Persist the latest successful rows and latest attempt metadata in a separate `DataTableResult` model. Use a SHA-256 request key derived from canonical source/request configuration, team ID, connection configuration version or sheet author, and reader ID only when reader identity is enabled. Use `Redis.ephemeralClient` distributed locking/coalescing around refreshes, while treating PostgreSQL as the durable result source. Results expire for removed sources after the 30-day recovery period.

**Rationale**: Shared pages and exports need a durable result without source access. A database result also preserves the last successful rows through failures and Redis eviction. The scoped key shares non-personalized results across documents/readers but keeps personalized results isolated.

**Alternatives considered**: Redis-only result caching, which cannot guarantee durable shared/export behavior or the 30-day grace period; a per-document result, which duplicates source requests and storage when documents use the same request.

**Repository evidence**: `server/utils/CacheHelper.ts` and `server/utils/MutexLock.ts` provide Redis cache/lock patterns. Queue workers are defined in `server/queues/tasks/`, with cron scheduling in `server/services/cron.ts`.

### Outbound HTTP and source safety

**Decision**: Route connection and link requests through `server/utils/fetch.ts`, which applies DNS/IP request filtering for every connection and redirect. Set the feature's workspace private-network setting explicitly in the fetch options; pass an empty allowlist when disabled. Follow redirects manually to enforce the five-hop limit and avoid forwarding configured credentials across origins. Validate pagination links and never send source credentials to a different origin. Consume response bodies incrementally with a 10 MiB aggregate byte ceiling across a refresh, a 15-second per-request timeout, a 20-page cap, and a 5,000-row cap. Record truncation separately from fetch failure.

**Rationale**: The shared fetch implementation already filters DNS answers and redirect targets and integrates with configured proxies. Streaming byte limits prevent untrusted endpoints from exhausting memory before parsing. Explicit redirect handling is needed to meet this feature's lower five-hop cap and preserve credential boundaries.

**Alternatives considered**: Raw `fetch`/`node-fetch`, which would bypass the repository's outbound request filtering; buffering complete responses and truncating after parsing, which would not protect memory; allowing all redirect/pagination origins to inherit credentials, which could disclose connection secrets.

**Repository evidence**: `server/utils/fetch.ts`, `server/utils/requestFilteringAgent.ts`, and `server/utils/url.ts` provide outbound request filtering and URL checks. `server/utils/fetch.ts` supports per-request timeout and private-network options.

### Credentials and diagnostics

**Decision**: Store connection credential material in an encrypted `DataType.BLOB` field using the existing `@Encrypted` model decorator. Present connection data through allowlisted presenters and never include secret values in document attributes, logs, results, or inspection responses. Store only sanitized request/response diagnostics; redact auth headers, cookies, secret query parameters, and cURL credentials. Cap retained diagnostic response content at 64 KiB.

**Rationale**: This follows the repository's encrypted credential storage and presenter boundaries while supporting editor diagnostics without exposing reusable secrets.

**Alternatives considered**: Plain JSON settings on the connection row, which would not provide the established encryption-at-rest behavior; returning a stored secret once from the settings endpoint, which conflicts with the specification.

**Repository evidence**: `server/models/UserAuthentication.ts` and `server/models/IntegrationAuthentication.ts` use the `@Encrypted` decorator on BLOB token columns. Existing API modules use presenters to define client-safe fields.

### Google Sheets authorization

**Decision**: Implement an explicit Google OAuth authorization for read-only Sheets access and store its encrypted tokens per user. Request only the Sheets read scope needed by the feature. Do not treat Outline Google sign-in as Sheets consent; sign-in tokens currently represent authentication and may not include Drive/Sheets scopes. Refresh credentials using a row lock and existing encrypted-token patterns. Keep the original author ID in the table node until an editor explicitly takes ownership or an admin reassigns it.

**Rationale**: The codebase has Google authentication-provider support, but no Sheets API client or user-granted Sheets authorization. An explicit scoped grant avoids assuming scopes that were never consented to and preserves predictable ownership.

**Alternatives considered**: Reuse an existing Google login token, which may not have Sheets scope and improperly broadens authentication consent; use a workspace service account, which conflicts with per-member author ownership and user access behavior.

**Repository evidence**: `server/models/UserAuthentication.ts`, `server/utils/passport.ts`, and `server/utils/oauth.ts` cover authentication-provider OAuth. No Google Sheets/Drive API integration or `spreadsheets.readonly` flow exists in the repository.

### API shape and authorization

**Decision**: Add a dedicated `server/routes/api/dataTables/` RPC module with sibling Zod schemas, policy, and presenter code. Follow Outline's existing named RPC routes and use document read/edit/download policies for table operations. Connection settings are admin-only; connection discovery returns only safe summary fields to members. Table result reads require document read authorization, including share authorization; refresh and inspect require document edit authorization. Generate CSV from displayed configured columns only when the document's existing download policy permits it.

**Rationale**: Connections have specific collection restrictions, table block behavior, result caching, and personal Google ownership that do not fit the existing generic integrations API. Existing route modules already provide consistent auth, validation, rate limiting, and policy patterns.

**Alternatives considered**: Add all behavior to `integrations`, which conflates generic plugin credentials and document table sources; embed API calls into documents routes, which would make routes too large and mix resource responsibilities.

**Repository evidence**: `server/routes/api/integrations/integrations.ts`, `server/routes/api/integrations/schema.ts`, `server/policies/`, and `server/presenters/` demonstrate API conventions. Document permissions are enforced in `server/routes/api/documents/documents.ts`.

### Result availability in shares and exports

**Decision**: Serve table configuration with document content and fetch results separately in a batched result request. Shared pages, custom-domain shares, and export paths may read only persisted results and must never trigger an upstream request. Render cached rows as ordinary static tables for HTML, Markdown, and PDF; JSON serialization retains live node attributes. Markdown/HTML static imports therefore produce ordinary static tables.

**Rationale**: Result loading stays independent from document content size and avoids blocking document reads. It also makes public rendering safe from source credentials and source availability. Existing document converters naturally preserve JSON ProseMirror nodes and parse static Markdown/HTML tables.

**Alternatives considered**: Fetch source data during share rendering or export, which would block public reads and expose the server to visitor-triggered requests; update the document after each refresh, which would create needless revisions.

For connections configured to send reader identity, a shared-page visitor has no authenticated Outline email/user ID and a result from another reader must not be reused. The safe behavior is to return a `personalizedUnavailable` state for that visitor and withhold personalized rows. Authenticated readers continue to receive their own isolated result. This resolves the tension between public result visibility and the spec's explicit per-reader isolation rule in favor of preventing cross-reader disclosure.

**Repository evidence**: `server/models/helpers/DocumentHelper.tsx` provides JSON, Markdown, HTML, and static HTML helpers; exports are wired in `server/routes/api/documents/documents.ts` and `server/routes/api/revisions/revisions.ts`. `server/converters/DocumentConverter.ts` handles imports.

### Workspace and operator controls

**Decision**: Add an instance environment kill switch defaulting to enabled, a workspace preference to enable/disable table creation and refresh, and a workspace preference controlling internal network access. Internal access defaults on for self-hosted installations and off for hosted service. Feature disablement prevents create/refresh operations while result reads/rendering remain available.

**Rationale**: This supplies the workspace and operator control in the specification while preserving existing cached content during a rollout or emergency disablement. The repository already uses environment configuration, team preferences, and `env.isCloudHosted` for deployment-specific defaults.

**Alternatives considered**: Remove or hide tables when disabled, which would lose readable cached content; rely on process-level egress configuration only, which does not expose the required workspace admin setting.

**Repository evidence**: `server/env.ts`, `server/models/Team.ts`, `shared/types/team.ts`, and team settings routes define instance and workspace preferences.

## Resolved planning assumptions

- The result transport and row display cap are both 5,000 rows; pagination stops at 20 pages and redirect following stops at five hops.
- Total downloaded response content is capped at 10 MiB per refresh, including all pages, and each HTTP page request has a 15-second timeout. These conservative limits make source processing bounded; they can be adjusted after measured payload sizes are available.
- Automatic refreshes are indexed by the `DataTableReference` projection and queued by a cron task. Request paths may enqueue due work but never wait for an upstream refresh when a usable result exists.
- Table result keys include a reader ID only for connections configured for reader identity. Google results use the table's Google author context, not the Outline reader.
- The existing Google OAuth client configuration is reused for an explicit Sheets consent flow where available; it is not assumed that existing login tokens contain Sheets scopes.
- The source list exposes only name, type, creator, and availability to non-admin members. Source base addresses, credentials, request templates, and settings remain admin-only.
