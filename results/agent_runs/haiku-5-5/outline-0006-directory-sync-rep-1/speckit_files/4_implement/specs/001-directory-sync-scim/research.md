# Research: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open point in the plan. Each entry gives the decision, the rationale, and the alternatives considered. Decisions made without a stakeholder answer are marked **Decision made by planner** so the product owner can override them.

Findings below come from reading the current code, so the file paths are real. Line numbers are omitted because they drift.

## Existing behavior this feature touches

| Area | Current behavior | Source |
|------|------------------|--------|
| Email matching on sign-in | `userProvisioner` matches existing users with `lower(email)` inside the team, and only accepts a verified email | `server/commands/userProvisioner.ts` |
| Email index | Only a plain btree index `users_email` on `email`; no index on `lower(email)` | `server/migrations/baseline/schema.sql` |
| Suspension | `users.suspend` event; `UserSuspendedProcessor` destroys all `OAuthAuthentication` rows of the user | `server/queues/processors/UserSuspendedProcessor.ts` |
| Web session check | `getUserForJWT` refuses suspended users with `UserSuspendedError` | `server/utils/jwt.ts` |
| API key check | `authentication.ts` refuses any `user.isSuspended` after API-key and OAuth lookup | `server/middlewares/authentication.ts` |
| Live editing | `CollaborationAuthorizationProcessor` invalidates `AuthenticationExtension` on `users.suspend` | `server/queues/processors/CollaborationAuthorizationProcessor.ts` |
| Welcome email | `UserCreatedProcessor` sends `WelcomeEmail` on `users.create` | `server/queues/processors/UserCreatedProcessor.ts` |
| Email change email | `UserUpdatedProcessor` sends `EmailUpdatedEmail` when `email` changes | `server/queues/processors/UserUpdatedProcessor.ts` |
| Email sign-in token | 10-minute JWT signed with `user.jwtSecret`, type `email-signin` | `server/models/User.ts`, `server/utils/jwt.ts` |
| Token secrets | `jwtSecret` is set on create only; nothing rotates it | `server/models/User.ts` |
| API keys | Prefix `ol_api_` plus 38 characters; matched by `ApiKey.findByToken` | `server/models/ApiKey.ts` |
| Rate limiting | Fixed windows in minutes, via `RateLimiterStrategy` on `Redis.ephemeralClient` | `server/utils/RateLimiter.ts` |
| Plugin hooks | `Hook.API` routes mounted inside the `api` router, which applies `apiResponse` and CSRF | `server/routes/api/index.ts` |
| Team domains | `TeamDomain` rows per team; `Team.allowedDomains`; `Team.defaultUserRole` | `server/models/TeamDomain.ts`, `server/models/Team.ts` |
| Plan gating | No plan or billing model exists in this repository. `env.isCloudHosted` is the only deployment switch | `server/env.ts` |
| Settings UI | Settings scenes under `app/scenes/Settings/`, for example `Users.tsx`, `Groups.tsx`, `ApiKeys.tsx`, `Security.tsx` | `app/scenes/Settings/` |
| Role model | `UserRole`: admin, member, viewer, guest | `shared/types/auth.ts` |
| Group external id | `Group.externalId` exists for OIDC group sync via `ExternalGroup` | `server/models/Group.ts`, `server/commands/groupsSyncer.ts` |

## R1. Where SCIM is served and how it skips the `api` stack

- **Decision**: Mount a SCIM router at `/api/scim/v2` on the root router in `server/routes/index.ts`, before the `api` router. It does not use `apiResponse`, `verifyCSRFToken` or the RPC body coalescer.
- **Rationale**: `apiResponse` wraps bodies in `{ data }`, which violates SCIM. CSRF applies to cookie sessions, and SCIM uses bearer tokens. Keeping SCIM separate lets it use `application/scim+json` and SCIM errors (FR-007) without changing the other API routes.
- **Alternatives considered**: (a) Plugin `Hook.API` route. Rejected: plugins are opt-in, and FR-048 requires availability without extra configuration. (b) SCIM under `/scim/v2` outside `/api`. Rejected: AGENTS.md puts routes under `/api/`, and the reverse proxy and body-size settings already cover `/api`.
- **Note**: The Outline RPC style is `POST /api/<resource>.<action>`. The admin endpoints follow that style (see `contracts/directory-api.md`), while SCIM keeps the RESTful shape the IdPs expect. This is a deliberate split.

## R2. Token format, storage and rotation

- **Decision**: Tokens use the prefix `ol_scim_` followed by 40 random base62 characters. Only a SHA-256 hash is stored, in `directory_connections.tokenHash`. Rotation moves the current hash to `previousTokenHash` with `previousTokenExpiresAt = now + 1 hour` (FR-038). Lookup is by hash. The plaintext is returned once, in the create or rotate response.
- **Rationale**: The prefix makes tokens recognizable in logs and secret scanners (spec Assumptions). Hashing follows the AGENTS.md rule "never store sensitive data in plain text". Matching the `ApiKey` pattern keeps one mental model. A hash can be looked up with an index, so no scan is needed.
- **Alternatives considered**: Storing the token encrypted with a server key. Rejected: it adds key management and gives no advantage for a random bearer token. Storing only the latest token. Rejected: FR-038 requires the previous one to stay valid for an hour.
- **Decision made by planner**: The "token shown only once" rule (acceptance scenario 3) applies to each generation. The UI keeps the token in memory only and does not persist it.

## R3. Request authentication and rate limit

- **Decision**: `scimAuthentication` middleware reads `Authorization: Bearer <token>`, hashes it, and loads the connection with its team. A connection is refused when its token is missing, revoked, or past its previous-token window (401 SCIM error). A connection whose `revokedAt` is set (turned off or token revoked) is refused and logged (edge case "Revoked or disabled connection"). The rate limit is a fixed window of 1 second per token hash, using `Redis.ephemeralClient` with `INCR` and `EXPIRE`. It allows 50 requests and returns 429 with `Retry-After` and a SCIM error.
- **Rationale**: FR-006 requires a per-token rate, and a 1-second fixed window gives the exact figure. The existing `RateLimiter` offers minute and hour windows only, so the plan adds one fixed-window helper, which is small and reusable.
- **Alternatives considered**: A token-bucket library. Rejected: an extra dependency for one rule. Per-IP limiting. Rejected: IdPs share egress IPs, and the spec limits per token.
- **Note**: Logging also happens for refused requests, because the spec says revoked-token requests are logged. The sync-log write for refused requests is best-effort and must not change the response.

## R4. Welcome link: 7 days, reusable, revoked by suspension

- **Decision**: A welcome link is a JWT with `type: "directory-welcome"`, `id` (user id), `createdAt`, and `expiresAt = createdAt + 7 days`, signed with `user.jwtSecret`. The sign-in route accepts that token type through `getUserForJWT(token, ["session", "directory-welcome"])`. Using the link does not spend it. Suspension rotates `jwtSecret` (see R5), which invalidates every outstanding welcome link and session.
- **Rationale**: Multi-use within 7 days is required (FR-025). Signing with `jwtSecret` reuses the existing verification, and the suspended-user check in `getUserForJWT` already refuses suspended people (edge case "Welcome link opened after suspension"). The "Get started" link uses the same route as the existing email sign-in and sets a session cookie through `signIn`.
- **Alternatives considered**: (a) A database row per link. Rejected: no revocation need beyond suspension, and the rotation covers it. (b) The existing 10-minute `email-signin` token. Rejected: it expires too soon and is not reusable. (c) Passing the link through `/auth/email` with a code. Rejected: spec requires direct sign-in without a choice of method (FR-024).
- **Decision made by planner** (open risk in Assumptions): The risk is accepted, because the PRD requires it. Revocation on suspension is covered by the `jwtSecret` rotation in R5. A link does not sign in an account that is suspended or whose connection is turned off, because `getUserForJWT` checks both.
- **Open point**: The "expired link" screen must show a message and offer the normal methods (FR-026). The plan reuses the existing `/?notice=` pattern in `server/middlewares/passport.ts`, with a new notice key.

## R5. Suspension: labels, sessions and live editing

- **Decision**: Directory suspension calls the existing suspend command, so the `users.suspend` event is emitted and `CollaborationAuthorizationProcessor` invalidates live connections. In the same transaction the command also rotates `jwtSecret` to a new random value (the same generator as `User.setRandomJwtSecret`). The label "Suspended by Okta" is produced in the presenter when `suspendedById` is null and `directoryConnectionId` is set, using the connection's provider name.
- **Rationale**: Reuse keeps one suspension path, so the collaboration, cache-invalidation and demotion processors apply unchanged. `jwtSecret` rotation ends web sessions and desktop and mobile tokens at once, which meets the 60-second target (SC-002) without a new session table. The `suspendedById` null case distinguishes IdP suspensions without a new column.
- **Alternatives considered**: (a) A `suspendedBySource` column. Rejected: `directoryConnectionId` already says the source. (b) Deleting sessions from Redis. Rejected: Outline sessions are JWTs, not server-side records.
- **Decision made by planner**: Rotation happens for every directory suspension, including unassign and delete, because all three call the same suspend command. Reactivation does not rotate again, and the reactivated person gets a new welcome link (spec User Story 2, scenario 7).
- **Caveat**: `User.checkRoleChange` requires at least one active admin. A directory suspension of the last admin raises `ValidationError("At least one admin is required")`. The SCIM response for that case is 409 with a SCIM error. The planner records this rule rather than bypassing it.

## R6. Deactivation handover: 14-day keys and app authorizations

- **Decision**: On a directory suspension, `UserSuspendedProcessor` skips the destroy of `OAuthAuthentication` rows when the user is directory-managed. In `authentication.ts`, API-key and OAuth bearer checks allow a suspended directory-managed user while `now < suspendedAt + 14 days` (constant `DIRECTORY_HANDOVER_DAYS = 14`). After the window the same `UserSuspendedError` as other suspended users is thrown. Session cookies and JWT sessions are never allowed in the window (FR-014 applies to them).
- **Rationale**: The spec keeps integrations alive for 14 days while ending sessions at once. The carve-out is limited to API-key and OAuth transports. `suspendedAt` is the anchor, so a reactivation inside the window clears the suspension and restores everything, and a later re-suspension starts a new window.
- **Alternatives considered**: (a) A separate `deactivatedAt` column. Rejected: `suspendedAt` already records the moment. (b) Keep OAuth rows and add a flag. Rejected: the processor destroys them before any check, so the skip is simpler.
- **Decision made by planner**: A daily cleanup task, modeled on the existing `Cleanup*` tasks in `server/queues/tasks/`, removes `OAuthAuthentication` rows of directory-suspended users whose window has ended. Nothing else is deleted, so API keys and content are untouched.
- **Open point**: The "Reassign" action on the admin digest (FR-030) needs a reassign endpoint. The plan uses the existing API key ownership transfer if one exists; otherwise it adds `directory.reassignCredential`. This is confirmed in tasks, not here.

## R7. Email matching and the case-insensitive index

- **Decision**: Lookups use `lower(email) = lower(:email)` inside `teamId`, the same expression `userProvisioner` uses. A migration adds a functional index on `users (teamId, lower(email))`, created `CONCURRENTLY` in its own migration file.
- **Rationale**: FR-008 requires case-insensitive matching. The existing index is plain, so the planner adds one. `CREATE INDEX CONCURRENTLY` cannot run inside a transaction, so it gets a dedicated migration, as AGENTS.md requires for live tables.
- **Alternatives considered**: Normalizing stored emails to lower case on write. Rejected: it changes existing rows and every sign-in path at once.

## R8. Company workspaces and the generic-domain risk

- **Decision**: Company workspaces are the teams that share at least one `TeamDomain` name with the connected team, after two exclusions. (1) Public and generic email domains are excluded from matching, using a fixed list in `server/utils/directoryPublicDomains.ts` (for example gmail.com, googlemail.com, outlook.com, hotmail.com, live.com, msn.com, yahoo.com, icloud.com, me.com, aol.com, proton.me, protonmail.com, gmx.com, gmx.net, qq.com, 163.com, mail.ru, yandex.com, zoho.com). (2) A domain that the connected team owns through a verified domain is the only one used. On a single-workspace installation the result is always empty (FR-032).
- **Rationale**: The spec requires this decision before release (Assumptions, "Matching of company workspaces"). Matching by public domains would merge unrelated companies, which is the risk the spec names.
- **Alternatives considered**: (a) Allow-list-only, where admins list company domains explicitly. Rejected: it adds a second setting for the same purpose. (b) Matching on the IdP's tenant id. Rejected: no organization object exists yet (spec Assumptions).
- **Decision made by planner**: The list is code, not configuration, and changes need a review. It is recorded for product sign-off.

## R9. Feature availability: self-hosted and cloud plans

- **Decision**: `server/utils/directoryFeature.ts` exposes `isDirectorySyncAvailable(team)`. On self-hosted it returns true unless the operator sets `DIRECTORY_SYNC_ENABLED=false` (FR-049 single setting, read in `server/env.ts`). On cloud it returns the result of a team capability check. The repository has no plan model, so the cloud check is a seam: a `Team` preference or a value supplied by the billing service, read through one function. The plan picks the source. Until it is known, the cloud check returns false, except for teams in the design-partner list behind the feature flag.
- **Rationale**: FR-042 and FR-048 need a deployment-specific switch, and this repository has no plan data. One function keeps the rule in a single place.
- **Decision made by planner**: The cloud source is a dependency to confirm with the billing owner before general availability. This is recorded in Open Dependencies below.

## R10. Directory-managed people and groups: read-only rules

- **Decision**: `User` and `Group` get a nullable `directoryConnectionId` foreign key. The `directoryExternalId` column stores the IdP's external identifier on users and groups. The policies in `server/policies/user.ts` and `server/policies/group.ts` refuse edits to name, email, role and suspension (users), and rename and membership (groups), when `directoryConnectionId` is set. The member list and group screens show "Managed by" from the presenter.
- **Rationale**: SC-007 requires every change to a directory-managed person or group to come from the IdP. Enforcing this in policies, not only in the UI, keeps the API consistent.
- **Alternatives considered**: Using `Group.externalId` for SCIM groups. Rejected: OIDC group sync already uses `externalId` with `ExternalGroup`, and sharing the column would mix two sources.

## R11. "Manage directory sync" permission

- **Decision**: A new `UserFlag.DirectoryManager` on the team-scoped `User` row (`user.flags` JSON). Only admins grant or remove it, through an admin endpoint. The `directorySync` policy allows admins and users with the flag. Billing, security, authentication and other admin settings keep requiring the admin role.
- **Rationale**: `users` rows are per workspace, so a flag on the row is naturally per-workspace (FR-022). It needs no schema migration. Admin-only settings already check `UserRole.Admin`, so the new permission cannot reach them.
- **Alternatives considered**: A new `UserRole`. Rejected: roles are the admin's visible tier and FR-016 fixes the role set to four. A separate `directory_managers` table. Rejected: a flag is enough for a boolean grant.

## R12. Role resolution and re-evaluation

- **Decision**: `directoryRoleResolver` returns, in order: the explicit role from the Outline SCIM extension (`urn:ietf:params:scim:schemas:extension:outline:2.0:User` `role`), if valid; else the highest role among `directory_role_mappings` matching the person's group display names or external ids; else `directory_connections.defaultRole`. "Highest" uses `UserRoleHelper` ordering (admin > member > viewer > guest). Changing the default role or any mapping enqueues `DirectoryRoleReevaluationTask`, which re-resolves every directory-managed user of that connection in batches and applies changes through the role-change path, so the one-minute target (FR-018) holds for normal sizes.
- **Rationale**: FR-015 gives the order, and the re-evaluation task keeps requests short. The explicit extension attribute is the only place a role can be set per user from the IdP.
- **Alternatives considered**: Re-evaluating inline in the mapping request. Rejected: a 9,000-person connection would hold the request open.
- **Decision made by planner**: The task runs with a row lock per user and skips users whose resolved role did not change, so repeated saves do not churn.
- **Open point**: The role change for the last admin raises the same error as in R5. The re-evaluation task records it in the sync log and continues with the other users.

## R13. Sync log: content, redaction and retention

- **Decision**: `directory_sync_logs` records time, method, path, status, duration, request headers and body as received, response body, and extracted `resourceType`, `email`, `externalId`, and whether a group name was truncated. The `Authorization` header value is replaced with its prefix and `***` before storage. Bodies longer than 64 KB are truncated and flagged. Entries older than 30 days are removed by `CleanupOldDirectorySyncLogsTask` (daily, FR-046). Downloads stream the filtered rows as JSON.
- **Rationale**: "As received" is kept for everything except the credential, because the token would otherwise sit in plain text (AGENTS.md secret rule). The 64 KB cap protects the database from large group pushes. The cap is a deviation the planner records for the product owner.
- **Alternatives considered**: Keep the full token in the log, as the spec's literal reading says. Rejected: it breaks the protected-form rule in the spec's own Assumptions ("Only a protected form of the token is kept").
- **Decision made by planner**: The 64 KB cap is not in the spec. It is recorded in Open Dependencies for confirmation.

## R14. Group membership and name limits

- **Decision**: A group PATCH applies up to 1,000 member changes in one transaction through `GroupUser.findOrCreateWithCtx` and `destroy` with request context, so per-item events fire as AGENTS.md requires for bulk deletions. Group names longer than 255 characters are truncated to 255 and the sync log entry records `truncated: true`.
- **Rationale**: "Atomically from the IdP's point of view" (edge case) is one transaction. Per-item events keep WebSocket and processor behavior correct.
- **Alternatives considered**: A bulk `DELETE ... WHERE` query. Rejected: it skips per-item events.

## R15. Frontend

- **Decision**: A "Directory sync" settings page in `app/scenes/Settings/Directory.tsx` with overview counts, IdP name, base URL, token dialog (generate and rotate, copy actions, shown once), default role and role mapping table, and a link to the sync log. The log is `app/scenes/Settings/DirectoryLog.tsx` with filters and a download. A `DirectoryConnectionsStore` in `app/stores/` uses `KeyedCoalescedFetch` for deduplication (AGENTS.md). The member list and group screens get read-only fields and a "Managed by" label. The page is hidden when `isDirectorySyncAvailable` is false.
- **Rationale**: Follows the existing Settings scenes and MobX store patterns.
- **Alternatives considered**: Building the log as a separate scene outside Settings. Rejected: FR-047 limits the log to admins and managers, which the Settings navigation already handles.

## R16. Email templates

- **Decision**: Three new templates, each with a `beforeSend` check that reloads the recipient and returns false when the user is missing or suspended (AGENTS.md subscription rule): `DirectoryWelcomeEmail` (button "Get started"), `DirectoryEmailChangedEmail` (heading "Your Outline sign-in email changed", sent to the new address) and `DirectoryHandoverDigestEmail`. `UserCreatedProcessor` skips `WelcomeEmail` for directory-created users, and `UserUpdatedProcessor` skips `EmailUpdatedEmail` for directory-managed users, so each change sends exactly one message.
- **Rationale**: The existing `WelcomeEmail` and `EmailUpdatedEmail` have different copy and a different button, and the spec names the exact heading. Skipping the generic emails avoids duplicates.
- **Note**: Heading and button text are UI strings. They are written in US English with full grammar and extracted automatically, not added by hand (AGENTS.md).

## Open Dependencies and Decisions to Confirm

| # | Item | Planner's decision | Who confirms |
|---|------|--------------------|--------------|
| D1 | Cloud plan source for Business and Enterprise | Seam in `directoryFeature.ts`; returns false until a source exists | Billing owner |
| D2 | Generic email domain list | Fixed list in code (R8) | Product owner |
| D3 | Sync-log body cap of 64 KB | Added, with truncation flag (R13) | Product owner |
| D4 | Credential redaction in logs | `Authorization` value redacted (R13); spec says "as received" | Security owner |
| D5 | Reassign action for handover keys | Reuse an existing ownership-transfer path if one exists, else add `directory.reassignCredential` | Tasks phase |
| D6 | Last-admin suspension | Keep the existing guard and return 409 (R5) | Product owner |
| D7 | Welcome-link risk | Accepted as the PRD requires; revoked by suspension (R4, R5) | Security owner |
