# Phase 0 Research: Directory Sync (SCIM 2.0 provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions, so every open point was decided here from the specification and from the code as it stands in this checkout. Each entry records the decision, why, and what else was considered. Entries marked **Review** change existing behavior or carry a security trade-off and should be looked at by the engineering lead.

## Findings in the existing code that shape the design

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | Every credential type (session JWT, API key, OAuth access token) loads the user and refuses when `user.isSuspended`. | `server/middlewares/authentication.ts`, `server/utils/jwt.ts` | Suspending the account already stops API keys and connected apps on the next request (FR-036). No per-key revocation is needed. |
| F2 | `users.suspend` events disconnect websockets and invalidate collaboration connections. | `WebsocketsProcessor`, `CollaborationAuthorizationProcessor` | Emitting the same event from the directory path satisfies FR-035. |
| F3 | `UserSuspendedProcessor` **destroys every OAuth authentication** of a suspended user. | `server/queues/processors/UserSuspendedProcessor.ts` | Conflicts with handover (FR-037, FR-038, US8-4). Must be deferred for directory suspensions (R12). |
| F4 | The OAuth refresh grant does not check whether the user is suspended. | `server/utils/oauth/OAuthInterface.ts` | Harmless today because F3 deletes the rows. Once rows are kept for handover, the refresh path must refuse suspended users (R12). |
| F5 | `events.list` filters `actorId IS NOT NULL`; `presentEvent` calls `presentUser(event.actor)` unconditionally; event types declare `actorId: string`. | `server/routes/api/events/events.ts`, `server/presenters/event.ts`, `server/types.ts` | Events with no human actor (FR-054) need explicit support (R14). |
| F6 | `Model.insertEvent` falls back to the created user as the actor of `users.create`. | `server/models/base/Model.ts` | Directory contexts must override this so the person is not recorded as having created themselves. |
| F7 | `ExternalGroup.authenticationProviderId` is `NOT NULL` and uniquely indexed with `externalId`. | `server/models/ExternalGroup.ts`, its migration | FR-024 requires reusing this link, so it must also be able to point to a directory connection (R8). |
| F8 | Guests are never given `GroupUser` rows (`groupsSyncer` skips them; `users.update_role` removes them). | `server/commands/groupsSyncer.ts`, `server/routes/api/users/users.ts` | Pushed membership cannot be stored only as `GroupUser` (R9). |
| F9 | `Group` policy only blocks `delete` for externally linked groups; `update` and membership changes are allowed. | `server/policies/group.ts` | FR-025 needs new server-side refusals. |
| F10 | `userProvisioner` overwrites `name`, `avatarUrl` and (when verified) `email` on SSO sign-in. | `server/commands/userProvisioner.ts` | Must be skipped for directory-managed accounts (FR-018). |
| F11 | The default rate limiter in `server/main.ts` keys unknown bearer tokens by IP at 1,000 requests per minute. | `server/middlewares/rateLimiter.ts` | Would throttle IdPs (shared egress IPs, 50 req/s allowance). SCIM needs its own limiter (R4). |
| F12 | `Team.plan` always returns `Community` in this repository; Business and Enterprise include every `PlanFeature`. | `server/models/Team.ts`, `shared/utils/PlanHelper.ts` | Availability on self-hosted cannot depend on the entitlement (R17). |
| F13 | `User.checkRoleChange` already refuses a demotion or suspension that removes the last active admin, under an advisory lock. | `server/models/User.ts` | FR-019 is enforced by the model hook; the SCIM layer only has to translate the error. |
| F14 | There is no unique index on `(teamId, lower(email))` for users. | migrations | Create-or-link needs its own serialization (R7). |
| F15 | `teams.update` validates `preferences` with a strict object of known keys. | `server/routes/api/teams/schema.ts` | A preference not added to that schema cannot be set through `teams.update`. |
| F16 | No audit-log screen ships in this repository (only an upsell placeholder); the audit trail is the `events.list` API with `auditLog: true`. | `plugins/upsell/client/AuditLog.tsx` | FR-054 and FR-055 are met at the API and presenter level. |

## Decisions

### R1 — Where the code lives

- **Decision**: Build in core, not as a plugin. Server: `server/routes/scim/` (protocol), `server/routes/api/directorySync/` (management RPC), `server/routes/auth/directory.ts` (Get started link), models in `server/models/`, commands in `server/commands/`, tasks in `server/queues/tasks/`. Client: `app/scenes/Settings/DirectorySync/` registered in `app/hooks/useSettingsConfig.ts`.
- **Rationale**: The feature changes `User`, `Group`, `ExternalGroup`, policies, the authentication path and `userProvisioner`. A plugin would still need all those core edits. FR-053 requires it on every self-hosted installation, and plugin models already live in `server/models/`.
- **Alternatives considered**: A `plugins/scim` plugin with `Hook.API`. Rejected: `Hook.API` routers mount under `/api` with RPC conventions (CSRF check, `coalesceBody`, RPC error envelope), which do not fit a REST protocol with `PUT`, `PATCH` and `DELETE`.

### R2 — Base address and mounting

- **Decision**: One Koa app mounted at `/scim/v2` in `server/services/web.ts`, next to `/api` and `/mcp` and before CSRF and CSP middleware. The base URL shown to users is `${env.URL}/scim/v2` for every workspace (FR-005). The app answers on any host; the token alone selects the workspace (FR-003).
- **Rationale**: Mirrors how `/mcp` is mounted. Bearer-only authentication means CSRF does not apply; cookies are never read on these routes.
- **Alternatives considered**: `/api/scim/v2` inside the API app. Rejected for the reasons in R1.

### R3 — Connection token

- **Decision**: Token format `ol_scim_` followed by 48 characters from a cryptographically secure generator (≥ 256 bits). Only the SHA-256 hash (`server/utils/crypto.hash`) and the last four characters are stored. The connection row holds `tokenHash` and `previousTokenHash` with `previousTokenExpiresAt`; both hashes are uniquely indexed. Generating a token moves the current hash to "previous" with a one-hour expiry, or clears it when "end the previous token now" is chosen (FR-050, D5). Turning the feature off nulls both hashes in the same transaction (FR-051). The plaintext is returned once in the generate response and never persisted or logged (FR-049).
- **Rationale**: Same scheme as `ApiKey.hash`; an unsalted fast hash is appropriate for a high-entropy random secret and allows an indexed lookup. The prefix makes leaked tokens recognizable to secret scanners. The 48-character body cannot match `ApiKey.match` (exactly 38) so the regular API never mistakes it for an API key.
- **Alternatives considered**: Reusing `ApiKey` with a special scope (ties the connection to a human user who can be suspended, contradicting "no human actor"); a JWT (cannot be revoked individually, and embeds the workspace in a client-readable form).

### R4 — Authentication, throttling of failures, and rate limit

- **Decision**:
  1. A SCIM-only middleware reads `Authorization: Bearer` (header transport only), hashes the value and looks up the connection by `tokenHash`, or by `previousTokenHash` with an unexpired `previousTokenExpiresAt`. It then loads the team and requires: instance switch on, team not suspended, feature available to the team, Directory Sync turned on. Anything else is a `401` in SCIM error format with no workspace data read (FR-003, FR-044). API keys, OAuth tokens and session JWTs are not accepted here.
  2. Failed attempts consume a per-IP limiter (20 per minute, `Redis.ephemeralClient`). Once an address is over the limit, a request from it is answered `429` with `Retry-After` **before any database lookup**, unless the presented token's hash is in a Redis set of hashes that authenticated successfully in the last 24 hours. A hit in that set only allows the normal database lookup to proceed; it never authenticates by itself.
  3. After authentication, a per-connection limiter allows 50 requests per second (points 50, duration 1 s, keyed by connection id), answering `429` with `Retry-After` (FR-008).
  4. `defaultRateLimiter` skips paths under `/scim/`, because it would otherwise key these tokens by IP (F11).
- **Rationale**: IdPs send all tenants' traffic from shared egress addresses. Blocking an address outright after failures would let one misconfigured or hostile tenant stop provisioning for every other customer. The "recently valid" set keeps working connections flowing while guesses from the same address are cut off without touching the database. Stale entries cost one lookup and cannot grant access, so rotation and disablement need no cache invalidation.
- **Alternatives considered**: Per-IP block for all requests (cross-tenant denial of service); no throttling beyond token entropy (fails FR-003); keying failures by token prefix (an attacker varies the token).

### R5 — SCIM protocol surface without new dependencies

- **Decision**: Hand-written, allow-list parsers in `server/routes/scim/`:
  - **Filter**: accepts exactly `userName eq "…"`, `externalId eq "…"`, `emails[type eq "work"].value eq "…"`, `id eq "…"` for Users, and `displayName eq "…"`, `externalId eq "…"`, `id eq "…"` for Groups; attribute names and `eq` are case-insensitive. Everything else is `400 invalidFilter` (FR-002).
  - **PATCH**: operations `add`, `replace`, `remove` (case-insensitive) on an allow-list of paths, plus the path-less form with an object value. Unknown paths are `400 invalidPath`. `password` is dropped wherever it appears (FR-007).
  - **Coercion**: `"true"`/`"false"`/`"True"`/`"False"` strings become booleans for `active`; emails without `type` or `primary` take the first entry as primary (FR-007).
  - Request bodies are validated with zod schemas in `server/routes/scim/schema.ts`, consistent with `validate()` elsewhere. Content types `application/scim+json` and `application/json` are accepted; responses are `application/scim+json`. JSON body limit 1 MB.
  - Pagination: `startIndex` (1-based, default 1), `count` (default 100, maximum 200). `attributes` and `excludedAttributes` are honored on reads and lists.
- **Rationale**: The supported grammar is small and closed by the spec. A closed parser cannot accidentally widen what a token can query. No new packages to vet.
- **Alternatives considered**: `scim2-parse-filter` / `scim-patch` (general grammars that would need restricting anyway, plus new dependencies); a generic SCIM server library (does not fit Sequelize models or policies).

### R6 — Identifiers and resource mapping

- **Decision**: SCIM `id` is the Outline UUID of the user or group. `externalId` is stored on `users.externalId` and on `external_groups.externalId`. Lists include every non-deleted account in the workspace, not only managed ones (spec assumption). All queries are built from a single helper that always applies `teamId = connection.teamId`; an identifier that is not a UUID, or belongs to another workspace, is `404` (FR-004, D1).
- **Rationale**: Stable identifiers that survive email changes; UUID validation before querying avoids database cast errors that would distinguish "malformed" from "missing".
- **Alternatives considered**: Exposing `externalId` as `id` (not stable before linking, and unknown for existing accounts).

### R7 — Create or link, and atomicity

- **Decision**: `POST /Users` takes a transaction-scoped advisory lock (`LockHelper.acquire`) on `directory:{teamId}:{lower(email)}`, then looks up by `lower(email)` within the team (exact, case-insensitive). Found: link (set `externalId`, `directoryManagedAt`), return `201` with the existing resource. Not found: create. A different account already holding the `externalId` is `409 uniqueness`; a partial unique index on `(teamId, externalId)` is the backstop (FR-011, FR-017). `PUT` and `PATCH` on an unmanaged account link it the same way ("update before create").
  Every write runs in one transaction (existing `transaction()` middleware). It first takes `FOR SHARE` on the connection row and rechecks that the feature is on; turning the feature off takes a conflicting row lock, so a request either commits completely before the switch or is refused (FR-009, "feature turned off mid-sync"). User rows are locked with `LOCK.NO_KEY_UPDATE` and `lock.of` the user model.
- **Rationale**: Follows the repository rules for linking by email and for row locks. Advisory lock is needed because there is no unique email index (F14).
- **Alternatives considered**: Adding a unique index on `(teamId, lower(email))` (existing data may violate it; out of scope).

### R8 — Directory groups reuse the external-group link

- **Decision**: Add nullable `external_groups.directoryConnectionId` and make `authenticationProviderId` nullable, with a check constraint that exactly one of the two is set and a partial unique index on `(directoryConnectionId, externalId)`. A pushed group creates a `Group` plus an `ExternalGroup` pointing at the connection (FR-024). A group whose IdP omits `externalId` uses the group's own UUID as the link's `externalId`.
  Refusals (FR-025): a policy helper `isDirectoryGroup(group)` requires the `externalGroups` association to be loaded (invariant, fails closed) and, while Directory Sync is on for the actor's team, denies `update`, `delete` and membership changes. `groupsSyncer` and `SyncUserGroupsTask` only ever touch external groups of their own authentication provider; a test asserts they leave directory groups alone.
  Name rules (FR-026): display name longer than `GroupValidation.maxNameLength`, or equal (case-insensitive) to any group in the workspace that is not linked to this connection, is `409 uniqueness` / `400 invalidValue` with a clear `detail`. This is checked in the command rather than relying on the model validator, which scopes uniqueness by `externalId`.
  Deleting through the directory destroys the `Group` with request context (per-item events for collaboration and websocket processors), removes the `ExternalGroup`, cascades role mappings and re-evaluates affected people (FR-027).
- **Rationale**: The spec names the existing link; the client already treats `externalId`-bearing groups as externally managed.
- **Alternatives considered**: A separate `directory_groups` table (duplicates `ExternalGroup`); a synthetic `AuthenticationProvider` row per connection (pollutes sign-in provider lists).

### R9 — Pushed membership is stored separately from `GroupUser`

- **Decision**: New table `directory_group_members (externalGroupId, userId)` records membership exactly as the IdP pushed it. `GroupUser` rows are derived from it for non-guest people only, created and destroyed per item with request context. Role evaluation and SCIM group responses read `directory_group_members`.
- **Rationale**: Guests must not gain group-derived access (F8). If only `GroupUser` existed, mapping a group to Guest would remove the membership that produced the role, and the IdP would see members it pushed disappear and push them again. Keeping the directory's view separate makes role evaluation stable and keeps the existing guest rule intact.
- **Alternatives considered**: Allowing guests in directory groups (changes access semantics for guests); forbidding Guest as a mapping target (contradicts FR-020).

### R10 — Role evaluation

- **Decision**: `users.directoryRole` stores the explicit role last sent in the extension attribute `urn:ietf:params:scim:schemas:extension:outline:2.0:User:role` (null when absent or removed). `directoryRoleEvaluator` computes: explicit role, else the highest role among mappings of the person's pushed groups, else the connection's `defaultRole`. It runs inside the request for the person being written and for every member touched by a group change (FR-022), and in `DirectoryRoleReevaluationTask` for the whole workspace after a mapping or default-role change, scheduled from `afterCommit` with non-fatal scheduling (FR-021). The task processes people in batches, one savepoint per person, so a last-admin refusal skips that person only.
  Role changes go through a new command `userRoleChanger`, extracted from the `users.update_role` route so both paths share guest clean-up of `GroupUser` rows and events. Existing guest constraints are kept: Guest requires the `Guests` entitlement, and a person whose email is on a workspace domain cannot become a guest. An explicit Guest role that violates them is `400 invalidValue`; a mapped or default Guest that violates them is skipped in favor of the next rule and logged.
  Last-admin refusals from `User.checkRoleChange` are returned as `409` with a clear `detail` (FR-019).
- **Rationale**: Storing the explicit role is the only way to honor "explicit role then none" and to re-evaluate without the IdP resending.
- **Alternatives considered**: Re-evaluating everything inline on mapping change (unbounded request time for 9,000 people).

### R11 — Who suspended whom

- **Decision**: One new column, `users.directorySuspendedAt`. Invariant: non-null means the directory made the suspension and `suspendedAt` is also set, with `suspendedById` null.
  - Directory deactivates an active person: set `suspendedAt` and `directorySuspendedAt`, rotate `jwtSecret`, emit `users.suspend`.
  - Directory deactivates a person already suspended by an admin: no change; the resource reports `active: false`.
  - Directory activates: only if `directorySuspendedAt` is set; clear both, emit `users.activate`, send the welcome email. Otherwise the resource keeps reporting `active: false` (FR-016).
  - An admin's `users.activate` on a directory-suspended person is refused while Directory Sync is on, and allowed once it is off. **Review**: the spec is silent; allowing it would let Outline admins restore access the IdP removed.
  - `DELETE /Users/{id}` behaves as deactivation and returns `204`; later reads still return the person with `active: false` (FR-015).
- **Rationale**: A single timestamp answers "who", gives the "Suspended by <IdP>" time, anchors the 14-day handover window and feeds the deactivation latency metric.
- **Alternatives considered**: A `suspensionSource` enum plus timestamp (two columns for the same information).

### R12 — Ending access, and keeping handover items alive

- **Decision**: Directory suspension rotates the person's `jwtSecret` in the same transaction. Sessions, collaboration tokens and outstanding Get started links are therefore void permanently, not merely refused while suspended (FR-032, FR-035). API keys and OAuth tokens stop through the existing suspended check (F1).
  `UserSuspendedProcessor` skips users whose `directorySuspendedAt` is set, so authorizations survive for handover. `OAuthInterface` refresh and token lookups refuse suspended users (closes F4). A daily `CleanupDirectoryHandoverTask` destroys remaining OAuth authentications of people still suspended 14 days after `directorySuspendedAt`, matching what happens to a suspended person's authorizations today (US8-3). API keys are left as they are, inert, exactly as for any suspended person.
- **Rationale**: Satisfies D2 with the smallest change: nothing new can authenticate, yet the rows needed for reassignment and for US8-4 (own items work again on reactivation) still exist.
- **Alternatives considered**: Soft-deleting keys and restoring on reassignment (restoring hashed credentials through paranoid rows is fragile and loses US8-4).

### R13 — Get started link

- **Decision**: A JWT signed with the person's `jwtSecret`, `type: "directory-signin"`, carrying `createdAt` and a hash of the email it was sent to. `GET|POST /auth/directory.callback` verifies: type, age ≤ 7 days, signature, email hash equals the account's current email, account not suspended, account still directory-managed, Directory Sync on and available for the team. It then calls the existing `signIn(ctx, "directory", …)` and lands on home. It does not consult `emailSigninEnabled` (FR-030). It is reusable (no Redis claim) (FR-031). Failure of any check redirects to the normal sign-in page with a notice. The route is rate limited and uses the same client-side `follow` redirect to `POST` as `email.callback`, so the token is not re-sent in a `GET` by link scanners and stays out of the redirect chain's logs.
  The link dies when: 7 days pass; the account is suspended (secret rotated, R12); the directory changes the email (hash mismatch, so a link in the old mailbox cannot be used); the person signs out of all sessions (secret rotation); the feature is turned off.
- **Rationale**: Matches how `email-signin` tokens are built, needs no table, and binds the link to one account and one address (FR-032). The email binding matters because FR-033 sends the new link "to the new address only": whoever still reads the old mailbox must not be able to sign in.
- **Alternatives considered**: Opaque tokens in a table (more moving parts; only benefit is individual revocation, which secret rotation already gives). Single-use or shorter-lived links (contradict FR-031; the spec's Assumptions already flag the weakness for review).

### R14 — Audit trail without a human actor

- **Decision**: Add `AuthenticationType.DIRECTORY = "directory"` (enum value added to `events.authType` by migration). SCIM writes use a context with no user, `authType: DIRECTORY`, the request IP, and event data `{ directoryConnectionId }`. `insertEvent` does not fall back to the created user when the context's auth type is `DIRECTORY` (F6). `events.list` with `auditLog: true` includes rows where `actorId IS NULL AND authType = 'directory'`; `presentEvent` returns `actor: null` for them and the client model labels them "Directory sync" (FR-054). Event types gain `actorId: string | null` for user and group events, and every processor and task consuming `users.*`, `groups.*` events is checked for a null actor (`GroupUserNotificationsTask`, `WebsocketsProcessor`, `WebhookProcessor`).
  New audited events with a human actor (FR-055): `directoryConnections.enable`, `.disable`, `.rotate_token`, `.update` (preset, default role, mappings), `users.grant_directory_manager`, `users.revoke_directory_manager`, `api_keys.reassign`, `oauthAuthentications.reassign`. All are added to `EventHelper.AUDIT_EVENTS`.
- **Rationale**: Keeps one audit trail and one event pipeline; no placeholder "system user" that could be signed into or counted as a member.
- **Alternatives considered**: A synthetic bot user per workspace (appears in member lists, counts, mentions).

### R15 — Sync log

- **Decision**: Table `directory_sync_logs`. One row per authenticated request, written after the response has been sent by an un-awaited insert whose failure is logged and counted but never surfaces to the IdP (FR-039). Redaction happens in process before the insert: `authorization`, `proxy-authorization`, `cookie`, `set-cookie` and any header whose normalized name contains `token`, `secret` or `key` are replaced by `"[REDACTED]"`; any `password` key at any depth of the body (case-insensitive, including inside PATCH `value` objects and when `path` is `password`) has its value replaced by the same marker (FR-040, D3). Bodies never pass through Redis or the task queue.
  Search (FR-041): each row stores `identifiers text[]`, the lowercased string leaves of the redacted request body (≤ 255 characters each, capped at 2,500), literals from the `filter` query and the id segment of the path, with a GIN index. The email / external-identifier filter is an exact, case-insensitive match against this array.
  Listing and download share one query builder and one presenter, so the download is exactly the filtered entries in the on-screen shape (FR-042). Download is capped at 10,000 entries per file and says so in the response when truncated. Every read adds `createdAt > now() - 30 days`, and a daily partitioned `CleanupDirectorySyncLogsTask` deletes older rows (FR-043).
- **Rationale**: At roughly 4 requests per second a large workspace writes about 10 million rows in 30 days, so substring search over JSON is not viable, while exact identifier lookup is what support work needs. Writing straight to Postgres keeps credentials and personal data out of Redis.
- **Alternatives considered**: Queue task per request (bodies in Redis, extra latency to appear); `ILIKE` over `requestBody::text` (sequential scans); trigram index (index size comparable to the data).

### R16 — No stored list answers

- **Decision**: Do not cache list responses. FR-010 permits a store but does not require one.
- **Rationale**: Every supported filter is an equality on an indexed column (`lower(email)` within team, `(teamId, externalId)`, primary key, group name within team), and unfiltered lists are paginated at ≤ 200. At the SC-005 load this is a handful of indexed reads per second. Not caching removes the cross-workspace and staleness risks called out in D4 entirely. A new index on `(teamId, lower(email))` is added for the lookup.
- **Alternatives considered**: Redis cache keyed by connection id, resource type, a per-type version counter and the normalized query. Kept as the documented follow-up if load tests against SC-005 show a need; the key must include the connection id.

### R17 — Availability, switches and the on/off state

- **Decision**:
  - Instance switch: env `DIRECTORY_SYNC_ENABLED` (default `true`). When false, `/scim/v2` answers `404`, policies deny, and no settings appear. On cloud this is also the rollout switch.
  - Plan: new `PlanFeature.DirectorySync` (automatically part of Business and Enterprise). A helper `isDirectorySyncAvailable(team)` is true when the instance switch is on and either the instance is not cloud-hosted or the team has the entitlement (FR-053, F12).
  - On/off: new `TeamPreference.DirectorySync` (boolean). It is **not** added to the `teams.update` schema, so it can only change through `directorySync.enable` / `directorySync.disable`, which are admin-only and, in one transaction, set the preference, create the connection row if missing, clear token hashes on disable and write the audit event (FR-045, FR-051).
- **Rationale**: Policies already receive the actor's team, so "is the directory in charge right now" is a cheap synchronous check everywhere name, email, role and group edits are authorized.
- **Alternatives considered**: An `enabled` column on the connection only (policies would need the connection loaded on every user and group check).

### R18 — Permissions

- **Decision**: New boolean column `users.isDirectoryManager`. Policy abilities on `Team`:
  - `manageDirectorySync`: same team, feature available and on, actor not suspended, and actor is admin, or `isDirectoryManager` and not a guest.
  - `toggleDirectorySync`, `grantDirectoryManager`, `reassignHandover`: admin only.
  On `User`: `update` name/email and `promote`/`demote`/`activate` deny for directory-managed people while the feature is on, including for the person themselves (FR-018, FR-023).
  All `directorySync.*` routes, the grant/revoke routes and reassignment require `AuthenticationType.APP`. **Review**: this means an API key or OAuth app cannot mint SCIM tokens, read the sync log or edit role mapping on a person's behalf.
  The flag is ignored when the holder is suspended (the authentication middleware already refuses them) and is cleared when the holder becomes a guest.
- **Rationale**: A dedicated column is explicit, queryable and auditable; `UserFlag` values are counters intended for non-security state. Restricting to app sessions follows the repository rule for credential-management routes.
- **Alternatives considered**: A new `UserRole` (would ripple through every role comparison); a team-level list of manager ids (no referential integrity).

### R19 — Welcome and email-change messages

- **Decision**: One template, `DirectoryWelcomeEmail`, with a `variant` of `welcome` or `emailChanged` that only changes the heading and subject (FR-033). It is scheduled from `afterCommit` with non-fatal scheduling, so mail problems never fail or delay the request (FR-034). `beforeSend` reloads the recipient and returns false if the account is suspended, deleted, no longer managed, or its email no longer equals the address the message was built for. The link is generated at schedule time against the post-commit `jwtSecret`. Sent on create and on directory reactivation; not on link (FR-029). `UserCreatedProcessor` already skips its own welcome email for accounts that have never been active, so there is no duplicate.
- **Rationale**: Reuses `BaseEmail`, the workspace's usual sender and the repository rule that send-time checks live in `beforeSend`.

### R20 — Handover

- **Decision**: Handover items are computed, not stored: API keys (not deleted, not expired) and OAuth authentications (grouped by `grantId`) whose owner has `directorySuspendedAt` within the last 14 days. `DirectoryHandoverSummaryTask` (daily cron, partitioned by team) sends one `DirectoryHandoverEmail` per active admin when the list is non-empty (FR-037). `directorySync.handover.list` and `directorySync.handover.reassign` are admin-only. Reassignment requires the target to be active, in the same workspace and, for API keys, allowed to hold one (`createApiKey` policy); it updates `userId` (for every row of the grant for OAuth), keeps scopes, and writes an audit event with previous and new owner (FR-038). The dialog shows the warning about holders of the existing secret. Reactivation needs no extra step: items still owned by the person work again and drop out of the list (US8-4).
- **Rationale**: No new table; the window is a pure function of `directorySuspendedAt`.

### R21 — Profile fields and photo

- **Decision**: New `users.title` (≤ 255 characters), presented to everyone who can read the user and shown on the profile (FR-013). Name comes from `name.formatted`, else given plus family name, else `displayName`, else the local part of the email; it must pass the existing `User.name` validators or the request is `400 invalidValue`. A photo URL is handed to the existing `UploadUserAvatarTask` (same fetch safeguards, size limits and `AvatarUpdated` handling as SSO avatars); failure keeps the old avatar and never fails the request.
- **Rationale**: "Same handling and safeguards as avatars from single sign-on" is met by using the same task.

### R22 — Observability

- **Decision**: `Metrics` counters and timings: `scim.request` (tags: status class, method, resource type, idp preset), `scim.request.duration`, `scim.auth.failed`, `scim.rate_limited`, `scim.log.write_failed`, and `scim.deactivation.duration` (request received to commit). Application logs for SCIM carry connection id, team id, method, path template and status only; never headers, tokens or bodies (FR-056).

### R23 — Testing approach

- **Decision**: Vitest, collocated: `server/routes/scim/*.test.ts` (protocol, tenant isolation, IdP quirks, atomicity), `server/routes/api/directorySync/*.test.ts` (management and permissions matrix), command and task tests, policy tests, and component-level tests only where logic exists on the client. Isolation tests use two teams with the same allowed domain and assert `404` plus unchanged rows after reload. Lock behavior is verified with separate transactions as the repository rules require. The published Okta and Entra conformance suites (SC-003) are run manually against a deployed instance and are described in [quickstart.md](./quickstart.md).

## Open items for reviewers

None of these block planning; each has a decision above.

1. Admins cannot lift a directory-made suspension while Directory Sync is on (R11).
2. Management routes are limited to app sessions (R18).
3. Get started link strength is as specified; R13 adds email binding and permanent invalidation on suspension but keeps 7 days and reuse.
4. Download cap of 10,000 entries per file (R15).
5. List responses are not cached (R16).
