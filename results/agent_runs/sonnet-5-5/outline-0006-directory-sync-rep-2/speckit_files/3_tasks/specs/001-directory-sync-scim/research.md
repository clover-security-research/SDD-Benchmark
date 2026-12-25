# Research: Directory Sync (SCIM 2.0 Provisioning)

All Technical Context items were resolvable from the repository and spec; no `NEEDS CLARIFICATION` remain. Decisions made autonomously are marked **(assumed)**.

## R1. Where the SCIM service lives and how it is mounted

- **Decision**: A Koa sub-app in `server/routes/scim/`, mounted in `server/services/web.ts` as `mount("/scim/v2", scim)` beside `/api` and `/mcp`, before `attachCSRFToken()`.
- **Rationale**: Plugin `Hook.API` routers are mounted under `/api` (`server/routes/api/index.ts`), but FR-001 wants one SCIM base URL shared by all workspaces. `/mcp` is the precedent for a separate token-authenticated sub-app. IdPs send no cookies, so CSRF and session middleware must not apply.
- **Alternatives**: Plugin under `/api/scim` (rejected: wrong base URL, API-key auth coupling, CSRF verification); separate service/port (rejected: operational burden for self-hosters).

## R2. Token authentication and workspace resolution

- **Decision**: Tokens are `ol_dir_` + 38 random chars. Store only SHA-256 (`hash()` from `server/utils/crypto`) of current and previous token, plus `last4` for display. Lookup by hash on `DirectoryConnection` (unique index on both hash columns); the connection's `teamId` is the only workspace used for every query. Previous token valid while `previousTokenExpiresAt > now` (exactly one hour). Reject when `enabled=false`, when env disables the feature, or the workspace lacks the entitlement.
- **Rationale**: Mirrors `ApiKey` hashing; satisfies FR-003, FR-022, FR-026. Hash lookup is constant-cost and avoids timing leaks on comparison.
- **Alternatives**: JWT tokens (rejected: not revocable without state); encrypting tokens (rejected: must be non-recoverable).

## R3. Rate limit (50 req/s per token)

- **Decision**: Add a `RateLimiter` entry keyed by `RateLimiter.identifierForCredential(token)` with 50 points/1 s using the Redis limiter (insurance in-memory fallback already exists). On exceed return SCIM error `429` with `Retry-After`.
- **Rationale**: Reuses existing infrastructure; returns the SCIM envelope IdPs retry on.

## R4. SCIM protocol details

- **Decision**: Hand-written, small SCIM layer (no third-party SCIM library) with:
  - Strict filter parser accepting only `attr eq "value"` for `userName`, `externalId`, `emails.value` / `emails[type eq "work"].value`, `displayName` (groups), `id`; everything else → 400 `invalidFilter`.
  - PATCH normalizer producing one internal change-set from: path + value, path-less with object value (Entra), string booleans ("False"/"True"), `emails` without `type` (first is primary, OneLogin), valuePath forms for `emails[type eq "work"]`, and group `members` add/remove/replace.
  - PUT as full replacement (JumpCloud uses it for deactivation).
  - Discovery endpoints (`ServiceProviderConfig`, `ResourceTypes`, `Schemas`) generated from a single capability constant so they "describe exactly the supported capabilities" (bulk/sort/changePasswords/etag = unsupported; filter supported maxResults 100; patch supported).
  - Outline extension schema `urn:outline:params:scim:schemas:extension:1.0:User` carrying `role`.
  - Errors in `urn:ietf:params:scim:api:messages:2.0:Error` with `application/scim+json`.
- **Rationale**: The supported surface is tiny and the IdP quirks are the hard part; a library would need patching for every quirk. Pattern: Zod schemas for validation via `validate()`.
- **Alternatives**: `scim2-parse-filter` / `scim-patch` libraries (rejected: would add dependencies and still need quirk handling; bundle/audit cost).

## R5. User provisioning semantics

- **Decision**: `userProvisioner` command inside a transaction:
  1. Match by `lower(email)` within `teamId` (and by `externalId` for updates). Match → set `externalId`, `directoryConnectionId`; no duplicate; no welcome email if already active and not suspended-by-directory.
  2. No match → create with `role` from resolver, ignoring `team.allowedDomains` (explicit spec decision) and invite/signup toggles.
  3. Unique `(teamId, externalId)` partial index; duplicate create retry returns 409 `uniqueness` (or existing resource when `externalId` matches — **assumed**: return 409, per RFC 7644).
  4. `userName` must equal primary email (case-insensitive), else 400 `invalidValue`.
  5. `password` removed from the body before any use or logging (also in the log redactor).
  6. Photo via the existing `AvatarProcessor`/`UserCreatedProcessor` SSO avatar import path (set `avatarUrl`; processor downloads as for SSO).
- **Rationale**: Reuses `User.create`/`updateWithCtx` and hooks (last-admin guard in `User.checkRoleChange` already takes a team-level advisory lock and throws `ValidationError`, which the SCIM layer maps to 400 `mutability`/409 with a clear message).
- **Last admin**: reuse the existing `User` `BeforeUpdate` check rather than duplicating; add explicit test.

## R6. Suspension and credential revocation within 60 s

- **Decision**: `userSuspender` command (transaction): set `suspendedAt`, `suspendedById = null`, `suspendedByDirectory = true` (shows "Suspended by <IdP>"); rotate `jwtSecret` (invalidates session, collaboration and welcome tokens — all signed with it); soft-delete the user's `ApiKey` rows (record names for the admin notice); destroy `OAuthAuthentication` rows synchronously in the same transaction (the existing `UserSuspendedProcessor` does it asynchronously, kept as a backstop); emit `users.suspend` (existing `WebsocketsProcessor` disconnects sockets and `CollaborationAuthorizationProcessor` handles collaboration). After commit, schedule the admin email (once per suspension; no-op when already suspended).
- **Rationale**: Making revocation part of the commit removes the dependency on queue latency (SC-001). `jwtSecret` rotation is the existing session-invalidation mechanism (`rotateJwtSecret`).
- **Idempotency**: Deactivating an already-suspended user is a no-op without events or emails. `active: true` only unsuspends users where `suspendedByDirectory = true`; manual admin suspensions are untouched.
- **Alternatives**: Reuse `users.suspend` processors only (rejected: queued, API keys unhandled); 14-day handover (dropped per spec).

## R7. Roles and groups

- **Decision**: Pure function `resolveDirectoryRole({ explicitRole, groupIds, mapping, defaultRole })` implementing explicit > highest mapped > default, with order `admin > member > viewer > guest`. Mapping stored as JSONB array `[{ externalGroupId | groupName, role }]` on `DirectoryConnection` (keyed by the IdP group's `externalId`, falling back to display name **(assumed)**). Invoked on user create/update, on group membership change, and by `DirectoryRoleReevaluationTask` (queued from `afterCommit` when mapping/default role changes; processes users in batches, collects per-user failures, safe to retry).
- **Groups**: `groupProvisioner` creates `Group` rows with `directoryConnectionId` + `externalId`, truncating names to 255 chars; membership replace/add/remove executes in one transaction (all-or-nothing, ≤ 1,000 members; members must be users of the same workspace, otherwise 400 and rollback). Group name collisions with an existing manual group get a numeric suffix **(assumed)**.
- **Read-only**: policies `update`/`delete`/`addUser`/`removeUser` on `Group` and `updateRole`/`update` (name, email) on `User` return false when directory-managed; API presenters expose `directoryManaged` so the UI shows read-only state. Existing sign-in group sync (`groupsSyncer`) is untouched, but skips groups where `directoryConnectionId` is set.
- **Existing models reused**: `Group`, `GroupUser`, `ExternalGroup` (sign-in sync, left alone — SCIM groups are linked on `Group` directly because `ExternalGroup` requires an `authenticationProviderId`).

## R8. Directory manager permission

- **Decision**: Boolean `users.isDirectoryManager` (default false). New policy ability `manageDirectory` on `Team` = `admin || (isDirectoryManager && !suspended && same team)`; admin-only abilities: `toggleDirectory`, `grantDirectoryManager`, `mapAdminRole`. The permission is checked in `server/policies` only; it never alters `role`, so a manager stays a Member and every other admin policy stays false. Granting uses a dedicated `users.updateDirectoryManager` admin-only endpoint (not the generic role endpoint). Removal takes effect immediately because policies read the user from the DB on each request.
- **Rationale**: Smallest change preserving least privilege; avoids a generic permission system.

## R9. Welcome link ("Get started")

- **Decision**: Stateless JWT `type: "directory-welcome"` signed with the user's `jwtSecret`, 7-day expiry, claims `{ id, email, iat }`, multi-use. Route `GET /auth/directory.welcome?token=` verifies signature, expiry, `suspendedAt == null`, `claims.email === user.email` (so an email change invalidates it) and that no `UserAuthentication` was created/updated for the user after `iat` (first SSO sign-in revokes it **(assumed)**: uses `UserAuthentication.updatedAt`/`createdAt`; verify during implementation that sign-in touches the row, otherwise add a `lastSignedInAt` write). Success → `signIn(...)` standard session only → redirect `/home`. Failure → redirect to the normal sign-in page with an "expired link" notice. Suspension rotates `jwtSecret`, so suspension revokes automatically.
- **Rationale**: Satisfies FR-019 without new token state; works regardless of enabled sign-in methods because the route does not consult `team.*SigninEnabled`. Grants a normal session only (no elevated flags).
- **Rate limit**: `rateLimiter(RateLimiterStrategy.TenPerMinute)`-style on the route.
- **Alternatives**: Reuse `email-signin` token (rejected: single-use, IP-bound, 10 min, requires email sign-in enabled).

## R10. Emails

- **Decision**: New templates extending `BaseEmail`: `DirectoryWelcomeEmail` (also used for reactivation and, with different heading, for "Your Outline sign-in email changed"), `DirectoryEmailChangedOldAddressEmail` (informational, no button), `DirectoryAccessRevokedEmail` (to admins, lists revoked keys/authorizations). Each implements `beforeSend` (reload user, bail when suspended/missing; admin email bails when recipient is no longer an admin). Sending uses the existing `schedule()` from `afterCommit`; if SMTP is not configured the existing `BaseEmail` path logs and skips, never throws into the SCIM response.
- **Rationale**: Follows AGENTS.md email rule and existing `WelcomeEmail`/`EmailUpdatedEmail` conventions.

## R11. Sync log

- **Decision**: `DirectorySyncLog` row per authenticated request, written after the response is produced via `setImmediate`-style detached promise with `.catch(Logger.error)`; never awaited by the request, never throws. Fields: method, path, query, status, durationMs, redacted request headers, request body, response body (text, capped 64 KB with `truncated` flags), plus `searchTerms text[]` (emails, userNames, externalIds extracted from path/query/body before truncation) for the "anywhere in the request" filter (GIN index). Redactor removes `authorization`, `cookie`, `set-cookie`, any `password` key at any depth (case-insensitive), and any string equal to a known token. Retention: `CleanupDirectorySyncLogsTask` (daily) deletes > 30 days; list queries also filter `createdAt > now - 30d`.
- **Rationale**: Dedicated table, indexed `(teamId, createdAt desc)`; avoids reusing `Event` (wrong semantics, volume). Extracted `searchTerms` is cheaper and safer than ILIKE over bodies at 9,000-user polling volume.
- **Download**: `directory.logs.download` returns JSON of exactly the filtered, same-shape entries, capped at 10,000 entries per download **(assumed)** with `truncated` indicator.

## R12. Caching (FR-030, SC-004)

- **Decision**: `DirectoryCache` keeps a per-team integer version in Redis (`Redis.ephemeralClient`). Cached value key = `scim:list:{teamId}:{version}:{hash(resource,query)}`, TTL 60 s. Sequelize `AfterSave/AfterDestroy/AfterBulk*` hooks on `User`, `Group`, `GroupUser` bump the team version in `afterCommit`; thus in-app edits and directory edits both invalidate within one request round trip. Keys are namespaced by `teamId`, so no cross-workspace reads. Redis failure → bypass cache.
- **Rationale**: Version-bump invalidation is O(1) and handles filters/pagination without key enumeration. Reuses `CacheHelper`.
- **Alternatives**: Only TTL (rejected: stale > few seconds); per-key invalidation (rejected: unbounded key space).

## R13. Plans, flags and operator disablement

- **Decision**: `DIRECTORY_SYNC_ENABLED` env (default `true`; when false the settings entry, `directory.*` endpoints and `/scim/v2` return 404 and the client hides the page). Add `PlanFeature.DirectorySync`; `PlanHelper` grants it to Business/Enterprise on cloud and to all plans when `!env.isCloudHosted`. Design-partner flag: reuse the existing team/feature flag mechanism if present, otherwise a `directorySyncBeta` check on the plan helper **(assumed; cloud-only, out of scope for self-hosted)**.

## R14. Events and observability (FR-029)

- **Decision**: Extend `Event` handling with actorless events: `users.create|update|suspend|activate`, `groups.create|update|delete|add_user|remove_user` carry `data.source = "directory-sync"` and `actorId = null`. New `directoryConnections.create|update|token_generate|mapping_update` with the acting user. One structured `Logger.info("scim", {...})` line and `Metrics.increment("scim.request", {method, status})` + `Metrics.histogram` for duration per request. Audit-log UI tolerates null actor.
- **Rationale**: Existing processors (websocket, search, webhooks) keep working off the same events.

## R15. UI

- **Decision**: Settings page `app/scenes/Settings/DirectorySync/` registered in `useSettingsConfig` with `can.manageDirectory` gating (not admin-gated), so managers see only this page. MobX store + models follow `app/stores/BaseStore`/`app/models/base/Model` patterns. Token display one-time via the generate response only. Members settings (`Users.tsx` and the row components) show a "Managed by <IdP>" badge and disable edit actions using presenter fields `directoryManaged` / `directoryIdp`.

## Post-design Constitution re-check

Design artifacts introduce no new violations of the AGENTS.md gates listed in plan.md: routes are thin, all multi-table writes are transactional, background work is scheduled in `afterCommit` and non-fatal, credentials are hashed/redacted, workspace scoping is by the token's `teamId` everywhere. **PASS**.
