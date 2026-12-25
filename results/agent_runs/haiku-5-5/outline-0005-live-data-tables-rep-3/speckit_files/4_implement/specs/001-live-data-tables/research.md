# Research: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each decision below was made without a stakeholder, as the spec's Assumptions section requires. Each one is a reasonable reading of the spec and the existing code, and each is listed for confirmation in design review.

## R-01: Where table configuration is stored

**Decision**: The table configuration is a block node (`dataTable`) in the document's ProseMirror content. Its attributes hold the source type, connection id, path or link, spreadsheet id and range, author id (Sheets), columns with labels, and refresh interval. Rows are not stored in the node.

**Rationale**: FR-008 and FR-038 require the configuration to be versioned with the document, to appear in revision history, to survive copy/paste, duplication, templates and JSON export, and to load with the document while results load separately. A node attribute gives all of that without a parallel store. Existing blocks (`embed`, `attachment`) already keep their configuration in node attributes.

**Alternatives considered**:
- A separate `data_tables` config table keyed by block id. Rejected: revision history, copy/paste and JSON import would each need custom sync, and the spec wants the table to travel with the document.
- Storing rows in the node. Rejected: FR-038 keeps documents small, and copies would duplicate results.

## R-02: Result store and sharing key

**Decision**: A `data_table_results` row per normalized request. The key is a SHA-256 hash over connection id, method, full URL with query string, non-secret headers, body, and for identity-dependent requests (FR-004) the reader's user id. Identity-dependent results carry a `identityUserId` and are never returned to other readers. Results store `rows` (JSONB, at most 5,000), `columns`, the masked request snapshot, the masked response metadata, the status, `lastSuccessAt`, `fetchedAt`, `expiresAt`, and `deletedAt`.

**Rationale**: FR-023 and SC-003 need one request per interval across documents and readers. Identical requests share a result (edge case: "Many documents show the same table"). FR-028 keeps the last known result after expiry, so `expiresAt` only controls when a refresh is due. FR-049 and the "Reader identity versus shared results" decision require per-reader identity results.

**Alternatives considered**:
- Redis-only cache. Rejected: FR-026 requires results to survive a cache clear and a restart.
- One result per table. Rejected: it multiplies source requests (SC-003).
- Storing rows in object storage (attachments). Rejected for the first release: 5,000 rows fit in a JSONB column bounded by the 10 MB source cap, and avoids a new file lifecycle. Revisit if rows grow.

## R-03: Refresh scheduling and coalescing

**Decision**:
- On view, the server returns the stored result immediately (FR-022). If the result is due (older than the shortest refresh interval among its tables, FR-024), the server queues a refresh through `server/commands/dataTableRefresh.ts`. The refresh takes a `MutexLock` on the request hash (`Redis.ephemeralClient`) so concurrent triggers coalesce to one source request.
- A `CronTask` (`server/queues/tasks/DataTablesRefreshCronTask.ts`) runs every minute and refreshes due results whose tables were viewed in the last 7 days (FR-025). Tables not viewed in that window refresh on their next view.
- Manual-only tables never refresh in the background (edge case), but fetch on first view when no result exists.

**Rationale**: FR-021 and FR-022 require the page not to wait on the source. A lock per request hash gives the at-most-one-request guarantee without a global queue. The existing `CronTask` base class and `MutexLock` are used elsewhere in the server.

**Alternatives considered**:
- Bull job per table. Rejected: thousands of tables would fan out, and the lock keyed by request hash is what enforces SC-003.
- Refreshing from the client. Rejected: readers must never cause a source request (FR-034), and the client cannot hold credentials.

## R-04: Outbound fetch engine and SSRF protection

**Decision**: A single module `server/utils/dataTables/fetchSource.ts` builds on `server/utils/fetch.ts`. It sets `timeout` to 15 s, streams the body and aborts when 10 MB is exceeded (FR-017), follows redirects up to 5 hops and strips credentials on any host or scheme change (FR-015), follows pagination links only on the connection origin (FR-014), and stops after 20 pages or 5,000 rows, setting a `rowsCut` flag (FR-016). `allowPrivateIPAddress` comes from the workspace **Reach internal services** setting (R-06), and `allowIPAddressList` continues to use `ALLOWED_PRIVATE_IP_ADDRESSES` (FR-050).

**Rationale**: `server/utils/fetch.ts` already validates each resolved address with the request-filtering agent and already blocks redirects to private addresses. Reusing it keeps one SSRF policy. The credential-stripping and origin rules sit above it because only the data-table module knows which credentials belong to a connection.

**Alternatives considered**:
- A new HTTP client. Rejected: it would bypass the existing SSRF filtering.
- Buffering then truncating. Rejected: FR-017 requires enforcing the limit while receiving.

## R-05: Parsing JSON and CSV

**Decision**: CSV is parsed with `@fast-csv/parse` (already in `package.json`), taking the first row as headers. Empty headers get generated names (`column_2`, and so on), and duplicates get suffixes so every column can be selected. JSON is parsed with `JSON.parse` on the bounded buffer. The editor selects the array with a JSON path limited to dot and bracket notation (`$.items`, `$.data.rows`), which is evaluated server-side.

**Rationale**: Reusing an existing parser avoids a new dependency. A small path evaluator covers the spec's examples. A full JSONPath library is not needed.

**Alternatives considered**: `jsonpath-plus` or a full JSONPath library. Rejected: more surface area than the spec requires.

## R-06: Reach internal services and the feature flag

**Decision**:
- **Reach internal services** is a team preference, `TeamPreference.DataTablesReachInternal`, in `shared/types/team.ts`. Its default is resolved at read time: `env.isCloudHosted` gives off, self-hosted gives on, and an explicit stored value overrides both (FR-050). Changing it is admin-only and emits an event (FR-054).
- The `dataTables` feature flag is a team flag, `TeamFlag.DataTables`, in `server/models/Team.ts`. Operators set it per workspace, as with `markedSafe`.
- `DATA_TABLES_ENABLED` is a new env setting in `server/env.ts`, default true. When false, the feature is hidden and no source requests are made (FR-056).

**Rationale**: Team preferences already hold admin-changeable workspace settings, and team flags already hold operator-set toggles. Each concern uses its existing mechanism.

**Alternatives considered**: An env-only setting for reach-internal. Rejected: the spec says workspace-wide and admin-controlled.

## R-07: Connections and secrets

**Decision**: `DataConnection` holds the name, base URL (`http` or `https`), auth type (none, bearer, header key, query key, basic), availability (all collections or a list), `sendReaderIdentity`, creator, and soft-delete. The secret is a `@Encrypted` column (existing decorator in `server/models/decorators/Encrypted.ts`). The presenter never returns the secret. Replacing a secret is a write-only field. Masking for the inspector, snapshots, cURL, exports, and logs uses one function in `server/utils/dataTables/request.ts`.

**Rationale**: FR-002 and SC-007 need encrypted storage and no re-display. `@Encrypted` is already used for user authentication tokens, so key management stays in one place.

**Alternatives considered**: A separate secrets store. Rejected: the repository already has an encryption-at-rest path that meets FR-002.

## R-08: Google Sheets authorship and reuse of the Google plugin

**Decision**:
- A member connects Google for Sheets from account integration settings. This reuses the Google plugin (`plugins/google/`) with an extra read-only scope (`https://www.googleapis.com/auth/spreadsheets.readonly`), requested only on a dedicated connect route, so ordinary sign-in is unchanged. The grant is stored in the existing `UserAuthentication` row, with the scope recorded in `scopes`.
- A Sheets table's `authorId` is the member whose `UserAuthentication` is used. Only that member's link is used to read the sheet.
- Any editor can change range, sheet, columns, and interval, and the author stays the same (FR-031). "Use my Google account" sets the author to the current editor (FR-032).
- When the author is suspended or removed, the refresh skips the table, and readers see the last result. Suspension and removal are handled by `UserSuspendedProcessor` and `UserDeletedProcessor`, which mark the table's index row as `authorLost`. Admins reassign in bulk under Settings → Data → **Needs a new owner** (FR-052, FR-053).

**Rationale**: The Google plugin already implements OAuth, token refresh, and `UserAuthentication` storage, so Sheets adds one scope and one route. Requesting the scope only on the dedicated route keeps sign-in consent unchanged.

**Alternatives considered**:
- Restricting Sheets authorship to admins. Rejected: FR-029 and FR-032 require member accounts.
- A second OAuth provider. Rejected: duplicates the Google plugin.

**Risk recorded**: Any editor can point a Sheets table at any spreadsheet its author can read (spec Assumptions). This is the PRD's intended behavior. Security review is required before the design-partner beta. The plan does not change this behavior.

## R-09: Public shares, document load and exports

**Decision**:
- Document load carries the table configuration with the document. Results load through a batched read endpoint (`dataTables.results`) keyed by table id, so documents stay small (FR-038).
- Public shares call only the batched read endpoint's share-scoped variant. It returns stored results and never queues a refresh (FR-034). Tables with no result return a "Data not loaded yet" state (FR-035). Identity-dependent results are not returned to anonymous visitors (FR-049).
- HTML, Markdown, and PDF exports run `DocumentHelper` export with a transform that replaces each `dataTable` node with a static table built from its last result (FR-036). JSON export keeps node attributes, so import resumes refreshing (FR-037). Markdown import produces static tables only.
- The Markdown serializer for the node follows the block-serializer rule: the leading blank line is written separately from the block opener, and list and blockquote prefixes apply to the opener.

**Rationale**: The export path already transforms nodes server-side for diagrams and embeds, so this follows an existing pattern. Keeping results off the document load keeps the 50 ms budget in SC-004.

**Alternatives considered**: Embedding results in document content. Rejected: it bloats documents and breaks FR-038.

## R-10: Editor node and slash command

**Decision**: `shared/editor/nodes/DataTable.tsx` is an atom block node. It uses `ReactNode` for the view, `sanitizeUrl` for any `href` or `src` written in `toDOM` (AGENTS security rule), and `RepairPlugin` for missing ids. Changes in `appendTransaction` are guarded with `isLocalDocChange`. The `/data` entry is added to `app/editor/menus/block.tsx`, offering "From a connection", "From a link", and "From Google Sheets" (FR-007).

**Rationale**: `Embed` and `Attachment` are the closest existing block nodes, so the pattern is established.

**Alternatives considered**: A plugin under `plugins/`. Rejected: the feature is core, and the spec makes the flag and env setting the gate, not a plugin install.

## R-11: Rate limits and audit events

**Decision**: Preview and refresh endpoints use the existing `rateLimiter` middleware with a per-user limit of 20 per minute (FR-051). Connection create, update, delete, and **Reach internal services** changes emit team or connection events through the existing `Event` union in `server/types.ts` (FR-054). Each fetch writes a structured log line with table id, source type, status, duration, size, row count, and cache hit or miss, with secrets masked (FR-055).

**Rationale**: Follows the existing middleware and event patterns.

## R-12: Testing strategy

**Decision**:
- Unit tests, co-located: `requestHash`, `request` masking, `curl`, `parse` (CSV headers, JSON array selection), `fetchSource` (redirect/credential stripping, pagination limits, 10 MB stream cap, timeout), `DataConnection` presenter, policy checks.
- Server integration tests for routes and commands against a local fixture HTTP server, with `// @vitest-isolate true` on any file that uses `vi.mock` or `vi.resetModules`.
- Editor tests for the node's parse, serialize, and parse round trip, including inside lists and blockquotes.
- End-to-end browser checks with the `verify-outline` skill for insert, reader view, share, and export.

**Rationale**: AGENTS.md testing rules and the spec's independent tests map to these layers.
