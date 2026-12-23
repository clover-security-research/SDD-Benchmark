# Research: Live Data Tables

## Repository Findings

- Outline stores persisted entities as Sequelize models in `server/models/`, registered by `server/models/index.ts`, with timestamped migrations in `server/migrations/`.
- Sensitive integration credentials use `@Column(DataType.BLOB)` with the `@Encrypted` decorator (`server/models/IntegrationAuthentication.ts`, `server/models/decorators/Encrypted.ts`). Presenters must expose metadata only.
- Koa APIs use action-style RPC routes, Zod validation, authenticated middleware, policy checks, and presenters. `server/routes/api/integrations/` is a close reference for team-managed resources.
- `server/utils/fetch.ts` validates destination IPs, applies configured private-address filtering, revalidates redirects, and supports timeouts/body aborts. It is the required outbound HTTP path for user-supplied sources.
- Bull tasks are implemented under `server/queues/tasks/`; periodic tasks extend `CronTask`. Redis is already used for ephemeral coordination and request caches.
- ProseMirror extension classes and rich schema registration live in `shared/editor/nodes/` and `shared/editor/nodes/index.ts`; server schema construction is in `server/editor/index.ts`. The editor's collaborative document content is ProseMirror JSON.
- Outline Markdown serialization lives in `shared/editor/lib/markdown/serializer.ts`; document conversion/export paths include `server/converters/DocumentConverter.ts` and server document rendering helpers. Shares are loaded through `server/commands/shareLoader.ts`.
- Workspace preferences are typed in `shared/types/team.ts`, defaulted in `shared/constants.ts`, validated by `server/routes/api/teams/schema.ts`, and updated through `server/commands/teamUpdater.ts`. `env.isCloudHosted` distinguishes cloud from self-hosted defaults.
- Google sign-in exists, but there is no Sheets API client or Sheets authorization model. `IntegrationAuthentication` provides proven encrypted token storage and refresh-lock patterns, but its team/provider relationships do not model per-user author ownership and retention cleanly.
- `@fast-csv/parse` is already installed. A new parsing dependency is not needed.

## Decisions

### 1. Store configuration in the document node and results outside Y.js

**Decision**: Add a block-level `dataTable` ProseMirror node whose attributes contain portable source configuration, selected/renamed columns, refresh interval, and stable table ID. Keep fetched rows and diagnostics in PostgreSQL result records. Do not write result refreshes into the collaborative document. Maintain an indexed `DataTableReference` projection keyed by document and table ID for author/source lookup, deletion handling, and bulk reassignment; the node configuration remains canonical and the projection is rebuilt/updated from document state changes.

**Rationale**: This matches Outline's document model, keeps JSON export/import, duplication, moves, history, and Outline Markdown round-trips self-contained, and avoids Y.js updates from scheduled jobs. The reference index supports administrative queries without treating the block's cached data as document content.

**Alternatives considered**: Store all table configuration only in relational rows (would make copies, exports, and re-import depend on another service operation); put result rows in node attributes (would cause collaborative churn, document growth, and identity-result leakage); scan all document JSON for each administrative operation (does not scale and is difficult to index).

### 2. Use durable shared result snapshots with request-key isolation

**Decision**: Persist a normalized request fingerprint and parsed result snapshot in PostgreSQL. Reuse results for equivalent source requests while fresh. A due-request scheduler takes the shortest configured interval among references sharing that request. Use Redis ephemeral locks/coalescing to prevent concurrent duplicate refreshes. Include the viewer ID in the fingerprint for identity-bearing requests; do not share these results across viewers. Preserve the last successful snapshot while recording the latest failed attempt separately. Expire removed-source snapshots after 30 days.

**Rationale**: PostgreSQL supports the 30-day retention requirement and survives Redis eviction/restarts. Shortest-interval scheduling meets the shared-result freshness rule without each document generating a separate request.

**Alternatives considered**: Redis-only storage (does not provide the required durable retention); per-block result snapshots (duplicates equivalent requests); replacing a good snapshot with an error response (removes the reader's useful fallback).

### 3. Refresh out of band and never fetch while rendering

**Decision**: Use a queue task for scheduled and on-demand refreshes. Editors may perform a bounded synchronous preview before insert; the preview uses the same parser, fetch filter, limits, and diagnostic redaction as refreshes. Reader result lookup, public share rendering, and export rendering only resolve a stored snapshot and return a not-loaded/stale/unavailable state when none exists.

**Rationale**: Readers and shares remain fast and do not cause request fan-out or let anonymous visitors trigger outbound requests. The editor can still get immediate feedback during setup.

**Alternatives considered**: Fetch on every page load (violates share behavior, makes performance depend on external services, and multiplies requests); fetch on cache miss during a reader request (makes a read trigger a source request contrary to the spec).

### 4. Reuse safe fetch and support a deliberately bounded read protocol

**Decision**: First release sends GET requests to HTTP/HTTPS sources through `server/utils/fetch.ts`. Apply source validation, workspace private-destination preference, per-hop redirect checks (maximum five), request timeout, streamed response byte limits, 20-page maximum, and 5,000-row cap. Use `@fast-csv/parse` for CSV and bounded JSON parsing with an editor-selected row-array path. Treat CSV's first row as headings. Direct URL sources are public and reject URL userinfo or credential-bearing query parameters; authenticated requests use a managed connection. Mask authorization headers and configured secret/query values in all presenters, inspection output, copied commands, and logs.

**Rationale**: Reuses the repository's existing SSRF filtering and parser dependency while putting explicit resource bounds around untrusted responses. GET is the minimal read-only method compatible with the spec's data sources and avoids adding write semantics.

**Alternatives considered**: Raw global `fetch` (does not use Outline's IP filtering/proxy rules); accept arbitrary methods or bodies (not required for the read-only source scope); buffer whole responses before applying a limit (can exceed memory limits before truncation).

### 5. Add dedicated Google Sheets authorization

**Decision**: Add a per-user, team-scoped Sheets authorization record with encrypted access/refresh tokens, granted read-only scope, expiration, and author-retention metadata. Use an explicit Google OAuth connect/disconnect flow with CSRF/state validation. Keep the original table author ID stable when another editor changes range or columns; provide a deliberate “use my account” action to reassign author. Retain authorization material for the specified 30 days after suspension/removal, then clean it up.

**Rationale**: Existing `IntegrationAuthentication` supplies encryption and token refresh patterns, but a dedicated model can express per-user table ownership and the special 30-day suspended/deleted-author lifecycle without changing unrelated integrations.

**Alternatives considered**: Reuse generic integrations authentication (simpler initially, but mismatched owner and lifecycle semantics); request broader Google account scopes (unneeded for read-only Sheets access); store tokens in block configuration (exposes credentials to document readers and exports).

### 6. Resolve personalized results safely for anonymous shares

**Decision**: For a connection configured to send the viewing member identity, refresh and cache only under that member's identity. A public share has no authenticated member identity, so it must not be served a snapshot generated for another member. It displays the non-personal cached result only if one exists; otherwise it shows a viewer-context-required/unavailable state with update metadata where safe. It never initiates an anonymous refresh.

**Rationale**: Prevents cross-viewer disclosure, as required by FR-004 and the spec's identity-isolation assumption. A public visitor cannot represent the identity needed to produce an isolated result.

**Alternatives considered**: Serve the last member's identity-specific snapshot to every share visitor (leaks personalized data); trigger a share-time request with an invented identity (incorrect source semantics and share-triggered network access).

### 7. Make preferences deployment-aware and enforce feature gating server-side

**Decision**: Add typed team preferences for private-network access and table enablement, defaulting private access on for self-hosted and off for cloud using `env.isCloudHosted`. Add an installation-level feature-disable setting and check both installation and team state in commands/routes, rather than hiding only the UI. Admin settings use existing team update flows.

**Rationale**: Implements both workspace and installation controls and honors the different deployment defaults without introducing a separate settings subsystem.

**Alternatives considered**: UI-only feature hiding (does not disable API access); one global constant for the network preference (cannot support workspace control); unconditional defaults (conflicts with the specified cloud/self-hosted policy).

### 8. Render static snapshots for export and preserve portable configuration

**Decision**: Keep the node configuration in JSON and Outline Markdown serialization. For HTML, PDF, and portable/common Markdown exports, resolve the latest stored result and render a static table (or explicit unavailable state). Outline-specific Markdown carries the configuration alongside a readable static representation so re-import restores the live block. JSON export naturally retains node configuration. Shared page rendering uses the same cache-only resolver.

**Rationale**: Separates portable configuration from changing query results and follows existing format-specific serializers and converter pathways.

**Alternatives considered**: Serialize only the source URL as Markdown (does not preserve configuration); serialize live data into every document revision (creates stale copies and unnecessary document writes); omit results in HTML/PDF/Markdown (fails FR-016).

## Resolved Design Questions

- **Request method**: GET only for the initial release; the inspector reports the actual method.
- **Per-viewer share result**: Anonymous visitors do not receive another member's personalized snapshot.
- **Cached result durability**: PostgreSQL is authoritative; Redis is coordination only.
- **Connection move behavior**: Existing table configuration retains its saved connection ID; collection scoping limits new picker choices, not existing uses.
- **Private destinations**: Apply the workspace preference in addition to existing outbound-IP validation; all redirects are revalidated.
- **Unknown response shapes and malformed CSV/JSON**: Return a bounded parse error to editors and retain the last successful result for readers.

## Risks and Mitigations

- An upstream source may change rows based on identity or hidden server state. Include identity in the cache key when identity is sent, and never serve that snapshot to another member or anonymous visitor.
- Secret material can appear in URL query parameters or error objects. Centralize secret-aware redaction before logging/presenting and keep raw upstream bodies out of normal logs.
- A user-controlled URL can target internal services or exploit redirects. Use the filtered fetch wrapper for every request and redirect, enforce the workspace private-destination setting, and cap time and streamed bytes.
- Request-equivalence needs stable normalization. Canonicalize URL, selected headers, auth credential version, parser/range options, and viewer identity before hashing; do not hash plaintext secrets into logs or return fingerprints to clients.
- Google authorization can outlive the user's normal account lifecycle. Keep explicit author-retention metadata, allow bulk reassignment, and clean encrypted tokens after the retention deadline.
- Static export must work when no result exists or its source has been removed. Render a deterministic status placeholder and do not fetch during export.
