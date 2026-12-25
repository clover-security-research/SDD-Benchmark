# Research: Directory Sync

All decisions below were made without an available stakeholder.

## R1 — Packaging
- **Decision**: Implement as a plugin, `plugins/directorysync`, using `Hook.API`, `Hook.Processor`, `Hook.Task` and `Hook.EmailTemplate`.
- **Rationale**: Matches the repository's extension model (`plugins/webhooks`). Self-hosted operators can disable it, which FR-036 requires.
- **Alternatives**: Core `server/routes/api` module. Rejected because it couples a large optional feature to core.

## R2 — Routing and connection address
- **Decision**: Mount the SCIM router at `/scim/v2`, outside `/api`, with its own middleware chain. It is not covered by CSRF or cookie auth. A single address serves all workspaces (FR-006).
- **Rationale**: SCIM clients send `application/scim+json` and do not use Outline's RPC conventions. The token identifies the workspace. Settings RPC stays under `/api/directorySync.*`.
- **Alternatives**: A per-workspace subdomain path. Rejected by FR-006.

## R3 — Token design
- **Decision**: Tokens look like `ols_<random>`. Store only a SHA-256 hash with a lookup prefix. A `DirectoryToken` row has `expiresAt`; rotation sets the previous token's `expiresAt` to `now + 1h`. The hash comparison is constant-time. Disabling Directory sync deletes all tokens.
- **Rationale**: Satisfies FR-034 (shown once, non-recoverable, predecessor valid for exactly one hour). The high-entropy token makes a fast hash acceptable.
- **Alternatives**: bcrypt. Rejected because it would add latency on every request and the token is already high-entropy.

## R4 — Role resolution
- **Decision**: A pure function `resolveRole(explicit, groupIds, mapping, default)` with precedence admin > member > viewer > guest, called after every person or membership write. Mapping or default edits enqueue `DirectoryRoleReevaluationTask`, which runs in batches and finishes within one minute. Re-evaluation refuses to demote the last active admin (A8). Admin-granting mapping or default changes require `user.isAdmin` (A7).
- **Rationale**: Deterministic, testable and idempotent.

## R5 — Atomic writes and large membership changes
- **Decision**: Each SCIM write runs in one transaction using the existing `withContext` / transaction middleware pattern. Group PATCH and PUT with up to 1,000 members apply in a single transaction using bulk `GroupUser` operations. Failure rolls back everything (FR-014, FR-019).

## R6 — Revocation within 60 seconds
- **Decision**: Suspension reuses the existing `users.suspend` event. Add `DirectoryUserProcessor` to rotate `jwtSecret` (ends web sessions and invalidates welcome links, A5). Collaboration connections are dropped through the existing websocket and collaboration authorization processors. A `DirectoryHandoverItem` is created for each API key and each OAuth authentication. API-key and OAuth authentication checks reject any owner who is suspended; `UserSuspendedProcessor` already deletes OAuth authentications, so those are preserved as handover items first. This resolves A1 (access stops immediately, items are recoverable for 14 days).
- **Alternatives**: Polling. Rejected as too slow.

## R7 — Welcome link
- **Decision**: A signed JWT (`type: directory-welcome`) containing user id and an `iat`. It is verified against `user.jwtSecret` with a 7-day expiry. It is reusable and consumed at `GET /auth/directory.welcome`, which creates a session through the existing sign-in helper and redirects to `/home`. It is refused when the user is suspended, the email in the token differs from the account email, or `jwtSecret` was rotated (FR-022, FR-023). This works even when only SSO is allowed because it bypasses the sign-in method choice, as `getEmailSigninToken` already does.

## R6a — Provider quirks (FR-005)
- **Decision**: Normalize input before validating: coerce `"True"`/`"False"` strings to booleans, accept pathless PATCH operations with object values, treat the first email as primary when `type` or `primary` is absent, treat a PUT with `active:false` as suspension, and accept and discard `password` (never stored or logged).

## R8 — Filtering and listing
- **Decision**: Write a small hand-rolled parser that accepts only `eq` on `userName`, `externalId`, `emails.value`, `displayName` and `id`. Any other filter yields `invalidFilter` (HTTP 400). Pagination uses `startIndex` and `count` (max 100). The `attributes` and `excludedAttributes` parameters are honored.
- **Alternatives**: A general SCIM filter library. Rejected because it would accept filters the spec forbids and widen the attack surface.

## R9 — List cache
- **Decision**: Cache list responses in `Redis.ephemeralClient`. The key is `directory:{teamId}:{resource}:{hash(query)}` with a 10-minute TTL. Any directory write bumps a per-team, per-resource version counter that is part of the key, which invalidates lists (FR-040, SC-008). The team id is always taken from the token and never from the request.

## R10 — Rate limit
- **Decision**: Use `RateLimiter` with a custom limiter keyed by token id, 50 points per second. Over-limit requests receive HTTP 429 in the SCIM error format.

## R11 — Sync log
- **Decision**: A `scimLogger` middleware captures request and response, redacts `Authorization`, `Cookie` and `password` values (A6), and enqueues `DirectoryLogWriteTask` so the response is never delayed or failed by logging (FR-032, US6.5). `CleanupDirectoryLogTask` runs daily and deletes entries older than 30 days. The log can be searched by email or external id through a stored, indexed `searchText` column holding extracted emails and external ids, rather than a `LIKE` over the JSON body. Downloads stream JSON from the same presenter used by the screen.
- **Alternatives**: Full-text search over the body. Rejected as heavier and prone to matching redacted data.

## R12 — Cross-workspace behaviour (A3)
- **Decision**: On deactivate, reactivate or profile change, find other teams where Directory sync is on, an allowed domain is shared, and a user with the same email already has the same `externalId`. Apply the change only to those users. Id resolution for a foreign account id looks up that user's email and externalId and then maps to the connected workspace's account. It never returns foreign data, and returns 404 when no mapped account exists.

## R13 — Directory manager permission
- **Decision**: Store as `User.flags`-style boolean via a new `directoryManager` column on `users`, managed through `users.update` by admins only. A new policy ability `manageDirectorySync` is true for admins or flagged members, and the settings routes check it. The `Settings` area lists only the Directory sync page for such members. Revocation takes effect on the next request because the policy reads the database user.

## R14 — Email changes
- **Decision**: Reuse `DirectoryWelcomeEmail` with a heading prop for the "Your Outline sign-in email changed" variant. The existing `EmailUpdatedEmail` goes to the old address; the implementation will call the existing path only if the current product behavior does so for email changes, otherwise it sends nothing to the old address.

## R15 — Handover digest
- **Decision**: A daily `HandoverDigestTask` finds undelivered or open items younger than 14 days, groups them by team and sends `HandoverDigestEmail` to admins. `directorySync.reassignHandoverItem` moves the key or authorization to a new owner. Items are purged after 14 days.

## R16 — Eligibility
- **Decision**: `DirectoryConnection` creation checks a helper, `isDirectorySyncEligible(team)`. Self-hosted is allowed unless `DIRECTORY_SYNC_DISABLED=true`. Cloud requires the Business or Enterprise plan and a rollout flag. Plan data comes from the existing billing and plan source. If none exists in this repository, the helper reads a `DIRECTORY_SYNC_CLOUD_ENABLED` environment toggle until billing integration lands.

## R17 — Observability
- **Decision**: One structured `Logger.info("directory-sync", …)` line per request, plus metrics through the existing metrics helper: requests by status and provider, latency, cache hit rate and time to suspension.

## Provider presets
Provider choice (Okta, Entra ID, JumpCloud, OneLogin) only changes help text and the "Managed by" label (A2).
