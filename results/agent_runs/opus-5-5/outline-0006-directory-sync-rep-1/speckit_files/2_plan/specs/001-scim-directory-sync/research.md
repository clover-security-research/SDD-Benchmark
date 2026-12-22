# Phase 0 Research: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No question could be put to a person. Every unknown from the Technical Context was resolved by reading the existing code and making a decision. Each decision lists its rationale and the alternatives considered.

## R1. Where the SCIM service lives and how it is mounted

- **Decision**: Implement the SCIM service in core at `server/routes/scim/` as a plain Koa + `koa-router` REST router, mounted in `server/services/web.ts` with `app.use(mount("/scim/v2", scim))` next to the `/api` and `/mcp` mounts, **before** `attachCSRFToken()` and `csp()`. The base URL shown to users is `${env.URL}/scim/v2` and is the same for every workspace (FR-001).
- **Rationale**: SCIM is resource-oriented REST (`GET /Users/{id}`, `PATCH`, `DELETE`), not Outline's RPC `POST /api/x.y` style, and IdPs require exact paths. `/api` routers add RPC conventions (POST-only, `{ data, policies }` envelopes, Outline error JSON) that conflict with SCIM. `/mcp` already shows a separately mounted non-RPC router. Bearer-only, cookie-free auth means CSRF does not apply.
- **Alternatives considered**: A plugin under `plugins/` (`Hook.API` only mounts under `/api`, and the feature needs core model columns on `users`, so it cannot be self-contained). A per-team base URL such as `/scim/v2/{teamId}` (rejected: the spec requires the token alone to determine the workspace, and a team id in the URL adds a second, spoofable selector).

## R2. Token format, storage and lookup

- **Decision**: Tokens are `ol_scim_` + 40 random characters (`randomString`), hashed with the existing `hash()` from `server/utils/crypto` (same as `ApiKey`). `directory_connections` stores `tokenHash`, `tokenLast4`, `previousTokenHash`, `previousTokenExpiresAt`. Lookup: `WHERE enabled AND (tokenHash = :h OR (previousTokenHash = :h AND previousTokenExpiresAt > now()))`, with unique partial indexes on both hash columns. **Generate token** moves the current hash to `previousTokenHash` with `previousTokenExpiresAt = now + 1h` (FR-032). **Revoke now** and **turning Directory Sync off** set all four columns to null (FR-032, FR-033).
- **Rationale**: Mirrors `ApiKey` (prefix for secret scanning, non-reversible storage). Two columns model "current + one previous" exactly and avoid an extra table and join on the hot path.
- **Alternatives considered**: A `directory_tokens` table with N rows (more flexible but unneeded, and harder to keep at "at most one previous"). Encrypted reversible storage via `@Encrypted` (rejected: FR-032 requires non-reversible).

## R3. Authentication, workspace confinement and cross-workspace safety

- **Decision**: A `scimAuthentication()` middleware parses `Authorization: Bearer`, resolves the connection (R2), loads its `team`, and refuses with SCIM `401` when the token is missing/unknown/expired, and `403` when the connection is disabled, the team is suspended or deleted, or the team is no longer entitled (R10). It sets `ctx.state.scim = { connection, team }`. Every query in SCIM commands is written with `teamId: team.id` and takes ids only from this context. Ids from path, filter or group member lists that are not UUIDs or not found in that team resolve to `404` (or `400 invalidValue` for member lists). The PRD's allowed-domain cross-workspace matching is **not** implemented (spec Assumptions).
- **Rationale**: FR-003, FR-026, SC-008. Centralizing `teamId` in a single context object makes it auditable, and the cross-workspace tests in quickstart check every route.
- **Alternatives considered**: Reusing `auth()` middleware (rejected: it resolves a *user*; SCIM has no acting user).

## R4. Rate limiting (50 req/s per token)

- **Decision**: A dedicated `RateLimiterRedis` (from `rate-limiter-flexible`, already a dependency) on `Redis.ephemeralClient` with `points: 50, duration: 1`, keyed `scim:{connectionId}:{tokenSlot}`, where the slot is `current` or `previous`. It runs after token resolution and before body parsing and transaction start, so a 429 never writes anything. Excess returns SCIM `429` with a `Retry-After` header (seconds, rounded up from `msBeforeNext`). An unreachable Redis falls back to the existing `RateLimiter.insuranceRateLimiter` pattern (log and allow).
- **Rationale**: FR-006 and AGENTS.md ("Use `Redis.ephemeralClient` for request-path … rate limits"). Keying per connection slot rather than raw token avoids storing token material in Redis.
- **Alternatives considered**: The global `rateLimiter()` middleware with a `RateLimiterStrategy` (its identifiers are IP/user/credential based and it throws Outline-format errors, not SCIM errors).

## R5. Caching of list/filter results

- **Decision**: **No cache.** `GET /Users?filter=…` and `GET /Groups?filter=…` always query PostgreSQL. A new concurrent functional index `users (teamId, lower(email))` serves `userName eq` / `emails…value eq`. A partial unique index `users (teamId, externalId) WHERE externalId IS NOT NULL` serves `externalId eq`. Group filters use `external_groups (directoryConnectionId, externalId)` and `(directoryConnectionId, lower(name))`.
- **Rationale**: FR-008 requires results that reflect every committed change from any source. The PRD's cache was unsafe (spec Assumptions). About 4 req/s with bursts of 25 on single-row indexed lookups is far below PostgreSQL capacity. SC-003 (p99 < 1 s) is met with index lookups. With no cache there is nothing to invalidate.
- **Alternatives considered**: A per-team Redis cache invalidated from `User`/`Group` hooks (correct but adds invalidation paths across SSO, admin actions and SCIM, and so a risk of stale reads, for no needed gain).

## R6. Filter grammar

- **Decision**: A small hand-written parser in `server/utils/scim/filter.ts` that accepts only `attr eq "value"` for the attributes in FR-002, case-insensitive attribute names and operator, double-quoted string values with JSON escapes, and the exact form `emails[type eq "work"].value eq "x"`. Anything else (including `and`/`or`, `sw`, `pr`) raises `ScimError(400, "invalidFilter")`. `userName`/email comparisons are case-insensitive (`lower()`); `externalId` and `id` are exact.
- **Rationale**: The supported set is tiny and fixed. A full RFC 7644 filter grammar library would accept far more than the spec allows and still need to be restricted.
- **Alternatives considered**: `scim2-parse-filter` or similar npm packages (new dependency, broader grammar than needed).

## R7. IdP quirks (FR-005)

- **Decision**: A normalization step in `server/routes/scim/schema.ts` (Zod 4, used by the existing `validate()` pattern) before commands run:
  - `active`: accept boolean or the strings `"true"`/`"false"` in any case (Okta).
  - PATCH `Operations[].op` case-insensitive (`Add`/`Replace`/`Remove`, Entra). If `path` is omitted, `value` must be an object whose keys are applied as attribute paths (Entra). Supported paths: `active`, `userName`, `externalId`, `displayName`, `name.givenName`, `name.familyName`, `name.formatted`, `title`, `emails[type eq "work"].value`, `photos[type eq "photo"].value`, the extension `urn:ietf:params:scim:schemas:extension:outline:2.0:User:role`, and for groups `displayName`, `externalId`, `members`, `members[value eq "id"]`.
  - `emails` without `type`: choose `primary: true`, else `type: "work"`, else the first (OneLogin).
  - Full `PUT` replaces mutable attributes; `active: false` in a PUT suspends (JumpCloud).
  - `password` is dropped during normalization and never passed further. The log redactor removes it independently (R9).
  - Unknown attributes are ignored (Zod `.passthrough()` on input, then picked).
- **Rationale**: Matches the spec's IdP-specific acceptance scenarios and SC-002 (validator suites).
- **Alternatives considered**: Per-IdP code paths keyed by the selected IdP (rejected: the IdP choice only sets help text and badge label, and the same request shapes can come from any IdP).

## R8. Transactions, atomicity and concurrency (FR-007)

- **Decision**: Each write request runs in one `sequelize.transaction`. Users: acquire `LockHelper.acquire(sequelize, "scim:user:{teamId}:{lower(email)}", transaction)` (advisory transaction lock, released at commit) before the email match and create/link, and lock the target row with `LOCK.NO_KEY_UPDATE` for updates. Groups: lock the `external_groups` row (`lock.of` the model) and resolve the full member list with one `User.findAll({ where: { teamId, id: ids } })`. If any id is missing, fail with `400` before any write. Then `GroupUser.bulkCreate`/`destroy` in the same transaction, chunked at 1,000. Side effects (welcome email, avatar upload, admin notifications, role reconcile) are scheduled with `afterCommit` + `scheduleOptional` (AGENTS.md).
- **Rationale**: Entra retries in-flight creates. The advisory lock on the normalized email makes "exactly one account" deterministic. The existing unique `(teamId, externalId)` index is a second line of defense that maps to `409 uniqueness`.
- **Alternatives considered**: Serializable isolation (retries and more aborts under IdP bursts); `findOrCreate` alone (races on case-variant emails without a functional unique index, and the existing data may already contain case duplicates, so a unique `lower(email)` index cannot be added safely).

## R9. Sync log storage and redaction (FR-036 to FR-040)

- **Decision**: A `directory_sync_logs` table (see data-model). A `scimRequestLogger()` middleware wraps the whole SCIM router (outermost, so 401/429/400 are captured). It captures the raw body text (`koa-body` or `ctx.request.rawBody` via `coaleseBody`-style buffering with a 1 MB limit). On `ctx.res` `finish` it calls `DirectorySyncLogHelper.record(...)` without `await` (errors are logged, never thrown) so logging does not delay the response. Redaction (`server/utils/scim/redact.ts`):
  - Headers: drop values of `authorization`, `cookie`, `set-cookie`, `proxy-authorization`, and any header whose normalized name (lowercase, `_`/`-` removed) contains `token`, `secret`, `key`, `password`, `auth` or `session`. Values become `"[REDACTED]"`.
  - Bodies: deep-walk parsed JSON and replace values of keys whose normalized name matches `password`, `secret`, `token`, `apikey`, `accesstoken`, `refreshtoken`, `clientsecret` or `credential`. This includes PATCH `Operations[].path == "password"` values and `value.password` in path-less ops. Unparseable bodies are stored as text after a regex pass that blanks `"password"\s*:\s*"…"`.
  - Response bodies are stored redacted the same way. They never contain tokens.
  The table stores `subjects text[]` (lowercased emails, `externalId`s, `userName`s and resource ids found in path, query and body) with a GIN index for the email/externalId filter. A `resource` column (`Users`, `Groups`, `ServiceProviderConfig`, …) and a `status` integer support the other filters. An entry is written only when the token resolved to a connection. Unknown-token requests produce only the structured server log line (FR-041), because they belong to no workspace.
- **Rationale**: Mirrors `WebhookDelivery` (JSONB request/response, cron cleanup). Fire-and-forget satisfies FR-036. Matching by normalized name follows the AGENTS.md log sanitization rule.
- **Alternatives considered**: Queueing log writes through Bull (adds Redis round trips and loses entries on queue failure; a direct insert after response is simpler). Full-text search over the JSON (slower, and less exact than the extracted `subjects`).

## R10. Plan gating, feature flag and self-hosted hide switch (FR-034)

- **Decision**:
  - Add `PlanFeature.DirectorySync = "directorySync"` in `shared/types/plans.ts`. Business and Enterprise get it automatically through `Object.values(PlanFeature)`. It is not added to Community, Standard or Legacy.
  - Entitlement helper `isDirectorySyncAvailable(team)` in `server/utils/directorySync.ts`: `env.DIRECTORY_SYNC_ENABLED && (!env.isCloudHosted || teamHasEntitlement(team, PlanFeature.DirectorySync))`.
  - New env `DIRECTORY_SYNC_ENABLED` (boolean, default `true`). Self-hosted installs can set it to `false` to hide the feature entirely (settings entries, routes return `404`). Cloud sets it to `false` until GA. This is the "feature flag until GA": the repository has no per-team feature-flag system, and adding one is out of scope.
  - The workspace on/off switch is the `directory_connections.enabled` column, shown as a toggle in **Settings → Authentication** (admin only).
- **Rationale**: Self-hosted needs "no configuration" (default true and no plan check off cloud). Cloud keeps plan gating via the existing entitlement mechanism.
- **Alternatives considered**: A `TeamPreference` for the on/off switch (rejected: the connection row already holds per-workspace state, and preferences are editable through `teams.update` by any admin, which would bypass the token revocation side effect of turning sync off).

## R11. Directory manager permission (FR-030, FR-031)

- **Decision**: A boolean column `users.canManageDirectory` (default `false`). Only admins can set it, through a new `users.updateDirectoryManager` RPC endpoint (`{ id, enabled }`). New policy abilities on `Team` in `server/policies/directoryConnection.ts`:
  - `manageDirectory`: `isDirectorySyncAvailable && (isTeamAdmin || actor.canManageDirectory) && !actor.isSuspended`, plus the connection being enabled for non-admins.
  - `administerDirectory` (enable/disable, manager grants, Admin mappings/default, "manage admins"): `isTeamAdmin` only.
  The client settings config shows **Directory sync** when `can.manageDirectory`. Directory managers see no other admin entries because those check `isTeamAdmin` already.
- **Rationale**: The actor is loaded on every request, so a column gives immediate revocation (scenario US4-2) with no extra query. It is a per-member grant, independent of role.
- **Alternatives considered**: A `directory_managers` join table (more general, but an extra join per policy check); the `flags` JSONB (documented as hidden internal flags, and awkward to query and index).

## R12. Role resolution and re-evaluation (FR-020 to FR-023)

- **Decision**: `DirectoryRoleHelper.resolve({ connection, explicitRole, groupExternalIds })` in `server/utils/directorySync.ts`. The order is: the extension `role` stored in `users.directoryRole`; else the highest mapped role among the person's directory-linked groups (`connection.roleMapping` keyed by IdP group `externalId`, with the display name kept for UI) using `Admin > Member > Viewer > Guest`; else `connection.defaultRole` (default `member`). Guests require `PlanFeature.Guests` like existing invites. If the team lacks it, `guest` resolves to `viewer`.
  - On every SCIM user and group write, affected users are resolved inline inside the transaction (so responses reflect the final state).
  - On mapping or default-role changes, schedule `DirectoryRoleReconcileTask` (`afterCommit`, `scheduleOptional`, with `jobId` debounce per connection). It pages through `users WHERE directoryConnectionId = :id` in batches of 500, each batch in its own transaction, and finishes well within 1 minute for 9,000 users (FR-021).
  - Admin protection: if `!connection.manageAdmins`, a request that would make anyone Admin, or that touches (links, modifies, demotes, suspends) a current admin, raises `ScimError(403, …)` with a message explaining the setting. In the reconcile task such users are skipped and logged. Validation in `directoryConnections.update` refuses Admin as a mapping or default role while `manageAdmins` is off, and refuses turning `manageAdmins` off while Admin mappings exist.
  - Last admin: reuse `User.checkRoleChange` (already takes `LockHelper` on `users:{teamId}` and throws `ValidationError("At least one admin is required")`). The SCIM error mapper turns it into a SCIM `400`/`mutability`-style error with a clear `detail` (FR-023).
- **Rationale**: Reuses the existing last-admin guard rather than duplicating it. Inline resolution satisfies FR-007. The task satisfies FR-021.
- **Alternatives considered**: Computing the role lazily at authentication time (would change role semantics across the app and break role-based queries).

## R13. Suspension, reactivation and access revocation (FR-014 to FR-018)

- **Decision**: SCIM deactivation calls `user.updateWithCtx(ctx, { suspendedAt: now, suspendedById: null, suspensionSource: "directory" }, { name: "suspend", data: { source: "scim", directoryConnectionId } })`. This emits the existing `users.suspend` event, which already:
  - rejects all API keys, OAuth tokens and session JWTs on next use (`authentication.ts` checks `user.isSuspended` for every auth type),
  - disconnects collaboration via `CollaborationAuthorizationProcessor` → `AuthenticationExtension.invalidate`,
  - deletes OAuth authentications via `UserSuspendedProcessor`,
  - signs out websockets via `WebsocketsProcessor`.
  The command also calls `user.rotateJwtSecret` in the same transaction, so already issued web session JWTs cannot be revived by a later reactivation. Before suspending, the command collects the user's `ApiKey` names/last4 and `OAuthAuthentication` client names. If any exist, it schedules `DirectoryAccessRevokedNotificationTask` (`afterCommit`) to email workspace admins (FR-017). `active: true` clears the suspension only when `suspensionSource === "directory"`. Otherwise it returns `active: false` unchanged (FR-015). Group memberships are never touched by suspension (FR-018). A welcome email is sent on reactivation (FR-027). SCIM `DELETE /Users/{id}` uses the same deactivation path (FR-014).
  - `UserSuspendedError` in `authentication.ts` currently looks up `suspendedById` for the admin email. For directory suspensions this is null, so no admin email is shown, which is acceptable.
- **Rationale**: SC-001 is met because enforcement is synchronous (DB flag checked on every request) and the collaboration disconnect is event-driven within seconds.
- **Alternatives considered**: Deleting API keys on suspension (irreversible; reactivation would not restore integrations, and the suspension flag already blocks them).

## R14. Welcome email and "Get started" link (FR-027 to FR-029)

- **Decision**: New template `server/emails/templates/DirectoryWelcomeEmail.tsx` (category: invitation, sender as other team emails). The **Get started** button links to `${team.url}/auth/directory.welcome?token=<jwt>`. The JWT has `type: "directory-welcome"`, `id: user.id`, `teamId`, and `expiresAt: now + 7d`, and is signed with the user's `jwtSecret` via a new `User#getDirectoryWelcomeToken()` next to the existing token helpers. The new handler in `server/routes/auth/` verifies signature, type, expiry, `teamId === ctx team` and `!user.isSuspended`, then **redirects** to `${team.url}/login?email=<email>` (prefill only, no session is created). Invalid, expired, suspended or wrong-workspace links redirect to `/login?notice=welcome-expired`, which shows a friendly message. The link is reusable and works on any device because it carries no session. Suspension rotates `jwtSecret` (R13), so outstanding links are invalidated at once (FR-029).
  - SSO linking on first sign-in already works for verified emails via `userProvisioner` (matches `lower(email)` in the team when `emailVerified === true`). Directory-created users are created with `lastActiveAt: null` and no `UserAuthentication`, which is the same shape as an invite, so first SSO sign-in links rather than duplicates (US2-8).
- **Rationale**: Meets the security-driven spec change: the link never bypasses sign-in policy.
- **Alternatives considered**: Reusing the magic sign-in email link (creates a session, which the spec forbids); storing a random token in a table (needs cleanup, and gives nothing JWT + rotation does not).

## R15. Email-change notifications (FR-013)

- **Decision**: New `DirectoryEmailChangedEmail` to the **new** address, with subject/heading "Your Outline sign-in email changed" (via `env.APP_NAME`; on default installs it reads "Outline"), containing the workspace URL only and no sign-in link. Reuse existing `EmailUpdatedEmail` for the **old** address. Both are scheduled `afterCommit`. Uniqueness: before update, check `lower(email)` within the team, excluding self, and return `409 uniqueness` on a conflict.
- **Rationale**: Reuses the existing security notice. Neither message is a credential.

## R16. Avatar import (FR-012)

- **Decision**: When `photos[type eq "photo"].value` changes, schedule the existing `UploadUserAvatarTask` (`afterCommit`, `scheduleOptional`) with `{ userId, avatarUrl }`. Only absolute `https:` URLs are accepted. Others are ignored and logged.
- **Rationale**: "The same way SSO avatars are imported" and no delay to the response. The task already applies the size limits and SSRF-safe fetch used for SSO.

## R17. Groups (FR-024, FR-025)

- **Decision**: Extend `external_groups`: make `authenticationProviderId` nullable, and add `directoryConnectionId` (FK, nullable, cascade), `displayName` (TEXT, full IdP name) and a check constraint so that exactly one of `authenticationProviderId`/`directoryConnectionId` is set. Add a unique index `(directoryConnectionId, externalId)` (where not null). A SCIM group's `id` is the `external_groups.id`. `POST /Groups` creates `Group` (name truncated to `GroupValidation.maxNameLength` = 255, `createdById` null) and the linked `ExternalGroup`. `displayName eq` matches `ExternalGroup.displayName` (full name). `DELETE /Groups/{id}` destroys the `Group` with request context (so `groups.delete` events and processors run) and the `ExternalGroup`. Outline-side protection: `group.update`, `group.add_user`, `group.remove_user` and `groupMemberships` policies deny when the group has a directory link (`Group.isDirectoryManaged` via an `externalGroups` include or a new `groups.directoryConnectionId` column). **Decision**: add `groups.directoryConnectionId` (nullable FK) for cheap policy checks.
  - `groups.createdById` is `NOT NULL` in the schema, so directory-created groups use the connection's `createdById` (the admin who created the connection) as the creator. The event has a null `actorId` and `data.source = "scim"`, so the audit trail still attributes the change to the directory.
- **Rationale**: Reuses the 1.13 external group model as the spec's "Directory group link" requires, while staying separate from SSO group sync (whose `groupsSyncer` must ignore directory-linked groups).
- **Alternatives considered**: A separate `directory_groups` table (duplicates the external group concept the spec asks to extend).

## R18. Events and observability (FR-009, FR-041)

- **Decision**: SCIM writes run with `createContext({ user: undefined, authType: null, ip: ctx.ip, transaction })`, so `Event.actorId` is null. They pass `data: { source: "scim", directoryConnectionId }` on every `updateWithCtx`/`createWithCtx`/`destroyWithCtx`. New event names: `directory_connections.create|update|token_generated|tokens_revoked|enable|disable` and `users.update_directory_manager`, recorded with the acting user. Server logging: one `Logger.info("http", "scim request", { method, path, status, durationMs, teamId, idp })` per request, with no headers or bodies. Metrics via `Metrics.increment("scim.requests", { status, idp })`, `Metrics.timing("scim.latency", ms)`, and `Metrics.timing("scim.deactivation_to_suspension", ms)` measured from request start to commit.
- **Rationale**: Existing `Logger`/`Metrics` wrappers. Event shape stays compatible with the audit log.

## R19. Frontend

- **Decision**: New scene `app/scenes/Settings/DirectorySync.tsx` with tabs **Overview**, **Setup**, **Roles**, **Log** (React functional components, styled-components, MobX). A new `DirectoryConnection` model and `DirectoryConnectionsStore`. Sync log entries are fetched with the paginated list pattern (`PaginatedList`) and not stored globally. Settings entry in `app/hooks/useSettingsConfig.ts` gated on `can.manageDirectory`. **Settings → Authentication** gains the admin-only toggle. **Settings → Members** (`UsersTable`, user menu) shows the "Managed by <IdP>" badge (admins and directory managers only), read-only role/name/email when `user.directoryManaged`, and an **Allow managing directory sync** menu action (admin only). Group settings show directory-created groups as read-only. `presentUser` adds `directoryManaged`, `directoryIdp` and `canManageDirectory` only when `includeDetails` and the viewer is an admin or directory manager (spec open question 2). The download is generated client-side from `directorySyncLogs.export` JSON (the server returns exactly the filtered, redacted entries in the on-screen shape).
- **Rationale**: Follows existing settings scene patterns (`ApiKeys.tsx`, `Authentication.tsx`, `Groups.tsx`).

## R20. Seat limits

- **Decision**: `userInviter` in this edition has no seat check. It applies the domain rule (`team.isDomainAllowed` for non-admin inviters) and the rule that guests cannot use a workspace domain (`team.isTeamDomain`). SCIM creation is performed by the workspace's own directory, so it skips the allowed-domain rule, as an admin invite does. It keeps the guest/team-domain rule: if the resolved role is Guest and the email is on a team domain, the role falls back to Viewer and a warning is written to the log entry. Any `ValidationError`/`PaymentRequiredError` thrown by model hooks that a cloud edition registers for seat limits is mapped by the SCIM error handler to `ScimError(403, detail)` with the original user-safe message. Billing is not changed.
- **Rationale**: Spec edge case "follows existing invite/seat behavior" without inventing seat logic the codebase does not have.
- **Alternatives considered**: Rejecting Guest-on-team-domain with `400` (would fail IdP pushes for mapping reasons the IdP cannot see).
