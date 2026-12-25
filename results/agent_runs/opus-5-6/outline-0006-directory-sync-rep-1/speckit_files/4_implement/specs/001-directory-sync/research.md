# Research: Directory Sync (SCIM 2.0 provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Each section records a decision, why it was made, and what else was considered. "Verified" means it was read in this checkout. No NEEDS CLARIFICATION items remain. Items needing a check during implementation are listed in [Checks to run early](#checks-to-run-early).

## Findings in the existing code that shape the design

These behaviors would break a requirement if the feature were simply added on top.

| # | Existing behavior (verified) | Conflict | Handled in |
|---|---|---|---|
| F1 | `UserSuspendedProcessor` deletes OAuth authorizations, and `CleanupDemotedUserTask` deletes API keys, on every `users.suspend` | FR-038: keep them for 14 days | R8 |
| F2 | `CleanupDemotedUserTask` also runs on `users.demote`, and a suspended user fails `createApiKey` | A role change on a suspended leaver would delete keys inside the window | R8 |
| F3 | `OAuthInterface.getRefreshToken` and `getAuthorizationCode` do not check suspension | FR-037: renewal must be refused | R8 |
| F4 | Sessions are only refused while suspended. The old cookie works again after activation | FR-037: sessions must end | R8 |
| F5 | Guests cannot belong to groups: `users.update_role` and `groupsSyncer` drop or skip them | A group mapped to Guest would remove its own members and so undo the role | R6 |
| F6 | `Group` names are unique per `externalId`, and null counts as one scope | A push without `externalId` would collide with a hand-made group | R7 |
| F7 | `userProvisioner` overwrites name, avatar and email at SSO sign-in | FR-020 | R5 |
| F8 | `users.invite_accepted` sends `WelcomeEmail` at the first sign-in of anyone never active | A second welcome email | R10 |
| F9 | `events.list` drops events with no `actorId`, and `presentEvent` needs an actor | FR-056: directory changes have no acting person | R11 |
| F10 | `Model.insertEvent` reads the team of a `GroupUser` from the signed-in user | Directory membership events would have no team | R11 |
| F11 | `Team.plan` always returns Community in this repository | FR-001: self-hosted would never be eligible through entitlements alone | R2 |
| F12 | `redirectOnClient(…, "POST")` submits by script for non-bots | FR-049: opening the link must not use it | R10 |
| F13 | `users` has no index on `lower(email)` and no unique email constraint | Lookup speed, and duplicates from concurrent creates | R4, R5 |
| F14 | Email sign-in looks up `email.toLowerCase()` by equality | A mixed-case stored email could not sign in | R5 |
| F15 | `REQUEST_TIMEOUT` is 10 seconds | FR-016: 1,000-member writes may take longer | R7 |

## R1. Where the code lives

**Decision**: Core code, not a plugin. SCIM is a separate Koa app in `server/routes/scim/`, mounted at `/scim/v2` in `server/services/web.ts` next to `/api` and `/mcp`, before `attachCSRFToken` and `csp`. Settings endpoints are ordinary RPC routes in `server/routes/api/`.

**Rationale**: `Hook.API` only mounts under `/api`, which has its own response envelope, error format, body parser, CSRF check and cookie/body/query token transports. SCIM needs none of these. The feature also changes core models, policies and sign-in.

**Alternatives considered**: A `plugins/scim` plugin (needs a new mount hook and still edits core models). `/api/scim` (contradicts FR-008).

**SCIM library**: None. The supported grammar is five equality filters and a small set of PATCH paths. A strict in-house parser is easier to audit than a general one, and avoids a dependency that would accept expressions FR-009 says to reject.

## R2. Eligibility and rollout

**Decision**: One function, `DirectorySyncHelper.isAvailable(team)`, used by policies, SCIM authentication and tasks:

1. `SCIM_ENABLED` is false → unavailable. The variable defaults to true.
2. Self-hosted → available.
3. Cloud → requires the new `PlanFeature.DirectorySync` (Business and Enterprise), and either `SCIM_GENERAL_AVAILABILITY=true` or `TeamFlag.DirectorySync` on the workspace.

It is evaluated on every SCIM request, so a downgrade refuses requests at once. An hourly `DisableIneligibleDirectoriesTask`, also triggered from `TeamUpdatedProcessor`, then runs the normal turn-off so accounts become editable.

**Rationale**: `Team.flags` already exists for operator-set state and is not writable through `teams.update`. The runtime check does not rely on plan changes passing through model hooks, because plans are managed outside this repository. No existing entitlement check changes; self-hosted access is the rule stated in FR-001.

**Alternatives considered**: `TeamPreference` (an admin could enable it themselves). An environment list of team ids (needs a deploy per design partner).

**Consequence**: Guest stays subject to `PlanFeature.Guests`. Where it is missing, Guest is not offered in the mapping, and an explicit `guest` role returns `invalidValue`.

## R3. Tokens, authentication and limits

**Decision**:

- Token: `ol_scim_` plus `randomString(40)`, stored as `hash(token)` (SHA-256) with the last four characters. Current and previous tokens are columns on the connection, **each with its own confirmation**.
- A dedicated `scimAuth` middleware reads only the `Authorization` header, requires `^ol_scim_\w{40}$`, and loads the connection by hash. `ctx.auth` receives `directoryConnection` and no `user`. SCIM tokens fail everywhere else because they match neither the API key nor the OAuth pattern and are not JWTs.
- Every failure returns the same 401.
- Rotating twice within an hour discards the oldest token.
- Limits: 300 requests per 5 seconds per connection. This accepts a steady 50 per second without rejecting ordinary jitter. The first choice, 250, returned 429 at exactly 50 per second in the load test, because delayed requests fell into the next window. It does not use `RATE_LIMITER_MULTIPLIER`, which could push it below the guaranteed rate. Over the limit: 429 with `Retry-After`.
- Failed tokens are counted per IP (20 per minute). **The token is checked first and only failures are counted**, because one IdP address serves many customers and a stranger must not be able to block them.

**Alternatives considered**: Reusing `ApiKey` (belongs to a person and would stop with them). Extending `auth()` (assumes a user, and allows other transports). A tokens table (only two can exist).

## R4. Reads: correctness and reuse

**Decision**: List responses are reused for up to 10 minutes from Redis. Correctness comes from a version number in Postgres:

- `directory_connections.version` is read with the connection during authentication, so it costs no extra query and is always read **before** the data.
- Key: `scim:list:{connectionId}:{version}:{sha256(canonical query)}`. The connection id is always part of the key.
- After a relevant write commits, `version = version + 1` runs through `afterCommit` and is awaited before the response is sent. Relevant writes are `User`, `Group`, `GroupUser`, `ExternalGroup`, `DirectoryUser` and `DirectoryGroupUser` changes that a SCIM response can show. SCIM writes always increment, even when nothing changed, so a retry after a crash repairs the version.
- Hooks on the models do this, so changes made in Outline are covered. Bulk updates that skip hooks (turn-off, propagation) call the helper directly.
- A `userName` lookup that had to consult linked workspaces is **never stored**, since its answer depends on several workspaces.
- Reads by id are never stored. All SCIM queries use the primary database, never `sequelizeReadOnly`.

**Rationale**: FR-012 is absolute, so reuse must never depend on Redis having received an invalidation. If Redis is down the answer is computed. The increment runs after commit in its own short statement, so it does not serialize long transactions or add a lock-order risk.

**Alternatives considered**: No reuse (simplest and correct, but the spec carries this forward as a fixed choice and FR-057 reports on it). Deleting keys on change (a missed delete serves wrong data). `max(updatedAt)` as a version (not in commit order, so it can miss a late commit). Incrementing inside the transaction (a 1,000-member write would block every other write).

**Index**: `users ("teamId", lower(email)) WHERE "deletedAt" IS NULL`, built concurrently.

**What lists contain**: All accounts in the connected workspace, including ones the directory has not matched yet. Okta and Entra look up `userName` first and then update by id instead of creating, so hiding unmatched accounts would cause duplicate-create errors.

## R5. People: matching, state and protection

**Decision**: Split the state in two.

- `users` gets what other code must check cheaply: `directoryConnectionId` (non-null means directory-managed), `suspendedByConnectionId`, `title`, `canManageDirectorySync`.
- `directory_users` (one per account) holds what the IdP said: `externalId`, explicit `role`, `active`, `photoUrl`, `removedAt`.

Any SCIM write by id to an unmatched account adopts it. Emails are stored in lowercase (F14).

**Protection (FR-020)** has two layers: routes and policies give a clear message, and a `User` `BeforeUpdate` hook rejects changes to protected fields unless the write carries a directory context. The hook covers API keys, MCP, SSO sign-in and future routes. In a linked workspace the role stays editable, because the directory does not control it there (FR-046).

**Turning off** clears `directoryConnectionId` on the connected and linked accounts in one statement and keeps `directory_users`, so turning on again re-matches people. `suspendedByConnectionId` also stays, so badges and later reactivation remain right.

**Suspension ownership**:

| Situation | Result |
|---|---|
| IdP deactivates an active person | Suspended, `suspendedByConnectionId` set |
| IdP deactivates a manually suspended person | `active=false` is stored; the suspension stays manual |
| IdP reactivates | Lifted only if `suspendedByConnectionId` is set; otherwise only `active=true` is stored |
| Admin suspends a directory-suspended person | Becomes a manual suspension; credentials are removed as they are today |
| Admin activates a directory-suspended person while sync is on | Refused: "Reactivate this person in Okta" |
| Admin lifts a manual suspension while the IdP says inactive | Becomes a directory suspension, so offboarding is not undone |

**Deletion through SCIM** suspends the account and sets `removedAt`. The account then returns 404 and is left out of lists until a create re-matches it. RFC 7644 requires 404 after a delete, and validation suites check for it (SC-002).

**Concurrency**: Creates and email changes take `LockHelper.acquire("users:email:{teamId}")`. `userProvisioner`'s create branch takes the same lock and checks again, so SSO sign-in and SCIM cannot create the same person twice.

**Alternatives considered**: Everything on `users` (eight more columns on the most-read table, and turning off would lose IdP state). A foreign-key join for "managed" (dozens of call sites load users without it).

## R6. Roles

**Decision**: `DirectoryRoleHelper.resolve` returns the explicit role, else the highest mapped role, else the default. It is evaluated in the write's own transaction.

**Directory membership is stored separately from Outline membership.** `directory_group_users` records what the IdP sent. `group_users` is derived from it and leaves out Guests. Roles and SCIM responses read `directory_group_users`. Without this, a group mapped to Guest would undo itself (F5).

**Ordering rule**: *Lock the user row first, then read the role inputs.* A mapping change commits, then a task locks and re-evaluates every managed person. Either the task sees the finished write, or the write sees the new mapping. The remaining gap is a person being created under the old mapping and not yet visible to the task. It is closed with `rolesRevision`: the post-commit version update returns the current revision, and if it differs from the one used, that person is evaluated again.

**Speed (FR-026)**: `EvaluateDirectoryRolesTask` splits people into chunks of 250 run by parallel workers at `TaskPriority.High`. Each chunk computes roles in one query and writes only the differences. 9,000 people are 36 chunks.

**Last admin**: The existing `checkRoleChange` hook already prevents it under a lock. A blocked demotion keeps the role and raises an alert. A blocked deactivation fails the request and raises an alert in a separate transaction, since the request's own is rolled back. A new or reactivated admin triggers re-evaluation.

**Unconfirmed tokens (FR-035)**: One guard, `assertAdminChangeAllowed`, compares each affected account before and after. If the token is unconfirmed, it rejects the whole request when anyone would become an Admin, or when an Admin would be reactivated or have their name or email changed. The guard sits after role resolution, so it covers explicit roles and groups alike. A person who is suspended is checked the same way, as their role takes effect later. Linked workspaces apply it to their own account's role.

If an admin maps a group to Admin, its existing members become Admins on that admin's authority. The dialog states how many people that affects.

**Workspace-domain rule**: `users.update_role` refuses Guest for addresses on a workspace domain. Directory roles skip this, because it follows from the allowed-domain setting that FR-021 sets aside, and it would make a Guest mapping useless for employees.

## R7. Groups

**Decision**: Extend `external_groups` with a nullable `directoryConnectionId`, make `authenticationProviderId` nullable, and add a check that exactly one is set. The SCIM id is the Outline `groups.id`.

- `Group.externalId` is always set: the IdP's value, or `outline:{groupId}` if none was sent. This keeps the name-uniqueness scope separate from hand-made groups (F6) and suppresses "added to group" notifications, which already skip groups with an `externalId`. The placeholder is never returned through SCIM.
- Creating a group whose `externalId` exists returns 409. Without an `externalId`, an existing *directory* group with the same name also returns 409, so a retried create does not duplicate.
- `NotContainsUrl` is skipped for directory group names. Only truncation to 255 is specified, and rejecting a name like `acme.com Staff` would block the group.
- Locks follow the connection: `Group.isExternallyManaged` is true for sign-in groups as today, and for directory groups only while the connection is on. Group queries that already include `externalGroups` also include the connection.
- `groups.createdById` and `group_users.createdById` are required, so they use the admin who turned sync on. History does not use them (R11).

**Large writes (FR-016)**: One transaction, members processed in batches of 200 in user-id order to avoid deadlocks, with one event per member as the repository requires for access changes. The route extends the timeout to 60 seconds (F15). Group PATCH returns 204, so the full member list is not sent back.

**Alternatives considered**: A new groups table (duplicates locks, badges and filters). Bulk insert without hooks (skips cache, collaboration and websocket updates).

## R8. Removing access, and the handover window

**Decision**: The suspending transaction does all of this: sets the suspension, **rotates `jwtSecret`** (ends every session, collaboration token and emailed sign-in token for good, F4), deletes unused OAuth authorization codes, revokes welcome links, removes `canManageDirectorySync`, and creates handover items. After commit, the pending email verification code is deleted from Redis, and `AuthenticationExtension.invalidate` is called directly as well as by the existing event, so live editing does not wait for a busy queue.

API keys and access tokens are already refused on each request while the owner is suspended. Added: `getRefreshToken` and `getAuthorizationCode` return false for a suspended user, **without** triggering reuse revocation (F3).

Cleanup changes (F1, F2): `UserSuspendedProcessor` and the API key part of `CleanupDemotedUserTask` skip people with `suspendedByConnectionId`. The task runs again on `users.activate`, so role rules apply to restored keys. Webhooks are still disabled at once, since they export data.

**Handover**: `directory_handovers` tracks each key or app. Accepting a key creates a new `ApiKey` with the same name, scopes and expiry and hard-deletes the old one. The new secret appears only in the response to the person accepting. The recipient must be allowed to create API keys, or the admin gets an explanation. An app is finished when that member completes the app's own authorization; Outline cannot start it, as redirect address and state belong to the client. An hourly task removes expired items. Reactivation restores anything not yet accepted.

The window continues if sync is turned off, because it is a promise about removal and not directory processing.

**Daily email**: A daily cron task groups open items per workspace. `lastNotifiedAt` prevents a repeat if cron runs twice. `beforeSend` rechecks that the recipient is still an active admin and that items remain.

## R9. Linked workspaces

**Decision**: Linking uses a code that one admin gives to another.

1. A connected-workspace admin creates a single-use code (7 days, stored hashed). This is their approval.
2. An admin of the other workspace enters it, sees the connected workspace's name and exactly what its directory can do, and approves.
3. Approval requires a shared allowed domain. If there is none, the message says so without naming domains.

Outline never lists or suggests workspaces, so nobody learns who else uses a domain. An active link is always checked against `team_domains`, and removing the last shared domain ends the link permanently.

**One directory per workspace**: a workspace has its own connection or follows one link, not both. Otherwise two IdPs could fight over one account, and `externalId` could not be unique.

**Applying changes**: For each link, a `directory_propagations` row is written **in the connected workspace's transaction**. After commit, each is applied in its own transaction before the response is sent, for up to 5 seconds in total. Failures and leftovers are retried by a task with backoff, and an hourly task collects any that were lost. After the last attempt the failure is added to the request's log entry and raised as an alert.

Each step copies the source's **current** directory state (name, email, title, photo, active), not a saved change. Retries therefore cannot apply an old deactivation over a newer reactivation. Earlier pending rows for the same person run first.

**Matching**: By the account in the connected workspace from which the linked account was first matched (`directory_users.sourceUserId`), then by email before the change. The order matters: if an email change was skipped in a linked workspace, another account there has the new address. Matching by email first would suspend that account when the person leaves, and leave the right one active. (Changed during implementation. The first design matched by email first. The second used `externalId`, which the token can change, so an unconfirmed token could have pointed it at another person.)

**Alternatives considered**: One transaction across workspaces (one failure would undo the others, against the spec). A queue job only (lost if Redis fails after commit; also breaks FR-012). Pending invitations sent to a workspace by name (reveals that it exists).

## R10. Welcome links

**Decision**: A `directory_welcome_links` table with hashed tokens, rather than JWTs, because used, replaced and revoked links must be told apart.

- `GET /auth/directory.welcome?token=…` never changes anything. It redirects to a page with a **Get started** button, or to normal sign-in if the person has a linked SSO identity.
- The button sends `POST /auth/directory.welcome`. The link is claimed by one conditional `UPDATE`, so two requests cannot both succeed, and then the existing `signIn()` runs. This never submits by script, unlike `redirectOnClient` (F12), as some mail scanners run scripts.
- A used link within 7 days shows **Send me a new link**, which emails a 10-minute single-use link to the current address. Limits: 3 per hour per person, 10 per hour per IP. The response is the same in all cases.
- Every use rechecks: not suspended, same email, no linked identity, newest link, sync on, link not revoked.

One link row is created in the account's transaction and the email is scheduled after commit, so repeated requests do not send twice. `UserCreatedProcessor` skips `invite_accepted` for anyone with a `directory_users` row (F8). The old address is already notified by `UserUpdatedProcessor`, whose email has no sign-in link.

An account that was invited but never used counts as not yet active, so it receives the welcome email when matched.

## R11. Audit history

**Decision**: Add `events.directoryConnectionId` and `AuthenticationType.SCIM`. `Context.auth` may hold a `directoryConnection` in place of a user, and `createContext` accepts it. `insertEvent` takes the team from the connection when the model has none (F10). `events.list` includes events that have either an actor or a connection, and `presentEvent` returns a `directory` label when there is no actor (F9).

One request can cause several events (`users.update`, `users.promote`, `users.suspend`), saved separately because processors depend on these names.

**Alternatives considered**: Recording the admin as actor (attributes automated changes to a person). A system user per workspace (appears in counts, mentions and billing).

**Compatibility**: Webhook payloads for these events have `actorId: null`. This goes in the release notes.

## R12. Sync log

**Decision**: An ordinary table, `directory_sync_logs`, written directly after the response finishes.

- **Writing**: a single insert on the response's `finish` event. If it fails, the already redacted entry goes to a queue task. Shutdown waits for writes in progress.
- **Content** is stored as `TEXT`, not `JSONB`. `JSONB` reorders keys, drops duplicates and rejects `\u0000`, but FR-053 requires content as received.
- **Searching**: `resourceType`, `resourceId`, `subjectEmail` and `subjectExternalId` are filled from the request or the affected resource, so a DELETE can be found by email. Each has an index starting with the connection id and ending with time. Paging uses a cursor.
- **Retention**: an hourly task deletes in batches of 1,000 across 15 partitions, like `CleanupOldEventsTask`. At 10 million entries per month that is about 14,000 per hour. Queries also filter by age, so nothing over 30 days is visible.
- **Download**: a streamed JSON array read by cursor, with an upper time bound fixed at the start. It stops when the client disconnects.

**Redaction** (`DirectoryLogRedactor`, applied before anything is stored or queued):

1. Header values matching `SensitiveHeaderPattern`, keeping the names.
2. Any body key equal to `password`, ignoring case, at any depth, including URN-prefixed names.
3. The `value` of PATCH operations whose `path` targets `password`.
4. Query filters that mention `password`.
5. The presented token, and anything matching `ol_scim_\w{40}`, in every stored string including the response.

Bodies that cannot be parsed or are too large are recorded as size and error only.

**Alternatives considered**: Native partitioning (faster deletes, but missing partitions break inserts, and the repository has no precedent; it can be added later without changing the API). Writing only through Redis (sends every body through the queue store).

**Operator reporting**: `Metrics` gains `timing()`, supported by the StatsD client already used. Tags are status class, method, resource and provider, never a workspace or person.

## R13. SCIM compatibility

| Topic | Decision |
|---|---|
| Content types | Accept `application/scim+json` and `application/json`; always reply with `application/scim+json` |
| Attribute names, operators, `op` | Case-insensitive |
| `active` | Boolean, or `"true"`/`"false"` in any case |
| PATCH without `path` | `value` is an object of attributes; dotted and URN keys are expanded |
| `emails` | `primary`, else type `work`, else first |
| `userName` and primary email | Compared ignoring case after all operations. If only one is sent, it sets both |
| PUT | Replaces what the directory manages; a missing optional attribute is cleared. Missing `active` leaves it unchanged, so a partial client does not reactivate someone by accident |
| User PATCH / group PATCH | 200 with the resource / 204 |
| Paging | `startIndex` from 1; default 100, maximum 200; order by `createdAt`, `id` |
| `excludedAttributes` | Also supported, as Entra uses it to skip `members` |
| Name | `displayName`, else `name.formatted`, else given and family name, else the part of the email before `@` |
| Conflicts / last admin | 409 `uniqueness` / 400 `mutability` with a clear `detail` |
| Not supported | Bulk, sort, ETag, password change; declared in ServiceProviderConfig |
| Body limit | 5 MB, enforced while reading. A 9,000-member replace is about 2 MB |

## Decisions made without the PRD owners

Beyond the spec's own departures, these choices are visible to customers. Please review them with those.

1. An admin cannot activate a person the directory suspended while sync is on (R5).
2. SCIM delete hides the person from SCIM until they are created again (R5).
3. A workspace may have its own directory or follow another, not both (R9).
4. Linking works by passing a code between admins (R9).
5. Directory roles ignore the rule against Guests on a workspace domain (R6).
6. A pushed group that matches an existing *directory* group by name, without an external id, returns a conflict (R7).
7. A linked workspace does not need an eligible plan of its own; only the connected one does.

## Checks to run early

Results from the implementation. The measurements used a production build and local containers on a shared, heavily loaded machine.

- **Done.** `koa-body` 8 does not need a change to parse `application/scim+json`. The requests in `server/routes/scim` tests use this content type.
- **Done.** `commit()` awaits `transaction.afterCommit` callbacks. Covered in `server/storage/transaction.test.ts`.
- **Done.** Adding 1,000 members (target: under 15 seconds). One insert per member took 10 to 20 seconds. With the inserts batched in `GroupUser.addUsers`, it takes 0.6 seconds for a new group and up to 1.6 seconds as a group grows to 9,000 members. All 1,000 events are still saved and queued. A request with one unknown member returns 400 and adds nobody.
- **Done.** Log with 10 million entries (18 GB, 128 MB of shared buffers). Filters on rare values, such as status 500 or `DELETE`, took 1.3 to 7.1 seconds with the first indexes. After the third migration, all 15 combinations tested answer within 18 ms. Cleanup deletes about 2,500 entries per second.
- **Done.** 50 requests per second for 10 minutes, with four web processes: 30,000 requests, none refused and no errors. 99th percentile: 78 ms for a lookup by `userName`, 233 ms for an update. The requests went through 8,880 people more than twice, which is over six times the rate of a 40-minute cycle for 9,000 people (3.75 per second). The 7-day run in SC-005 was not done.
- **Done.** Deactivation (SC-001) during that load, measured until an API key was refused, for 120 people: median 67 ms, 99th percentile 399 ms, longest 511 ms. Linked workspaces were not part of this measurement.
- **Done.** Mapping change for 9,000 people (SC-006): 18 seconds to Viewer, 11 seconds back.
- **Open.** The Okta and Entra ID validation suites, and the JumpCloud and OneLogin checks (SC-002). They need accounts at the providers and a public address. The fixtures in `server/test/fixtures/` follow the documented request formats and were not recorded from the providers.

## Release note text

> **Directory Sync.** Identity providers can now create, update and deactivate people, and manage groups and roles, with SCIM 2.0.
>
> - Self-hosted installations get the feature without configuration. An admin turns it on in the settings. Set `SCIM_ENABLED=false` to remove it.
> - `SCIM_GENERAL_AVAILABILITY` is only used by the cloud-hosted service.
> - Webhooks and audit events for changes made by a directory have `actorId: null`, as no person made the change. Check that your integrations accept this.
> - There are three database migrations. They can run before the new version is deployed. Two of them build indexes concurrently.
