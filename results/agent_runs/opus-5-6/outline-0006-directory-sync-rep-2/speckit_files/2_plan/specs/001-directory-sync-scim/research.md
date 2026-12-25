# Research: Directory Sync (SCIM 2.0 provisioning)

**Date**: 2026-12-25 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Findings come from reading this repository. No one was available to confirm choices, so each decision below was made here. Those marked **(confirm)** interpret or extend the spec and should be checked in review.

## R1. Where the SCIM interface lives

- **Decision**: A separate Koa app in `server/routes/scim/`, mounted at `/scim` in `server/services/web.ts` beside `/api` and `/mcp`. Resources are under `/scim/v2`. It is mounted only when `SCIM_ENABLED` is true. Any host is accepted; the token alone selects the workspace.
- **Rationale**: SCIM needs `GET/POST/PUT/PATCH/DELETE`, its own error format and `application/scim+json`. The `/api` app is POST-only RPC, wraps responses, coalesces bodies and checks CSRF. `/mcp` is the precedent for a separate protocol app. Mounting before `attachCSRFToken` keeps cookies out.
- **Alternatives**: A plugin (`Hook.API` only mounts under `/api`, and this feature changes core models); a SCIM library (none is in the project, and the needed subset is small and full of IdP exceptions).

## R2. Token format, storage and authentication

- **Decision**: Tokens are `ol_scim_` + 48 random characters, stored as a SHA-256 hash in `directory_tokens`. A dedicated `scimAuth` middleware reads the `Authorization: Bearer` header only. It checks the shape first, then loads token, connection and team in one indexed query.
- **Rationale**: Matches `ApiKey` and `OAuthAuthentication`. A long random value (about 285 bits) needs no slow hash. The length means `ApiKey.match` (exactly 38 characters) never matches, so `/api` refuses it; `scimAuth` in turn accepts nothing else (FR-006). A separate table gives each token its own expiry, creator, approval and last use.
- **Rotation**: Under a row lock on the connection, generating a token revokes every older token except the current one, whose expiry becomes at most one hour away. Approval is never inherited.
- **Alternatives**: Columns on the connection (duplicated current/previous fields); JWT (cannot be revoked without a lookup).

## R3. Rate limiting

- **Decision**: Exempt `/scim` from `defaultRateLimiter` in `server/main.ts` and apply two limiters built with `RateLimiterRedis` on `Redis.ephemeralClient` with an in-memory fallback:
  1. 50 requests per second, keyed by connection id, after authentication. Applied even when `RATE_LIMITER_ENABLED=false`, because FR-014 is unconditional.
  2. Failed authentications, 60 per minute per IP. Once exceeded, further *failures* get 429 instead of 401; valid tokens still pass.
- **Rationale**: The default limiter allows 1,000 requests per minute per IP. A single IdP at 25 per second sends 1,500, and one IdP's customers share egress addresses. An IP limit on valid requests would therefore break FR-014 and let one customer block another.
- **Alternatives**: The route-level `rateLimiter()` (keyed by path and IP, so it splits by resource id and shares across customers).

## R4. Reuse of lookup answers (FR-015)

- **Decision**: No response cache. Lookups are served from Postgres with the indexes in [data-model.md](./data-model.md#indexes). The lookup metric is still emitted with `reused:false`, so the FR-061 dashboard is truthful.
- **Rationale**: FR-015 permits reuse but does not require it. Names, emails, roles and groups change from many places, including bulk statements that skip model hooks, so correct invalidation would touch all of them. SC-005 needs about 4 lookups per second and FR-014 needs 25, both easy for an indexed query. This also removes the cross-workspace leak found in the PRD design.
- **Alternatives**: A workspace-keyed cache with a version counter; revisit only if load tests miss the target.

## R5. Directory state separate from Outline state

- **Decision**: Store what the directory *says* in new tables (`directory_users`, `directory_groups`, `directory_group_members`) and derive what Outline *enforces* (`users.role`, `users.suspendedAt`, `group_users`).
- **Rationale**: FR-037 requires reporting memberships that Outline does not hold (guests cannot be in `group_users`). FR-026 requires changes received during suspension. A Guest mapped by group must also stay stable (US4-4), which is impossible if becoming a guest deletes the evidence.
- **Projection rule**: a `group_users` row exists exactly when the directory lists the person and their Outline role is not Guest. Suspended people keep theirs, as today.
- **Alternatives**: Extend `external_groups`. It requires an `authenticationProviderId`, drives the sign-in group sync, and its presence permanently blocks editing in `groups.*`, whereas FR-007 makes groups editable when sync is off.

## R6. Matching and adopting people

- **Decision**: `POST /Users` matches by case-insensitive email in the connected workspace. A `PUT`, `PATCH` or `DELETE` by id on an unmanaged account also makes it directory-managed. **(confirm)**
- **Rationale**: Lists must return unmanaged people so IdPs can match them. Okta and Entra then write to the id they found and never send a `POST`. Without adoption those people would silently stay unmanaged.
- **Concurrency**: An advisory lock on `directory-email:<teamId>:<email>` through `LockHelper` prevents duplicates between concurrent creates. `users` has no unique email constraint and existing data may hold duplicates that differ in case. More than one match is refused as a conflict and reported as a problem.
- **Identifiers**: `externalId` is optional, because not every IdP sends it. A missing identifier never counts as equal, so FR-018 reactivation through `POST` needs one. Lookup followed by `active: true` works without it.

## R7. Only directory groups are exposed

- **Decision**: `/Groups` returns only groups created by this connection. Existing Outline groups are invisible to it. `groups.externalId` is set to the group's own id; the IdP's identifier is stored in `directory_groups`.
- **Rationale**: Okta can link to a group it finds by `displayName` and then overwrite its members, which is the takeover FR-034 forbids. `Group` validates name uniqueness per `externalId`, so a distinct value lets two groups named "Engineering" coexist without weakening the validator. A set `externalId` also stops `GroupUserNotificationsTask` notifying people about sync changes.

## R8. Suspension origin and lifting

- **Decision**: Two independent holds on `users`: the existing `suspendedById` (admin) and a new `suspendedByConnectionId` (directory). `suspendedAt` is set while either applies. Each side removes only its own hold.
- **Rationale**: Satisfies FR-025 in both directions. If an admin suspends someone whom IT later disables, lifting the admin's hold must not let the leaver back in. A legacy row with `suspendedAt` and neither id counts as an admin hold.

## R9. Ending access within 60 seconds

- **Decision**: One command, `userDirectorySuspender`, does the following in the request's transaction: set the hold; rotate `jwtSecret`; delete API keys, OAuth authentications and OAuth authorization codes; revoke welcome links; clear the directory manager permission; and record handover items. After commit it clears the email verification code, publishes `AuthenticationExtension.invalidate({ userIds })`, and emits the normal `users.suspend` event.
- **Rationale**: Today revocation runs in background processors, one of which has `Background` priority, so a queue backlog could exceed 60 seconds. Deleting credentials in the transaction also makes FR-026 certain: a quick reactivation cannot revive them. Rotating `jwtSecret` ends web, desktop and collaboration tokens and emailed sign-in links permanently. The event still disconnects websockets, disables webhooks and informs webhook subscribers.
- **Order matters**: handover items are captured before the credentials are deleted.

## R10. Protecting managed fields on every route

- **Decision**: Two layers. Policies return the read-only state to the UI. Model hooks on `User`, `Group` and `GroupUser` are the enforcement: they reject changes to name, email, title, photo, role, group name and membership while a directory governs the record, unless `ctx.auth.type` is `AuthenticationType.SCIM`. Internal flows that must write (directory photo upload, `UserDeletedProcessor`) pass an explicit `directoryBypass` option.
- **Rationale**: FR-021 and FR-035 say "any route". Writes come from `users.update`, `users.updateEmail`, `users.update_role`, `userProvisioner`, `UploadUserAvatarTask`, `groups.*` and `groupsSyncer`. A hook covers those and future ones. SSO sign-in must not fail on the hook, so `userProvisioner`, `UploadUserAvatarTask` and `groupsSyncer` are also changed to skip governed fields.
- **Cost**: The governance query runs only when a protected field changed.
- **Alternatives**: Route checks only (easy to miss one, and SSO does not pass through them).

## R11. Computing roles

- **Decision**: One function, `DirectoryRoleHelper.resolve`: supplied role, else highest mapped role, else default role. SCIM requests apply it synchronously to affected people. Mapping and default changes schedule `DirectoryReconcileRolesTask`, which finds people whose role differs with one set-based query, then updates only them in chunks of 100.
- **Refusals**: A request is refused if *its own change* would promote someone to Admin with an unapproved token, or remove the last active admin. If the difference existed already, the request proceeds, the role is left as it is, and the problem stays open. **(confirm)** Otherwise one pending admin would block unrelated profile updates and the initial import.
- **Linking the last admin**: linking alone is not a request to demote, so the account is linked, stays Admin and is reported.
- **Mapping version**: `rolesVersion` on the connection increments on each save and is part of the Bull `jobId`. Without it, a save during a running job would be deduplicated and lost.
- **Guests**: the directory may make someone a guest even when their email uses a workspace domain. The existing `isTeamDomain` rule applies to manual changes only.

## R12. Closing the route to Admin

- **Decision**: "Protected person" means anyone whose Outline role is Admin, whose supplied role is Admin, or who belongs to a group mapped to Admin, including suspended and unmanaged people. An unapproved token cannot: change a protected person's email; reactivate one whose resolved role is Admin; supply the Admin role; or add **anyone** to an Admin-mapped group.
- **Rationale**: Checking only the final role leaves a gap. An unmanaged person added to the group gains nothing now but would become Admin later, when adopted by an approved token.
- **Accepted residual risk**: an unapproved token may demote an admin and then change the email of the resulting member. Regaining Admin still needs an approved token, and admins are emailed at each step.
- **Session only**: all `directorySync.*` endpoints require `AuthenticationType.APP`, so a leaked API key cannot change mappings or read the log.

## R13. Atomicity, turning off and concurrency

- **Decision**: Every SCIM write runs in one transaction which first takes `FOR SHARE` on the connection row and rechecks that it is enabled and the token valid. Turning off, rotating, revoking and saving mappings take `FOR UPDATE`. Then lock group rows, then user rows in id order, then the existing `users:<teamId>` advisory lock. Deadlocks are retried twice.
- **Rationale**: `FOR SHARE` lets SCIM requests run in parallel, while turning off waits for those in flight and nothing starts afterwards. Because of that lock, nothing on the request path may update the connection row; last-request time is stored on the token row by the log writer.
- **Refusals**: a refused request rolls back, so its problem record and alert are written in a *separate* transaction afterwards.

## R14. Linked workspaces

- **Decision (agreement)**: Admin A creates a one-time link code, valid for 7 days, and gives it to Admin B outside Outline. Admin B enters it, sees A's workspace name and what the link permits, and accepts. The shared domain is checked on acceptance. Links are directional.
- **Rationale**: Asking A for B's address would let A probe for workspaces, which FR-047 forbids. An invalid, expired or non-matching code gives one generic error.
- **Decision (delivery)**: Changes are written to an outbox table, `directory_propagations`, in the same transaction, one row per linked workspace. `DirectoryPropagationTask` handles rows in order per person at `High` priority. If a job is lost, the next SCIM write on the connection schedules it again, with an hourly sweep as the last resort.
- **Rationale**: Scheduling only after commit loses a deactivation if Redis is unavailable at that moment. Order matters: "email A→B, then deactivate" must look up A and then B. FR-052 also needs a durable result to report.
- **Checked when applied, not when queued**: link still active, domain still shared, source still on, target has no active connection of its own.

## R15. Sync log

- **Decision**: Redact in process, then insert directly after the response has been sent. If the insert fails, queue the already redacted entry for retry. In-flight writes are drained on shutdown.
- **Rationale**: Meets the one-second visibility goal without adding latency. Raw content never reaches Redis, which counts as storage.
- **Redaction**: `server/logging/sanitize.ts` is unsuitable: it truncates below four levels and filters a key named `content`, while FR-056 requires everything else as sent. A new `DirectoryLogRedactor` walks the whole body, matches credential names regardless of case or separators, handles `PATCH` paths ending in a credential name and filter expressions, and replaces the live token wherever it appears.
- **Search**: emails and identifiers found in the path, query and body are stored lower-case in a `text[]` column with a GIN index, for exact matching.
- **Volume**: a 9,000-person tenant with 40-minute cycles writes about 325,000 rows a day. Cleanup deletes in batches of 5,000 until none remain, rather than using the cron default limit of 10,000. Load testing must measure table size; daily partitions are the fallback.

## R16. Welcome links

- **Decision**: Random tokens stored as hashes in `directory_welcome_links`. The email job carries only the link id; the token is created in the template's `beforeSend`, after rechecking the person's status. The URL is `/welcome#token=…`. The page needs a click, which posts the token to `/auth/welcome.redeem`. Use is claimed with one conditional `UPDATE`.
- **Rationale**: A fragment is not sent to servers, so the token stays out of proxy logs and traces. Mail scanners load the page but do not submit it. `getEmailSigninToken` cannot be reused: it lasts 10 minutes, is tied to the requesting IP, and its callback requires email sign-in to be on, which FR-043 deliberately separates.
- **"Not signed in by any other method"**: `signIn()` revokes a person's welcome links when the service is not `welcome`. A link is not eligible for direct sign-in if the person already had another sign-in, an SSO identity or a passkey when it was issued.
- **Setting**: nullable; null follows `team.emailSigninEnabled`, so turning email sign-in off later also closes this route unless an admin chose otherwise.

## R17. API key handover

- **Decision**: Reassigning creates an `apiKeys` row for the new owner whose value nobody knows. The new owner, signed in, reveals it once; revealing generates the value and stores its hash. Scope and expiry are copied. Reassignment is refused if the old key had expired or the new owner may not create API keys.
- **Rationale**: Meets both "a new key is created on reassignment" and "shown once, only to that owner" without storing a recoverable secret.
- **Daily email**: cron tasks also run at every process start, so the task claims a team conditionally on `lastNotifiedAt` being over 20 hours old.

## R18. Audit history

- **Decision**: Add `AuthenticationType.SCIM`. Directory events have a null `actorId`, that `authType`, and `data.directoryConnectionId`. `events.list` includes them for the audit log, and `presentEvent` returns an actor named "Directory sync". Add `groups.add_user`, `groups.remove_user` and the new `directory*` events to `AUDIT_EVENTS`.
- **Rationale**: `events.list` currently excludes events without an actor and `presentUser(event.actor)` would throw. Attributing them to an admin would be false. `events.authType` is a `varchar`, so no migration is needed. `groups.createdById` and `group_users.createdById` are `NOT NULL`; they use the connection's creator, which is bookkeeping only.

## R19. Availability and rollout

- **Decision**: `DirectorySyncHelper.isAvailable(team)` is `SCIM_ENABLED && (!isCloudHosted || (entitled && rolledOut))`. Entitlement is a new `PlanFeature.DirectorySync`; Business and Enterprise include it automatically and Legacy does not. Staged rollout uses a `TeamFlag.DirectorySync`, removed at general availability.
- **Rationale**: Self-hosted installs report the Community plan here, so a plan check alone would hide the feature from them, contrary to FR-001.
- **Lost eligibility**: refused at once by the per-request check, and an hourly task then performs a real turn-off so that a new token is needed later.

## R20. Turning on again

- **Decision**: Identifiers and group links are kept when sync is off. On turning on, directory memberships for existing groups are reseeded from the current `group_users`, supplied roles are cleared, and roles do not change until the directory next evaluates a person. **(confirm)**
- **Rationale**: Reusing old directory state would undo changes admins made while it was off, and could even restore an Admin role that was removed.

## R21. SCIM parsing and IdP behavior

- **Decision**: Zod schemas plus two small hand-written parsers: `attribute eq "value"` filters and `PATCH` paths. Attribute names and URNs are case-insensitive. Unknown attributes are ignored but still logged. On `PUT`, omitted title, photo and supplied role are cleared; omitted `active` and `externalId` are kept.
- **Limits**: 1 MB body, 1,000 member changes, page size 100 by default and 200 at most.
- **Check in implementation**: confirm with a test that `koa-body` parses `application/scim+json`. Authentication must run before body parsing.
