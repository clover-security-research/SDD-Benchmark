# Research: Directory Sync (SCIM 2.0 provisioning)

**Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

All findings come from reading this repository at `a172a1775` and from RFC 7643/7644. `node_modules` was not installed, so library behavior was not executed; where that matters it is stated.

## Findings in the existing code that shape the design

| #   | Finding                                                                                                                                                   | Consequence                                                                                                                                               |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| F1  | `server/main.ts` applies `defaultRateLimiter()` to every path, keyed on IP (1,000/min by default). IdPs send all customers' traffic from a few addresses. | `/scim` must skip it and use its own limiter, or FR-011's 50/s and SC-005 fail.                                                                           |
| F2  | `Model.insertEvent` takes the team from the model or `ctx.auth.user`. `GroupUser` has no `teamId`, and SCIM has no user.                                  | Without a change, `groups.add_user` events have no workspace.                                                                                             |
| F3  | `insertEvent` sets `actorId` to the new user's own ID on `users.create` when there is no actor.                                                           | SCIM creations would be attributed to the created person, breaking FR-056.                                                                                |
| F4  | `events.list` filters `actorId != null`, and `presentEvent` calls `presentUser(event.actor)`.                                                             | Directory events would be missing from the audit log, then crash it.                                                                                      |
| F5  | Suspension only blocks access while it lasts. The session JWT is signed with `users.jwtSecret`, which suspension does not rotate.                         | Old sessions would work again on reactivation, breaking FR-043.                                                                                           |
| F6  | `UserSuspendedProcessor` deletes OAuth authentications but not outstanding authorization codes.                                                           | A code issued before suspension could be exchanged after it.                                                                                              |
| F7  | `CleanupDemotedUserTask` destroys a suspended person's API keys in the background.                                                                        | Handover items must copy key details in the suspension transaction.                                                                                       |
| F8  | Guests cannot be in groups: `users.update_role` removes memberships and `groupsSyncer` skips guests.                                                      | Mapping a group to Guest would remove the membership that produced the role, and the role would flip back. IdP membership must be stored separately (R6). |
| F9  | `Group.isUniqueNameInTeam` compares name and `groups.externalId`. Entra uses the same object ID in SSO claims and SCIM.                                   | An SSO-synced group and a pushed group could collide, breaking FR-026.                                                                                    |
| F10 | `userProvisioner` overwrites email, name and avatar on SSO sign-in.                                                                                       | Needs a directory-managed branch (FR-018).                                                                                                                |
| F11 | An SSO sign-in by someone never active emits `users.invite_accepted`, and `UserCreatedProcessor` then sends `WelcomeEmail`.                               | Directory-created people would get a second welcome email.                                                                                                |
| F12 | `BaseEmail` puts props in the Bull queue and logs them when `beforeSend` returns false.                                                                   | A sign-in token must never be an email prop.                                                                                                              |
| F13 | `groups.createdById` and `group_users.createdById` are `NOT NULL`.                                                                                        | SCIM has no person to record; the columns become nullable.                                                                                                |
| F14 | There is no `(teamId, email)` unique constraint.                                                                                                          | Create and email-change need a shared lock to stay unique.                                                                                                |
| F15 | `Team.plan` always returns Community in this repository, and `Team.flags`/`TeamFlag` already hold hidden per-workspace flags.                             | Self-hosted availability cannot use `teamHasEntitlement`; the rollout flag can use `TeamFlag`.                                                            |
| F16 | `sanitize()` stops at depth 3 and filters any `content` field.                                                                                            | It cannot be reused for the sync log, which must keep everything except credentials.                                                                      |
| F17 | The members page is titled "Users" in this version.                                                                                                       | "Settings → Members" in the spec is implemented on `Settings/Users.tsx`.                                                                                  |

## Decisions

### R1. Where the code lives

- **Decision**: Core server code. SCIM is a separate Koa app in `server/routes/scim`, mounted in `server/services/web.ts` beside `/api` and `/mcp`. Settings actions are normal RPC routes.
- **Rationale**: No plugin hook can mount a path outside `/api` and `/auth`, and the feature changes core models (`User`, `Group`, `Event`), policies and sign-in. A separate app gives SCIM its own body parser, errors and authentication, so sessions, CSRF and API keys never apply.
- **Alternatives**: A `plugins/scim` package (needs a new hook and still edits core); routes under `/api` (wrong error format, and other credentials would be accepted).

### R2. SCIM library

- **Decision**: No new dependency. Implement a small filter parser (one `eq` comparison), a path parser (`attr`, `attr.sub`, `attr[sub eq "x"].sub`, URN-prefixed) and zod schemas.
- **Rationale**: The spec allows five filters and rejects others. The hard part is IdP deviations, which libraries do not cover.
- **Alternatives**: `scimmy` or `scim2-parse-filter` (adds a dependency for a small part of the grammar).

### R3. Tokens

- **Decision**: `ol_scim_` plus 48 random characters. Store SHA-256 hashes in the connection row: current, and previous with an expiry. Look up by hash, then check that the connection is on, the workspace is not suspended or deleted, and it is eligible.
- **Rationale**: Same scheme as `ApiKey`; a fast hash is suitable for a high-entropy secret. Two columns enforce "only the immediately previous one". 48 characters cannot match `ApiKey.match`, which needs exactly 38. No positive result is cached, so revocation is immediate.
- **Alternatives**: A tokens table (allows more than two); JWTs (cannot be revoked without a lookup).

### R4. Consistency between SCIM writes and settings changes

- **Decision**: Each SCIM write takes a **shared** transaction advisory lock `directory:<connectionId>` and then re-reads the connection and links. Turning off, changing tokens, mappings, default role or admin control, and removing a link take it **exclusively**. `LockHelper` gains `acquireShared`.
- **Rationale**: Without it, a request that read the old mapping could overwrite a role just written by re-evaluation, and a write could finish after a link was removed. Shared locks do not serialize SCIM requests against each other.
- **Lock order**: directory advisory lock → email advisory lock(s), sorted → group row → all affected user rows, sorted by ID → the existing `users:<teamId>` lock taken by the `User` hooks. All user rows are locked before the first update, which avoids a deadlock between group changes and single deactivations.
- **Alternatives**: `SELECT … FOR SHARE` on the connection row (would conflict with updating `lastRequestAt`).

### R5. Identity of people

- **Decision**: Add columns to `users` (see [data-model.md](./data-model.md)). The SCIM `id` is `users.id`. Matching takes `LockHelper` lock `user-email:<teamId>:<lower(email)>`; `userProvisioner` and `userInviter` take the same lock before creating.
- **Rationale**: One connection per workspace makes a join table unnecessary. The shared lock closes the race between SCIM and first SSO sign-in (F14).
- **Alternatives**: A unique email index (existing data may contain duplicates, and the migration would fail on them).
- **Unmanaged accounts**: They are visible to list and lookup in the connected workspace, because IdPs look up before they create. The first successful write by ID makes the account directory-managed.

### R6. Groups

- **Decision**: Extend `external_groups` with a nullable `directoryConnectionId` and make `authenticationProviderId` nullable, with a check that exactly one is set. Store IdP membership in a new `external_group_members` table. `group_users` is derived from it, excluding guests. The SCIM group ID is `groups.id`; `groups.externalId` holds the `external_groups.id`.
- **Rationale**: Solves F8: membership survives while someone is a guest, SCIM reads return what the IdP sent, and access returns if the role rises. Solves F9: the uniqueness scope can never match another group. The IdP's own ID is still returned as `externalGroup.externalId`.
- **Creating without an external ID** (Okta): a second group with the same name and no external ID is a `409 uniqueness`, so a retried create does not duplicate. The IdP then uses the ID.
- **Alternatives**: Only `group_users` (breaks Guest mapping); a separate `directory_groups` table (duplicates the external-group UI and policies).

### R7. Role evaluation

- **Decision**: A pure function `evaluateDirectoryRole` with inputs: current role, explicit role, mapped roles, default role, admin control. It is used by SCIM requests, by the bulk task, and when an admin removes Admin in Outline.
- **Admin control off**: a current Admin is returned unchanged; mappings to Admin are ignored rather than lowered. An explicit `role` that would add or remove Admin is `403`. An explicit value equal to the current role is accepted.
- **Explicit role storage**: kept in `users.directoryRole`. `PUT` without it clears it; `PATCH` without it leaves it.
- **Last admin**: a SCIM request that would remove the last admin fails as a whole, including group changes and deletes (FR-022). In the background re-evaluation the person keeps Admin, the rest continue, and Overview warns (edge case in the spec).
- **Event names**: `users.promote`/`users.demote` for role changes, because access-revoking processors listen to those.

### R8. Bulk re-evaluation within one minute (SC-010)

- **Decision**: A high-priority task finds people whose role would change with one set-based query, then schedules chunks of 250. Each chunk locks its people, re-evaluates from current data and updates only differences.
- **Rationale**: Re-reading state makes tasks safe to repeat and to overlap. Per-person updates keep events and hooks. 9,000 changes is the worst case and needs a timed test.
- **Alternatives**: One SQL update (skips events that revoke access).

### R9. Suspension

- **Decision**: One command in one transaction: set `suspendedAt` and `suspendedByConnectionId`, rotate `jwtSecret`, delete OAuth authentications and authorization codes, revoke welcome links and codes, snapshot handover items. The `users.suspend` event then uses the existing processors to disconnect websockets and collaboration and clean up API keys.
- **Rationale**: Every HTTP request is refused from commit; only open sockets depend on the queue. Fixes F5 to F7.
- **Lifting**: only the connection that applied a suspension can lift it. `users.suspend` and `users.activate` by an admin clear `suspendedByConnectionId`, so an admin's action takes over.

### R10. Read-only enforcement

- **Decision**: Enforce in a `BeforeUpdate` hook on `User`, which refuses name, email or role changes on managed people unless the save carries an internal `directorySync` option. Routes return a clear message first, and policies drive the UI.
- **Rationale**: "Every interface and API" is safest at one point; a policy alone misses direct `user.update` calls. The hook only queries when one of those fields changes.
- **SSO**: `userProvisioner` skips name and email for managed people. It sets an avatar only if there is none.
- **Photos** are not listed in FR-018, so people may still change their own; the existing `AvatarUpdated` flag then stops the directory overwriting it, as with SSO.

### R11. Workspace links

- **Decision**: The requesting admin gets a single-use code (stored hashed, 7-day expiry) and passes it to an admin of the other workspace, who enters it in their own settings and approves. No workspace name or address is ever entered by the requester.
- **Rationale**: The requester learns nothing until approval (FR-047), and the approver is proven to be an admin there.
- **Eligibility**: only the connected workspace needs the feature. The other workspace's admins can always approve or remove from Settings → Authentication, whatever their plan. _Assumption: the spec does not say._
- **Alternatives**: Request by subdomain (reveals existence or needs a misleading answer).

### R12. Applying a change to linked workspaces

- **Decision**: Transactional outbox. The connected workspace's transaction resolves each target account by the old email and writes a `directory_link_operations` row. After commit the request applies the rows itself, one transaction each, with a 5-second total budget. A retry task and an hourly sweep handle the rest.
- **Rationale**: Durable if the process dies, isolated per workspace (FR-051), fast in the normal case (SC-001), and visible in the next list request (FR-014). Rows for one target apply in order, so a late retry cannot undo a newer change.
- **Failures**: last admin, admin email not allowed and email conflict are permanent; database errors are retried. Permanent failures appear in both workspaces and are emailed to the linked workspace's admins.
- **Alternatives**: One transaction for all (a linked failure would undo the change); a task only (slower and not visible to the next request).

### R13. IDs from linked workspaces

- **Decision**: For an ID in a linked workspace, resolve the person by email. Changes go to the connected account if there is one, and to all linked accounts. If there is no connected account, any successful write other than deactivation creates it. Responses keep the requested ID.
- **Rationale**: A user-name lookup may return a linked account, so the IdP updates that ID and never sends a create. Without this rule FR-050 would never happen for Okta or Entra.
- **Exposure**: a linked account shows only user name, name, title and active state. Its role, groups and own external ID are left out.
- **When the linked account is the only target** and its workspace refuses the change, the request returns the error, since nothing was changed.

### R14. List reuse

- **Decision**: No list cache.
- **Rationale**: FR-014 is conditional ("if"). SC-005 is about 4 requests per second and each is an indexed lookup. Without a cache, workspace separation and freshness hold by construction. Request metrics carry `reused:false` so FR-058 stays reportable if reuse is added later.
- **If load tests disagree**: key by connected workspace plus a per-workspace generation counter for every workspace in scope, increased after commit.

### R15. Sync log

- **Decision**: Insert into Postgres after the response has finished, outside the request's transaction. Redact in memory first. Store headers and bodies as JSON **text**, and exact-match search terms in a `text[]` column with a GIN index.
- **Rationale**: Text keeps key order and accepts escaped NUL characters, which `jsonb` rejects. Substring search over the volume below is too slow, while the spec needs whole emails and external IDs.
- **Volume**: 9,000 people every 40 minutes is about 324,000 rows a day, or 9.7 million in 30 days, for one large customer. List pages are capped at 200 resources and cleanup runs in batches. **This is the main operational risk**; monthly partitioning is the fallback and does not affect the API.
- **Failure**: a failed insert is reported with `Logger.error` and a metric, without the entry. Pending inserts are awaited at shutdown.
- **Alternatives**: Queue (moves large bodies through Redis and is slower than the one-second target); object storage (not filterable).

### R16. Redaction

- **Decision**: A dedicated `redactScimExchange`. It splits names into words (camelCase, `-`, `_`, `.`) and redacts values whose name contains a credential word: password, passphrase, secret, token, key, credential, cookie, authorization, signature. It covers headers, query and filter literals, nested bodies, PATCH `path` + `value`, and `{name|type|key, value}` pairs. It also replaces any `ol_*_` credential, and any collected secret value of 6 or more characters, wherever it appears.
- **Rationale**: PATCH puts the sensitive name in `path`, not in the key, so key-based filtering alone leaks it. False positives are acceptable; leaks are not.
- **Unreadable bodies** (invalid JSON, or over 1 MB) are not stored.

### R17. Welcome links

- **Decision**: `welcome_links` rows hold the state. The token is `<linkId>.<HMAC-SHA256(SECRET_KEY, "welcome:" + linkId)>`, computed in the template's `beforeSend`, so only the link ID is queued (F12) and retries send the same link.
- **Flow**: the link opens a client page that shows the account and workspace; only a CSRF-protected POST creates a session. First use is claimed with an atomic update. Later uses need a code from `VerificationCode`, extended with a separate purpose and an atomic consume.
- **Codes** are read from Redis in the template's `beforeSend`, for the same reason as the token (F12).
- **Never signed in** means no `lastActiveAt` and no `lastSignedInAt`.
- **Revocation**: `signIn()` is the single place all methods pass through, so any service other than `welcome` revokes the links there.
- **Alternatives**: JWT with `jwtSecret` (state is still needed for first use, and rotation would tie links to sessions).

### R18. Email change and other sign-in links

- **Decision**: Email sign-in tokens gain an `email` claim that must equal the current email. The old address's verification code is deleted. Welcome links store their email and must match.
- **Rationale**: FR-019 without rotating `jwtSecret`, which would sign the person out.

### R19. Availability

- **Decision**: `isDirectorySyncAvailable(team)`: `SCIM_ENABLED` is not false, and either the install is self-hosted, or the workspace has the new `PlanFeature.DirectorySync` and `TeamFlag.DirectorySync`. Turning off never requires availability.
- **Rationale**: Business and Enterprise receive all `PlanFeature` values, so no plan logic changes, and Legacy is excluded by its explicit list. The existing license check is not modified.
- **After losing eligibility** tokens stop, but managed fields stay read-only until an admin turns the feature off, as FR-002 only restores editing on turn-off. With `SCIM_ENABLED=false` nothing is treated as managed.

### R20. Attribution

- **Decision**: Add `AuthenticationType.SCIM = "scim"` (the column is a plain string, so no migration) and let the context carry `teamId` and `directoryConnectionId`. Events have a null actor and the connection ID in `data`.
- **Rationale**: Fixes F2 to F4 without inventing a system user.

### R21. IdP behavior

Handled for every provider rather than by the chosen one, because the setting only affects help text:

| Source      | Behavior                                                                | Handling                                             |
| ----------- | ----------------------------------------------------------------------- | ---------------------------------------------------- |
| Okta, Entra | `active` as `"true"`, `"False"`                                         | Case-insensitive boolean parse                       |
| Okta        | `password`                                                              | Dropped before validation, redacted in the log       |
| Entra       | `op: "Add"`, no path with object value, dotted or URN keys in the value | Normalize operation names; expand each key as a path |
| Entra       | `excludedAttributes=members`                                            | Supported as well as `attributes`                    |
| Entra       | Remove members with a `value` array and no filter                       | Supported beside `members[value eq "…"]`             |
| OneLogin    | Emails with no type                                                     | First entry is primary                               |
| JumpCloud   | Full `PUT` for each change                                              | `PUT` compares and writes differences only           |

Primary email: `primary: true`, else type `work`, else the first. On `POST` and `PUT` both `userName` and an email are required and must match. On `PATCH`, changing either changes the address; if both are sent they must match.

### R22. Constitution

- **Decision**: `.specify/memory/constitution.md` is the unfilled template, so it defines no gates. `AGENTS.md` is used as the gate source.

## Open points for product review

None block implementation. The departures listed in the spec still need product and security confirmation. Assumptions added here: linked workspaces need no eligibility (R11), directory photos do not replace a photo the person chose (R10), and a retried group create without an external ID is a conflict (R6).
