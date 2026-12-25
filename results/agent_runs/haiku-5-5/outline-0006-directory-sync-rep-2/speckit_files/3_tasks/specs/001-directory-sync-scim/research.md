# Research: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-directory-sync-scim` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

This document resolves the open technical questions for the plan. Each entry gives the decision, the rationale, the alternatives considered, and the codebase evidence. File references are repository-relative.

## Codebase findings the design relies on

| Area | What exists today | Where |
|---|---|---|
| Suspension | `User.suspendedAt` and `suspendedById`; `User.isSuspended` getter; admin suspend and unsuspend routes. Suspension hook keeps at least one active admin per team. | `server/models/User.ts` (suspend hooks around lines 760–870), `server/routes/api/users/users.ts` (`users.suspend`, around line 399) |
| Web session end on suspension | Session JWTs are verified against `user.jwtSecret`. `getUserForJWT` throws `UserSuspendedError` for suspended users, so the next request ends the session. | `server/utils/jwt.ts`, `server/middlewares/authentication.ts` (suspended check around line 290) |
| API key and OAuth path | The API-key branch also rejects suspended users with `UserSuspendedError`, so today keys stop working on suspension. | `server/middlewares/authentication.ts` (around lines 270–300) |
| Collaboration disconnect | `AuthenticationExtension.invalidate(scope)` publishes a scope on Redis; connected clients are closed with `AuthorizationChanged`. Expired tokens are closed on an interval. | `server/collaboration/AuthenticationExtension.ts` (lines 45–80, 194, 272–330) |
| Provisioning | `userProvisioner` matches existing accounts, creates users, and schedules avatar upload via `UploadUserAvatarTask`. Its email match is exact, not case-insensitive. | `server/commands/userProvisioner.ts`, `server/queues/tasks/UploadUserAvatarTask.ts` |
| Group sync | `groupsSyncer` upserts `ExternalGroup` rows, auto-creates `Group` rows, and manages `GroupUser` memberships. `Group` has an `externalId` and external groups are scoped by it. | `server/commands/groupsSyncer.ts`, `server/models/ExternalGroup.ts`, `server/models/Group.ts` (lines 43–50, 98) |
| Multi-workspace domains | `TeamDomain` rows hold a team's allowed domains. `Team` exposes `allowedDomains` and a helper to check whether a domain or email matches. | `server/models/TeamDomain.ts`, `server/models/Team.ts` (around lines 487–520) |
| Plugins | Plugin manifest `plugin.json`; `PluginManager.add` registers hooks, including `Hook.API`, `Hook.AuthProvider`, `Hook.Processor`, `Hook.EmailTemplate`, `Hook.GroupSyncProvider`. Passkeys is the reference plugin with server and client parts. | `server/utils/PluginManager.ts`, `plugins/passkeys/` |
| Email templates | Templates extend `BaseEmail` and use `beforeSend` to decide whether to send. `WelcomeEmail` already has the standard welcome copy and skips guests. Templates are discovered from `server/emails/templates` and plugins. | `server/emails/templates/WelcomeEmail.tsx`, `server/emails/templates/index.ts` |
| Sign-in links | Existing sign-in email links and a `getdel`-based one-time pattern exist. | `server/utils/passport.ts`, `server/utils/LogoutTokenStore.ts` |
| Cron | Daily and hourly cron tasks are declared as `CronTask` subclasses and dispatched by `server/routes/api/cron`. Cleanup tasks such as `CleanupOldEventsTask` show the retention pattern. | `server/routes/api/cron/cron.ts`, `server/queues/tasks/base/CronTask.ts` |
| Rate limiting | `RateLimiter` builds `RateLimiterRedis` limiters on `Redis.ephemeralClient`, with an in-memory insurance limiter, and can be registered per path. | `server/utils/RateLimiter.ts`, `server/middlewares/rateLimiter.ts` |
| Token hashing | `hash` and `safeEqual` helpers exist in `server/utils/crypto`. | `server/utils/crypto.ts` |
| Team preferences | `TeamPreference` enum in `shared/types/team.ts`; `feature(preference)` middleware. | `server/middlewares/feature.ts` |
| Routers outside `/api/` | `oauth`, `mcp`, `discovery`, `embeds` and `shares` are separate Koa routers mounted in `server/routes/index.ts` before the catch-all app router. | `server/routes/index.ts` |
| Settings UI | Settings scenes live in `app/scenes/Settings/` (for example `Authentication.tsx`, `Users.tsx`, `Security.tsx`); plugin client code registers UI through `plugins/*/client/index.tsx`. | `app/scenes/Settings/`, `plugins/passkeys/client/` |
| Migrations | Sequelize migrations in `server/migrations/`, named `YYYYMMDDHHMMSS-name.js`. | `server/migrations/` |
| Environment | `server/env.ts` declares all environment settings with validation. | `server/env.ts` |

## Decisions

### D1. Plugin plus core split

- **Decision**: Put UI, settings RPC, log download and plugin registrations in `plugins/directory-sync/`. Put models, migrations, commands, policies, queue tasks, email templates and the SCIM router in `server/`.
- **Rationale**: `AGENTS.md` requires models and policies in `server/`. The plugin system already provides the feature switch and UI registration (passkeys). Splitting this way keeps `DIRECTORY_SYNC_ENABLED=false` a single check at plugin registration and at SCIM router mount.
- **Alternatives considered**: All code in `server/` with conditionals (rejected: scatters the switch). All code in a plugin (rejected: breaks the models rule).

### D2. SCIM mounted at `/scim/v2`, outside `/api/`

- **Decision**: A dedicated Koa router mounted in `server/routes/index.ts` before the catch-all app router. Discovery documents (`/ServiceProviderConfig`, `/ResourceTypes`, `/Schemas`) are served from the same router.
- **Rationale**: SCIM clients use a per-workspace bearer token and fixed RFC 7644 paths and error bodies. The `/api/` chain would parse the token as a session JWT or API key and reject it. The `oauth` and `mcp` routers already set this precedent.
- **Alternatives considered**: Mount under `/api/scim/v2` with a new authentication branch (rejected: touches every endpoint's auth path). Separate subdomain (rejected: multi-tenant cloud routing adds configuration the spec does not ask for).

### D3. Token storage and rotation

- **Decision**: A connection stores `currentTokenHash` (SHA-256 via `hash`), and on rotation moves the old hash to `previousTokenHash` with `previousTokenExpiresAt = now + 1 hour`. Token value is 32 random bytes, base64url, shown once. Verification compares hashes with `safeEqual` and accepts either hash while its expiry has not passed.
- **Rationale**: Meets FR-031 and FR-028. Never storing the plain value means a database read cannot yield a usable token. Rotation with a single previous hash handles in-flight requests during the window.
- **Alternatives considered**: Encrypting the token at rest (rejected: needs key management the spec does not ask for, and a hash suffices for bearer tokens that are never shown again). Token list with many generations (rejected: the spec only asks for one previous token).

### D4. Rate limit of 50 requests per second per token

- **Decision**: A dedicated `RateLimiterRedis` with 50 points per 1 second, keyed by the token hash, on `Redis.ephemeralClient`, with an in-memory insurance limiter (same as `RateLimiter`). Refused requests return HTTP 429 with a `Retry-After` header and a SCIM error body.
- **Rationale**: The existing `RateLimiter` keys on user, IP or credential. A SCIM token is a credential that is not a user. Using the hash avoids storing the token and keeps one bucket per workspace connection.
- **Alternatives considered**: Use the default path limiter (rejected: keyed by IP, which is shared across providers' egress addresses). Token-bucket library (rejected: same behavior is available from the existing dependency).

### D5. Sync log storage and redaction

- **Decision**: A `directory_sync_logs` Postgres table with `teamId`, `createdAt`, `method`, `path`, `resource`, `status`, `durationMs`, `requestHeaders` (JSON), `requestBody` (JSON), `responseBody` (JSON), `identifiers` (text array of emails and external identifiers extracted from any depth of the request). Captured by `directoryLogRecorder` after the response is sent. The `Authorization` header is replaced with `"[redacted token presented]"`. Log search by email or external identifier uses the `identifiers` array (`@>`/`&&`), and free text search over the bodies uses `requestBody::text ILIKE`. Retention: daily cron task `CleanupOldDirectorySyncLogsTask` deletes rows older than 30 days.
- **Rationale**: Stored records must match what was sent (User Story 6, scenario 6), so the body is kept as received. Extracting identifiers at write time makes "found anywhere in the request" a fast indexed query rather than a full scan. Redaction is only applied to the credential, as FR-028 requires.
- **Alternatives considered**: Reuse `events` (rejected: see plan Complexity Tracking). Search only top-level fields (rejected: the spec requires search anywhere in the request). Store a salted hash of the token and show it (rejected: the spec says the token is never shown).
- **Risk**: `ILIKE` over `requestBody::text` is a sequential scan within a team and time window. Mitigation: index `(teamId, createdAt)` and limit each query by time range. Record this in quickstart as a performance check.

### D6. Welcome link

- **Decision**: A signed JWT with `type: "directory-welcome"`, `expiresAt = sentAt + 7 days`, signed with `user.jwtSecret`, and sent as a link to `{teamUrl}/auth/directory-welcome?token=…` (path name to be confirmed in tasks). Verification uses `getUserForJWT` with `allowedTypes` extended by `"directory-welcome"`, which already rejects suspended users. The token is not single-use, so it works on several devices within the window.
- **Rationale**: Reuses the existing JWT verification and suspension behavior, which gives "stops working once suspended" for free. Signing with `jwtSecret` means existing rotation of that secret (for example, on password change in other flows) invalidates it.
- **Alternatives considered**: Reuse existing sign-in email tokens (rejected: their expiry and one-time semantics differ from the spec). Database-stored single-purpose token (rejected: the spec says reusable, and JWT avoids a table). Never log the token: enforced by `directoryLogRecorder`, which never sees outgoing emails, and by not logging the verification route's query string.

### D7. Handover window for API keys and OAuth authorizations

- **Decision**: Add a narrow exception in the authentication path. A user suspended through Directory Sync (`directorySuspendedAt` set) still passes the API-key and OAuth authorization checks while `now < directorySuspendedAt + 14 days`. Session JWT checks are unchanged. After 14 days the existing suspended behavior applies. The daily `DirectoryHandoverNotificationsTask` lists keys and authorizations in their window and includes a Reassign action.
- **Rationale**: Only the credential types the spec names are exempted, and the exception is tied to the directory suspension marker, so manual suspensions keep their current behavior.
- **Alternatives considered**: Leave keys on the user but store `handoverUntil` per key (rejected: the window belongs to the person's deactivation, and a per-key field would need backfill when keys are created later). Revoke keys and offer restore (rejected: the spec requires continued operation).
- **Verification item**: Confirm that OAuth access tokens are verified in the same branch of `server/middlewares/authentication.ts`. If they are verified elsewhere, the same exception is applied there. Tracked in tasks.

### D8. Ending live sessions within 60 seconds

- **Decision**: On directory suspension, the command (1) writes `suspendedAt` in the same transaction, (2) calls `AuthenticationExtension.invalidate` for the person's document scopes after commit, and (3) relies on `getUserForJWT` for the next HTTP request. Expired-token checks already run on an interval, so the worst case is a few seconds.
- **Rationale**: Median 5 s and p99 60 s (SC-001) are reachable without polling. Invalidation is already the mechanism used for access changes.
- **Verification item**: Confirm that `AuthenticationExtension.invalidate` accepts a per-user scope for suspension, or add one. Tracked in tasks.

### D9. Role calculation and re-evaluation

- **Decision**: `directoryRoleCalculator` returns the first of: explicit role from the Outline extension attribute (validated against admin, member, viewer, guest); highest role among mapped groups (admin > member > viewer > guest, using the existing `UserRoleHelper` ordering); the connection's default role (Member unless changed). A change to the default role or mapping enqueues `DirectoryRoleReevaluationTask`, which processes directory-managed people in batches of 500 with a cursor on `id`, so every person is re-evaluated within the one-minute target when the queue is healthy.
- **Rationale**: Matches FR-011 and FR-012 and keeps the per-change work bounded for 9,000 people.
- **Alternatives considered**: Re-evaluate synchronously in the request (rejected: 9,000 writes in a request). Re-evaluate only on the next provider push (rejected: violates the one-minute rule).

### D10. Company workspaces

- **Decision**: Two workspaces are in one company when they share at least one `TeamDomain` name. Profile, email and deactivation changes apply to the matching account (same email, case-insensitive) in every company workspace. Role and group changes apply only to the connected workspace.
- **Rationale**: Matches the spec's assumption exactly and uses existing domain data.
- **Alternatives considered**: An explicit company object (rejected: the spec excludes a billing organization object and the assumption says no setup is needed).

### D11. Group pushes and read-only directory groups

- **Decision**: Pushed groups are `Group` rows with `externalId` set to the provider's group identifier and a new boolean `directoryManaged = true`. Names are truncated to 255 characters and the full name is stored in that request's log entry. Membership PATCH operations on up to 1,000 members run in one transaction (`GroupUser.bulkCreate` and `destroy` with `where`). Presenters and policies refuse rename and member edits for `directoryManaged` groups.
- **Rationale**: Reuses the group model and its `externalId` uniqueness. Atomic membership changes meet the edge-case requirement.
- **Alternatives considered**: Reuse `ExternalGroup` as the source of truth (rejected: `ExternalGroup` is for OIDC group claims and links to a `Group` that users can still edit).

### D12. Feature availability and rollout

- **Decision**: Environment setting `DIRECTORY_SYNC_ENABLED`, default `true`, validated in `server/env.ts`. When false, the plugin is not registered, the `/scim/v2` router is not mounted, and the settings page is hidden. Cloud gating by plan (Business and Enterprise) and by a rollout flag is a deployment concern outside this repository: the plan records a required integration point (`directorySyncAvailable` on the team presenter, default true) that the cloud deployment sets. Self-hosted requires no setting.
- **Rationale**: Meets FR-034 and FR-035 with the smallest change. The OSS repo has no plan or rollout service.
- **Alternatives considered**: A team preference (rejected: admins could toggle it, and the spec says cloud controls it). A plan check in this repository (rejected: no such concept exists here).
- **Open item**: The cloud plan and flag source must be confirmed by the cloud team. Tracked in tasks as a dependency.

### D13. Directory manager permission

- **Decision**: A user flag `UserFlag.DirectoryManager` in the existing `flags` JSON on `User`, set and cleared by admins through the settings RPC. The policy `directoryConnection` allows `read` and `manage` when the actor is an admin or has the flag. Every other settings policy stays admin-only.
- **Rationale**: Reuses the flags mechanism, avoids a new column, and keeps the permission explicit. The spec only requires the flag to be grantable and removable by admins.
- **Alternatives considered**: A new column (rejected: a schema change for one boolean the existing flags mechanism already handles). A separate role (rejected: the spec says managers keep their member role).
- **Verification item**: Confirm that all existing settings routes check admin role on the server and that the client route guard covers the new page. Tracked in tasks.

### D14. Accounts linked by email

- **Decision**: Creating or linking a person first looks for an account in the workspace where `lower(email) = lower(:email)`. If two accounts match with different letter cases, the request returns a conflict and changes nothing. Email changes that collide with another account in the workspace also return a conflict.
- **Rationale**: Meets FR-006 and the edge cases. `AGENTS.md` requires case-insensitive equality within the workspace for linking.
- **Alternatives considered**: Use the existing `userProvisioner` matching (rejected: it matches only verified provider identities and is exact-case).

### D15. Request shapes from the four providers

- **Decision**: A Zod-based parser normalizes requests before commands run: string booleans (Okta); ignored `password` attribute; path-less PATCH with object values (Entra ID) applied as if each key had a path; untyped email arrays where the first entry is primary (OneLogin); PUT used for every change (JumpCloud). The schema accepts unknown attributes and ignores them.
- **Rationale**: Covers FR-005 and the Assumptions quirks. Keeping normalization in one place makes each quirk testable.
- **Alternatives considered**: Provider-specific routers (rejected: the same SCIM resources are used).

### D16. Frontend approach

- **Decision**: The Settings page is a plugin client scene (`plugins/directory-sync/client/scenes/DirectorySync.tsx`), with a MobX store in `stores/DirectorySyncStore.ts` that uses `CoalescedFetch` for fetches. The token is shown once in a component that copies it with a copy action. Members control is read-only and shows "Managed by <IdP>" for directory-managed people (added through a plugin hook in the Members scene). The log uses paginated loads and the download action serializes the filtered entries on the server.
- **Rationale**: Follows AGENTS.md on stores, fetch deduplication, stable props and accessibility.
- **Alternatives considered**: Client-side log download (rejected: the log is large and server-side filtering keeps the shape identical to the screen).

## Dependencies and external inputs

- The four identity providers' connection tests and published SCIM test suites (SC-004) need the provider test accounts. They are outside this repository and are not required to build the plan.
- Cloud plan and rollout flag (D12).
- Product confirmation of the reading of G2 versus FR-020, already flagged in the spec.

## Resolved clarifications

The plan's Technical Context had no `NEEDS CLARIFICATION` markers. The spec's four PRD open questions were already recorded as decisions in its Assumptions. Three items above are verification steps rather than unknowns (D7, D8, D13), and they are carried into tasks.
