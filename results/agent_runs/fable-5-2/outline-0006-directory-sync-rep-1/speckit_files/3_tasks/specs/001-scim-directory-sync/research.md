# Phase 0 Research: Directory Sync (SCIM 2.0 provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the spec and from reading the repository at commit `a172a1775`. Items marked **Needs confirmation** are judgment calls that go beyond what the spec states; they are safe defaults, not settled product decisions.

## Findings about the existing code that shape the design

| Area | What exists today | Consequence |
|---|---|---|
| Suspension | `server/middlewares/authentication.ts` and `server/utils/jwt.ts` refuse suspended users for sessions, API keys and OAuth access tokens. `users.suspend` events drive `WebsocketsProcessor` (disconnect sockets), `CollaborationAuthorizationProcessor` (invalidate live editing) and `UserSuspendedProcessor` (delete OAuth authentications, asynchronously). | Directory suspension reuses the `users.suspend` event. Credentials are additionally revoked inside the request transaction, see R6. |
| Last admin | `User.checkRoleChange` (`@BeforeUpdate`) refuses a demotion or suspension that leaves no active admin, under the `users:<teamId>` advisory lock. | FR-026 and US1-6 are already enforced at model level. The SCIM layer only translates the error. |
| Suspension origin | `users.suspendedById` is the only record of who suspended. | A new column is needed to tell directory suspensions from admin suspensions (FR-021). |
| Email uniqueness | `users_email` is a plain btree on `email`. There is no unique index per workspace and no index on `lower(email)`. | Uniqueness is enforced under the `users:<teamId>` advisory lock plus a new functional index, see R8. |
| Email sign-in | `plugins/email/server/auth/email.ts`: one-time, 10-minute, IP-bound link. Users with an SSO authentication are redirected to SSO instead of being sent a link. Link pre-fetching is defeated with a client-side `follow=true` POST. | The welcome link must not be stronger than this, see R9. |
| SSO first sign-in | `userProvisioner` attaches a first SSO sign-in to an existing account when the provider reports a verified, matching email. | SSO-only workspaces work with directory-created accounts with no change. |
| Groups | `Group.externalId` scopes the name-uniqueness validation. `ExternalGroup` + `groupsSyncer` implement group sync at SSO sign-in, keyed by `authenticationProviderId`. `groups.createdById` and `group_users.createdById` are `NOT NULL`. Guests cannot be group members (`groups.add_user`, `users.update_role`). | Pushed groups need their own identity table, a nullable creator, and a membership record that survives the guest rule, see R10. |
| Audit events | `Model.insertEvent` writes `actorId` from `ctx.auth.user`. `events.list` filters `actorId IS NOT NULL`, and `presentEvent` calls `presentUser(event.actor)`. `events.authType` is `varchar`. | Events with no person as actor need changes in the list route and presenter, see R12. |
| Plans | `PlanFeature` / `PlanHelper` / `teamHasEntitlement`. `Team.plan` returns `Community` in this repository; Business and Enterprise get every `PlanFeature` value automatically. | Availability is a new `PlanFeature.DirectorySync` on cloud and an operator switch on self-hosted, see R2. |
| Rate limiting | `defaultRateLimiter()` in `server/main.ts` applies 1,000 requests per 60 s per IP (or per credential) to every route. | 25 requests per second from one IdP address would be throttled. The SCIM mount needs its own limiters, see R4. |
| Routing | `/api` is an RPC Koa app with CSRF verification and the `{ data, policies }` envelope. `/mcp` and `/oauth` are separate Koa apps mounted in `server/services/web.ts`. Plugins can only add routers under `/api`. | The SCIM protocol surface is a new Koa app mounted at `/scim/v2`, see R1. |
| Outbound fetch | `server/utils/fetch.ts` uses the vendored request-filtering agent. `UploadUserAvatarTask` → `attachmentCreator` → `FileStorage.storeFromUrl(..., { imagesOnly })`. | Photos reuse `UploadUserAvatarTask` unchanged (FR-019). |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | No ratified principles exist. `AGENTS.md` is used as the gate source, see plan.md. |

## Decisions

### R1. Where the feature lives

- **Decision**: Core code, not a plugin. Protocol surface in `server/routes/scim/` (own Koa app mounted at `/scim/v2`, before CSRF middleware). Management RPC in `server/routes/api/directorySync/`. Models in `server/models/`, policies in `server/policies/`, commands in `server/commands/`, tasks and processors in `server/queues/`. Client in `app/scenes/Settings/DirectorySync.tsx` and `app/scenes/Settings/components/`.
- **Rationale**: The feature changes `User`, `Group`, the user and group policies, the events route and the rate limiter. The plugin hooks cannot mount a non-`/api` router, and plugin models already live in `server/models/` (for example `WebhookSubscription`). `/mcp` and `/oauth` are the precedent for protocol-shaped surfaces.
- **Alternatives considered**: A `plugins/scim` plugin (would need a new mount hook and would still edit core models and policies). Serving SCIM under `/api` (CSRF verification, RPC envelope and error format are all wrong for SCIM clients).

### R2. Availability (FR-015)

- **Decision**: One helper, `DirectorySyncHelper.isAvailable(team)`, used by policies, the SCIM authenticator and the team presenter:
  - Self-hosted: available unless the operator sets `DIRECTORY_SYNC_ENABLED=false`. The entitlement is not consulted.
  - Cloud: requires `teamHasEntitlement(team, PlanFeature.DirectorySync)` and, until general availability, the staged-rollout flag `TeamFlag.DirectorySync` on the team. `DIRECTORY_SYNC_GENERAL_AVAILABILITY=true` removes the flag requirement.
  - When `DIRECTORY_SYNC_ENABLED=false`, the `/scim/v2` app is not mounted and the settings entry, routes and presenter fields are absent.
- **Rationale**: Matches the spec's "every self-hosted installation, where an operator setting can hide it entirely" and the staged cloud rollout. Existing entitlements (Guests, AuditLog, GroupSync) are not touched.
- **Alternatives considered**: Gating self-hosted on the entitlement (contradicts FR-015, `Team.plan` is `Community` there). A `TeamPreference` for rollout (admins can edit preferences through `teams.update`, so it cannot gate a plan feature).

### R3. Token format, storage and authentication (FR-003, FR-010, FR-011)

- **Decision**:
  - Value: `ol_scim_` followed by 40 characters from `randomString` (about 238 bits). Total length 48, which the existing `ApiKey.match` (38 word characters after the prefix) and JWT parsing both reject, so a directory token can never authenticate on `/api`, `/mcp` or the collaboration server. A test asserts this.
  - Storage: SHA-256 hex in `tokenHash` (same construction as `ApiKey.hash`; the value has full entropy so a slow hash adds nothing), plus the last four characters for display. The plain value exists only in the response to `directorySync.rotate_token`.
  - Rotation: the current hash moves to `previousTokenHash` with `previousTokenExpiresAt = now + 1 hour`, or is discarded when `revokePrevious` is true. A third rotation overwrites the previous slot, so at most two tokens are ever valid.
  - Lookup: one query on the hash with the expiry, `enabled`, team not deleted or suspended, and `DirectorySyncHelper.isAvailable`. Every failure, including a malformed header, a disabled connection and an unavailable plan, returns the identical SCIM 401 body and headers.
  - The header is the only accepted transport (`Authorization: Bearer`). Query-string and body tokens are ignored.
- **Rationale**: Reuses the hashing convention already reviewed for API keys. A uniform 401 satisfies "MUST NOT disclose whether any workspace, person or group exists".
- **Alternatives considered**: A separate tokens table (the spec caps tokens at two, columns are simpler). Reusing `ApiKey` (ties the token to a person and to `/api` scopes).

### R4. Rate limiting (FR-008, SC-005)

- **Decision**:
  - `defaultRateLimiter()` skips paths under the SCIM mount. The SCIM app applies its own two limiters, both on `Redis.ephemeralClient`.
  - Failed authentication: keyed by `ctx.ip`, 30 failures per 60 s. The limiter is checked before the token lookup (a blocked address gets 429 without touching the database) and consumed only on failure. A token that does not have the `ol_scim_` prefix and the right length is rejected without a database query.
  - Authenticated: keyed by the token hash, 3,000 points per 60 s (50 per second sustained, bursts allowed), scaled by `RATE_LIMITER_MULTIPLIER`. Exceeding it returns 429 with `Retry-After` and a SCIM error body. These requests are recorded in the sync log.
- **Rationale**: 9,000 checks every 40 minutes is under 4 per second on average, and 25-per-second bursts fit inside the window. The per-address limiter stops token guessing without ever throttling a valid IdP that shares an address with an attacker's failed attempts, because successful requests do not consume it.
- **Alternatives considered**: Raising the global default (affects every route). A one-second window of 50 (rejects harmless short bursts above 50).

### R5. SCIM protocol coverage (FR-001, FR-002, FR-005)

- **Decision**: Hand-written, with no SCIM dependency. Small, separately tested modules in `server/routes/scim/`: filter parser (only `attr eq "value"` for the five attributes in FR-002, everything else is `invalidFilter`), PATCH operation normalizer, attribute projection, error formatter, and zod schemas for bodies. Unsupported and advertised as such in `ServiceProviderConfig`: bulk, sort, ETag, change password. `filter.maxResults` is 200.
- **IdP shapes normalized before validation**: boolean sent as `"True"`/`"False"`; operation names in any case (`Replace`); PATCH with no `path` and an object value; `emails` with no `type` or `primary` (first is primary); value-path filters such as `emails[type eq "work"].value` and `members[value eq "<id>"]`; `remove` on `members` with the ids in `value` (Entra) or in the path (Okta); PUT used for every change; `password` present on POST and PUT.
- **PUT and `active`**: when a PUT omits `active`, the account's state is left unchanged. It is never treated as `true`.
- **Rationale**: The supported grammar is tiny and every published IdP quirk is a data-shape issue that a generic library does not solve. A dependency would also add parsing surface on an unauthenticated-adjacent endpoint.
- **Alternatives considered**: `scim2-parse-filter` and `scim-patch` from npm (full grammar we must then restrict, extra supply-chain surface).

### R6. What a directory deactivation does (FR-021, FR-036, SC-001)

- **Decision**: One command, `directoryUserSuspender`, inside the request transaction, with the row locked `NO_KEY_UPDATE`:
  1. Sets `suspendedAt`, `suspendedById = null`, `suspensionSource = "directory"` through `updateWithCtx(..., { name: "suspend" })`, so the existing last-admin hook and the existing `users.suspend` processors run.
  2. Rotates `jwtSecret`, so sessions, collaboration tokens and transfer tokens issued before the suspension stay invalid even after a later reactivation.
  3. Records a handover item for each API key and each OAuth authentication the person owns (name, kind, last use, never the secret), then soft-deletes the API keys and destroys the OAuth authentications. Revocation is permanent: reactivation does not bring them back.
  4. Deletes the person's unredeemed welcome links.
- **Rationale**: The transaction commit is the moment access ends for every credential type, because the authentication middleware reads the user row on each request. Socket disconnection and collaboration invalidation follow through the queue within seconds, inside the 60-second bound. Permanent revocation matches "refused from that moment" and "set up a replacement"; a key that silently works again on reactivation would be a surprise to the admins who were told it stopped.
- **To verify during implementation** (each with a test): the OAuth refresh-token grant in `server/routes/oauth`, passkey sign-in in `plugins/passkeys/server/auth`, email sign-in and SSO sign-in all refuse a suspended user. The first two were not confirmed by reading during planning.
- **Alternatives considered**: Relying on the suspension check alone (keys and old sessions revive on reactivation). Leaving OAuth deletion to the asynchronous `UserSuspendedProcessor` (correct today because of the suspension check, but the handover list needs the rows before they are deleted).

### R7. Suspension origin and reactivation (FR-021)

- **Decision**: New nullable column `users.suspensionSource` (`"admin"` | `"directory"`). `users.suspend` sets `"admin"` (also when the account is already suspended by the directory, which makes the suspension sticky). `users.activate` clears it. The directory unsuspends only when `suspensionSource = "directory"`. Existing suspended rows have `null`, which is treated as an admin suspension. When the directory sends `active: true` for an admin-suspended account, the request succeeds and the response shows `active: false`.
- **Rationale**: Fails closed for historical suspensions. Returning success with the true state avoids an IdP retry loop while still telling the IdP the truth.

### R8. Matching, linking and uniqueness (FR-016 to FR-018)

- **Decision**:
  - `userName` and the primary email are compared after trimming and lowercasing; a mismatch is a 400 `invalidValue`. The stored email is lowercased, as the rest of the product does.
  - Create runs under the `users:<teamId>` advisory lock: look up by `lower(email)` in the workspace; link if found, create otherwise. Soft-deleted accounts are not matched.
  - New index `users_team_id_lower_email` on `("teamId", lower(email))`, created concurrently. New partial unique index on `("teamId", "scimExternalId")` where `scimExternalId IS NOT NULL AND "deletedAt" IS NULL`.
  - An `externalId` already attached to another account in the workspace is a 409 `uniqueness`. The error text names only the attribute.
  - Provisioned people are accepted whatever their domain (spec assumption); `inviteRequired` and allowed domains are not applied.
- **Rationale**: A unique index on email cannot be added safely because existing workspaces may contain historical duplicates. The advisory lock is the one the model already uses for user-count invariants.
- **Residual risk**: An invite or SSO sign-up racing a SCIM create for the same new address does not take the lock. `userInviter` and `userProvisioner` are changed to take it too.

### R9. Welcome link (FR-032 to FR-034)

- **Decision**:
  - A random 32-byte token, stored only as a SHA-256 hash in `directory_welcome_links` with the account, the workspace, the lowercased email it was issued for, `expiresAt = now + 7 days` and `consumedAt`.
  - Route `GET|POST /auth/directory.welcome`, rate limited, using the same `follow=true` client-side POST as `email.callback` so that mail scanners do not spend the link.
  - Direct sign-in happens only when all of these hold: the link exists and is not expired; `consumedAt` was null and is claimed atomically (`UPDATE ... WHERE "consumedAt" IS NULL`); the account is not suspended; the account's email still equals the link's email; the workspace's connection is enabled; `team.emailSigninEnabled` is true; and the account has no SSO authentication (the same rule the email sign-in route applies). The session is created by the existing `signIn(ctx, "email", ...)`, so its lifetime is the normal one.
  - Any other case for a known, unexpired link redirects to the workspace sign-in page with the email prefilled. An unknown or expired token redirects to the sign-in page with nothing prefilled.
  - Links are deleted when the account is suspended, when its email changes and when Directory Sync is turned off.
- **Rationale**: A database row gives one-time use, server-side revocation and nothing recoverable from a database dump. Mirroring the email route's SSO rule keeps the link from being a way around SSO for a person who already signs in with it.
- **Alternatives considered**: A JWT signed with `jwtSecret` (cannot be revoked individually without rotating the secret, and would be invalidated by step 2 of R6 only by accident).

### R10. Groups (FR-029, FR-030)

- **Decision**:
  - `directory_groups` holds the IdP's group identity and points at the Outline group it produced. The SCIM `id` of a group is the Outline group id, and only groups with a `directory_groups` row for the calling connection are visible to SCIM. Every other group id is 404, so the directory can never read, change or delete a hand-made group.
  - Creating a group always creates a new Outline group. `Group.externalId` is set to `scim:<directoryGroupId>`, which keeps it out of the name-uniqueness scope of hand-made groups (`externalId` null) and of SSO-synced groups. Two pushed groups with the same display name are refused with 409 `uniqueness`.
  - `groups.directoryConnectionId` is the lock marker used by the `update` and `delete` group policies, so `groups.update`, `groups.delete`, `groups.deleteAll`, `groups.add_user`, `groups.remove_user` and `groups.update_user` refuse pushed groups without an extra query.
  - `directory_group_members` records the membership as the directory pushed it. Outline `group_users` rows are created only for members whose role is not Guest, and are created or removed when a role change crosses that line. This is what lets "members of Contractors are Guests" work.
  - Membership changes create and destroy `GroupUser` rows one by one with the request context, so the per-item `groups.add_user` / `groups.remove_user` events reach the collaboration and websocket processors. A request naming an unknown member is refused as a whole with the identifier in the error.
  - `groups.createdById` and `group_users.createdById` become nullable for rows created by the directory.
- **Rationale**: Separation by construction is simpler to verify than "never adopt" checks.
- **Alternatives considered**: Reusing `ExternalGroup` (requires an authentication provider and would let sign-in group sync and SCIM touch the same rows).

### R11. Roles (FR-023 to FR-028)

- **Decision**: One pure function, `DirectoryRoleResolver.resolve`, used everywhere:
  1. `users.directoryRole` (the explicit role last sent in `urn:ietf:params:scim:schemas:extension:outline:2.0:User:role`), else the highest role mapped from the person's `directory_group_members`, else `defaultRole`.
  2. While `directoryAdminAssignment` is off: an explicit `admin` is refused at the request (400); a resolved Admin is never applied; an account that currently holds Admin is skipped entirely and its role stays editable in Outline. The check is made at resolution time as well as when mappings are saved, so a mapping saved while the setting was on cannot promote after it is turned off.
  3. Guest is assignable only when the workspace has the existing `PlanFeature.Guests` entitlement and the person's email is not on an allowed domain (the two rules `users.update_role` applies). An explicit Guest that breaks them is refused; a mapped or default Guest that breaks them resolves to Viewer.
  4. The last-admin model hook applies to every change; the SCIM layer returns 400 and the background task records an audit event and skips the person.
- **`directoryAdminAssignment` is a `TeamPreference`**, changed through the existing admin-only `teams.update`. It has to be per workspace, not per connection, because FR-041 applies it in linked workspaces that have no connection of their own. Turning it on shows a confirmation that states the consequence and the number of directory-managed admins whose role would change.
- **Re-evaluation** (FR-027, SC-011): `DirectoryRolesReevaluateTask`, scheduled from `afterCommit` with non-fatal scheduling after a mapping, default-role or preference change. One set-based query computes the resolved role for every managed person; only rows that differ are updated, each in its own transaction with model hooks.
- **Role changes share one command**, `userRoleChanger`, extracted from the `users.update_role` route, so guest group clean-up behaves the same from both callers.
- **Needs confirmation**: the Viewer fallback in point 3.

### R12. Audit attribution (FR-051)

- **Decision**: Directory mutations run with a context that has no user, `authType = AuthenticationType.DIRECTORY` (new enum member; the column is `varchar`), and `event.data.directoryConnectionId`. `events.list` includes rows with a null actor when `authType` is `directory`; `presentEvent` returns `actor: null` for them and clients render "Directory sync". Management actions (`directorySync.enable`, `.disable`, `.rotate_token`, `.update`, `.add_manager`, `.remove_manager`, `.link_request`, `.link_approve`, `.link_remove`) are ordinary events with the acting person and are added to `EventHelper.AUDIT_EVENTS`.
- **To verify during implementation**: every processor that handles `users.*` and `groups.*` events tolerates a null `actorId` (`NotificationsProcessor`, `WebsocketsProcessor`, `plugins/webhooks` `WebhookProcessor`, `UserDemotedProcessor`, `AvatarProcessor`).
- **Alternatives considered**: A synthetic system user per workspace (appears in member lists and seat counts, and is one more account that could be signed in to).

### R13. Sync log (FR-043 to FR-047, SC-006)

- **Decision**:
  - Written with a direct insert from a `finish` listener on the response, not awaited by the request and not sent through the queue. A failed insert is logged and counted in a metric.
  - Redaction happens before the row is built, in `ScimRedactor`: header values are replaced by `[REDACTED]` for `authorization`, `proxy-authorization`, `cookie`, `set-cookie` and any header whose name matches `auth|token|secret|key|password|signature|credential|session`; every value under a body key that matches `password` (any case, any depth) and every PATCH operation whose `path` matches `password` is replaced; any remaining occurrence of the presented token string in any stored string is replaced. A body that is not valid JSON is not stored; a marker with its length is stored instead, because it cannot be redacted reliably.
  - Stored bodies are capped at 256 KB each with a truncation marker.
  - Search (FR-045): at write time the lowercased string leaves of the redacted body, the filter value and the path identifiers are stored in a `searchTerms text[]` column with a GIN index. Filtering by email or IdP identifier is an exact, case-insensitive match on that array.
  - Reads filter on `createdAt > now - 30 days` as well as relying on the daily `CleanupDirectorySyncLogsTask`, so an entry stops being visible at 30 days regardless of when the task runs.
  - Download uses the same presenter as the list, capped at 10,000 entries per file.
  - Requests that fail authentication are written to the operational log only.
- **Alternatives considered**: Writing through the queue (adds latency to the one-second bound). Full-text search over bodies (heavier, and substring search over JSON is not needed for exact identifiers).

### R14. List answers and caching (FR-009)

- **Decision**: No response cache in the first version. Lists and filters are served from indexed queries scoped by the token's workspace.
- **Rationale**: The dominant traffic is read-by-id and `userName eq`, both single-index look-ups. Without a cache, answers are always current and cannot cross workspaces. If measurements later justify a cache, its key must include the workspace id and the link set, it must be cleared on every directory write, and its lifetime must be at most 10 minutes.

### R15. Several workspaces (FR-038 to FR-042)

- **Decision**:
  - `directory_workspace_links` with `pending` and `approved` states. An admin of the connected workspace requests by the other workspace's address; the response is the same whether or not that workspace exists. Admins of the other workspace see the pending request (connected workspace name and requesting admin) in their Directory sync settings and approve or decline. Pending requests expire after 7 days. Both sides can remove a link; removal takes effect on the next request because the link set is read per request.
  - The approval dialog states what is being granted: the other workspace's directory will be able to suspend, reactivate, rename and change the sign-in email of people in this workspace.
  - Each SCIM request builds a `DirectoryScope` (connection, workspace id, approved linked workspace ids). Every person look-up goes through one resolver that takes the scope; an id outside it produces the same 404 as an id that does not exist.
  - Unfiltered lists and all group operations use the connected workspace only. `userName eq` checks the connected workspace, then linked ones in link-creation order.
  - A lifecycle or profile change applies to the addressed account and to the account with the same lowercased email in every other workspace in scope, in one transaction, taking the per-workspace advisory locks in sorted order.
  - **A linked workspace's own protections skip that workspace instead of refusing the request**: last admin, Admin email with the preference off in that workspace, or an email already used there. The skip is recorded as an audit event in the linked workspace and in the sync log entry. The same conditions in the connected workspace refuse the request.
  - Creation is never fanned out.
  - Linking is offered only on cloud (self-hosted installations have one workspace).
- **Rationale for the skip rule**: A condition in workspace B must not stop workspace A's leaver from being suspended, and the IdP has no way to act on B's condition.
- **Needs confirmation**: the skip rule (FR-007 says each request applies entirely or not at all; this plan reads that as applying to the connected workspace and to everything actually changed, which is one transaction).

### R16. Directory managers (FR-048 to FR-050)

- **Decision**: Boolean column `users.directoryManager`. Policy helper `canManageDirectorySync(actor, team)` = available and (admin, or active Member with the flag). The flag is cleared by a model hook whenever the role changes away from Member or the account is suspended, so it does not come back silently on a later promotion. All `directorySync.*` routes require `AuthenticationType.APP`: an API key or OAuth token can neither mint a directory token nor read the log. Enabling, disabling, manager grants and links additionally require Admin.
- **Token-owner alert**: `DirectoryTokenOwnerProcessor` listens for `users.suspend`, `users.demote`, `users.delete` and `directorySync.remove_manager`; when the affected person generated the current token and can no longer manage directory sync it emails the active admins once per token (`tokenOwnerAlertSentAt`).

### R17. Managed fields are read-only (FR-022, FR-028)

- **Decision**: `users.directoryConnectionId` is the managed marker. It is set when the directory creates, links or updates an account and cleared in bulk when Directory Sync is turned off or a link is removed, while `scimExternalId` is kept so that reconnecting does not duplicate people. New policy abilities `updateName`, `updateEmail` and `updateRole` on `User` deny when the marker is set (with the Admin exception in R11). They are enforced in `users.update`, both `users.updateEmail` routes (request and confirmation, so a confirmation link issued before the account became managed cannot be used), `users.update_role`, the MCP user tools, and the SSO sign-in path in `userProvisioner` / `accountProvisioner` where it copies profile fields.
- The presenter exposes `isDirectoryManaged`, `suspendedByDirectory`, `suspendedAt` and `title` under `includeDetails`; the policy result drives the read-only controls and the badge. The badge label comes from the connection's provider.

### R18. Handover notifications (FR-037)

- **Decision**: `directory_handover_items` rows written in R6. `DirectoryHandoverDigestTask` (daily cron) emails each workspace's active admins the items that are undismissed and younger than 14 days, with links to the API keys and Applications settings. `directorySync.handover_dismiss` is admin-only. Rows older than 14 days are deleted by the same task.

### R19. Email change (FR-020, FR-035)

- **Decision**: Applied immediately in the transaction. Refused in the connected workspace when the address belongs to another account (409 `uniqueness`) or when the account holds Admin and the preference is off (400). After commit: `DirectoryEmailChangedEmail` to the new address (button to the workspace sign-in page) and the existing `EmailUpdatedEmail` to the old address. Welcome links for the account are deleted. Neither message carries a token.

### R20. Observability (FR-052)

- **Decision**: One `Logger.info("scim", ...)` line per request with method, route template, status, duration and workspace id; no query string, headers or body. Metrics through the existing `Metrics` helper: request count tagged by status class and provider, request duration, and deactivation duration measured from request receipt to commit plus from event creation to socket disconnection in the processor.

## Open items carried forward

- The ten "Decisions that differ from the PRD" in the spec are still unconfirmed by the PRD's author. This plan implements the spec as written.
- **Needs confirmation**: R11 point 3 (Viewer fallback) and R15 (linked workspaces are skipped, not refusing).
- Not covered by the spec and left unchanged: webhook subscriptions and third-party integrations created by a deactivated person keep running.
