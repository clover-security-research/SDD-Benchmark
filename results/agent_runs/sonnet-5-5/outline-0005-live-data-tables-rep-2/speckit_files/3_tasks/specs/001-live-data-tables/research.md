# Research: Live Data Tables

No `NEEDS CLARIFICATION` markers remain. Decisions below were made without user input.

## R1. Outbound request safety
- **Decision**: Reuse `server/utils/fetch.ts` with `allowPrivateIPAddress` derived from the team's "Reach internal services" preference, pass `allowIPAddressList: []` (the instance `ALLOWED_PRIVATE_IP_ADDRESSES` list is not widened and does not override deny rules) and a `denyIPAddressList` for link-local (`169.254.0.0/16`, `fe80::/10`) and cloud metadata (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`). Redirects use `redirect: "manual"`; the fetcher re-validates each hop and rejects cross-host hops for connection tables (FR-017).
- **Rationale**: The vendored agent already resolves DNS and validates every address (including proxy pre-flight), so DNS-rebinding is covered; manual redirects are needed to strip credentials and apply host rules.
- **Alternatives**: Custom DNS checks (duplicates logic); relying on node-fetch auto-redirect (cannot control credentials).
- **Open check for implementation**: confirm deny list wins when `allowPrivateIPAddress` is true; add a test, and extend the agent if not.

## R2. "Reach internal services" default
- **Decision**: `TeamPreference.ReachInternalServices` is optional; effective value is the stored one, else `!env.isCloudHosted`. Change is admin-only through `teams.update` and emits an audit event (`teams.update` event with the changed preference).
- **Alternatives**: Env var only (spec requires per-workspace admin control).

## R3. Cache storage
- **Decision**: Persist results in Postgres `data_table_results` (rows as JSONB, max 5,000), keyed by SHA-256 of a canonical key; Redis holds a per-key fetch lock (`MutexLock`) and a "last viewed" marker. Postgres rather than Redis because the last good result must survive eviction (removed-source 30-day retention, share pages, exports) and rows can be ~MBs.
- **Key**: `teamId | sourceType | connectionId | normalized URL (path+query) | accept | (viewerId if reader identity) ` or `teamId | spreadsheetId | range | authorId`. Author is included for Sheets because access is per Google account.
- **Freshness**: `ttlSeconds` stored on the result as the minimum interval over tables that requested it (updated on view). Expired and viewed ≤7 days ago → refreshed by cron; manual-only tables never refresh in background.
- **Alternatives**: Redis-only (loses last-good on eviction); per-document cache (violates SC-005).

## R4. Table configuration in the document and identity
- **Decision**: New atom block node `data_table` with attributes listed in contracts/document-node.md. `tableId` is a UUID assigned by a `RepairPlugin` when missing or duplicated within the document; on paste/duplicate/template/import, server `DocumentHelper` helpers and client plugin regenerate ids (FR-007, edge cases). Table ids are not trusted for authorization.
- **Markdown**: export writes an HTML comment with base64 JSON config (no secrets exist in config) immediately before a static Markdown table of the latest result; the Markdown parser re-creates the node from the comment and drops the static table that follows. Without the comment (foreign Markdown) the table stays a normal table. JSON (ProseMirror) export keeps the node.
- **Alternatives**: Custom fenced block (not valid GFM elsewhere); config-less static table (loses FR-007).

## R5. Authorization at fetch time (FR-024/025)
- **Decision**: `resolveTable` takes `(document, tableConfig, actor?)`: loads the connection scoped by the document's `teamId`, ignores connection if missing/deleted → "Source removed" state. Availability (collection list) is checked only on insert/connection change, enforced by comparing the incoming document change's table configs against the stored document in the persistence path (`documents.update`, collaboration persistence) and by the preview/refresh endpoints. Existing unchanged tables are exempt.
- **Rationale**: Content arrives from Yjs, so the server cannot rely on the picker; diffing configs on save is the enforcement point. Implementation verifies where the collaboration `persistence` extension can reject or sanitize the change (to be decided in tasks; fallback: neutralize unauthorized new/changed connection attributes to a "not permitted" state on save).
- **Share access (FR-022)**: share endpoint loads the shared document tree, extracts table ids from its content, and only serves a table found in a document included in that share.

## R6. Google Sheets
- **Decision**: Add read-only scope `https://www.googleapis.com/auth/spreadsheets.readonly` as an incremental authorization from the existing Google plugin, stored as an `IntegrationAuthentication` row with a new `IntegrationService.GoogleSheets` per user (encrypted token/refresh token already supported). Reads call `sheets.googleapis.com` only, with the author's refreshed token (FR-019).
- **Change check (FR-026)**: when editor B changes spreadsheet/range, server performs a metadata/values probe with B's own Google token; failure → refused.
- **Offboarding (FR-028)**: a processor on `users.suspend`/`users.delete` marks the user's authored tables (found via results/config index `data_table_authors`) as "needs owner" and deletes/disables their GoogleSheets authentication so it is never used; admins list and bulk-reassign. Per-table config lives in documents, so discovery uses a denormalized `data_table_results.authorId` plus a scan of documents containing `data_table` nodes for the author (indexed through the existing document content search is not available; the scan is bounded to the team and runs only in the processor and on the admin list).
- **Alternatives**: Service account (readers need sheet sharing, contradicts spec); keep 30-day refresh (conflicts with G6, rejected in spec).

## R7. Reader identity (FR-006/020)
- **Decision**: Fetched only in the signed-in viewer's request (`dataTables.info` with `refresh` when stale); result key includes viewer id; background refresh skips these; share visitors and exports never read/write these keys.

## R8. Inspector and secrets (FR-029/030)
- **Decision**: Fetcher builds a snapshot in which header values for credential headers, `Authorization`, and any query parameter configured as the API key are replaced with `••••`; basic auth password and bearer tokens never enter snapshots. cURL builder uses the masked snapshot. Stored snapshots are masked before persistence. Response header values such as `Set-Cookie` are masked too.
- **Alternatives**: Show raw to admins (spec: never revealed to anyone).

## R9. Parsing
- **Decision**: JSON arrays picked by a JSON path of keys (e.g. `data.items`); CSV by streaming parse with row cap. Use an existing CSV parser dependency if present in `package.json` (to verify during tasks); otherwise add a small well-maintained one with `yarn`. Limits enforced while streaming the body (10 MB) per AGENTS.md.

## R10. Scheduling
- **Decision**: `RefreshDataTablesTask` as a `CronTask` (`TaskInterval.Minute` if available, else Hour with documented 5-minute granularity limit) selects expired results with `lastViewedAt > now - 7d`, enqueues `RefreshDataTableTask` per key, which takes a `MutexLock` and fetches. Enqueueing is non-fatal.
- **Note**: If the cron interval enum lacks minutes, 5-/15-minute freshness is served by on-view refresh (stale-while-revalidate) as the primary mechanism; cron is the fallback.

## R11. Feature gating
- **Decision**: No per-team feature-flag framework exists in the repository. Use `DATA_TABLES_ENABLED` (env, default true) exposed through `env`/public client env; GA gating is a deployment concern via the same switch. When false: no fetches, creation hidden, node renders unavailable placeholder with the last result.

## R12. Real-time and payloads
- **Decision**: Results are never in the Yjs document or document payloads (FR-032). Clients fetch `dataTables.info` per table with batching by document (`documentId` + `tableIds`). Realtime update of results is out of scope; client polls on interval while visible.
