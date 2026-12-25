# Research: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves every open technical question for the plan. The spec had no `NEEDS CLARIFICATION` markers. The open points were questions about how the existing codebase works, plus places where the spec and the codebase disagree. The codebase was surveyed directly (server utilities, editor nodes, models, plugins, queues and routes). Each decision below records what was chosen, why, and what was rejected. Decisions that go against an explicit spec statement, or that need product sign-off, are marked **Needs confirmation**.

## Codebase facts that drive the decisions

- `server/utils/fetch.ts` wraps `node-fetch` and applies the vendored `requestFilteringAgent` (`server/utils/requestFilteringAgent/index.ts`). The `allowPrivateIPAddress` option controls private-address access. Timeouts, redirects and the proxy pre-flight already exist.
- `server/models/IntegrationAuthentication.ts` stores secrets with the `@Encrypted` decorator (`server/models/decorators/Encrypted.ts`) on `DataType.BLOB` columns.
- `server/utils/CacheHelper.ts` provides `getDataOrSet` with in-flight de-duplication. `server/utils/RedisPrefixHelper.ts` centralizes Redis key names. `Redis.ephemeralClient` (`server/storage/redis.ts`) is the required client for request-path caches, locks and rate limits (AGENTS.md).
- `server/middlewares/rateLimiter.ts` exposes `rateLimiter(RateLimiterStrategy.*)`. Routes such as `server/routes/api/accessRequests` already use `TwentyFivePerMinute`. A 20-per-minute strategy is needed (FR-050).
- `server/routes/api/cron/cron.ts` runs every `CronTask` for a period when called with `UTILS_SECRET`. Background refresh and cleanup use this mechanism, so no new scheduler is added.
- `server/models/Event.ts` plus `Event.create` / `Event.createFromContext` (used in `server/commands/*`) provide audit events.
- `shared/editor/nodes/` holds the node definitions (`Embed.tsx`, `Table.ts`, `ReactNode.ts`). `shared/editor/nodes/index.ts` registers them. The `/` menu lives in `app/editor/components/BlockMenu.tsx`.
- `plugins/google/` provides Google as an authentication provider (`plugins/google/server/auth/google.ts`). It does not provide a Sheets connection.
- `shared/types/plans.ts` defines `PlanFeature`. `shared/types/team.ts` defines `TeamPreference`. No general-purpose feature flag system was found (a search for `FeatureFlag` in `server`, `app` and `shared` returned nothing).
- The latest migrations are in `server/migrations/` (for example `20261128153744-remove-maintainer-approval-required.js`).
- `docs/ARCHITECTURE.md` describes the layout used by this plan.

## D-00: Constitution gate

**Decision**: No constitutional gate is enforced. `.specify/memory/constitution.md` is the unfilled template with placeholder principles. The repository rules in `AGENTS.md` are used as the gates in plan.md instead.

**Rationale**: The constitution has no ratified principles to check against. Inventing principles would be a guess and would bind future steps. `AGENTS.md` is the checked-in standard the repo actually enforces.

**Alternatives considered**: Filling the constitution with principles derived from `AGENTS.md`. Rejected, because amending the constitution is a governance act outside this step.

## D-01: Table configuration lives in the document content as a block node

**Decision**: A new ProseMirror block node `dataTable` stores configuration only: source type, connection ID, path, link URL, spreadsheet ID, range, author ID, columns with keys and labels, and refresh interval. The node is an atom with no content.

**Rationale**: Spec FR-007 requires configuration to flow through revision history, copy/paste, duplication, templates, collection moves and JSON/Markdown export and import. Storing it in document content gets all of these with the existing document pipeline. Moving a document between collections does not change the attributes (FR-008).

**Alternatives considered**: A separate `DataTable` table keyed by document ID. Rejected, because it would need its own copy, duplication, revision and export logic, and would break FR-007.

## D-02: Rows are cached in Postgres, not Redis

**Decision**: A new model `DataTableResult` (table `data_table_results`) holds the latest rows, status, `fetchedAt`, error message and inspector record for each `(sourceKey, readerKey)`. A unique index on `(sourceKey, readerKey)` enforces one row per source identity and reader.

**Rationale**: The spec requires results to survive restarts, to be kept for 30 days after a connection is removed (FR-006, US6-4), and to be inspected later (FR-039). Redis TTLs cannot express "keep the last result for 30 days, then drop it." Postgres does, and a single indexed lookup meets SC-002 and SC-003. The 5,000-row cap and 10 MB response cap bound row size.

**Alternatives considered**:
- Redis with a 30-day TTL. Rejected: it is not durable across cache eviction, and the inspector data would also live there.
- A JSON file store in object storage. Rejected: adds an external dependency and latency to the document-open path.

## D-03: Connections are a Postgres model with an encrypted secret

**Decision**: A new model `DataConnection` (table `data_connections`) stores: team ID, name, base URL, sign-in type (`none`, `bearer`, `apiKeyHeader`, `apiKeyQuery`, `basic`), `sendReaderIdentity`, collection IDs (null means all collections), created-by user ID, and an `@Encrypted` secret BLOB. Secret replacement is a separate write path. Presenters never include the secret.

**Rationale**: Matches the existing `IntegrationAuthentication` pattern (FR-002, SC-008). Admin-only access is enforced in `server/policies/dataConnection.ts`.

**Alternatives considered**: Storing connections in `Integration` with a new `IntegrationType`. Rejected, because `Integration` is tied to collections and event subscriptions, and its presenter path is already used by many clients.

## D-04: Google Sheets access uses a per-member account model

**Decision**: A new model `UserGoogleAccount` (table `user_google_accounts`) with `userId`, `teamId`, an `@Encrypted` refresh token, granted scopes, and `revokedAt`. It is created by a Sheets connection flow that reuses the Google OAuth client from `plugins/google` and adds the read-only `https://www.googleapis.com/auth/spreadsheets.readonly` scope.

**Rationale**: Sheets authorship (FR-026 to FR-029) is personal. Offboarding (FR-045) must revoke one member's access without touching team integrations. Keeping a separate model makes that a single-row operation.

**Alternatives considered**: Reusing `IntegrationAuthentication`. Rejected: it is team-scoped, and mixing personal offboarding into it would change integration lifecycle (already recorded in plan.md Complexity Tracking).

## D-05: CSV parsing

**Decision**: Use an existing CSV parser if one is already in the dependency tree. If none is present, write a bounded RFC 4180 parser in `server/utils/dataTables/parseResponse.ts`, reading the stream with the 10 MB and 5,000-row limits. The implementer must check `yarn.lock` for an existing parser before adding one. Adding a dependency requires `yarn install` to update the lockfile.

**Rationale**: The repo already depends on many packages, so one may be present. The limits must be enforced while reading (AGENTS.md: "enforce limits while consuming data"), and a custom parser makes that easy to verify.

**Alternatives considered**: Adding a new dependency without checking. Rejected: it adds supply-chain surface for a small need.

**Outcome (T003)**: `@fast-csv/parse` is already a direct dependency (`package.json`) and is used by `server/converters/CsvConverter.ts`, so it is reused and no custom RFC 4180 parser is written. The 5,000-row and 10 MB limits are enforced while the stream is read in `server/utils/dataTables/parseResponse.ts`.

## D-06: Manual refresh versus "at most one request per interval" (SC-004)

**Decision**: "Refresh now" is honored for an editor, but it is coalesced. If a source identity already has a request in flight, the editor waits for that request. If a request for the same identity completed within the last 60 seconds, the existing result is returned without a new source request. Otherwise a new request is sent. Preview and refresh are also limited to 20 per minute per user (FR-050).

**Rationale**: FR-016 and US2-3 require that "Refresh now" changes the data. SC-004 and FR-021 require at most one request per identity per interval. Both cannot hold literally. The 60-second burst guard is a compromise that keeps manual refresh useful while bounding source load. It is a deviation from a literal reading of SC-004. **Needs confirmation** from product (see Open decisions).

**Alternatives considered**:
- Strictly one request per interval, even for manual refresh. Rejected: "Refresh now" would not refresh, which breaks FR-016.
- No burst guard. Rejected: thirty documents with a manual refresh button would produce thirty requests.

## D-07: Background refresh runs from the cron route over a viewed index

**Decision**: `RefreshDataTablesTask` is a `CronTask` (registered like the existing cron tasks) run from the existing cron route. It reads a Redis sorted set of source identities scored by last-viewed time, takes the members viewed in the last 7 days (FR-023), and refreshes each one whose result is older than its interval. Every read of a table result updates its score in the sorted set. Each due source is refreshed under a Redis single-flight lock. A reader who opens a document with a stale result gets the old rows immediately and an enqueued refresh (FR-020).

**Rationale**: Uses the existing scheduling and `Redis.ephemeralClient` mechanisms. Avoids a per-read database write. Background refresh is the only automatic source request (spec Assumptions).

**Alternatives considered**:
- A new long-running worker. Rejected: no existing pattern for it, and cron already exists.
- Refreshing every table regardless of views. Rejected: FR-023 limits it to recently viewed tables.

## D-08: Feature gating and the instance-wide switch

**Decision**: Two environment settings in `server/env.ts`:
- `DATA_TABLES_ENABLED` (default `false`): the operator's instance-wide switch (FR-049). When off, existing tables show cached results as static content, and preview, insert, refresh and new connections are refused.
- `DATA_TABLES_TEAM_IDS` (comma-separated, default empty): the design-partner allowlist (FR-051). An empty list with the feature enabled means all workspaces. The allowlist is removed at general availability.

**Rationale**: The codebase has no general feature flag system (see codebase facts). `PlanFeature` is for plan entitlements, which does not match design-partner access. Environment settings are the simplest mechanism that meets the spec, and they are easy to remove at GA.

**Alternatives considered**:
- A new `PlanFeature.DataTables`. Rejected: entitlements are plan-based, while the spec asks for a temporary rollout gate.
- A `TeamPreference` for each team. Rejected: it is user-visible and requires an admin action to join the beta.

## D-09: Markdown representation keeps configuration and the static table

**Decision**: Markdown export writes the latest cached result as a standard Markdown table (FR-035), followed by a fenced code block with the info string `outline-data-table` containing the JSON configuration (FR-007, FR-036). Markdown import prefers the fence when present and falls back to a plain table, which imports as an ordinary table. The fence carries no credentials and no secret.

**Rationale**: Markdown has no native construct for a live data block. The fence round-trips configuration, and the table keeps the export readable without Outline. The AGENTS.md rule for block serializers applies: the leading blank line is written separately, and parse/serialize/parse equality is tested inside lists and blockquotes.

**Alternatives considered**:
- Exporting only the table. Rejected: loses configuration (FR-007).
- Exporting only the configuration. Rejected: FR-035 requires the static table.

## D-10: "Reach internal services" default and storage

**Decision**: Store the setting as a team preference (`TeamPreference.DataTablesReachInternal`, stored with the existing team preferences). Its default depends on deployment: on for self-hosted, off for the cloud service (FR-048). The implementation must use the existing hosted-versus-self-hosted check. If none exists, add an explicit `DATA_TABLES_REACH_INTERNAL_DEFAULT` environment setting. Changes are audited (FR-046) and passed to `fetch` as `allowPrivateIPAddress`.

**Rationale**: Matches the spec default, keeps the setting in Settings → Data, and reuses the existing SSRF filter. The default is applied when the preference is unset.

**Alternatives considered**: A new global setting. Rejected: it must be per workspace.

**Outcome (T002)**: The repository already has a hosted-versus-self-hosted check, `env.isCloudHosted` (`server/env.ts`, true for `app.getoutline.com` and `app.outline.dev` URLs). The default is therefore `!env.isCloudHosted`, which is on for self-hosted and off for cloud when the team preference is unset. No `DATA_TABLES_REACH_INTERNAL_DEFAULT` environment setting is added.

## D-11: Offboarding stops Google fetches immediately

**Decision**: When a member is suspended or removed, `UserSuspendedProcessor` (and the removal path) calls `googleAccountDisconnecter`, which marks `UserGoogleAccount.revokedAt` and deletes the stored refresh token. Fetch checks that the author is an active member before calling Google, so it is refused even if the revocation has not yet run (SC-009). Sheets tables keep their last result for readers, and admins see them under "Needs a new owner."

**Rationale**: The spec's Assumptions section records that the PRD's 30-day continuation conflicts with G6, and that this choice needs product confirmation. Implementing immediate stop satisfies FR-045 and SC-009.

**Alternatives considered**: The PRD's 30-day continuation. Rejected per the spec's Assumptions.

## D-12: Reader identity keys results per reader

**Decision**: `readerKey` is `null` for tables without reader identity, so one result is shared by every reader of the same source identity. When `sendReaderIdentity` is on, `readerKey` is a keyed hash of the reader's user ID, so each reader's response is stored separately and never shared (FR-022). Per-reader rows expire 7 days after the reader's last view.

**Rationale**: Prevents leakage of viewer-dependent rows, such as on-call shifts, as the spec requires. Keyed hashing avoids storing the raw user ID in the key.

**Alternatives considered**: Sharing one result and relying on client filtering. Rejected: leaks rows the viewer should not have seen.

## D-13: Shared pages and exports read cached results only

**Decision**: The public share loader attaches the latest cached results for the document's tables, following the `server/presenters/share.ts` pattern, and never fetches. Missing results show "Data not loaded yet" (FR-034). HTML, PDF and Markdown exports render cached results as static tables through the existing export tasks (`ExportHTMLZipTask`, `ExportMarkdownZipTask`) and the HTML helper. JSON export keeps configuration only.

**Rationale**: Spec Scenario US7 and FR-034 forbid source requests from shares. Reusing the export tasks keeps the output consistent.

**Alternatives considered**: Fetching when a share is opened. Rejected by FR-034.

## D-14: Sorting and filtering are client-side only

**Decision**: Sorting and filtering state is local component state in the block view. It is never written to the document or sent to the source (FR-037).

**Rationale**: Matches the spec and avoids a document write on every sort.

**Alternatives considered**: Saving view state in node attributes. Rejected by FR-037.

## D-15: Inspector and cURL never include credential values

**Decision**: The fetch command stores the request record after redaction: the credential is replaced by a typed placeholder (`{header:Authorization}`, `{query:api_key}`, `{basic}`). `toCurl` renders the redacted record with `<YOUR_CREDENTIAL>` placeholders (FR-040, FR-041). Logs go through the existing log sanitization, which filters credential keys regardless of case, underscores or hyphens (AGENTS.md).

**Rationale**: The spec asks for full request visibility without showing secrets (Assumptions, SC-008). Redacting at storage time means no code path can leak an unredacted record.

**Alternatives considered**: Redacting only in the UI. Rejected: the database would still hold the raw credential in the record.

## Open decisions for product (not blocking the plan)

1. **D-06**: confirm the 60-second coalescing window for "Refresh now" against SC-004.
2. **D-11**: confirm immediate stop of Sheets refreshes on offboarding (already flagged in the spec).
3. **D-08**: confirm that the design-partner allowlist is acceptable in place of a plan entitlement.

These are recorded here so the user can redirect the plan without blocking the work.
