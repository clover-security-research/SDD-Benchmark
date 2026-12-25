# Research: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This file records the technical decisions taken for the plan. Each item follows the Spec Kit format: Decision, Rationale, Alternatives considered. The spec had no open clarification markers, so there were no `NEEDS CLARIFICATION` items to resolve. Where the spec conflicts with existing behaviour or with itself, the conflict is listed in the last section with the decision taken.

## Findings from the codebase

These facts constrain every decision below. Each was checked in the repository at the current commit.

- No SCIM code exists. `scim` appears only in this feature's specs.
- Routes are RPC-style (`users.suspend`, `groups.create`) under `server/routes/api/`. Top-level routers (`assets`, `discovery`, `embeds`, `shares`, `app`) are mounted in `server/routes/index.ts`. `oauth` and `mcp` are also mounted outside `/api`.
- Suspension is enforced per request. `getUserForJWT` (`server/utils/jwt.ts`) and the authentication middleware (`server/middlewares/authentication.ts`) both throw `UserSuspendedError` when `user.isSuspended`.
- Existing sessions are JWTs signed with the per-user `jwtSecret`. Email sign-in uses a separate `email-signin` token (`User.getEmailSigninToken`, 10 minutes, single use, bound to the requesting IP) and `getUserForEmailSigninToken` in `server/utils/jwt.ts`. `signIn` in `server/utils/authentication.ts` issues the session.
- Open collaboration connections are closed by `CollaborationAuthorizationProcessor` on the `users.suspend` event. Socket.IO clients are disconnected by `WebsocketsProcessor` on the same event.
- `UserSuspendedProcessor` deletes all `OAuthAuthentication` rows for a suspended user.
- The authentication middleware rejects every suspended user, including API-key callers. API keys are in `server/models/ApiKey.ts`.
- `User.checkRoleChange` (`@BeforeUpdate`) throws "At least one admin is required" when the last active admin is suspended or demoted. The same guard is repeated for deletion.
- `Group.externalId` is written by `server/commands/groupsSyncer.ts` for OIDC group sync. It is not free for another meaning.
- `User` has no `title` column.
- `TeamDomain` (`server/models/TeamDomain.ts`, field `name`) stores a team's allowed email domains. These are the basis of the company workspace set.
- Rate limiting in `server/middlewares/rateLimiter.ts` is registered per route path. A per-token limit needs a custom middleware on `Redis.ephemeralClient`.
- Cron-style retention and handover work uses `CronTask` (`server/queues/tasks/base/CronTask.ts`), triggered by `server/routes/api/cron`. `CleanupOldEventsTask` is the retention pattern.
- Audit events are rows in the `events` table (`server/models/Event.ts`) with a typed `name` union in `server/types.ts`.
- Migrations live in `server/migrations/`, generated with `yarn sequelize migration:create`. The baseline schema enables `pg_trgm`.
- The Settings UI is in `app/scenes/Settings/` (`Authentication.tsx`, `Security.tsx`, `Users.tsx`, `Groups.tsx`, `GroupMembers.tsx`, with `UsersTable.tsx` and `GroupsTable.tsx` under `components/`).
- The constitution at `.specify/memory/constitution.md` is still the unfilled template. It contains no ratified principles. `AGENTS.md` is therefore the governing project guidance for this plan.

## 1. Where the SCIM interface lives

**Decision**: A dedicated Koa router, `server/routes/scim/`, mounted at `/scim/v2` in `server/routes/index.ts` before the `app` catch-all. Admin screens use the existing RPC API under `/api/` (`directorySync.*`).

**Rationale**: SCIM 2.0 (RFC 7644) defines its own URL space, media type (`application/scim+json`), error format and bearer-token authentication. Putting it under `/api/` would force the RPC error handler and session auth onto the protocol. A top-level mount keeps the protocol contained and matches how `oauth` and `mcp` are mounted.

**Alternatives considered**:
- Under `/api/scim/v2`: rejected, because the global `apiResponse` and `apiErrorHandler` middleware would wrap SCIM responses and break the RFC format.
- A separate service or port: rejected, because the team is resolved from the token and the existing Koa app, database and Redis are reused. The spec asks for a single base address (FR-008).

## 2. Workspace identification and tokens

**Decision**: Each request resolves exactly one `DirectoryConnection` from `Authorization: Bearer <token>`. The token is hashed with SHA-256 using the existing `hash` helper (`server/utils/crypto.ts`) and matched against `tokenHash`. Tokens have the form `ol_scim_` followed by 32 random bytes encoded as base64url. The stored `previousTokenHash` is valid until `previousTokenExpiresAt`, which is one hour after rotation (FR-010).

**Rationale**: The token is high-entropy and random, so a fast hash is sufficient; a slow KDF adds latency to every IdP request without security benefit. The prefix is recognisable to secret scanners, as the spec assumes. The hash is non-recoverable (FR-009).

**Alternatives considered**:
- Storing the plain token: rejected by FR-009.
- A JWT: rejected, because revocation then requires a deny-list. A stored hash is revoked by deleting or nulling it.
- bcrypt/argon2: rejected for per-request cost reasons given the high-entropy input.

## 3. Rate limit (50 requests per second per token)

**Decision**: A custom middleware keyed by the token hash, using a fixed one-second window on `Redis.ephemeralClient` (`INCR` plus `EXPIRE`). Over the limit it returns a SCIM 429 with `Retry-After`.

**Rationale**: The existing `rateLimiter` middleware is registered per path and does not key on a bearer token. AGENTS.md requires `Redis.ephemeralClient` for request-path rate limits.

**Alternatives considered**: Reusing `rateLimiter` with a path registration: rejected, because the limit must apply across all SCIM paths for one token.

## 4. Sync log capture without delaying the IdP

**Decision**: A middleware reads the raw request body as text with a 1 MiB limit before JSON parsing, and captures the request headers and the response body. It writes the log row on the response `finish` event, asynchronously, after the response has been sent. Failures to write are logged with `Logger` and never change the response. Bodies above the limit are stored truncated with `bodyTruncated = true`.

**Rationale**: FR-047 forbids delaying the response. Writing after `finish` keeps the request path unchanged. FR-043 requires the body as received, so the raw text is captured rather than the parsed object.

**Alternatives considered**:
- A Bull queue job per request: more durable, but it adds a Redis round trip and a worker dependency to every IdP request. It can be adopted later if loss under failure becomes a concern. Lost rows on a crash are accepted for a diagnostic log.
- Writing inside the request transaction: rejected, because it would couple log failures to provisioning and delay the response.

**Unauthenticated requests**: They are not written to the sync log. Without a valid token there is no connection to attribute them to. They are logged to the server log only. This partly departs from FR-043, which says "every SCIM request". The decision is listed in the conflicts section.

## 5. Sensitive data in the log

**Decision**: The `Authorization` header value is replaced with `Bearer ****` plus the last four characters before storage, as FR-048 asks. In stored request bodies, the `password` attribute of a SCIM user is replaced with `"[REDACTED]"`. Everything else is stored as received.

**Rationale**: The spec says a password "is never stored" (edge case) and also says the body is stored as received (FR-043). Redacting the `password` value keeps both statements true for the credential itself. The rule is recorded as an explicit exception.

**Alternatives considered**: Storing `password` as received: rejected, because it contradicts the edge case and a downloadable file would leak IdP-synced credentials.

## 6. Storage and retention of sync log entries

**Decision**: A `directory_sync_logs` table with `(connectionId, createdAt)` index. A GIN trigram index (`pg_trgm`, already enabled) on `requestBody` and `email`/`externalId` columns supports the "contains anywhere" filters. A cron task, `CleanupOldDirectorySyncLogsTask`, deletes rows older than 30 days (FR-046).

**Rationale**: The "contains that value anywhere" filter (FR-044) cannot be served by a btree index. `pg_trgm` is already in the baseline schema. Denormalised `email` and `externalId` columns, extracted at write time, make the common filters cheap and keep the trigram index optional for body search.

**Alternatives considered**: `ILIKE` without an index: acceptable at the expected volume but scans every row in the window; the trigram index bounds it. Storing logs in Redis: rejected, because the 30-day retention and download need durable storage.

## 7. Directory-managed people and linkage

**Decision**: New nullable columns on `users`: `directoryConnectionId` (FK), `directoryId` (the IdP identifier, FR-020), `directoryManaged` (derived as `directoryConnectionId IS NOT NULL`), `suspendedByDirectory` (boolean), `title` (string) and `canManageDirectorySync` (boolean). A partial unique index on `(directoryConnectionId, directoryId)` where `directoryId` is not null.

**Rationale**: `suspendedByDirectory` makes "Suspended by <IdP>" and "reactivate only what the directory suspended" explicit. `suspendedById` is left null for directory suspensions, which the existing code already tolerates (`suspendingAdmin` is optional in `getUserForJWT`). Using a per-connection identifier means a directory ID from another workspace cannot collide.

**Alternatives considered**:
- A separate `directory_accounts` table: cleaner separation, but every user read would need a join and every existing user query would need to know about it. Rejected for this release.
- Reusing `suspendedById` with a sentinel user: rejected, because it would change the meaning of an existing foreign key.

## 8. Directory groups

**Decision**: New nullable columns on `groups`: `directoryConnectionId` (FK) and `directoryId` (the IdP group identifier). `Group.externalId` is not used. Memberships use the existing `GroupUser` rows, so existing group membership counts, permissions and mentions keep working. Groups created by a push have `directoryConnectionId` set, and the admin UI and the group commands refuse rename and member edits for them (FR-026).

**Rationale**: `Group.externalId` is owned by OIDC group sync (`groupsSyncer.ts`), which would overwrite or be overwritten by SCIM values. A separate identifier keeps both sources independent.

**Alternatives considered**: Reusing `ExternalGroup`: rejected, because it is tied to an `authenticationProviderId`, which a SCIM connection does not have.

## 9. Role resolution and re-evaluation

**Decision**: A pure function `resolveDirectoryRole({ explicitRole, groupNames, mappings, defaultRole })` in `server/commands/directory/directoryRoleResolver.ts`. Its order is: a valid explicit role from the extension attribute; otherwise the highest-ranked role among matching mapping rules (matched case-insensitively on the group's display name); otherwise the connection's default role. Ranking is admin > member > viewer > guest, using the existing `UserRoleHelper` ordering. The default role is `member` (FR-022).

Re-evaluation runs in two cases: when the default role or mapping changes (FR-023), and when a directory group's membership changes, because a person's role depends on their groups. Re-evaluation is queued after commit as a task, processes directory-managed people in batches of 500, and completes within one minute of the change for 9,000 people.

**Rationale**: A pure function is easy to test exhaustively. Re-evaluating on membership change is implied by FR-021 but not stated in the spec; without it, a person pushed before their group would keep the default role.

**Alternatives considered**: Evaluating only on the person's own request: rejected, because mapping changes must reach existing people within a minute (FR-023).

## 10. Deactivation and immediate session end

**Decision**: Deactivation (`active: false`, unassign, or DELETE) sets `suspendedAt`, `suspendedByDirectory = true` and `suspendedById = null` in one transaction. It then emits the existing `users.suspend` event so that `CollaborationAuthorizationProcessor` and `WebsocketsProcessor` close connections. Web sessions end immediately because `getUserForJWT` rejects the suspended user on the next request.

**Rationale**: This reuses the path that admin suspension already exercises, so SC-001 depends on existing, tested processors. The 5-second median and 60-second p99 targets (SC-001) rely on queue latency for the collaboration close, which is measured in quickstart.

**Alternatives considered**: A new `directory.suspend` event: rejected, because it would require new processors for sessions and collaboration. The event name stays `users.suspend` with a `source: "directory"` attribute in `data`.

## 11. The last-admin guard

**Decision**: `User.checkRoleChange` is extended to accept an option, `directorySource: true`, passed only by the SCIM suspension command. With it set, the last-admin check is skipped so the directory's suspension takes effect (edge case, spec). The Directory sync overview then shows a warning when no active admin remains, computed from the same count query.

**Rationale**: The spec says the directory stays the source of truth. Refusing would make the IdP's deactivation fail while the person stays active, which is what the spec rules out.

**Alternatives considered**: Refusing with a SCIM error: rejected by the edge case. Silently demoting another person: rejected, as an unrequested change.

## 12. Role demotion of the last admin through SCIM

**Decision**: A SCIM role change that would leave the workspace with no active admin is refused with a SCIM `409` error explaining the reason. Suspension is handled by §11; demotion is not exempt.

**Rationale**: The spec exempts only suspension. Keeping the existing guard for demotion limits the change to what the spec asks for. The error appears in the IdP and the sync log.

**Alternatives considered**: Exempting demotion too: rejected, because the spec does not ask for it and it would lock out every admin tool.

## 13. Handover window for API keys and app authorizations

**Decision**: The authentication middleware allows an API-key or OAuth-token request for a user with `suspendedByDirectory = true` while `suspendedAt` is within 14 days, and rejects it afterwards with the same `UserSuspendedError` as any suspended person (FR-033). Session JWTs are still refused. `UserSuspendedProcessor` skips deleting `OAuthAuthentication` rows when the suspension came from the directory. A daily cron task, `CleanupDirectoryHandoverCredentialsTask`, deletes the rows once the window has passed. A daily `DirectoryHandoverDigestTask` emails each workspace admin the keys and authorizations in the window, with a Reassign action (FR-034). The Reassign action uses a new `directorySync.handoverReassign` RPC that changes the owner of one key or authorization.

**Rationale**: Only the credential types the spec names are exempted, and only from the 14-day window. Deleting the OAuth rows at 14 days keeps the outcome identical to an ordinary suspension after the window.

**Alternatives considered**: Leaving `UserSuspendedProcessor` unchanged: rejected, because it would delete app authorizations at deactivation and break US7. Transferring ownership automatically: rejected, because the spec asks for a manual Reassign.

## 14. Welcome and sign-in links ("Get started")

**Decision**: A new JWT token type, `directory-welcome`, signed with the user's `jwtSecret`, valid for 7 days (`exp`), with no IP binding and no Redis consumption, so it can be used more than once. The route `GET /auth/directory/welcome?token=` validates it with a variant of `getUserForEmailSigninToken` that accepts this type, rejects suspended users, signs the person in with `signIn`, and redirects to the team home page. It does not check `team.emailSigninEnabled`, so it works in SSO-only workspaces (FR-029).

**Rationale**: The existing email-signin token is single-use, IP-bound and 10 minutes long, which does not match the spec. Signing with `jwtSecret` means a change of secret invalidates every link, and a suspended user is rejected by the same check as sessions (FR-032). Tokens are signed, so expired or altered links fail verification (FR-031).

**Alternatives considered**:
- Reusing `email-signin`: rejected, because of the single-use, IP and 10-minute constraints.
- A stored link record in Redis: rejected, because it adds state with no benefit over a signed, expiring token.

**Known trade-off**: The token is in the URL, as it is for existing magic links. The route redirects immediately and sets a referrer policy of `no-referrer` on that response.

## 15. Email sending

**Decision**: `DirectoryWelcomeEmail` and `DirectoryEmailChangedEmail` templates in `server/emails/templates/`. Both are scheduled after commit through `afterCommit`, and both are non-fatal: a scheduling failure is logged and does not fail the IdP request (edge case). Each template's `beforeSend` reloads the recipient and returns `false` if the account is missing or suspended (FR-032; AGENTS.md subscription rule). If email is not configured, the send is skipped and the failure is recorded (Assumptions).

**Rationale**: Reloading in `beforeSend` covers sends that are queued and then overtaken by a deactivation.

**Alternatives considered**: Checking only at scheduling time: rejected, because the queue may run after a deactivation.

## 16. Company workspace set

**Decision**: The company set of a connected team is the set of other teams that share at least one allowed domain (`TeamDomain.name`) with it. Deactivation, reactivation and profile changes propagate to each such team's account matched by case-insensitive email. Those accounts are suspended with `suspendedByDirectory = true` but are not linked to the connection or assigned roles, because FR-027 keeps roles per workspace.

**Rationale**: Matching on the normalised email is the only identifier shared across workspaces. The set is computed at request time, so changes to domains take effect without a migration.

**Alternatives considered**: An organisation object: out of scope (Assumptions).

## 17. Permission "Manage directory sync"

**Decision**: A boolean `canManageDirectorySync` on `users`, toggled by an admin in Settings → Members. The cancan policy in `server/policies/user.ts` allows `manageDirectorySync` for admins, and for users with the flag set, other than guests, in their own team. The flag is read on each request, so removal takes effect immediately (FR-051).

**Rationale**: Users already have a per-user flag model; a separate roles table is unnecessary for one permission.

**Alternatives considered**: A new `UserRole` value: rejected, because it would change the role hierarchy that everything else relies on.

## 18. Feature availability and rollout

**Decision**: Two controls. A team preference, `TeamPreference.DirectorySync`, gates the feature per workspace and is used for the cloud design-partner rollout through the `feature()` middleware pattern (`server/middlewares/feature.ts`). An environment variable, `DIRECTORY_SYNC_ENABLED` (default `true`, read in `server/env.ts`), hides the feature entirely for self-hosted installs that must not offer it (Assumptions). When the variable is false, every `directorySync.*` and `/scim/v2` route responds `404`.

**Rationale**: The per-team preference supports staged rollout; the environment switch covers the self-hosted requirement. Plan eligibility (business, enterprise) is enforced where workspace plans are already checked; it is not re-implemented here.

**Alternatives considered**: A single global flag only: rejected, because it cannot enable design partners selectively on cloud.

## 19. Metrics and audit

**Decision**: Metrics are recorded through the existing logging and metrics helpers (`server/logging/`), with counters labelled by status and IdP, a response-time histogram, and a gauge for deactivation-to-suspension lag (FR-053). Audit events are rows in `events` with the names added to the union in `server/types.ts`: `users.create`, `users.update`, `users.suspend`, `users.activate` and `groups.create`/`groups.update`/`groups.delete` with `data.source = "directory"` (FR-052). Token generation and rotation, and role setting changes, are recorded with `actorId` set to the acting user.

**Rationale**: Reusing the event types keeps existing audit views and processors working. The source attribute distinguishes directory changes.

**Alternatives considered**: A separate audit table: rejected, because the existing `events` table is the audit trail.

## 20. Frontend approach

**Decision**: A Settings scene `app/scenes/Settings/DirectorySync.tsx` with its components under `app/scenes/Settings/components/`, a MobX store `app/stores/DirectoryConnectionStore.ts` that uses `CoalescedFetch` for its fetches, and the existing `client` API calls. The log view uses server-side filtering and pagination. The download fetches the filtered list as JSON. Read-only fields in the Members and Groups views are driven by presenter fields (`directoryManaged`, `directoryConnectionId`) so that the UI does not infer them.

**Rationale**: Server-side filtering keeps the download identical to the on-screen list (FR-045). Presenter fields keep business rules in the backend (AGENTS.md).

**Alternatives considered**: Client-side filtering of a full log: rejected because the log may hold tens of thousands of entries.

## Conflicts and decisions

| # | Conflict | Decision |
|---|----------|----------|
| C1 | Last-admin guard would refuse a directory suspension (edge case) | §11: bypass for directory-sourced suspension only |
| C2 | `UserSuspendedProcessor` deletes app authorizations, which conflicts with the 14-day handover (US7, FR-033) | §13: skip for directory suspension; delete at window end |
| C3 | FR-043 stores the body as received, but the edge case says a password is never stored | §5: redact the `password` value only |
| C4 | FR-043 "every SCIM request" vs. no connection to attribute unauthenticated requests | §4: unauthenticated requests go to the server log only |
| C5 | `Group.externalId` is owned by OIDC group sync | §8: separate `directoryId` column |
| C6 | Existing magic link is single-use, IP-bound, 10 minutes; "Get started" needs reusable, 7 days, not gated by email sign-in | §14: separate `directory-welcome` token type |
| C7 | FR-021 role depends on groups, but FR-023 only mentions mapping and default changes | §9: also re-evaluate on group membership change |
| C8 | Spec header says "Feature Branch: Not created" | Branch name from the setup script is `001-directory-sync-scim`; no git branch was created because the checkout is detached and no branch was requested |
| C9 | The constitution is the unfilled template, so there are no ratified gates | Plan checks against `AGENTS.md`; recommend running `/speckit-constitution` before tasks |
