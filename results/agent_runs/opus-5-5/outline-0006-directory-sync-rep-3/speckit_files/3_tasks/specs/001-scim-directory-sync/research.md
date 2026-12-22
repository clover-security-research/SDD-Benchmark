# Research: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. Each entry records the decision, why it was chosen, and the alternatives that were rejected. No reviewer was available, so all decisions were taken by the planner and are recorded here for review.

The decisions are grounded in the current codebase. File references are project-relative.

---

## R1. Where the SCIM endpoint lives and how it is mounted

- **Decision**: Implement SCIM as core server code, not a plugin. Add a dedicated Koa app at `server/routes/scim/index.ts` and mount it in `server/services/web.ts` with `app.use(mount("/scim/v2", scim))`, next to `/api` and `/mcp`, **before** `attachCSRFToken()`, `csp()` and `/auth`. When the self-hosted kill switch is off (R13), the mount is skipped and `/scim/v2` falls through to the normal 404.
- **Rationale**: `Hook.API` plugin routers always mount under `/api` (`server/routes/api/index.ts:95-97`). There is no plugin hook for top-level routes. SCIM is a bearer-token protocol, so it must sit before CSRF middleware, as `/mcp` does. The feature also changes core models (`User`, `ExternalGroup`, `Event`), core policies and core commands. A plugin would only own a thin slice.
- **Alternatives considered**:
  - A new `Hook.Route` plugin hook. This adds framework surface for one caller.
  - Mounting under `/api/scim/v2`. The `/api` app applies `verifyCSRFToken`, the RPC `apiResponse` envelope and `apiErrorHandler`, and all three conflict with SCIM's response format.

## R2. Authenticating a workspace-level bearer token

- **Decision**: Add a new SCIM-only middleware, `server/routes/scim/middlewares/scimAuthentication.ts`. It does not change the shared `auth()` middleware. Tokens have the form `ol_scim_` plus 38 random base62 characters. The middleware stores only `hash(token)` (SHA-256, `server/utils/crypto.ts:30`) in `directory_connections.tokenHash`, plus a `previousTokenHash` with `previousTokenExpiresAt`. Lookup steps:
  1. Parse `Authorization: Bearer <token>`. If it is missing or malformed, return 401.
  2. Find the connection by `tokenHash = hash(token)`, or by `previousTokenHash = hash(token)` where `previousTokenExpiresAt > now()`.
  3. Require `connection.enabled` and a team that is not suspended or deleted. Otherwise return 401.
  4. Require the feature to be available for the team (R13). Otherwise return 403.
  5. Set `ctx.state.scim = { connection, team, tokenHash }` and build the request `Context` with `createContext({ authType: AuthenticationType.SCIM, transaction })`, with no user.

  `AuthenticationType` gains `SCIM = "scim"`. The `events.authType` column is already `varchar(255)`, so no migration is needed.
- **Rationale**: `validateAuthentication` (`server/middlewares/authentication.ts:168`) always resolves a `User` and requires `ctx.auth.user`. A workspace token has no user, and the spec says tokens belong to the connection, not to the person who generated them. Hash-only storage meets FR-004's "only a one-way fingerprint". The unique indexes on `tokenHash` and `previousTokenHash` keep lookups to O(1).
- **Alternatives considered**:
  - Reusing `ApiKey` owned by the generating user. Tokens would break when that user is suspended, which violates User Story 5 scenario 4. Tokens would also carry that user's role.
  - A synthetic "directory bot" `User` row per team. It appears in member lists and counts and needs special-casing everywhere, and the spec requires that directory actions have "no human actor".
  - Comparing hashes in constant time. This is not needed, because the lookup uses the hash as an index key. Timing reveals nothing usable about a 256-bit preimage.

## R3. Rate limiting (50 req/s per token) and the global limiter

- **Decision**: The SCIM app uses its own `rateLimiter({ duration: 1, requests: 50 })`-style limiter, keyed on `RateLimiter.identifierForCredential(token)` (`server/utils/RateLimiter.ts`). It uses the existing `RateLimiterRedis` on `Redis.ephemeralClient`, and the multiplier comes from `env.RATE_LIMITER_MULTIPLIER`. An exceeded limit returns SCIM `429` with `Retry-After`. `defaultRateLimiter()` (`server/middlewares/rateLimiter.ts:112`, applied to every service in `server/main.ts:79`) is changed to skip paths under `/scim/v2`.
- **Rationale**: The default limiter keys unknown token formats by IP, at 1,000 requests per 60 s. Entra bursts at 25 req/s, or 1,500 per minute, often from shared egress IPs, so the default limiter would fail sync cycles and violate SC-003. Keying on the credential gives exactly "per token" semantics. A rotated token and its predecessor have separate buckets, which is acceptable because the grace window is one hour.
- **Alternatives considered**: Adding the SCIM prefix to `getRateLimiterIdentifiers` and keeping the global limiter. The global per-minute budget would still clash with the 50/s limit and with bursts.

## R4. SCIM protocol implementation (parsing, filters, PATCH, errors)

- **Decision**: Hand-write a small SCIM layer in `server/utils/scim/`. No new dependency is added. It has these parts:
  - `ScimFilter.ts`: a strict parser for the five supported expressions. These are `userName eq "x"`, `externalId eq "x"`, `emails[type eq "work"].value eq "x"` and `id eq "x"` for users, and `displayName eq "x"`, `externalId eq "x"` and `id eq "x"` for groups. Attribute names are case-insensitive. Values are case-insensitive for `userName` and emails and exact for ids. Anything else throws `ScimError.invalidFilter`.
  - `ScimPatch.ts`: applies RFC 7644 §3.5.2 operations (`add`, `replace`, `remove`, case-insensitive) to a normalized resource. It accepts path-less operations with an object `value` (Entra), simple value-filter paths such as `emails[type eq "work"].value` and `members[value eq "id"]`, and extension URN-prefixed paths.
  - `ScimCoerce.ts`: normalizes IdP quirks. String booleans become booleans, a missing email `type` makes the first email primary, and `password` is dropped.
  - `ScimError.ts`: builds `urn:ietf:params:scim:api:messages:2.0:Error` bodies with `status` and `scimType`.
  - `ScimSchemas.ts`: static `ServiceProviderConfig`, `ResourceTypes` and `Schemas` documents.
  - `presentScimUser` and `presentScimGroup` in `server/presenters/scim/`.

  Request validation uses zod schemas in `server/routes/scim/schema.ts`. Unknown attributes are ignored with `.passthrough()` or stripping, rather than rejected.
- **Rationale**: Only a narrow subset of SCIM is required. A full SCIM library (e.g. `scim2-parse-filter`, `scimmy`) would accept filters the spec says must return `invalidFilter`, and would bring its own resource model. A strict hand-written parser for exactly the supported grammar is safer and fully testable.
- **Alternatives considered**: `scimmy` (a full SCIM server framework, whose data model conflicts with Sequelize models) and `scim2-parse-filter` (accepts the whole filter grammar).

## R5. Atomic writes and response-shows-final-state (FR-012)

- **Decision**: Every SCIM write runs inside one Sequelize transaction, opened by the existing `transaction()` middleware (`server/middlewares/transaction.ts`), with the request `Context` carrying it. The response is built by reloading the resource inside the same transaction after the command finishes. Side effects go through `afterCommit` (`server/storage/transaction.ts:18`). These cover emails, avatar import, cache-version bumps, propagation to linked workspaces and admin notices. Optional side effects use non-fatal scheduling (`scheduleOptional`), as AGENTS.md requires.
- **Rationale**: This matches existing route patterns and AGENTS.md ("Use transactions for multi-table operations"; "Schedule optional background work … from `afterCommit`").

## R6. Data model changes for people (external id, title, managed marker)

- **Decision**: Add these columns to `users`:
  - `externalId` (string, nullable), with a partial unique index `(teamId, externalId) WHERE externalId IS NOT NULL AND deletedAt IS NULL`.
  - `title` (string, nullable, max 255).
  - `directoryConnectionId` (UUID FK → `directory_connections`, nullable, ON DELETE SET NULL). This is the directory-managed marker.
  - `suspendedByDirectoryConnectionId` (UUID FK, nullable). It records "Suspended by <IdP>".
  - `isDirectoryManager` (boolean, default false). This is the per-person permission.

  "Directory-managed" is the computed value `directoryConnectionId IS NOT NULL AND connection.enabled`, so turning sync off makes accounts editable again without changing any account (FR-005). A functional index `(teamId, lower(email))` is added for the email-matching path.
- **Rationale**:
  - SCIM needs a stable per-workspace external identifier, which `UserAuthentication.providerId` is not (it belongs to an auth provider, and not every SCIM user has signed in).
  - A dedicated boolean column for the directory manager permission is queryable ("who can manage directory sync") and auditable.
  - `User.flags` is a numeric counter map documented as internal. `User.preferences` is user-writable through `users.update`, so it must never hold a permission.
- **Alternatives considered**:
  - A separate `directory_users` join table. This needs an extra join on every user presentation and policy check.
  - Storing the permission in `flags`. Rejected for the reasons above.

## R7. Email uniqueness and case-insensitive matching

- **Decision**: SCIM stores emails lowercased. All SCIM lookups use `lower(email) = lower(:email)` within `teamId`. Creation and email changes take a transaction-scoped advisory lock keyed on `(teamId, lower(email))` before checking existence. This uses `pg_advisory_xact_lock(hashtext(...))` through a small helper next to `server/storage/LockHelper.ts`. A conflict returns SCIM 409 `uniqueness`.
- **Rationale**: `users` has no unique index on email, only the btree `users_email`, and existing data may contain historic case-variant duplicates. A unique index migration could fail on existing installs. The advisory lock serializes concurrent creates for the same address, which IdPs do on retries, without a schema constraint.
- **Alternatives considered**: A unique index on `(teamId, lower(email))`. This could fail the migration on existing data. It can be revisited with a data-cleanup migration later.

## R8. Groups: reusing `ExternalGroup`

- **Decision**: Extend `external_groups` as follows:
  - Make `authenticationProviderId` nullable.
  - Add `directoryConnectionId` (FK, nullable, ON DELETE CASCADE).
  - Add a CHECK constraint so that exactly one of the two is set.
  - Add a partial unique index `(directoryConnectionId, externalId) WHERE directoryConnectionId IS NOT NULL`.

  The SCIM group `id` is the Outline `Group.id`. The SCIM `externalId` is stored in `ExternalGroup.externalId`. The full display name is stored in `ExternalGroup.name` truncated to 255 and on `Group.name` truncated to 255; the untruncated original stays in the sync log.

  Group name uniqueness (`Group.isUniqueNameInTeam`) is scoped by `externalId`, so directory groups set `Group.externalId` to the SCIM external id, or to the group id when none is sent, just as `groupsSyncer` does today.

  Membership writes use one transaction. Removals and additions use `GroupUser.destroyWithCtx` and `createWithCtx` per item, so processors receive per-item `groups.add_user` and `groups.remove_user` events (AGENTS.md, bulk deletions). Users are loaded in one query (`id IN (...) AND teamId = :teamId`). Guests are skipped, matching `groupsSyncer` and `users.update_role`, which remove guests from groups.
- **Rationale**: The spec says "the existing link between an Outline group and an external group, extended to record which directory connection created it". The client already understands `Group.externalGroup` and `isExternallyManaged` (`app/models/Group.ts:62-78`).
- **Alternatives considered**: A separate `directory_groups` table. This would duplicate `ExternalGroup` and the client UI.

## R9. Read-only enforcement for directory-managed people and groups

- **Decision**: Enforce read-only state in server policies, which the client policies then reflect:
  - `server/policies/user.ts`: `promote` and `demote` are denied for directory-managed users. Name and email changes in `users.update` and `users.updateEmail` are rejected for directory-managed users, including self-edits, with `ValidationError("Managed by <IdP>")`. Admin `suspend` and `activate` remain allowed (spec edge case).
  - `server/policies/group.ts`: `update`, `delete` and membership changes are denied for groups whose `externalGroups` include an enabled directory connection.
  - Route-level checks in `server/routes/api/groups/groups.ts:294-310,504,572` cover the same cases.

  The SCIM commands bypass these policies because they act as the directory.
- **Rationale**: Policies drive both the server and the client (`usePolicy`), which gives one source of truth.

## R10. Directory actor in audit events

- **Decision**: SCIM changes produce ordinary model events (`users.create`, `users.update`, `users.suspend`, `users.activate`, `users.promote`, `users.demote`, `groups.*`) through `createWithCtx` and `updateWithCtx`, with:
  - `actorId: null`
  - `authType: "scim"`
  - `data.directory = { connectionId, provider }`

  This data is merged into the event through a new optional `Context.event.data` hook.

  `BaseEvent.actorId` in `server/types.ts:147` is widened to `string | null`. Each processor that subscribes to these event names is audited for null handling. `tsc` lists every affected site.

  New management events carry the acting person:
  - `directorySync.enable`, `directorySync.disable`, `directorySync.update`, `directorySync.rotateToken`, `directorySync.mappingsUpdate`
  - `users.grantDirectoryManager`, `users.revokeDirectoryManager`
  - `teamLinks.create`, `teamLinks.confirm`, `teamLinks.delete`
- **Rationale**: `events.actorId` is already nullable in the database (`schema.sql:382-396`). FR-040 requires "no human actor" plus source identification. A bot user was rejected (R2).

## R11. Suspension, session revocation and integrations (FR-018–FR-020)

- **Decision**: A new command, `directoryUserSuspender(ctx, { user, connection })`, does the following:
  1. Sets `suspendedAt`, `suspendedById = null` and `suspendedByDirectoryConnectionId` through `updateWithCtx(..., { name: "suspend" })`. This reuses the existing `users.suspend` pipeline:
     - `WebsocketsProcessor` disconnects sockets.
     - `CollaborationAuthorizationProcessor` invalidates live editing.
     - `UserSuspendedProcessor` destroys OAuth authorizations.
     - `UserDemotedProcessor` schedules `CleanupDemotedUserTask`.
  2. Additionally calls `user.rotateJwtSecret({ transaction })`. All JWT-based sessions and welcome links are then cryptographically dead even before processors run.
  3. Before commit, collects the user's `ApiKey` and `OAuthAuthentication` rows (name and last4 or client name). After commit, it schedules a `DirectoryIntegrationsAffectedEmail` to workspace admins when the list is non-empty.

  API keys and OAuth tokens are rejected immediately by the existing `user.isSuspended` check (`server/middlewares/authentication.ts:290-297`). `directoryUserActivator` clears the suspension fields and sends the welcome email (R12).
- **Rationale**: This reuses well-tested pipelines. Rotating `jwtSecret` closes the gap where suspension does not rotate secrets today. Metric `scim.deprovision.duration` measures the time from request start to commit (SC-001).
- **Alternatives considered**: A 14-day API key handover. The spec rejects it.

## R12. Welcome sign-in link

- **Decision**: Add a new JWT type, `directory-welcome`, in `server/utils/jwt.ts`. It is signed with `user.jwtSecret` and carries `{ id, email, type, createdAt }`, with a 7-day expiry. Token creation is `User.getDirectoryWelcomeToken()`. Verification in `getUserForDirectoryWelcomeToken(token)` requires all of the following:
  - The signature is valid against the current `jwtSecret` (directory suspension rotates it).
  - The token is not expired.
  - `user.isSuspended === false`.
  - The token `email` equals the current email (lowercased).
  - The user has **never completed a regular sign-in**: `lastSignedInAt IS NULL`, no `UserAuthentication`, and no passkeys.

  The token is not single-use, because FR-030 requires repeated use on several devices. There is no IP binding.

  The route is `GET /auth/directory.welcome?token=…`, in a new file `server/routes/auth/directoryWelcome.ts` registered in `server/routes/auth/index.ts`. It follows the email plugin's `follow=true` client-side redirect pattern so link prefetchers cannot act on it. On success it calls `signIn(ctx, "directory", { user, team, ... })` with a new option `recordSignIn: false`. That option still records a `users.signin` event with `service: "directory"` but leaves `lastSignedInAt` untouched, so the link keeps working until the first regular sign-in. On failure it redirects to `/` (the normal sign-in page) with `notice=welcome-link-expired`.

  The link deliberately bypasses `team.guestSignin` and the SSO-only setting (FR-030). For people who have signed in before, the welcome email button links to the team URL instead (FR-032).
- **Rationale**: This meets FR-030–FR-032 and the security narrowing in the spec's Assumptions. The `lastSignedInAt` signal is already maintained by `user.updateSignedIn` (`User.ts:527`) for every regular sign-in path (passport, email, passkeys).
- **Alternatives considered**:
  - Reusing the `email-signin` token. It is single-use, bound to the IP and valid for only 10 minutes.
  - A DB-stored link row. A stateless JWT bound to `jwtSecret` and email already gives every required invalidation.

## R13. Feature availability (plans, staged rollout, self-hosted switch)

- **Decision**:
  - **Self-hosted**: a new env var `DIRECTORY_SYNC_ENABLED` (`@IsOptional() @IsBoolean()`, default `true`, `@Public` so the client can hide UI) in `server/env.ts`. When it is false, the `/scim/v2` mount is skipped, `directorySync.*` RPC routes return 404, and the settings UI is hidden.
  - **Cloud** (`env.isCloudHosted`): a new `PlanFeature.DirectorySync` in `shared/types/plans.ts`, included for Business and Enterprise in `shared/utils/PlanHelper.ts`. Until GA, the team must also have the hidden `TeamFlag.DirectorySyncPreview` (`server/models/Team.ts:66`), set by staff. A new env var `DIRECTORY_SYNC_GA` (default `false`) lifts the flag requirement.
  - The single helper `DirectorySyncHelper.isAvailable(team)` encodes these rules and is used by policies, routes and the SCIM auth middleware. A plan downgrade gives SCIM 403 and leaves accounts unchanged.
- **Rationale**: These mechanisms already exist: env switches, `TeamFlag`, `PlanFeature`/`teamHasEntitlement`. There is no feature-flag system to reuse (research finding). On self-hosted, `Team.plan` is always Community, so plan gating must apply only on cloud.

## R14. List-response cache (FR-042, SC-003)

- **Decision**: Use `Redis.ephemeralClient` (AGENTS.md) with versioned keys:
  - Version key: `scim:ver:{teamId}:{users|groups}`, an integer incremented with `INCR`.
  - Entry key: `scim:list:{teamId}:{resource}:{version}:{sha256(normalized filter, startIndex, count, attributes)}`, 30-second TTL.
  - A read gets the version, then the entry. On a miss it computes the result and writes it with `SET EX`.
  - Version bumps run in `afterCommit` hooks on `User` (save, destroy, bulk update), `Group`, `GroupUser`, `ExternalGroup` and `TeamDomain` changes. This covers SCIM, SSO sign-in, admin actions and background tasks, so any change makes earlier entries unreachable at once.
  - Reads by id never use the cache.
  - Hits and misses are reported as `scim.list_cache.hit` and `scim.list_cache.miss`.

  Cache errors degrade to direct queries.
- **Rationale**: Versioned keys avoid `SCAN` deletion (`CacheHelper.clearData` uses SCAN+UNLINK on the default client, which is too slow for a hot path). The spec requires per-workspace keys and invalidation from any source.
- **Alternatives considered**: `CacheHelper.getDataOrSet` with prefix clearing. It runs on the wrong client for invalidation and needs a SCAN on each change.

## R15. Sync log storage, redaction and retention (FR-036–FR-039)

- **Decision**:
  - **Storage**: a new table `directory_sync_logs` (see [data-model.md](./data-model.md)).
  - **Writing without slowing the response**: the SCIM app's outermost middleware captures method, path, query, headers, raw parsed body, status, response body and duration. On `ctx.res` `finish` it calls `DirectorySyncLog.record(...)` fire-and-forget, catching and logging any error (`Logger.error`, with `Metrics.increment("scim.log.write_failed")`).
  - **Which requests are logged**: requests whose token resolves to a connection through the current or previous hash, including an expired previous hash and a disabled connection. These "name a valid connection" (User Story 6, scenario 1). Unauthenticated requests with unknown tokens are not attributable to a workspace and are only counted in metrics.
  - **Redaction**: `server/utils/scim/ScimLogRedactor.ts` runs before storing.
    - Headers: `authorization`, `cookie`, `set-cookie`, `proxy-authorization` and any header matching `SensitiveHeaderPattern` (`server/logging/sanitize.ts:28`) are replaced with `[Filtered]`.
    - Body: recursively, any key named `password` (case-insensitive), and any PATCH op whose `path` is `password` (or whose `value` object contains `password`), has its value replaced with `[Filtered]`.
    - Finally, any occurrence of the raw bearer token string anywhere in the serialized headers, query or bodies is replaced.
    - The existing `sanitize()` is **not** used. It filters `content`, `token` and `secret` keys and caps depth at 3, which would break "store everything else as received".
  - **Search**: on write, extract `searchTerms text[]`, a lowercased set of every email-shaped string, `userName`, `externalId` and id value found in the path, query and request body. This is indexed with GIN. The email or external-id filter uses `searchTerms @> ARRAY[lower(:term)]`. Status class, method and resource are separate indexed columns.
  - **Retention**: a new cron task, `CleanupDirectorySyncLogsTask` (`TaskInterval.Hour`, partition window as in `CleanupOldEventsTask`), deletes rows older than 30 days in batches.
- **Rationale**: Volume is high, about 324k requests per day for a 9,000-person Entra directory. Full-text `ILIKE` over JSON would not scale. An exact identifier match over an extracted array satisfies "email or external identifier found anywhere in the request". Batched hourly deletes keep table bloat bounded.
- **Alternatives considered**:
  - `pg_trgm` over the body text. This needs an extension, and the index is heavy.
  - Writing logs through a Bull task. That adds Redis round-trips and job overhead per request; direct asynchronous inserts are cheaper.

## R16. Role evaluation and Admin protection (FR-022–FR-025)

- **Decision**: `DirectoryRoleHelper.resolve({ explicitRole, mappedGroupIds, mappings, defaultRole })` is a pure function. It returns the explicit role, else the highest mapped role (using `UserRoleHelper` ordering, `shared/utils/UserRoleHelper.ts:76-84`), else the default role. Mappings whose group is soft-deleted are ignored.

  The command `directoryRoleApplier(ctx, { user, role, connection })` enforces two rules:
  - **Admin guard**: when `connection.allowAdminRole` is false, it refuses granting Admin, and refuses demoting, suspending or changing the email or name of a current Admin. Direct SCIM requests get SCIM 403 (`mutability` detail). Background re-evaluation skips the person and logs a warning in the audit events (`directorySync.roleSkipped`). A guard fires only when a protected field **actually changes**. Full-replace requests that repeat an Admin's current values succeed (JumpCloud sends full replacements).
  - **Last admin**: this is already enforced by `User.checkRoleChange` (`server/models/User.ts:762-802`). That hook throws `ValidationError("At least one admin is required")` under `LockHelper` and is mapped to SCIM 400 `invalidValue`.

  Re-evaluation after a mapping or default-role change runs `DirectoryRoleEvaluationTask` (afterCommit, `TaskPriority.High`, deduplicated per team via `jobId`). It handles batches of 500 users, each batch in its own transaction, so 10,000 users finish well within one minute (SC-009).

  Directory managers cannot choose Admin for a mapping or the default role unless `allowAdminRole` is on. Only admins can toggle it. This is validated server-side in `directorySync.update` and `directorySync.updateMappings`.
- **Rationale**: This matches the spec's narrowing ("directory managers are not admin-equivalent").

## R17. Cross-workspace links and propagation (FR-033–FR-035)

- **Decision**: A new table `team_links` holds one row per unordered pair `(teamId, linkedTeamId)` with `teamId < linkedTeamId`, plus `requestedByTeamId`, `requestedById`, `confirmedById` and `confirmedAt`. The lifecycle is:
  1. An admin of A calls `teamLinks.create { subdomain | url }`. This creates a pending link and reveals nothing about B beyond a generic success.
  2. An admin of B sees the incoming request in **Settings → Directory sync → Overview → Linked workspaces** and calls `teamLinks.confirm`.
  3. Either side can call `teamLinks.delete`.

  Directory managers are denied these actions by policy.

  Propagation runs in `PropagateDirectoryUserChangeTask` (scheduled afterCommit from the suspender, activator and profile updater, `TaskPriority.High`, 5 attempts). For each **confirmed** link whose other team lists the person's email domain in `allowedDomains`, it finds the account in that team by `lower(email)` and applies suspend, activate, or a name, email, title or photo change. The receiving team's Admin guard and last-admin protection apply. Events are recorded in the receiving team with `actorId: null`, `authType: "scim"`, and `data.directory.sourceTeamId`. Roles and groups never propagate.
- **Rationale**: This implements the spec's mutual opt-in. It is asynchronous so a slow or misconfigured linked workspace cannot fail or slow the source IdP's request. Retries keep deprovisioning reliable.
- **Alternatives considered**: Synchronous propagation inside the SCIM transaction. It would lock rows across teams, and a guard failure in a linked team would make the source team's request fail.

## R18. Email change notifications (FR-017, edge case)

- **Decision**: A directory email change uses `updateWithCtx(..., { email })`. The existing `UserUpdatedProcessor` then already sends `EmailUpdatedEmail` to the **previous** address. A new template, `DirectoryEmailChangedEmail` ("Your Outline sign-in email changed"), is scheduled afterCommit to the **new** address. Its button is a welcome sign-in link only when the person has never signed in (R12). Otherwise it links to the team URL. The email change also invalidates outstanding welcome links because the token's `email` claim no longer matches.
- **Rationale**: This reuses the existing old-address notice and prevents directory-driven account takeover.

## R19. Welcome email and the existing WelcomeEmail

- **Decision**: Add a new template, `DirectoryWelcomeEmail`, with a **Get started** button sent from the workspace's usual sender (`BaseEmail`). Its `beforeSend` reloads the user and refuses to send if the user is suspended or deleted. It is scheduled afterCommit by the provisioner (new account) and the activator (reactivation). The existing `UserCreatedProcessor` skips `users.create` for invited (never-active) users, so no duplicate welcome is sent.
- **Rationale**: This keeps the existing invite and welcome behavior untouched.

## R20. Observability (FR-041)

- **Decision**: Use `Metrics` (`server/logging/Metrics.ts`) for all measures:
  - `scim.request` increment with tags `{ status, provider, method, resource }`
  - `scim.request.duration` gauge (ms), with the same tags
  - `scim.list_cache.hit` and `scim.list_cache.miss`
  - `scim.deprovision.duration` gauge (ms from request receipt to commit)
  - `scim.rate_limited`
  - `scim.log.write_failed`
- **Rationale**: These are existing tools. The spec does not ask for a new backend.

## R21. Front end structure

- **Decision**: Build a core settings scene at `app/scenes/Settings/DirectorySync/`. It is registered in `app/hooks/useSettingsConfig.ts` (group "Workspace", after "Authentication") with `enabled: can.manageDirectorySync`. That team ability is true for admins and for directory managers when the feature is available. Tabs use link-mode `Tab` with extra routes in `app/routes/settings.tsx` (`/settings/directory-sync/:tab(token|roles|log)`), following the existing `groups/:id/members` pattern.

  Data comes from a new `DirectoryConnectionsStore` (single model `DirectoryConnection`) and a log fetched through `client.post("/directorySync.logs", …)` with `useTableRequest` (no store needed). Fetch deduplication uses `CoalescedFetch` (AGENTS.md).

  The toggle lives in `app/scenes/Settings/Authentication.tsx`, with a confirm-on-disable dialog modelled on `DisableGroupSyncDialog`. Other UI changes:
  - Member badges go in `app/scenes/Settings/components/UsersTable.tsx`.
  - The "Allow managing directory sync" action is added to `app/hooks/useUserMenuActions.ts` and `app/actions/definitions/users.tsx`.
  - The title is shown on the profile (`app/components/UserProfile` or equivalent).
- **Rationale**: Directory managers are not admins, so the page needs its own ability rather than `can.update`. The listed files are the existing extension points.

## R22. Testing strategy

- **Decision**: Use Vitest with collocated `*.test.ts` files (AGENTS.md):
  - Unit tests for the filter parser, PATCH applier, coercion, redactor, role resolver and cache keys.
  - Route tests for `server/routes/scim/*.test.ts` using the existing server test harness (`server/test/support`, factories in `server/test/factories.ts`). These use real Postgres and Redis.
  - IdP conformance fixtures: recorded request sequences for Okta, Entra, JumpCloud and OneLogin (string booleans, path-less PATCH, full-replace deactivation, emails without `type`, `password`), replayed in tests.
  - Task tests for role evaluation, propagation and log cleanup.
  - The real-app check (`verify-outline` skill) for the UI and the welcome link.

  Tests that use `vi.mock` start with `// @vitest-isolate true`.
- **Rationale**: These are existing conventions. SC-002 (IdP test suites) is validated manually before GA using the quickstart.

---

All NEEDS CLARIFICATION items from the Technical Context are resolved above.
