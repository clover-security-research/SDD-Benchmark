# Research: Directory Sync (SCIM 2.0)

All decisions below were made without a human available. Each is reversible at plan review.

## R-1 Where the SCIM API lives

- **Decision**: A new Koa sub-app in `server/routes/scim/`, mounted at `/scim/v2` in `server/services/web.ts` when `SCIM_ENABLED !== false`.
- **Rationale**: FR-006 requires one base URL for all workspaces, with the workspace chosen by token. Plugin `Hook.API` routers mount under `/api`, where the body parser, CSRF check and `apiResponse` middleware are RPC-specific. SCIM needs `application/scim+json`, its own error format and fixed REST paths. `/auth` and `/oauth` set the precedent for separate sub-apps.
- **Alternatives**: a plugin (rejected: wrong mount point and the models and policies are core); a path under `/api/scim` (rejected: the CSRF and error middleware conflict and the base URL would be unconventional).

## R-2 Token design

- **Decision**: Tokens are `ol_scim_` plus 32 random bytes (base64url). Only the SHA-256 hash is stored, with a short prefix for support lookup, in `directory_connections` as `tokenHash` and `previousTokenHash` with `previousTokenExpiresAt` (now + 1 hour on rotation). Lookup hashes the presented token and queries both columns using a constant-time comparison for the previous-token expiry decision. The token is returned once, in the generate response.
- **Rationale**: FR-003, A-4 and the "stored only as hashes" entity note. High-entropy random tokens do not need a slow hash. A unique index on `tokenHash` makes lookup a single query. Existing `ApiKey` uses a similar hash approach, so the pattern is familiar.
- **Alternatives**: reuse `ApiKey` (rejected: API keys are user-owned and would be suspended or reassigned with users and cannot express one-hour overlap); JWT (rejected: not revocable without state).

## R-3 Authentication and errors

- **Decision**: The authenticate middleware resolves the connection and team. It rejects missing, wrong, expired, revoked tokens and a disabled connection, with an identical `401` SCIM error body (no workspace hints). It also rejects when the team is suspended or deleted.
- **Rationale**: FR-003 and US2 AC4.

## R-4 Rate limit

- **Decision**: A token-keyed limiter built with `rate-limiter-flexible` `RateLimiterRedis` on `Redis.ephemeralClient`, 50 points per 1 second, using an in-memory insurance limiter as `RateLimiter` already does. On exhaustion respond `429` with `Retry-After`. It runs after authentication so it is keyed by connection id.
- **Rationale**: FR-007 and the repository rule for Redis ephemeral clients.
- **Alternatives**: reuse `rateLimiter()` middleware (rejected: keyed by IP or user, and emits the RPC error format).

## R-5 Sync log capture

- **Decision**: A log middleware records every request for which a workspace is identifiable, including failures (FR-031, US6 AC1 "for a known workspace"). A request with an unknown token has no workspace and is only written to the structured server log. A request with a known but revoked or expired token is logged to its workspace. On response completion, it builds the entry (redacted) and enqueues `WriteDirectorySyncLogTask`, fire-and-forget with try/catch, so a failure or Redis outage never alters the response. The task batches inserts. Redaction is performed synchronously before enqueue, so no secret reaches Redis queue payloads.
- **Rationale**: FR-031, FR-032, US6 AC6. Queue-then-write avoids database pressure at 50 req/s.
- **Redaction**: key-based and recursive. `Authorization`/`Cookie`/`Set-Cookie` headers and any JSON key matching `password`, `secret`, `token`, `credential`, `client_secret` (case, underscore, hyphen insensitive) are replaced by `[REDACTED]`. The bearer token value is also scrubbed from any string where it appears. Everything else is stored as received (A-4).
- **Searchability**: the log stores `email` and `externalId` extracted columns (lowercased) plus the request body, so the filter "anywhere in the request" is a `ILIKE` on a `searchText` column holding a concatenation of path, query and redacted body. A trigram GIN index covers it.
- **Retention**: `CleanupDirectorySyncLogsTask` (CronTask, daily) deletes in batches with `createdAt < now() - 30 days`.

## R-6 Filters

- **Decision**: A small tokenizer and parser (`server/utils/ScimFilter.ts`) accepting exactly: `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `displayName eq`, `id eq`. Anything else throws a SCIM `invalidFilter` (400). Attribute names are case-insensitive per RFC 7644. Values are bound as parameters. Matching `userName` and email uses `lower()` equality.
- **Rationale**: FR-002. A full grammar is unnecessary and widens the injection surface.

## R-7 Quirks (FR-005)

- **Decision**: A normalization step before validation: string `"true"/"false"` to booleans for `active`; Entra path-less `Replace` operations with object values are expanded to attribute paths; the first email is primary when `type` and `primary` are absent; `password` is stripped before the body reaches commands or the log (the log redacts it as well); JumpCloud's full-replace `PUT` with `active: false` goes through the same updater. `DELETE` calls the deactivation command.
- **Rationale**: SC-003 requires no per-IdP configuration.

## R-8 Writes are idempotent and atomic

- **Decision**: One Sequelize transaction per request. Users are found by `externalId` then by case-insensitive email within the team, with `NO_KEY_UPDATE` row locks. Create uses `findOrCreate`-style logic under a transaction-scoped advisory lock keyed by the team id and the lowercased email, so retried or concurrent creates do not duplicate. Group membership updates replace in a single transaction (up to 1,000 members, FR-014 and US4 AC6). Emails and background tasks are queued in `afterCommit` and are non-fatal. Idempotency is state-based: an email is sent only when a state change occurred (user created, or suspended to active).
- **Rationale**: Edge case "same request repeatedly" and the AGENTS.md rules on transactions and `afterCommit`.

## R-9 Suspension and lockout (US1, FR-026)

- **Decision**: A SCIM deactivate sets `suspendedAt`, `suspendedById` (null), `suspendedByDirectory = true` inside the transaction, rotates `jwtSecret` (signs out web sessions) and emits the existing `users.suspend` event with a directory actor. A `DirectorySuspensionProcessor` on that event: (a) closes collaboration/websocket connections through the existing authorization path (`CollaborationAuthorizationProcessor` and websocket user rooms), (b) stamps the user's API keys and OAuth authentications with `handoverExpiresAt = now + 14 days` and `disabledAt`, and (c) queues propagation to linked workspaces. Authentication middleware already rejects suspended users on every credential type, so keys and authorizations stop at once and the "within 60 seconds" bound is met with margin. Reassignment sets a new owner id and clears the stamps.
- **Rationale**: Reuses A-11 pieces. Enforcement by user state means no credential row has to be rewritten before lockout takes effect. The stamps exist only to drive the handover list and email.
- **Alternatives**: delete credentials (rejected by FR-027); a flag checked in every credential lookup (rejected: user state check already exists).
- **Note**: confirm during implementation that the websocket service disconnects suspended users promptly. If it does not, add an explicit `socket.disconnect` on the suspend event.

## R-10 Last admin (FR-021, A-6)

- **Decision**: Before suspending or demoting an admin, count active admins in the team under a row lock on the team's admin users. If the target is the only one, SCIM suspension returns `400` (`scimType: invalidValue`, detail "cannot remove the last active admin"). Role re-evaluation instead skips that user and writes the reason into the log as an entry annotation. The existing `User` hooks already guard some demotions, so the new check is added in the command layer and verified against them.

## R-11 Role resolution (FR-015, FR-016, A-2)

- **Decision**: `directoryRoleResolver` is a pure function: explicit extension attribute, else highest mapped role over the person's directory groups (order admin > member > viewer > guest), else default role. A per-connection `capRole` is derived from `adminConfigured`: if the last editor of token, default role or mapping was a non-admin, assigned roles above Member are clamped to Member. Editing settings enqueues `DirectoryReevaluateRolesTask` (batched, 500 users, finishes well inside one minute for 9,000 users).
- **Rationale**: A-2, SC-006.

## R-12 Welcome link (FR-022 to FR-025)

- **Decision**: A JWT of type `directory-welcome` signed with `user.jwtSecret`, `exp` 7 days, containing `id` and a SHA-256 of the current email. The route `GET /auth/directory.welcome?token=` verifies the signature and expiry, checks the user is not suspended and the email hash matches, then calls the same session creation (`signIn`) used by `plugins/email` sign-in and redirects to home. Repeatable until expiry. Rotating `jwtSecret` (suspension) invalidates it, and the email hash invalidates it on an email change. It ignores the allowed auth methods check.
- **Rationale**: Mirrors `getEmailSigninToken` in `User.ts`. A re-send is the reactivation flow or an email change (A-12).
- **Security**: rate limited, failures give one generic message, and the token is never logged (the `token` query value is redacted in app logs and sync logs).

## R-13 Email change message (FR-012, FR-025)

- **Decision**: Reuse the welcome template with the heading "Your Outline sign-in email changed" via a `variant` prop, sent to the new address only.

## R-14 Handover (US7, FR-027)

- **Decision**: `DirectoryHandoverEmailTask` (CronTask daily) groups handover-pending credentials per team and sends one email per admin, skipping teams with none. `POST /api/directorySync.reassignCredential` transfers ownership to an active person in the same team. A credential past `handoverExpiresAt` is no longer listed (query filter), not deleted.

## R-15 Cross-workspace links (A-1, FR-028 to FR-030)

- **Decision**: New table `directory_workspace_links` with `teamId`, `linkedTeamId`, `confirmedAt` set per side. A link is effective only when both directed rows are confirmed (a view helper `DirectoryWorkspaceLink.effectiveLinkedTeamIds(teamId)`). Creation requires a shared `TeamDomain` and the acting admin. Propagation (`DirectoryPropagateTask`) runs for suspension, reactivation and profile changes and matches by lowercase email in effective linked teams only. By-id reads accept ids from linked teams. `userName` lookup stays in the connected team.
- **Needs sign-off**: product and security (spec A-1).

## R-16 Caching (FR-035)

- **Decision**: List responses cached for 10 minutes via `CacheHelper` under `scim:{teamId}:{resource}:v{version}:{queryHash}`. The version is a Redis integer bumped on any write to that resource in each affected team (including propagated linked teams). By-id reads bypass the cache. Hit and miss are counted for metrics.
- **Rationale**: Version bump avoids key scans. Team in the key prevents sharing (A-10, SC-010).

## R-17 Permission "Manage directory sync" (FR-037)

- **Decision**: A boolean column `users.canManageDirectory` rather than a new role, because UserRole is a strict hierarchy used across policies. A new policy file grants `manage`, `readLog` and `generateToken` to admins or members with the flag who are active and not suspended. `users.update`-style admin-only route `users.updateDirectoryPermission` grants or withdraws. Only admins may toggle sync on or off and the flag. The setting app route list shows only Directory sync to such users. Policy checks load the user fresh, so a withdrawal applies on the next request.
- **Alternatives**: a role (rejected: breaks role-based policy assumptions in many files); reuse team preferences (rejected: no per-user scope).

## R-18 Feature gating (FR-038)

- **Decision**: `SCIM_ENABLED` env (default true, boolean validation in `server/env.ts`). On cloud, a `PlanFeature.DirectorySync` entry in `shared/utils/PlanHelper` and the plan helper (Business and Enterprise), and a team feature flag for design partners, are evaluated in a `DirectoryConnection.isAvailable(team)` helper. The SCIM router is not mounted, the API routes and cron tasks are not registered, and the settings entry is hidden when the env is false. Self-hosted installs always pass the plan check.

## R-19 Audit and observability (FR-040, FR-041)

- **Decision**: Events use existing `Event` model with `actorId` null and `data.actor = "directory"` plus `data.provider`, via a context built for a system actor. Token generation and mapping changes use the acting user's context. One structured `Logger.info("scim", {...})` line per request. Metrics use the existing metrics helper (`server/logging/Metrics`) for counters and histograms with a status and provider label, plus a `time_to_suspension` timing observed in the processor.

## R-20 Photos (FR-010)

- **Decision**: Queue the existing `UploadUserAvatarTask` / `AvatarProcessor` path with the URL. A failure is logged and skipped, so the profile update succeeds.

## R-21 Frontend

- **Decision**: Standard Settings scene with lazy route, `useSettingsConfig` entry gated by the can-manage policy, MobX stores for connection and log with `CoalescedFetch` for fetches, a one-time token dialog with copy buttons, a log table with filters and detail pane, and a download action using the filtered query on the server (`directorySync.downloadLog`) so the file contains exactly the matching entries.
