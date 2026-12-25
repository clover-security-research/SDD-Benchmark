# Research: Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical question for the plan. Each entry gives the decision, the rationale, and the alternatives considered. Decisions were made without a human in the loop (see plan.md, "Decisions taken without review"); each one is open to revision.

## 1. Language, framework and test runner

- **Decision**: TypeScript (strict) in the Yarn 4 / Turbo monorepo. Web UI in `apps/web` (Next.js 16 App Router, `app/` routes with `modules/` views). API in `packages/trpc` (tRPC 11, `viewer` routers). Domain logic in `packages/features/assistant-access`. Tests with Vitest (`TZ=UTC yarn test`); E2E with Playwright only for the critical flows, and only when the `ready-for-e2e` label is applied.
- **Rationale**: This is the repository's existing stack (CLAUDE.md, `agents/rules/testing-timezone.md`, `architecture-vertical-slices.md`). The spec's features (inbox, settings, acting-as banner, avatar menu) map onto existing layers without new frameworks.
- **Alternatives considered**: A separate service or a new app (`apps/assistant`). Rejected: the spec says accounts, bookings and settings are shared with the existing app, and the spec forbids changes beyond the new screens.

## 2. Access-level enforcement model

- **Decision**: A single capability matrix in `packages/features/assistant-access/lib/accessLevels.ts`, mapping each level (`BOOKINGS` < `BOOKINGS_AVAILABILITY` < `FULL`) to a set of named capabilities (for example `booking.confirm`, `availability.edit`, `eventType.edit`, `calendars.selectConflictChecks`). Route and procedure checks call one function, `assertCapability(delegation, capability)`. The highest grantable level is capped by the instance setting (FR-013).
- **Rationale**: The levels are cumulative (FR-015, FR-016). One matrix keeps the rule in one place, and tests can assert the matrix directly (SC-003). It also keeps `if (level === ...)` checks out of services (`patterns-factory-pattern.md`).
- **Alternatives considered**: Per-page `if` checks. Rejected: they drift, and SC-003 needs every action covered.

## 3. How "acting as" is represented in a request

- **Decision**: An httpOnly, `SameSite=Lax` cookie `cal-acting-as` holds the principal's user id. It is never trusted on its own. On each request, the server looks up an active `AssistantDelegation` for `(principalId, session.user.id)`. If none exists, the cookie is ignored and cleared. The effective user for the request is the principal, and the real actor is kept in `ctx.actor` for attribution. Switching is a tRPC mutation (`assistant.actAs`) that sets or clears the cookie.
- **Rationale**: The repository already carries an impersonation identity in the NextAuth JWT (`impersonatedBy`, `packages/features/auth/lib/next-auth-options.ts`). Reusing the JWT would need a session re-issue on every switch and would not let revocation take effect immediately (FR-029). A per-request delegation check does: revocation is seen on the next request with no cache.
- **Alternatives considered**: (a) Writing `actingAsUserId` into the JWT. Rejected: the token is stale until refreshed, which breaks the immediate-revocation rule. (b) A client-sent header. Rejected: trivially spoofable unless backed by the same server check, so it adds nothing over the cookie.

## 4. Revocation latency

- **Decision**: No cache for delegation lookups in v1. The lookup is one indexed query on `(principalId, assistantId, status)`.
- **Rationale**: FR-029 and SC-003 require the next action to be refused. A cache would need cross-instance invalidation. The query cost is small next to the page render.
- **Alternatives considered**: A Redis cache with invalidation on revoke. Deferred until measured to be needed.

## 5. Join codes

- **Decision**: 6-digit numeric code generated with `crypto.randomInt(0, 1_000_000)`, zero-padded. Uniqueness among pending invitations is enforced by a partial unique index in a raw SQL migration (`WHERE status = 'PENDING'`), with a bounded retry on collision (5 attempts, then `ErrorWithCode`). A resend generates a new code and overwrites the old one, so the old code stops working (FR-008). The code is stored in plain text, because the principal must read it back in the UI for 14 days. The code is never logged (FR-054).
- **Rationale**: The principal needs to see the code (FR-005, FR-031). Hashing would prevent that. The secret is short-lived, and access is still gated by sign-in plus the attempt limit.
- **Alternatives considered**: Encrypting the code with `symmetricEncrypt`. Rejected: it cannot be used for the uniqueness index. Storing a hash and showing the code only once. Rejected: FR-031 requires showing pending codes later.

## 6. Join-attempt limiting

- **Decision**: Five consecutive failed join attempts per account lock code entry for 15 minutes (FR-007). The counter and lock live in Redis via the existing `packages/lib/rateLimit.ts` helper, keyed by user id. The message is generic (no existence leak). A successful join resets the counter.
- **Rationale**: The repo already has a rate-limit primitive used for auth flows (`packages/features/auth/lib/verifyCodeUnAuthenticated.ts`). Reusing it avoids a new table.
- **Alternatives considered**: A DB counter column on `User`. Rejected: it adds a schema change to a hot table for no gain.

## 7. Chat delivery targets and secret storage

- **Decision**: One `AssistantChatChannel` row per delegation (FR-039, one channel per delegation). The incoming-webhook URL is stored encrypted with `symmetricEncrypt` from `packages/lib/crypto.ts` (key `CALENDSO_ENCRYPTION_KEY`) and returned masked (scheme and host kept, path replaced by `••••`). The per-kind payload formatting lives in `packages/features/assistant-access/lib/chat/formatters/` (Slack-compatible blocks, Google Chat cards, Teams Adaptive Card, Mattermost/Rocket.Chat/Zulip text with attachments, generic JSON).
- **Rationale**: FR-040 requires encryption at rest and masking. The existing crypto helper already holds the key.
- **Alternatives considered**: Per-provider OAuth apps. Rejected: the spec uses incoming webhooks only, which avoids app registration.

## 8. Internal-address delivery vs the existing SSRF guard (conflict)

- **Decision**: Deviate from the existing guard only as far as FR-041 requires, and only on self-hosted instances. When `IS_SELF_HOSTED` is true, private, loopback and link-local hosts are allowed for chat delivery. The cloud-metadata hosts (`169.254.169.254`, `metadata.google.internal` and the others in `ssrfProtection.ts`) are blocked on every deployment. On SaaS (`IS_SELF_HOSTED` false), the existing guard applies unchanged, and an internal chat host is refused with a clear message. Redirects are followed (FR-042), but each hop is re-validated with the same rules. The response body returned to the assistant (FR-043) is truncated to 1 KB and returned only to the assistant who configured the channel.
- **Rationale**: FR-041 cannot be met on SaaS without weakening the guard for every webhook. Self-hosters are the audience that needs internal chat servers. FR-043 returns response bodies, which is an SSRF read primitive, so truncation and the self-hosted gate limit it.
- **Alternatives considered**: (a) Allow internal hosts everywhere. Rejected: it removes SSRF protection for SaaS. (b) Refuse internal hosts everywhere. Rejected: it violates FR-041 and blocks the self-hosted beta customers.
- **Flagged for human review**: This is the largest security decision in the plan. See plan.md.

## 9. Accept / Decline links in chat

- **Decision**: Each link is a signed, stateless token: HMAC-SHA256 over `bookingUid|action|delegationId|expiresAt`, keyed from `CALENDSO_ENCRYPTION_KEY` with a domain-separated label. The link opens `/assistant/action/[token]`. The GET renders a page with a single button, which POSTs to confirm or decline. The action runs only if the booking is still `PENDING` and its start time has not passed (FR-047). It then goes through the existing confirm or decline handler with attribution.
- **Rationale**: GET requests that change state are unsafe. Chat link-unfurlers and email scanners would auto-accept bookings. The two-step page keeps the action behind a POST.
- **Alternatives considered**: A one-step GET. Rejected for the unfurler risk above. Slack or Teams interactive callbacks. Rejected: they need a registered app, not an incoming webhook.
- **Deviation**: Spec US4 says "one-click". Accept now takes two clicks (the link, then the button) to stay safe against link previews. Flagged for review.

## 10. Notification delivery and retries

- **Decision**: Use the existing Tasker pattern (`packages/features/tasker`, Trigger.dev or in-process per `ENABLE_ASYNC_TASKER`). Add `packages/features/assistant-access/lib/tasker/` with `AssistantChatTasker` (async, `.trigger()`) and `AssistantChatSyncTasker` (inline fallback). The chat delivery task retries with `maxAttempts: 3`, `factor: 2`, `minTimeoutInMs: 60000`, `maxTimeoutInMs: 300000`, which gives about 10 minutes in total (FR-048). Each attempt has a 10-second timeout. Each delivery records status, HTTP status and latency. It never throws into the booking flow (FR-048).
- **Rationale**: The retry config matches the repo's documented `trigger/config.ts` example. Failures stay outside the booking transaction.
- **Alternatives considered**: Delivering inline inside the booking handler. Rejected: a slow chat server would delay bookings.

## 11. Daily digest scheduling

- **Decision**: A scheduled task runs hourly (`schedules.task` with cron `0 * * * *`, UTC). For each active delegation with digest on, it computes the local hour in the assistant's time zone. It sends only at 07:00 local and only once per local calendar day (tracked by `digestLastSentOn`, a date). It sends nothing on quiet days (FR-049).
- **Rationale**: Cron is UTC-only, and assistants can be in any zone. An hourly tick with a local-hour check is the simplest correct approach.
- **Alternatives considered**: One cron per time zone. Rejected: it does not scale with the number of zones and adds configuration.

## 12. Attribution in booking history and attendee emails

- **Decision**: Reuse the booking audit system (`packages/features/booking-audit`). The assistant is recorded as the `AuditActor` (type `USER`). The `BookingAudit.data` JSON records `onBehalfOfUserId` and `assistantDelegationId`. The history view shows "by [assistant] (assistant)" (FR-053). Attendee confirmation emails gain a line "Confirmed by {assistant} on behalf of {principal}" (US3 scenario 5). The principal's "Assistant activity" view (FR-052) queries `BookingAudit` filtered by the assistant actor ids of that principal's delegations, for 90 days.
- **Rationale**: The audit model is already immutable and actor-based. Adding fields in `data` avoids a schema change.
- **Alternatives considered**: A separate activity table. Rejected: it duplicates `BookingAudit`.

## 13. Feature flag and rollout

- **Decision**: Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts`. Seed a `Feature` row disabled by default, with a migration named `seed_assistant_access_feature` (per `data-prisma-feature-flags.md`). Every entry point checks the flag. When it is off, existing delegations are kept but suspended (FR-055).
- **Rationale**: This is the repo's standard flag mechanism, and the spec requires off-by-default.
- **Alternatives considered**: An environment variable. Rejected: the spec wants the instance admin to toggle it at runtime.

## 14. Instance settings (max level, max assistants per principal)

- **Decision**: A singleton row `AssistantAccessSettings` (id `1`) holding `maxAssistantsPerPrincipal` (default 10) and `maxGrantableLevel` (default `FULL`). Editable from the admin area (`apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/`, a new `assistant-access` page). Defaults are used if the row is missing.
- **Rationale**: FR-056 asks for admin control, and that is not satisfied by env vars alone. A singleton row avoids a new config system.
- **Alternatives considered**: Env vars. Rejected for the reason above.

## 15. Calendar privacy (FR-035, SC-007)

- **Decision**: Every assistant-reachable calendar view goes through the existing busy-times service (`packages/features/busyTimes`), which returns only `{start, end}` for connected calendars. A contract test seeds a titled external event and asserts that no assistant-facing procedure returns its title, attendees, location or description, at all three levels.
- **Rationale**: The spec notes that the availability privacy rule already exists but must be verified on every reachable page before beta (spec Assumptions). A test is the only way to check that across pages.
- **Alternatives considered**: A manual audit only. Rejected: it does not give SC-007 its measurable proof.

## 16. Performance targets

- **Decision**: Inbox first page (up to 50 rows across 14 principals) p95 ≤ 800 ms server time. Delegation check adds ≤ 1 indexed query per acting-as request. Digest run handles 10,000 delegations in one scheduled run by batching by assistant (no O(n²) joins, `performance-avoid-quadratic.md`).
- **Rationale**: Matches the spec's scale (14 principals per assistant; 10 assistants per principal by default) with headroom.
- **Alternatives considered**: None needed; these are targets to measure during implementation.

## Resolved clarifications

All `NEEDS CLARIFICATION` items in the Technical Context are resolved by the decisions above. The constitution file is still the unfilled template (no ratified principles), so the gates in plan.md use the repository's CLAUDE.md and `agents/rules/` instead.
