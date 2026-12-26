# Phase 0 Research: Directory Sync (SCIM 2.0 provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions, so every open point below was decided from the specification and from how this repository already works. Decisions that go beyond what the specification says are marked **(plan-level decision, confirm)**.

## Findings about the existing codebase

These facts were read from the code and shape the decisions that follow.

| Area | What exists today | Consequence |
|------|-------------------|-------------|
| Suspension | `server/middlewares/authentication.ts` and `server/utils/jwt.ts` refuse every session, API key and OAuth token when `user.isSuspended`. `users.suspend` only sets `suspendedAt`/`suspendedById`. `UserSuspendedProcessor` deletes OAuth authentications asynchronously. `WebsocketsProcessor` and `CollaborationAuthorizationProcessor` disconnect sockets on `users.suspend`. | Access stops as soon as `suspendedAt` commits. But the JWT secret is not rotated and API keys are not removed, so they would work again after reactivation. The spec forbids that (Story 1, scenario 5). |
| Last admin | `User.checkRoleChange` (`@BeforeUpdate`) takes the `users:{teamId}` advisory lock and throws `ValidationError("At least one admin is required")` on demotion or suspension of the last active admin. | FR-018 is already enforced at the model. The provisioning layer only has to translate the error. |
| Account matching | `userProvisioner` links an SSO identity to an existing account by email only when the provider reports the email as verified, and treats accounts with `lastActiveAt = null` as invited. | A provisioned, never-signed-in account behaves like an invite: the first SSO sign-in links to it (Story 2, scenario 5) with no new code in the sign-in path. |
| Groups | `groups.externalId` and the `external_groups` table already exist for sign-in-time group sync from an authentication provider (`groupsSyncer`, `PlanFeature.GroupSync`). Group names are unique per team, scoped by `externalId`. | A second, independent source of "external" groups is being added. It must not be confused with `external_groups`, which is keyed by authentication provider. |
| Guests | Guests cannot be group members (`groups.add_user`, `groupsSyncer`, and `users.update_role` removes memberships on demotion to Guest). Group memberships grant guests collection access in `Collection.accessibleIds`. | Role mapping "members of `Contractors` are Guests" cannot be stored only as `group_users` rows, see R13. |
| Events | `Model.insertEvent` writes `actorId` from `ctx.auth.user`, `authType` from `ctx.auth.type` (a `varchar` column), and `data`. `actorId` is nullable. For a user `create` with no actor it falls back to the created user's own id. | Directory changes can be recorded with no human actor, a new auth type and the connection id in `data`. The fallback must be skipped for directory creates. |
| Routing | `/api` is a POST-only RPC application with its own response envelope, error format and CSRF check. `/mcp` and `/oauth` are separate Koa applications mounted in `server/services/web.ts`. Plugins can only add RPC routers under `/api` (`Hook.API`). | SCIM needs REST verbs, `application/scim+json` and SCIM errors, so it is a separate mounted application like `/mcp`. |
| Rate limiting | `server/utils/RateLimiter.ts` wraps `rate-limiter-flexible` on `Redis.ephemeralClient`, keyed by path and identifier. | The same primitives serve per-token and per-source limits. |
| Plans | `PlanFeature` and `PlanHelper.features`: Business and Enterprise get `Object.values(PlanFeature)`. `Team.plan` returns `PlanHelper.defaultPlan` (Community) in this tree. | A new `PlanFeature.DirectorySync` is automatically in Business and Enterprise. Self-hosted availability cannot be decided by plan and needs its own rule (R21). |
| Avatars | `UploadUserAvatarTask` downloads through `attachmentCreator` with the avatar preset, which applies the outbound request filtering and image limits used for SSO avatars. | FR-013's "same safeguards" is met by scheduling that task. |
| Log sanitizing | `server/logging/sanitize.ts` filters sensitive keys in logged objects. | Useful as a model, but the sync log needs its own redactor with a visible marker and SCIM-specific rules (R14). |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | No ratified principles exist. Gates are taken from `AGENTS.md`, see plan.md. |

## Decisions

### R1. Where the feature lives

- **Decision**: Core application code, not a plugin. SCIM endpoints in `server/routes/scim/`, mounted at `/scim/v2` in `server/services/web.ts` next to `/mcp` (before CSRF token attachment). Management endpoints as RPC routes in `server/routes/api/directorySync/`. Settings UI in `app/scenes/Settings/DirectorySync.tsx`.
- **Rationale**: The feature changes `User`, `Group`, their policies, the member list and the audit trail. `AGENTS.md` requires models in `server/models/` and policies in `server/policies/`. The plugin hook set has no way to mount a non-RPC application.
- **Alternatives considered**: A `plugins/scim` plugin with a new `Hook` type for mounted applications: adds a plugin mechanism for a single consumer while most of the change would still be in core. Serving SCIM under `/api/scim.*`: IdPs require REST paths and verbs.

### R2. SCIM protocol implementation

- **Decision**: Hand-written handlers with zod schemas (the repository's validation library). No new dependency. The filter parser accepts only the five expressions of FR-002 with a small anchored grammar. Anything else returns `400 invalidFilter`.
- **Rationale**: The supported surface is small and fixed. A general filter-to-SQL library widens the query surface for no benefit and would have to be constrained back down to FR-002.
- **Alternatives considered**: `scimmy`, `scim2-parse-filter`, `scim-patch`: general-purpose, mutate plain objects rather than Sequelize models, and accept filters the spec says must be refused.

### R3. Provisioning token

- **Decision**: Token format `ol_scim_` followed by 38 random characters from `randomString` (`shared/random.ts`). Only the SHA-256 hash (`hash()` in `server/utils/crypto.ts`) and the last four characters are stored, on the connection row. Rotation moves the current hash to `previousTokenHash` with `previousTokenExpiresAt = now + 1 hour`. A second rotation inside the hour discards the older previous token. The plain value is returned once in the rotate response and never again. The token is accepted only in the `Authorization: Bearer` header.
- **Rationale**: Mirrors `ApiKey` (hash and `last4`). The token is high-entropy, so an unsalted fast hash with a unique-index lookup is appropriate. The prefix and length do not match `ApiKey.match` or `OAuthAuthentication.match`, so a provisioning token can never authenticate against `/api`, and an API key can never authenticate against `/scim/v2`.
- **Alternatives considered**: A separate `directory_tokens` table: more flexible, but the spec defines exactly "current and previous". Reusing `ApiKey` with a scope: an API key belongs to a user, so it would die with that user and could be created by any member.

### R4. Authentication, throttling and request limits on `/scim/v2`

- **Decision**: One `scimAuth` middleware:
  1. Refuse everything with `404` when the installation has the feature disabled (R21).
  2. Throttle by source IP before any lookup: more than 10 failed authentications per minute from one IP returns `429` with `Retry-After`. The counter is consumed only on failure.
  3. Look up the connection by token hash (current, or previous and not expired). Require the team's Directory sync switch to be on, the team not suspended and the feature available to the team.
  4. Any failure returns the same `401` SCIM error body with no workspace information.
  5. After success, apply 50 requests per second keyed on the token hash. Over the limit returns `429` with `Retry-After: 1`.
  - Limiters use `rate-limiter-flexible` on `Redis.ephemeralClient` and follow `env.RATE_LIMITER_ENABLED` like the existing ones.
  - The body parser accepts only JSON (`application/json`, `application/scim+json`), no multipart, with a 1 MB limit enforced while the body is read. Oversize returns `413`, malformed JSON `400 invalidSyntax`.
  - `count` is capped at 100. `startIndex` and `count` are validated as positive integers.
- **Rationale**: FR-003, FR-004, FR-009, Story 3 scenario 4, and the `AGENTS.md` rules on ephemeral Redis and enforcing limits while consuming data. 1 MB comfortably fits a 1,000-member group change (about 100 KB).
- **Alternatives considered**: The global `rateLimiter()` middleware: keyed on user or IP, and IdPs call from shared address pools.

### R5. Workspace isolation

- **Decision**: The connection resolved from the token is the only source of `teamId`. Handlers never read a team from the path, body, host or query. All reads and writes go through a small set of scoped loaders (`DirectoryUsers.find(teamId, id)`, `DirectoryGroups.find(teamId, connectionId, id)`), which add `teamId` to the `where` clause rather than checking after loading. A non-UUID id, an id from another team and an unknown id all produce the same `404` body. Member values in group requests are resolved with the same scoped loader, and a member that is not in the workspace is refused as an invalid value without revealing whether it exists elsewhere.
- **Rationale**: FR-004, SC-005 and spec decision 2. Putting the team in the query makes a missing check fail closed.
- **Alternatives considered**: Load by primary key then compare `teamId`: one forgotten comparison leaks or mutates another workspace.

### R6. No saved list answers in the first release

- **Decision**: Lists are always answered from the database. No cache is introduced.
- **Rationale**: FR-010 makes saved copies optional ("if used"). The stated load (9,000 people checked every 40 minutes, SC-004) is a few indexed lookups per second. Leaving the cache out removes the cross-workspace risk recorded as spec decision 6 and makes every read current.
- **Consequence**: The "saved-answer hit rate" figure of FR-040 is not emitted because there is nothing to measure. If a cache is added later it must be keyed `scim:{teamId}:{resourceType}:{hash of normalized query}`, expire within 10 minutes and be cleared for that team and resource type on every directory write.
- **Alternatives considered**: `CacheHelper` with per-team keys: workable, but unnecessary complexity now.

### R7. Deactivation

- **Decision**: A command `directoryUserSuspender` runs in one transaction with the user row locked (`LOCK.NO_KEY_UPDATE`):
  1. Set `suspendedAt = now`, `suspendedById = null`, `suspensionSource = "directory"` with event name `suspend`, so existing processors disconnect sockets and collaboration sessions.
  2. Rotate `jwtSecret`, which invalidates every session, collaboration and transfer token.
  3. Collect then delete the person's API keys (soft delete, `ApiKey` is paranoid) and OAuth authentications, each with request context so per-item events are emitted.
  4. After commit, schedule an email to workspace admins listing the stopped integrations (name, type, last used). No secret, hash or `last4` is included (FR-017).
  - `DELETE`, `PATCH active=false`, `PUT active=false` and string forms of false all reach this command. `DELETE` returns `204` and the account remains, suspended.
  - If the account is already suspended by an admin it stays as it is: the source remains `admin`.
  - The last-admin guard in `User.checkRoleChange` aborts the transaction. The request returns `400` with a clear message and nothing changes.
- **Rationale**: FR-005, FR-015, FR-016, FR-018 and Story 1 scenario 5: credentials that existed before the suspension must not come back on reactivation. Suspension alone already blocks every request. Removing the credentials in the same transaction makes that permanent.
- **Alternatives considered**: Relying on the asynchronous `UserSuspendedProcessor`: leaves API keys intact and OAuth grants alive until the queue runs. A grace period (PRD FR-20): rejected by spec decision 1.

### R8. Reactivation

- **Decision**: `active: true` unsuspends only when `suspensionSource = "directory"`. Otherwise the request succeeds and the answer shows `active: false`. Reactivation clears the suspension fields, sends the welcome email again and restores nothing else. While Directory sync is on, an admin cannot activate a person the directory suspended (`activate` policy), because the IdP would still consider them inactive. Admins can still suspend anyone, which records `suspensionSource = "admin"`.
- **Rationale**: FR-015, FR-023, spec decision 8, G3.
- **Alternatives considered**: Letting admins override a directory suspension: creates a state the IdP cannot see and reopens the offboarding gap.

### R9. Creating and linking accounts

- **Decision**: A command `directoryUserProvisioner`:
  - Takes a transaction-scoped advisory lock (`LockHelper`) on `directory-user:{teamId}:{lowercased email}`, then looks for an account in the team by `lower(email)`, including soft-suspended ones.
  - Found and not linked: link it (`externalId`, `directoryConnectionId`, `directoryManagedAt`). Role is unchanged until role evaluation (R11). No welcome email.
  - Found and linked with the same `externalId`: idempotent, returns the existing resource.
  - Found and linked with a different `externalId`, or `externalId` already used by another account: `409 uniqueness`.
  - Not found: create with `lastActiveAt = null` so the first SSO sign-in links to it, then send the directory welcome email.
  - A `PUT` or `PATCH` by id on an unmanaged account in the team links it the same way (FR-011).
  - `userName` must equal the primary email (ignoring case). The primary email is the entry marked `primary`, else the first entry. Mismatch returns `400 invalidValue`.
  - The email must pass `team.isDomainAllowed` (FR-019).
  - Database backstop: partial unique index on `users ("teamId", "externalId")` where `externalId` is not null and the row is not deleted.
  - `password` is dropped by the schema before the handler runs (FR-007).
- **Rationale**: FR-011, FR-012, the "stale not found" edge case and the `AGENTS.md` rule on exact case-insensitive email matching within the workspace.
- **Alternatives considered**: Relying on a unique index alone: the existing email column has no case-insensitive unique index, and adding one on a large existing table could fail on legacy duplicates.

### R10. Protecting admins while the directory may not grant Admin **(plan-level decision, confirm)**

- **Decision**: While "Allow the directory to grant the Admin role" is off, a provisioning request may not change the email address of an account whose current role is Admin. The request is refused with `400 mutability` and a clear message, and the entry is flagged in the sync log. Name, title, photo, group and deactivation changes still apply.
- **Rationale**: The spec limits the directory manager so that "the helpdesk role cannot make itself or anyone else an admin" (spec decision 7). A directory manager holds the token, can link any existing account by id (FR-011), and FR-014 applies email changes immediately. Without this rule they could change an admin's email to an address they control and sign in as that admin wherever email sign-in is enabled, which defeats FR-021 without ever sending a role. The notices of FR-027 only tell the victim afterwards. When an admin has switched Admin granting on, the workspace has already accepted that the token holder controls who is an admin, so the restriction is lifted.
- **Alternatives considered**: No restriction: leaves the escalation open. Never allowing email changes for admins: breaks legitimate renames in workspaces that manage admins through the directory. Requiring email confirmation for every change: contradicts FR-014.

### R11. Role resolution

- **Decision**: A pure function `DirectoryRoleResolver.resolve` implements FR-020 and FR-021:
  1. Explicit role from the extension `urn:ietf:params:scim:schemas:extension:outline:2.0:User` attribute `role`, stored on the user as `directoryRole` so later re-evaluation still knows it.
  2. Otherwise the highest role among mappings for the person's directory groups (order: admin, member, viewer, guest).
  3. Otherwise the connection's default role.
  - An Admin result while the switch is off falls through to the next rule and adds the flag `admin_not_allowed`.
  - A Guest result is subject to the rules that apply to admins today (`addGuest` entitlement, and no Guest for an email on a workspace domain). If it is not allowed, resolution falls through and adds the flag `guest_not_allowed`.
  - An existing Admin who becomes directory-managed keeps Admin while the switch is off (Story 4 scenario 8): resolution never demotes a current Admin in that state.
  - Applying the result goes through `user.updateWithCtx` so the existing hooks run. The last-admin error is caught per person: the role is left unchanged and the flag `last_admin_protected` is recorded.
  - The default role is validated to never be Admin.
- **Rationale**: FR-018, FR-020, FR-021, FR-022, Story 4 scenarios 4, 5, 8, 9.
- **Alternatives considered**: Storing only the resolved role: a mapping change could not tell an explicit role from a mapped one.

### R12. Applying mapping and default-role changes within one minute

- **Decision**: Mapping, default-role and switch changes schedule `DirectoryRoleSyncTask` from `afterCommit` with non-fatal scheduling. The task reads all managed people of the team in batches of 500, computes roles with one query per batch, and updates only people whose role differs, one short transaction each. It writes the run time and a bounded list of problems (`roleSyncIssues`, at most 50) to the connection for the overview, and one audit event. Group pushes re-evaluate the affected members inside the request's own transaction.
- **Rationale**: FR-022, SC-008, and the `AGENTS.md` rule on scheduling transaction-dependent background work. Updating only differences keeps a 9,000-person workspace well inside a minute.
- **Alternatives considered**: Re-evaluating inline in the settings request: holds one long transaction and times out on large workspaces. A periodic sweep only: cannot guarantee one minute.

### R13. Directory-owned groups and membership

- **Decision**:
  - A pushed group is an ordinary `groups` row with `directoryConnectionId` set and the IdP's `externalId` stored when sent. It is never matched to a group without `directoryConnectionId`, so a same-named Outline group is never taken over.
  - The name-uniqueness validator is scoped: among directory-owned groups of one connection the display name must be unique ignoring case (`409 uniqueness`), and directory-owned groups are excluded from the uniqueness check of Outline-created groups and the reverse.
  - Names over `GroupValidation.maxNameLength` return `400 invalidValue`. Nothing is truncated.
  - What the IdP pushed is recorded in a new table `directory_group_members`. This is the membership SCIM returns and the input to role mapping. `group_users` is kept in step with it for every member whose role is not Guest, in the same transaction, with per-item context so the existing events and collaboration invalidation fire. When a role changes to or from Guest the projection for that person is corrected.
  - Deactivation does not touch either table (FR-025).
  - `DELETE /Groups/{id}` deletes the Outline group with context, removes its mappings and re-evaluates the roles of its former members.
  - While Directory sync is on, the `update` and `delete` group policies and the `groups.add_user`, `groups.remove_user`, `groups.update_user` routes refuse directory-owned groups. Icon, color and mention settings remain editable.
- **Rationale**: FR-024, FR-025, the "existing same-named group" edge case, and the guest invariant. If membership lived only in `group_users`, mapping a group to Guest would delete the very membership that produces the Guest role and the role would flip back on the next evaluation. Keeping guests out of `group_users` preserves today's rule that guests get collection access only through explicit sharing.
- **Alternatives considered**: Reusing `external_groups`: keyed to an authentication provider and filled at sign-in, different ownership and lifecycle. Allowing guests in `group_users`: silently widens guest access to every collection shared with the group.

### R14. Sync log

- **Decision**:
  - New table `directory_sync_logs`, one row per authenticated request.
  - The row is built and redacted in memory, then inserted after the response has been sent (`ctx.res` `finish`), not awaited by the request. Failures are logged and counted, and never affect the IdP.
  - `DirectorySyncRedactor` runs before anything is stored or logged:
    - Headers: `authorization`, `proxy-authorization`, `cookie`, `set-cookie`, and any header whose name contains `token`, `secret`, `key`, `auth`, `password` or `credential` have their value replaced by `[REDACTED]`.
    - Body, at any depth: values of keys matching `password`, `secret`, `token`, `credential`, `apiKey`, `privateKey`, ignoring case, underscores and hyphens. PATCH operations whose `path` names such an attribute have their `value` replaced. Path-less operations with an object value are walked the same way.
    - Query string: the same key rule.
    - Finally the presented token's literal value is replaced wherever it appears in the serialized entry.
  - Everything else is stored as received. Stored request bodies are bounded by the 1 MB request limit. Stored response bodies over 256 KB are replaced by a truncation marker with the original size. **(plan-level decision)**
  - Filtering: `statusClass`, `method`, `resourceType`, and `subject`. At write time every email-like or identifier-like string in the path, query and request body is lowercased into a `subjects text[]` column (capped at 2,000) with a GIN index, so "an email or IdP identifier anywhere in the request" is an indexed exact match.
  - Download returns the filtered entries as JSON with the same presenter the list uses, paged internally and capped at 10,000 entries per download.
  - `CleanupDirectorySyncLogsTask` (daily cron, batched, partitioned like the other clean-up tasks) deletes rows older than 30 days.
  - Unauthenticated requests are never written.
- **Rationale**: FR-035 to FR-038, SC-006, spec decisions 5 and 9. Redacting before the row exists means no later code path can leak the secret. Posting the row through the task queue would put megabyte payloads in Redis for a write the web process can do itself.
- **Alternatives considered**: A queue task per entry: more durable but slower and heavier, and the log is diagnostic rather than a system of record. Trigram search over the body text: large index on a table that can reach millions of rows. Redacting on read: the secret would be at rest for 30 days.

### R15. Welcome, email-change and admin notices

- **Decision**: New templates in `server/emails/templates/`, all in the `Authentication` category so they are not subject to notification preferences:
  - `DirectoryWelcomeEmail`: **Get started** opens the workspace URL (`team.url`), where the sign-in screen offers the workspace's enabled methods. No token, code or session material.
  - `DirectoryEmailChangedEmail`: sent to the new address, heading "Your Outline sign-in email changed", no link that signs in.
  - The existing `EmailUpdatedEmail` is sent to the old address.
  - `DirectoryIntegrationsStoppedEmail`: to active admins, FR-017.
  - `DirectoryTokenChangedEmail`: to active admins on generate, rotate and revoke, naming who did it.
  - All are scheduled from `afterCommit`.
- **Rationale**: FR-026, FR-027, FR-017, Story 6 scenario 5, spec decisions 3 and 4.
- **Alternatives considered**: Reusing `WelcomeEmail`: it is suppressed for guests and is sent again by `UserCreatedProcessor` on first sign-in, which stays as it is.

### R16. Photos

- **Decision**: An `https` photo URL is passed to `UploadUserAvatarTask` after commit. Any failure (unsafe address, not an image, too large) is swallowed by the task and the rest of the update stands. No URL is fetched in the request path.
- **Rationale**: FR-013 and the photo edge case. The task already applies the SSO avatar safeguards.

### R17. Audit trail attribution

- **Decision**: Add `AuthenticationType.SCIM = "scim"`. Directory requests build their context with `createContext({ authType: AuthenticationType.SCIM, ip })` and no user, and pass `event.data.directoryConnectionId`. `Model.insertEvent` skips the "user created themselves" fallback for this auth type, so `actorId` is null. The events screen renders a null actor with this auth type as "Directory sync". Management actions use the signed-in person's context and new event names (`directoryConnections.enable`, `.disable`, `.update`, `.rotate_token`, `.revoke_token`, `directoryRoleMappings.create`, `.update`, `.delete`, `users.grant_directory_manager`, `users.revoke_directory_manager`). Group rows created by the directory use the connection's creator for the non-null `createdById` column, while the event itself carries no actor.
- **Rationale**: FR-039. `events.authType` is a `varchar`, so no enum migration is needed.

### R18. Directory manager permission

- **Decision**: A boolean column `users.isDirectoryManager`. The permission is effective only while the person is active and their role is Member or Admin, evaluated in policy on every request. It is also cleared in the same transaction when the person is suspended or their role drops below Member, so it never returns by itself. Granting and removing are admin-only and require an interactive session. New team abilities:
  - `manageDirectorySync`: admins and effective directory managers. Token, IdP choice, default role, non-admin mappings, overview, log.
  - `configureDirectorySync`: admins only. On and off, the Admin switch, mappings to Admin, managers.
  - Every `directorySync.*` and `directoryRoleMappings.*` route requires `AuthenticationType.APP`, which is stricter than FR-032 and keeps log contents away from API keys and connected apps. **(plan-level decision)**
  - Directory managers see only the Directory sync entry in workspace settings because all other entries stay bound to their existing abilities.
- **Rationale**: FR-031, FR-032, Story 6.
- **Alternatives considered**: A new `UserRole`: roles are ordered and exclusive, and the spec says the person keeps their own role.

### R19. On, off and what "managed" means

- **Decision**: The on/off state is `TeamPreference.DirectorySync`, written only by `directorySync.enable` and `directorySync.disable`. `teams.update` must refuse this key. Disabling clears both token hashes in the same transaction. Links (`externalId`, `directoryConnectionId`) are kept so turning sync on again re-links instead of duplicating. A person or group is treated as managed only when it is linked and the preference is on, which policies can evaluate synchronously from `actor.team`.
- **Rationale**: FR-028, FR-030, FR-034, the "turned off then on again" edge case.
- **Alternatives considered**: An `enabled` column on the connection: policies would need the connection loaded for every user and group check.

### R20. Protocol details and IdP quirks

- **Decision**:
  - `ServiceProviderConfig`: `patch` supported, `filter` supported with `maxResults` 100, `bulk`, `sort`, `etag` and `changePassword` not supported, authentication scheme `oauthbearertoken`.
  - Resource ids are Outline UUIDs. `meta.location` is built from `env.URL`.
  - Accepted without configuration: booleans as `"True"`/`"False"`/`"true"`/`"false"`, PATCH operation names in any case, PATCH with no `path` and an object value, `emails` without `type` (first is primary), value paths such as `emails[type eq "work"].value`, `members[value eq "…"]` removal, `PUT` for every change including deactivation, and the enterprise extension being present (ignored).
  - `attributes` and `excludedAttributes` trim the response. Group lists omit `members` unless requested, so a list of groups never serializes thousands of members by default.
  - A `POST` for a person previously deactivated by the directory links by email and applies `active` from the request, which is how Entra and Okta re-create a previously deleted assignment.
- **Rationale**: FR-001, FR-006 and the "IdP quirks" edge case.

### R21. Availability

- **Decision**: One environment setting, `DIRECTORY_SYNC_AVAILABILITY`, with values `all` (default), `flagged` and `off`:
  - `off`: settings hidden, `/scim/v2` answers `404` to everything.
  - `flagged`: additionally requires `TeamFlag.DirectorySync` on the team, for the staged cloud rollout to design partners.
  - In the cloud the team also needs the new `PlanFeature.DirectorySync` entitlement (Business and Enterprise through `PlanHelper`). Self-hosted installations are not subject to the plan check.
  - A single helper `isDirectorySyncAvailable(team)` is used by the policy, the settings presenter and `scimAuth`.
- **Rationale**: FR-028 and the rollout assumption. One helper keeps the interface and the settings from drifting apart.

### R22. Operations

- **Decision**: `Metrics.increment("scim.request", { status, idp, resource })`, `Metrics.timing("scim.request.duration")`, `Metrics.timing("scim.deactivation.duration")` measured from request start to commit, and `Metrics.increment("scim.log.write_failed")`. One `Logger.info("scim", …)` line per request with method, route template, status, duration, team id and connection id. Header values, bodies, query values and tokens are never logged, because filters contain email addresses.
- **Rationale**: FR-040, SC-001.

### R23. Testing approach

- **Decision**: Vitest specs collocated with the code. A `server/test/ScimHelper.ts` (beside the existing `McpHelper.ts`) builds connections, tokens and IdP-shaped payloads for Okta, Entra ID, JumpCloud and OneLogin. Required coverage:
  - Two-workspace isolation for every route, including ids and member values from the other workspace (SC-005).
  - Redaction with credential-bearing requests in each IdP's shape, asserting on the stored row after reload (SC-006).
  - Deactivation: old session token, API key and OAuth token are refused, and stay refused after reactivation.
  - Token lifecycle: shown once, previous valid for an hour, immediate revoke, disable revokes all.
  - Role resolution table, the Admin switch, last-admin protection and the admin email rule (R10).
  - Directory manager abilities and that API-key authentication is refused on management routes.
  - Concurrent create for the same email produces one account.
  - The IdPs' published validation suites (SC-003) are run against a deployed instance and are outside the automated suite, see quickstart.md.
- **Rationale**: `AGENTS.md` testing rules: collocated tests, no new test directories.

## Open items for the product owner

None block planning. These plan-level decisions should be confirmed alongside the nine already listed in the spec:

1. R10: the directory cannot change an Admin's email while Admin granting is off.
2. R6: no saved list answers in the first release, so no hit-rate metric.
3. R8: admins cannot reactivate a person the directory suspended while sync is on.
4. R14: stored response bodies over 256 KB are truncated, and downloads are capped at 10,000 entries.
5. R18: all Directory sync management routes, including reading the log, require an interactive session.
