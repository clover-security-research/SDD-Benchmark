# Research: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

This document resolves every open technical question raised while filling the Technical Context of [plan.md](./plan.md). Nobody was available to answer questions, so each decision below was made from the specification, the existing Outline codebase and the SCIM 2.0 RFCs (RFC 7643, RFC 7644), and is recorded with its rationale and the alternatives considered.

---

## R1. Where the SCIM endpoint lives and how it is mounted

- **Decision**: Implement the SCIM service in core as a separate Koa app at `server/routes/scim/`, mounted at `/scim/v2` in `server/services/web.ts` next to the existing `mount("/api", api)` and `mount("/mcp", mcp)` lines, before CSRF and CSP middleware. Base URL shown to admins: `${env.URL}/scim/v2`. One base URL serves all workspaces; the workspace is found from the bearer token (FR-004).
- **Rationale**: SCIM clients require RFC 7644 REST paths (`/Users/{id}`, `PATCH`, `DELETE`, `application/scim+json`), which do not fit the RPC-style `/api/*.method` router, its `POST`-only conventions, its error envelope or its CSRF handling. `server/routes/mcp/index.ts` already shows the pattern of a separate Koa app with its own authentication, body parser, rate limiter and error format mounted at the root. A single base URL also avoids exposing per-workspace URLs, which would reveal that a workspace exists (FR-004).
- **Alternatives considered**:
  - *Plugin under `plugins/directory-sync`*: `PluginManager` hooks only mount routers under `/api` (`Hook.API`), and the feature changes core models (`User`, `ExternalGroup`), policies, the authentication middleware's suspension handling and member settings. A plugin would still need all those core changes, so the split would add indirection without isolation.
  - *Per-workspace base URL (`https://<subdomain>/scim/v2`)*: breaks for custom domains and leaks workspace existence. Rejected.

## R2. Token format, storage, rotation and lookup

- **Decision**: Tokens are `ol_scim_` + 40 random base62 characters (≈238 bits), generated with `crypto.randomBytes`. Only `hash()` from `server/utils/crypto.ts` (SHA-256 hex, the same scheme `ApiKey` uses) is stored, in `directory_connections.tokenHash`, plus the last four characters (`tokenLast4`) for display. On rotation the current hash moves to `previousTokenHash` with `previousTokenExpiresAt = now + 1 hour`; a second rotation overwrites the previous slot, which ends the earlier grace period at once (spec edge case "Token rotation overlap"). Lookup is a single indexed query: `WHERE enabled AND (tokenHash = :h OR (previousTokenHash = :h AND previousTokenExpiresAt > now()))`, with unique partial indexes on both hash columns. Comparison is on the hash, so timing of string comparison does not reveal the token.
- **Rationale**: SHA-256 over a high-entropy random secret is non-reversible and fast enough for 50 requests/second per connection; bcrypt-style slow hashes are only needed for low-entropy passwords. Matches the existing `ApiKey` model, so reviewers already know the pattern.
- **Authorization on rotation (FR-024)**: When `allowAdminAssignment` is on, only workspace admins may generate or rotate the token; the policy `rotateToken` checks this so a directory manager cannot send `Admin` for themselves.
- **Alternatives considered**: Storing an encrypted token (`EncryptedField`) — reversible, violates FR-003. JWT tokens — cannot be revoked individually without a deny list, and expose claims. Rejected.

## R3. Authentication failure responses

- **Decision**: Missing, malformed, unknown, revoked or expired tokens, a disabled connection, a workspace that is suspended or not eligible (FR-001) all return the same `401` SCIM error `{"schemas":["urn:ietf:params:scim:api:messages:2.0:Error"],"status":"401","detail":"Authentication failed"}` with `WWW-Authenticate: Bearer`. Unauthenticated requests are logged only to server logs (spec Assumptions).
- **Rationale**: A single indistinguishable response does not reveal whether a workspace or connection exists (FR-004, spec edge case "Feature disabled or plan not eligible").

## R4. Rate limiting per connection

- **Decision**: A dedicated `RateLimiterRedis` instance (from `rate-limiter-flexible`, already used by `server/utils/RateLimiter.ts`) on `Redis.ephemeralClient` with `points: 50`, `duration: 1`, keyed by `scim:<directoryConnectionId>` so the current and previous token share one bucket. Applied after token authentication and before body processing. Over-limit requests receive `429` with a SCIM error body (`scimType` omitted, `detail: "Too many requests"`) and a `Retry-After` header in whole seconds; nothing is processed and no sync log entry is written for them (only a counter metric), so a flood cannot fill the log.
- **Rationale**: AGENTS.md requires `Redis.ephemeralClient` for rate limits. Keying by connection rather than token satisfies "counting current and previous token together, so rotation does not double the limit". SC-005 (≈4 req/s steady) stays far below the limit.
- **Alternatives considered**: Reusing the `rateLimiter()` middleware — it keys by user or IP and path, not by connection. Rejected.

## R5. Request context and audit actor for directory changes

- **Decision**: Add `AuthenticationType.Directory = "directory"` to `shared/types/auth.ts` and to the `events.authType` Postgres enum (migration). SCIM handlers run with a context built by `createContext({ authType: AuthenticationType.Directory, ip, transaction })` with no `auth.user`; every `Event` written for directory changes has `actorId = null`, `authType = "directory"` and `data.directoryConnectionId` plus `data.provider`. The audit-log presenter renders such events as "Directory sync (<IdP>)" (FR-043). Admin-side actions (enable/disable, token rotation, mapping changes, manager grants, workspace links) are ordinary `/api` calls and record the acting user as usual.
- **Rationale**: Existing commands and `updateWithCtx` already accept a context without a user (`actorId: user?.id || defaultAttributes.actorId`), so existing processors (`WebsocketsProcessor`, `CollaborationAuthorizationProcessor`, search, webhooks) receive the normal `users.*`/`groups.*` events. A dedicated auth type is queryable and distinguishes directory changes from admin changes without a fake "system user" row.
- **Alternatives considered**: A synthetic bot user per workspace — would appear in member lists and counts and would need to be excluded from every query. Rejected.

## R6. Suspension semantics and the effect on sessions, API keys and connected apps

- **Decision**:
  - Directory suspension sets `suspendedAt = now`, `suspendedById = null` and a new `users.suspendedByDirectory = true` via `user.updateWithCtx(ctx, …, { name: "suspend", data: { source: "directory" } })`, so the existing `users.suspend` event fans out unchanged: `WebsocketsProcessor` disconnects sockets, `CollaborationAuthorizationProcessor` disconnects collaboration sessions, and `authentication.ts` already rejects any request of a suspended user (cookie JWT, API key and OAuth access token paths all reach the `user.isSuspended` check). This meets FR-033 / SC-001 without deleting anything.
  - Re-deactivating an already suspended account is a no-op on `suspendedAt` (spec edge case "Repeated deactivation").
  - Reactivation (`active: true`) clears suspension only if `suspendedByDirectory` is true; an admin suspension (`suspendedById` set or `suspendedByDirectory` false) is left as is, and the SCIM response reports `active: false` (FR-018).
  - `users.activate` by an admin clears `suspendedByDirectory` too; `users.suspend` by an admin sets it to false and records `suspendedById` (so a later directory reactivation cannot lift it).
  - **Conflict with existing cleanup**: `UserSuspendedProcessor` destroys `OAuthAuthentication` rows and `UserDemotedProcessor` → `CleanupDemotedUserTask` destroys `ApiKey` rows on every `users.suspend`. FR-034 requires keys and authorizations to be kept so reactivation restores them. Both handlers will skip credential deletion when `event.data.source === "directory"`; webhook subscriptions created by the person are still disabled as today (they are an export channel and are not covered by FR-034). A new `DirectorySuspensionNoticeTask` collects the person's non-expired API keys and OAuth authorizations and emails workspace admins (FR-034).
- **Rationale**: Reuses the proven, already-tested suspension pipeline. Rejection is enforced at request time, so the 60-second bound holds even if a queue is delayed; only the websocket/collaboration disconnect depends on the queue, and it is processed within seconds in normal operation.
- **Alternatives considered**: Revoking keys (soft delete) and restoring them on reactivation — deleted `ApiKey` rows are paranoid and restoring them complicates `ApiKeyCleanupProcessor`; rejection by suspension check is simpler and already correct.

## R7. Last-admin protection

- **Decision**: Rely on the existing `User.checkRoleChange` `@BeforeUpdate` hook (advisory lock `users:<teamId>`, throws `ValidationError("At least one admin is required")`). The SCIM layer maps that error to `400` with `scimType: "mutability"` and a clear `detail`, and records a `lastAdminProtected` issue on the connection's `issues` list shown on the overview (spec US4-7, edge case "Workspace owner/last admin"). The role re-evaluation task catches the error per person, keeps Admin, and records the same issue instead of failing the batch.
- **Rationale**: One source of truth; concurrency already handled by the lock shared with deletion.

## R8. Role resolution and the "Directory may assign Admin" safeguard

- **Decision**: A pure helper `DirectoryRoleResolver.resolve({ explicitRole, mappedRoles, defaultRole, allowAdminAssignment })` in `server/utils/DirectoryRoleResolver.ts` implements FR-021/FR-024:
  1. explicit Outline role from the IdP (stored on the user as `directoryRole` so re-evaluation can respect it), else
  2. the highest-privileged role among mappings for directory groups the user is a member of (Admin > Member > Viewer > Guest, via `UserRoleHelper`), else
  3. the connection's `defaultRole`;
  4. if the result is `Admin` and `allowAdminAssignment` is false → `Member`, and the result carries `downgraded: true`, which the SCIM handler writes into the sync-log entry's `notes`.
- **Explicit role attribute**: Read from the enterprise-extension-free attribute `roles[]` (RFC 7643 §4.1.2, `primary` first, otherwise first value) whose `value` case-insensitively equals `admin`, `member`, `viewer` or `guest`. Unknown values are ignored (treated as "no explicit role"). This works with Okta, Entra ID, JumpCloud and OneLogin without custom schema extensions (FR-011); IdPs that never send `roles` fall through to group mappings and the default role.
- **Existing admin matched by email (spec edge case)**: if the account found by email is an Admin and `allowAdminAssignment` is false, the create returns `409`/`400` with a clear detail and the account is untouched.
- **Re-evaluation within one minute (FR-022)**: Mapping/default changes schedule `DirectoryRoleReevaluationTask` from `afterCommit` with non-fatal scheduling (AGENTS.md rule); the task pages through directory-managed users in batches of 500 and updates each changed role in its own short transaction with `updateWithCtx` (Directory context), so `users.promote/demote` events and cache invalidation fire. A deduplicating `jobId` per connection collapses bursts of edits. Group-membership pushes re-evaluate affected members inline within the same transaction (FR-010).
- **Policy (FR-024)**: Only admins can toggle `allowAdminAssignment`, map a group to Admin or set Admin as default; enforced in `server/policies/directoryConnection.ts` and re-checked in the route handlers against the submitted values.

## R9. Groups pushed by the directory

- **Decision**: Reuse `ExternalGroup` to link IdP groups to Outline `Group`s. Migration makes `external_groups.authenticationProviderId` nullable and adds `directoryConnectionId` (FK, `ON DELETE CASCADE`) with a check constraint that exactly one of the two is set and a unique index on `(directoryConnectionId, externalId)`. A SCIM group create always creates a **new** Outline group (the directory never adopts an existing group, FR-027); `Group.externalId` is left null so the existing case-insensitive team name uniqueness validator applies, and a collision returns SCIM `409 uniqueness` (spec edge case "Group name too long"). Names are truncated to `GroupValidation.maxNameLength` (255); the full name remains in the stored request body of the sync log.
- **Membership writes (FR-026)**: A `PATCH` with up to 1,000 `add`/`remove`/`replace` member operations runs in one transaction: resolve all `value`s to users of the connected workspace (unknown or foreign ids → whole request fails with `400 invalidValue`, nothing applied), then `GroupUser.bulkCreate`/`destroy` in bulk, emit `groups.add_user`/`groups.remove_user` events per changed member (AGENTS.md rule for downstream processors), and re-evaluate affected members' roles. Requests over 1,000 operations are refused with `400 tooMany`, advertised via `ServiceProviderConfig.bulk`/`patch` limits.
- **Locking in Outline (FR-027)**: `server/policies/group.ts` denies `update`, `addMember`/`removeMember` style abilities and `delete` for a group linked to an `ExternalGroup` whose `directoryConnectionId` belongs to an enabled connection. The client shows "Managed by <IdP>". When Directory sync is turned off, the policy stops matching (FR-044).
- **Delete**: `DELETE /Groups/{id}` destroys the Outline group (memberships cascade; collections/documents untouched), emitting `groups.delete` via the existing command path, inside a transaction loading the model with request context (AGENTS.md bulk-deletion rule).
- **Alternatives considered**: A new `directory_groups` table — duplicates `ExternalGroup`, and the existing groups UI already understands external links. Rejected.

## R10. Linked workspaces (FR-035 – FR-037)

- **Decision**: New `team_links` table: one row per pair, `teamId` (requester), `linkedTeamId`, `requestedById`, `acceptedById`, `acceptedAt`, unique on the unordered pair (`LEAST/GREATEST` expression index). Admin A creates a request by the other workspace's URL/subdomain; admins of B see pending requests in Directory sync settings and accept; either side deletes. Acceptance requires at least one shared `team_domains.name`; propagation re-checks the shared-domain condition at the time of each change so removing a domain silently stops propagation.
- **Propagation**: After the connected workspace's change commits, `DirectoryPropagationTask` (scheduled from `afterCommit`, non-fatal) finds accounts in accepted-linked workspaces with the same email (exact case-insensitive) and applies deactivation, reactivation and profile changes in each linked workspace's own transaction, honouring that workspace's FR-018 (admin suspensions), FR-023 (last admin) and FR-024 (no admin takeover: an Admin account in B is not suspended or re-emailed unless B allows admin assignment). Roles and groups are never propagated. Failures are recorded as issues on the originating connection, not returned to the IdP, and nothing about B is placed into A's SCIM responses or logs beyond the opaque fact that propagation ran (SC-008).
- **Linked-workspace ids (FR-037)**: `GET/PUT/PATCH /Users/{id}` resolve `id` first in the connected workspace; if not found and `id` belongs to an account in an accepted-linked workspace, resolve to the connected workspace's account with the same email; responses always describe the connected workspace's account. `DELETE` and list/filter lookups never cross workspaces (spec US8-5).
- **Rationale**: The spec rejects allowed domains alone as proof of ownership; mutual consent plus a shared domain is the minimum safe model until an organization object exists.
- **Alternatives considered**: Synchronous propagation inside the SCIM request — would lengthen IdP requests and couple failures across workspaces. Rejected in favour of async propagation, which still completes within seconds; SC-001 is measured for the connected workspace.

## R11. Welcome link (FR-029 – FR-032)

- **Decision**: A JWT signed with the user's `jwtSecret` (like the existing email sign-in and email-update tokens), with payload `{ id, type: "directory-welcome", connectionId, email, issuedAt }` and a 7-day expiry. Validity requires all of: signature valid, not expired, `user.directoryWelcomeIssuedAt` equal to `issuedAt` (so a newer link invalidates older ones), `email` equal to the current account email, account not suspended, and the connection still enabled. The token is multi-use (no Redis claim, unlike `getUserForEmailSigninToken`). New route `GET /auth/directory.welcome?token=…` in `server/routes/auth/` follows the email plugin pattern: `GET` responds with `ctx.redirectOnClient(…, "POST")` so link-scanning bots do not sign in, `POST` validates and calls `signIn(ctx, "directory", …)`, which sets the session cookie and redirects to the home page. It does not consult enabled authentication providers, so it works in SSO-only workspaces (FR-031). Failures redirect to `/?notice=directory-welcome-invalid`, which the login page renders as "This link is no longer valid. Sign in normally or contact your IT team."
- **Rotating the secret**: Suspension rotates nothing (it would also be redundant: the check reads current state). Admins can still invalidate all links by turning Directory sync off.
- **Rationale**: Uses existing primitives; per-user state (`directoryWelcomeIssuedAt`) gives "newer link invalidates older" without a new table.
- **Alternatives considered**: A `welcome_links` table with hashed random tokens — more storage and cleanup for no additional guarantee. Rejected.

## R12. Emails

- **Decision**: New template `server/emails/templates/DirectoryWelcomeEmail.tsx` (variants: `welcome` — subject "Welcome to <workspace>", and `emailChanged` — heading "Your Outline sign-in email changed"), sent through the existing `EmailTask` and the workspace's usual sender. New template `DirectorySuspensionNoticeEmail.tsx` sent to each active workspace admin listing the suspended person's API key names (with last four characters) and OAuth app names. Both are transactional, so they ignore notification subscriptions; the suspension notice's `beforeSend` reloads the recipient and returns false if they are no longer an active admin.
- **Rationale**: Matches the `BaseEmail` pattern; follows the AGENTS.md rule to re-check recipients in `beforeSend`.

## R13. Photo import

- **Decision**: When `photos[]` (primary first, else first) changes, schedule the existing `UploadUserAvatarTask` from `afterCommit` (same path SSO uses, with its size/type/SSRF safeguards via `requestFilteringAgent`). Failures leave the previous avatar and are logged; the SCIM request never fails because of a photo (FR-014).

## R14. Email changes and allowed domains

- **Decision**: Email is normalised (trim, lowercase). If the team has any `TeamDomain` rows, the domain must be one of them (FR-016) else `400 invalidValue`. Uniqueness within the workspace is checked case-insensitively; conflict → `409 uniqueness`. On success, the account email changes immediately (no confirmation link), `directoryWelcomeIssuedAt` is bumped and a `DirectoryWelcomeEmail` (`emailChanged` variant) goes to the new address (FR-015, FR-030). `userName` and the primary email must match case-insensitively, otherwise `400 invalidValue` (FR-013).

## R15. Sync log storage, redaction, filtering and export

- **Decision**: New `directory_sync_logs` table (see data-model). A Koa middleware wraps every **authenticated** SCIM request, captures method, path, query, status, duration, headers, parsed body and response body, and inserts the row **without awaiting** it in the response path (`void DirectorySyncLog.create(...).catch(err => Logger.error(...))`), so the IdP gets its response even if the write fails (spec edge case "Log write failure", FR-038).
  - **Redaction**: header names `authorization`, `cookie`, `proxy-authorization`, `x-api-key` and any header whose normalised name contains `token`, `secret` or `password` → `"[redacted]"`; in bodies, any key matching `password` (case-insensitive, ignoring `_`/`-`) at any depth, and `value` entries of PATCH operations whose `path` is `password` → `"[redacted]"`. Implemented as a pure, unit-tested `DirectoryLogRedactor` in `server/utils/`.
  - **Filtering (FR-039)**: columns `status`, `method`, `resourceType` (`Users`, `Groups`, `ServiceProviderConfig`, …) with a composite index `(directoryConnectionId, createdAt DESC)`, plus a `subjects text[]` column holding every email-like string, `userName`, `externalId`, path id and filter literal found in the request (lowercased), with a GIN index; the email/external-id filter is `subjects @> ARRAY[:term]`. This makes "anywhere in the request" exact and indexed instead of a full-text scan of JSON.
  - **Export (FR-040)**: `directorySyncLogs.export` streams the filtered entries (within retention) as a JSON array via the same presenter as the list, with `Content-Disposition: attachment`.
  - **Retention (FR-041)**: `CleanupDirectorySyncLogsTask` (`CronTask`, daily, partitioned) deletes rows older than 30 days, modelled on `CleanupWebhookDeliveriesTask`.
  - **Body size**: SCIM body parser limit 2 MB (enough for 1,000 members); stored bodies are capped at 256 KB each with a `truncated: true` marker to bound row size.

## R16. Cached list responses without stale reads (FR-042)

- **Decision**: Cache SCIM list responses in Redis (`Redis.ephemeralClient` via `CacheHelper`, TTL 10 minutes) under the key `scim:list:<teamId>:<version>:<sha256(normalised query)>`, where `version` comes from a new `directory_cache_versions(teamId PK, version bigint)` row that is incremented **inside the same transaction** as every change that can alter a SCIM representation: `User` changes to `name`, `email`, `avatarUrl`, `title`, `suspendedAt`, `directoryExternalId`, `directoryConnectionId`, `role`; `Group` create/update/destroy; `GroupUser` create/destroy (including bulk paths); `ExternalGroup` create/destroy. Each list request first reads `version` (one PK lookup) and then reads the cache or the database.
- **Why this is never stale**: a writer's increment commits atomically with its data. A reader that observes the old version either read old data before the commit (stored under the old key, never served after the commit because subsequent readers see the new version) or read new data (harmless). This holds for every source (SCIM, admin actions, SSO sign-in group sync, linked-workspace propagation) because it is implemented with model hooks and explicit calls in bulk paths, not in the SCIM layer — fixing the PRD §8.5 flaw noted in the spec.
- **Contention**: incrementing a dedicated per-team row (not the `teams` row) keeps lock scope tiny; the upsert takes a row lock until commit, serialising only writers of SCIM-visible fields in that team. Hot non-SCIM writes such as `lastActiveAt` do not bump.
- **Alternatives considered**: `afterCommit` Redis generation bump — leaves a window between commit and bump where stale cached entries are served. Cache key without team — leaks across workspaces. Both rejected per the spec Assumptions.
- **Sizing**: 9,000 users polled every 40 minutes ≈ 90 pages of 100 every 40 minutes; uncached each page is one indexed query with `LIMIT/OFFSET` on `(teamId, createdAt, id)` plus group membership lookup, well within 1 s p99 (SC-005). The cache mainly absorbs repeated identical `filter=userName eq` lookups.

## R17. Filters, paging and attributes

- **Decision**: A small hand-written parser in `server/scim/filter.ts` accepts exactly `attrPath eq "value"` for `userName`, `externalId`, `emails[type eq "work"].value`, `emails.value`, `displayName` (Groups), and `id`, case-insensitive attribute names and operator, with JSON string unescaping. Anything else (other operators, `and`/`or`, `not`, unknown attributes) returns `400 invalidFilter` (FR-008). `startIndex` is 1-based (default 1, values < 1 treated as 1), `count` default 100, max 200 (advertised in `ServiceProviderConfig.filter.maxResults`); beyond the end returns an empty `Resources` with correct `totalResults`. `attributes`/`excludedAttributes` are honoured for top-level attributes, `id` and `schemas` always returned. Group `members` are omitted from list responses when `excludedAttributes=members` (Entra ID/Okta send it).
- **Alternatives considered**: A general SCIM filter library (e.g. `scim2-parse-filter`) — would accept filters we then have to reject, and adds a dependency for five expressions. Rejected.

## R18. IdP compatibility quirks (FR-009, FR-011)

| Quirk | Handling |
|---|---|
| Okta string booleans (`"active": "False"`) | Zod preprocess: `"true"`/`"false"` (any case) → boolean, everywhere a boolean is expected, including PATCH values. |
| Okta "Sync password" | `password` attribute accepted on POST/PUT and PATCH, dropped before processing, redacted in logs. |
| Entra ID PATCH without `path`, value as object | Each key of `value` applied as if it were a separate `replace` with that path; keys like `name.givenName` and `urn:…:enterprise:2.0:User:…` handled; `op` case-insensitive (`Replace`, `Add`). |
| Entra ID `filter=userName eq "x"` pre-create lookup | Connected-workspace only (spec US8-5). |
| Entra ID `excludedAttributes=members` on groups | Supported (R17). |
| OneLogin emails without `type` | First email is primary if none is marked primary or typed `work`. |
| JumpCloud PUT for all changes including deactivation | PUT treated as full replace of supported attributes; omitted `active` defaults to `true` per RFC 7643 only for create, and to "unchanged" for PUT to avoid accidental reactivation. |
| Unknown attributes / extension schemas | Ignored, never rejected. |
| `Content-Type: application/json` instead of `application/scim+json` | Both accepted; responses use `application/scim+json`. |

## R19. Eligibility and configuration flags (FR-001)

- **Decision**:
  - New env var `DIRECTORY_SYNC_ENABLED` (boolean, default `true`) in `server/env.ts`, exposed to the client via the env presenter. When `false`, the settings page, API routes and `/scim/v2` all behave as if the feature does not exist (`404` for settings/API, `401` for SCIM).
  - New `PlanFeature.DirectorySync` in `shared/types/plans.ts`, included in Business and Enterprise via `Object.values(PlanFeature)`; self-hosted installs are always eligible (`!env.isCloudHosted || team.entitlements.includes(PlanFeature.DirectorySync)`).
  - Cloud rollout flag: env `DIRECTORY_SYNC_ROLLOUT_TEAM_IDS` (comma-separated; empty means everyone) evaluated only when `env.isCloudHosted`; removed at GA.
  - One helper `DirectorySyncHelper.isAvailable(team)` used by policies, SCIM authentication and the client env.
- **Rationale**: There is no generic feature-flag service in the codebase; env-based gates match existing patterns.

## R20. Directory manager permission (FR-002)

- **Decision**: New boolean column `users.directoryManager` (default false). Admins toggle it via `users.updateDirectoryManager` (`AuthenticationType.APP` only), recorded as an event with the acting admin. Policy `manage` on `DirectoryConnection` = `isTeamAdmin || (actor.directoryManager && actor.isMember-or-higher && !actor.isSuspended)`; guests and viewers cannot hold it (granting is refused). Nothing else in the policy layer looks at the flag, so it grants no other admin setting (FR-002, US3-7). Removing it takes effect on the next request because policies are evaluated per request.
- **Alternatives considered**: A new role — the spec explicitly says the workspace role must not change. `UserFlag` — designed for counters, not permissions. Rejected.

## R21. Member settings and "Managed by <IdP>"

- **Decision**: `presentUser` adds `directoryManaged: boolean`, `directoryProvider` (only when the viewer can manage the directory or is an admin — spec Assumption "badge for non-admins"), `directoryManager`, `title`, and `suspendedByDirectory`. Policies `update` (name/email), `promote`/`demote`/`updateRole` deny changes for directory-managed users while the connection is enabled; turning the connection off restores editability (FR-019, FR-044). The client `UsersTable`/`UserDialogs` show the badge and render controls read-only. The member list status shows "Suspended by <IdP>" with the time (US1).

## R22. Testing approach

- **Decision**: Vitest, collocated `*.test.ts` files (AGENTS.md). Server route tests use the existing `getTestServer()` helper and factories in `server/test/factories.ts` (adding `buildDirectoryConnection`, `buildDirectorySyncLog`, `buildTeamLink`). IdP compatibility is covered by recorded request fixtures per IdP (Okta, Entra ID, JumpCloud, OneLogin) replayed through the SCIM app in `server/routes/scim/compat.test.ts`. Concurrency-sensitive behaviour (last admin, cache versioning, group membership atomicity) uses separate transactions as AGENTS.md requires. Tests that mock modules start with `// @vitest-isolate true`.
