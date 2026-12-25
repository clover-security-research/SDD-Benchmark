# Research: Assistant Access

All Technical Context unknowns are resolved below. Every decision was taken without a human available to answer, so rationale and alternatives are recorded.

## Findings about the existing codebase

- **Impersonation is not implemented in this fork.** `session.user.impersonatedBy` exists in `packages/types/next-auth.d.ts`, `getServerSession.ts` (lines ~127-145) and the booking-audit viewer, but there is no impersonation credentials provider (only `id: "credentials"` in `next-auth-options.ts`). Acting-as must be built; the types and the audit display are reusable.
- **tRPC auth** goes through `isAuthed` in `packages/trpc/server/middlewares/sessionMiddleware.ts`, which calls `getUserSession(ctx)` from `packages/features/auth/lib/userFromSessionUtils.ts`. Every `authedProcedure` (and the admin/pbac variants) passes through it, which makes it a single choke point.
- **`getServerSession` has an in-memory `CACHE` keyed by the JWT.** Acting-as state must not be placed in that cache.
- **Booking audit** (`packages/features/booking-audit`) already has `AuditActor` (USER/ATTENDEE/GUEST/SYSTEM/APP), `BookingAudit.context` JSON with `impersonatedBy` (user uuid), and `BookingAuditViewerService.enrichImpersonator`. It is a good base for FR-039/040/041.
- **One-click confirmation** is `apps/web/app/api/link/route.ts`: an encrypted token `{bookingUid, userId}` decrypted with `CALENDSO_ENCRYPTION_KEY`, then `confirmHandler` with the *principal* as ctx user. It cannot be reused as is, because it is neither delegation-bound nor attributable (FR-031).
- **SSRF helper** `packages/lib/ssrfProtection.ts` (`isPrivateIP`, `isBlockedHostname`, `validateUrlForSSRF`) blocks private ranges, but it only validates the DNS result up front, and on self-hosted it is permissive. Chat delivery needs allow-list semantics, always-blocked ranges and a check on the connected address (FR-035).
- **Rate limiting** is `checkRateLimitAndThrowError` / `rateLimiter()` (Unkey). It is a no-op without `UNKEY_ROOT_KEY` (typical of self-hosted), so the join-code throttle cannot depend on it alone.
- **Feature flags**: `packages/features/flags/config.ts` (`AppFlags`) and the `Feature` table, toggled through `viewer/admin/toggleFeatureFlag`. Seeding follows `agents/rules/data-prisma-feature-flags.md`.
- **Crons** are `apps/web/app/api/cron/*/route.ts` guarded by `CRON_API_KEY`, scheduled by `.github/workflows/cron-*.yml`.
- **Instance settings** have no general key-value store (`Deployment` is a single row for logo/theme/license).
- **Emails** are class-based templates in `packages/emails/templates` plus `email-manager.ts`.
- **Locked users**: `User.locked` exists. **User deletion** cascades relations.

## Decisions

### D1. Persistence: one `AssistantDelegation` row per invitation/delegation
- **Decision**: a single table holding both the pending invitation and the resulting delegation, with a `status` enum (`PENDING | ACTIVE | REVOKED | LEFT | EXPIRED | CANCELLED`). Partial unique index: one `ACTIVE` row per `(principalId, assistantId)`. Re-granting creates a **new row** (FR-027).
- **Rationale**: the spec's key entity is exactly this, and a single row makes "atomic accept" a single conditional `UPDATE`.
- **Alternatives**: separate Invitation and Delegation tables (more joins, two state machines to keep consistent); reuse `Membership` (couples to teams, which FR-047 forbids).
- **Added by clarification**: `CANCELLED` is added to the spec's status list so a cancelled invite is distinguishable from an expired one. It maps to "invalid" for users.

### D2. Secrets at rest
- **Invite link token**: 32 random bytes (base64url). Only `sha256(token)` is stored (`tokenHash`, unique). The raw token exists only in the email.
- **Join code**: the principal must be able to *see* it, so it is stored encrypted (`symmetricEncrypt`, `CALENDSO_ENCRYPTION_KEY`), with a lookup column `joinCodeHash = HMAC-SHA256(code, key)` and a partial unique index over `PENDING` rows. Code generation retries on collision. Codes are drawn with `crypto.randomInt(0, 1_000_000)`, zero padded.
- **Webhook URL**: `symmetricEncrypt` in `chatWebhookUrlEncrypted`. Only `chatKind` and a masked display (`https://host/…`) leave the server (FR-036). The masked form is computed at save time and stored as `chatWebhookHostMasked`, so the URL does not have to be decrypted just for display.
- **Alternatives**: store codes hashed only (principal could not see them, so FR-002 fails); store codes in plaintext (database leak equals account takeover of pending invites).

### D3. Level enforcement on every operation (the open planning decision in the spec)
- **Decision**: acting-as resolves to a session whose `user` is the principal, so existing handlers behave as for the principal (FR-021). The `isAuthed` middleware then applies **`assertAssistantPolicy(path, actingAs)`** whenever `ctx.session.user.actingAs` is set:
  - `accessPolicy.ts` holds `TRPC_POLICY: Record<string, Level | "never">` keyed by procedure path or path prefix. The longest prefix wins and an unlisted path is denied.
  - `"never"` covers FR-023: `viewer.auth.*` password/2FA, `viewer.apiKeys.*`, `viewer.me.delete/lock`, `viewer.assistant.*` management (never for acting-as), `viewer.admin.*`, sessions and credentials.
  - `BOOKINGS` covers `viewer.bookings.*`, the read endpoints the bookings page needs, and `viewer.me.get` and the other shell read endpoints.
  - `AVAILABILITY` covers `viewer.availability.*`, `viewer.holidays.*`, `viewer.travelSchedules.*`, `viewer.ooo.*`.
  - `FULL` covers `viewer.eventTypes.*` and calendar selection (`viewer.calendars.setDestination/…` conflict-check selection only).
- **Coverage guard**: `policyCoverage.test.ts` walks `appRouter._def.procedures` and fails if any procedure path matches no policy entry. New procedures therefore force an explicit decision. A second test asserts `viewer.admin.*` and credential-bearing paths are `"never"`.
- **Pages**: `PAGE_POLICY` (path prefix → level) is applied in each affected `page.tsx` through `checkActingAsPagePolicy()`, which redirects to `/bookings/upcoming` (FR-022). Permission checks go in `page.tsx`, per CLAUDE.md.
- **Non-tRPC routes** (`/api/*`, server actions, API v2): `resolveEffectiveSession()` is *not* called there, so the acting-as cookie has no effect and the assistant is treated as themselves. This is fail-closed. It also means acting-as is a web-app-only concept (the spec's v1 scope).
- **Instance-admin principal** (edge case): the effective session's `role` is forced to `USER` while acting-as, and `viewer.admin.*` is `"never"`. Both apply, for defence in depth.
- **Alternatives**: (a) resolve in the session only, with menu hiding (the PRD design, rejected by the spec: it grants the principal's full power at every level); (b) annotate each procedure with a `withAssistantLevel()` helper (touches hundreds of files and is easy to forget, and the registry plus coverage test gives the same guarantee centrally); (c) a Next.js proxy path allow-list only (does not see tRPC batch payload procedure names reliably).
- **Batch calls**: tRPC batches resolve per-procedure through the middleware, so each procedure is checked individually.

### D4. Acting-as state and per-request re-validation (FR-024)
- **Decision**: cookie `cal-acting-as`, httpOnly, `SameSite=Lax`, `Secure` in production, value `v1.<delegationId>.<principalId>.<assistantId>.<issuedAt>.<hmac>`, signed with `NEXTAUTH_SECRET`. It is set and cleared by `assistant.actingAs.start/stop`. `resolveEffectiveSession({ session, cookies })` does the following on every call:
  1. Verifies the HMAC and that `assistantId == session.user.id`.
  2. Loads the delegation by id (`status = ACTIVE`, same principal and assistant).
  3. Checks the feature flag is enabled, the principal and assistant are not `locked`, and neither is deleted.
  4. Computes `effectiveLevel = min(delegation.level, settings.maxLevel)`.
  5. On any failure, it clears the cookie and returns the assistant's own session. The next request is therefore refused or reverted (US5 scenario 1).
- A level change takes effect on the next request (US5 scenario 2), because the level is read from the DB on each call.
- **No chaining** (edge case): a session already acting-as cannot start another act-as (`actingAs.start` is `"never"` while acting; the assistant must stop first).
- **Switching** principals sets the cookie and the client invalidates all React Query caches and navigates with a full reload (US4 scenario 7, no stale data).
- **Alternatives**: put it in the NextAuth JWT (needs a `session.update()` round trip and stays valid after revocation unless re-checked anyway); URL-scoped (leaks the principal into links and is easy to drop).

### D5. Attribution (FR-039/040/041)
- **Acting-as mode**: actor = principal (the session user), `context.impersonatedBy = assistant.uuid` (existing field), plus a new optional `context.viaAssistant: true` so the viewer renders "by Maria Costa (assistant)". No schema migration is needed because `BookingAudit.context` is JSON, and the Zod `contextSchema` in `dto/types.ts` gains optional fields.
- **Inbox mode**: actor = assistant (`makeUserActor(assistant.uuid)`), `context.onBehalfOf = principal.uuid`, `viaAssistant: true`.
- **Chat link**: actor = the assistant who configured the channel, `source` marks the chat channel (`context.channel = "assistant_chat"`), per FR-031.
- **Assistant activity** (FR-041): query `BookingAudit` where `bookingUid IN (principal's bookings)` and `createdAt >= now-90d` and (`context.viaAssistant = true`), using the principal's own booking uids only. This is paged and limited to the principal's own bookings.
- **Attendee emails**: add an optional `actedOnBehalf?: { assistantName; principalName }` to the booking-confirmed, declined, cancelled and rescheduled email data. When it is present, the template adds the "Confirmed by {{assistant}} on behalf of {{principal}}" line. When it is absent, the output is unchanged (non-breaking).
- **Open item for tasks**: confirm during implementation exactly where the audit producers populate `context.impersonatedBy` today. Only the viewer reference was found in the research pass, so the producer side must be wired from `ctx.session.user.impersonatedBy`.

### D6. Inbox actions in the assistant's identity (FR-017/018)
- **Decision**: `assistant.inbox.*` procedures use `authedProcedure`. They are called by the assistant in their own session (not acting-as). Each one calls `AssistantAccessResolver.requireDelegationForBooking(assistantId, bookingUid, requiredCapability)`:
  1. Loads the booking owner (`Booking.userId`) with a `select`.
  2. Finds an `ACTIVE` delegation from that owner to the assistant (the flag and `maxLevel` also checked).
  3. Checks the capability against the effective level. All inbox actions are Bookings-level.
  4. Builds the handler `ctx.user` for the **principal** (the existing booking handlers need the organizer's user data) but passes an `actor` override of `makeUserActor(assistant)` and the on-behalf context to the audit producer.
- **Why not call handlers with the assistant as ctx.user**: the booking confirm/decline/cancel handlers authorize against the organizer, so they would refuse the assistant. Delegating at the service boundary keeps handlers unchanged.
- **Cross-principal queries** (list) take `principalIds ∩ activePrincipalIds(assistant)` server-side. The client-supplied filter can never widen the set (FR-014).

### D7. Free/busy calendar tab (FR-019, FR-042)
- **Decision**: reuse the busy-time computation that powers `packages/features/troubleshooter` and return only `{start, end, source: "busy"}` intervals. The DTO has no title, attendees, location or description fields, so details cannot leak by accident. The Zod response schema uses `.strict()`.
- **Alternatives**: return full busy events and strip client-side (leaks over the wire).

### D8. Join throttling and code guessing (FR-007/008)
- **Decision**: a DB-backed attempt counter, because the Unkey limiter no-ops on self-hosted and an in-memory counter is not shared across serverless instances. A small `AssistantJoinThrottle` table holds rows `(scope, key, windowStart, failures, lockedUntil)`.
  - Per user: 5 failures per 15 min, then a 15 min lock (a correct code from a locked user is refused, FR-007).
  - Instance-wide: 100 failures per hour, then lock code entry for 15 min (link joins are unaffected, because tokens have 256 bits).
  - Each throttled attempt logs a `warn` (user id and counts only, never the code).
  - Failure messages are uniform ("This invitation link or code is not valid or has expired"), except expired and already-used, which the spec requires to be clear (these are only distinguishable by the holder of a valid credential, so they reveal nothing about other principals).
- **Invitations per principal**: max 20 invites per rolling 24 h (a constant in `constants.ts`, checked with a count query on `createdAt`, FR-008). The cap is separate from the "max assistants" limit (active plus pending).
- **Accepted risk**: the instance-wide lock can be triggered deliberately to block code joins (a DoS on the code path only). It is bounded to 15 min and logged, and link joins keep working.
- **Alternatives**: rely on the Unkey limiter only (not enforced when `UNKEY_ROOT_KEY` is unset); an in-memory counter (not shared across serverless instances).
- **Added table**: `AssistantJoinThrottle` (see data-model).

### D9. Atomic, single-use accept (FR-004, edge cases)
- `UPDATE "AssistantDelegation" SET status='ACTIVE', assistantId=?, acceptedAt=now(), tokenHash=NULL, joinCodeHash=NULL, joinCodeEncrypted=NULL WHERE id=? AND status='PENDING' AND expiresAt > now()`. A row count of 0 means a concurrent winner, expiry or cancellation, and the service re-reads to choose the message. The `ACTIVE` partial unique index turns a duplicate pair into a constraint violation mapped to "already your assistant". Self-accept is rejected before the update.

### D10. Instance settings storage
- **Decision**: a single-row `AssistantAccessSettings` (`id = 1`, same pattern as `Deployment`): `maxLevel`, `maxAssistantsPerPrincipal`, `allowedChatDestinations String[]`. The default row is seeded in the migration.
- **Alternatives**: columns on `Deployment` (a different concern, and licence data lives there); env vars (not editable by the admin UI, contradicts FR-046).
- The enabled/disabled switch stays in `Feature` (`assistant-access`, `OPERATIONAL`, `enabled=false`), added to `AppFlags` so Settings → Admin → Features lists it for free (FR-045).

### D11. Outbound chat delivery and SSRF (FR-032/034/035)
- **Decision**: `safeChatFetch()` in `packages/features/assistant-access/lib/chat/`:
  1. Parse the URL (http/https only, no credentials).
  2. Resolve DNS itself (`dns.lookup` with `all: true`) and decide on **every resolved address**: always refuse loopback, link-local (including 169.254.169.254), unspecified, multicast, cloud-metadata hostnames and IPv4-mapped IPv6 forms of those. Private/internal ranges (RFC1918, ULA, CGNAT) and internal hostnames are allowed only if they match the admin `allowedChatDestinations` (exact host, `*.suffix`, or CIDR).
  3. Connect to the **validated IP** (custom `lookup` in an `undici` Agent / `https.request`, with the original host in `Host`/SNI) so DNS rebinding cannot swap the address between check and connect.
  4. Disable automatic redirects, follow up to 3 manually, and re-run steps 1-3 on each `Location`.
  5. Timeout 5 s, response body capped at 4 KB (also used by the sample dialog, FR-033).
- The same validation runs at **save time** for early feedback (`ErrorWithCode.Factory.BadRequest` with an explanation), but delivery always re-validates.
- The existing `ssrfProtection.ts` helpers (`isPrivateIP`, `isBlockedHostname`) are reused for the range checks, and a new `destinationRules.ts` adds the allow-list matching. The existing file is not modified, because its semantics are used by other features.
- **Alternatives**: only call `validateUrlForSSRF` and then `fetch` (vulnerable to rebinding, and follows redirects unchecked); allow all internal destinations (lets any assistant probe the internal network through the sample dialog, as the spec notes).

### D12. Reliable delivery: DB outbox plus cron (FR-032)
- **Decision**: `AssistantNotificationOutbox` rows (`delegationId`, `event`, `payload`, `attempts`, `nextAttemptAt`, `status`). The booking event handler enqueues rows and makes one best-effort immediate attempt after the response (`waitUntil`/fire-and-forget; errors never propagate to the booking, FR-032). The cron route `api/cron/assistant/outbox` (every minute) delivers due rows. Attempt schedule: now, +2 min, +10 min after the first failure, so 3 attempts over about 10 minutes with growing waits, then `FAILED` plus an error log.
- **Rationale**: it works with the async tasker both on and off, survives restarts, and the retry state is observable.
- **Alternatives**: Trigger.dev task with `retry` (no retry when `ENABLE_ASYNC_TASKER=false`); in-process `setTimeout` (lost on serverless freeze).
- Cleanup: delivered or failed rows older than 7 days are pruned by the same cron.

### D13. Chat Accept/Decline (FR-030/031)
- **Token**: `symmetricEncrypt(JSON {v:1, bookingUid, delegationId, action: "accept"|"decline", exp})` with `CALENDSO_ENCRYPTION_KEY`. The token is bound to one booking and one delegation. On use, the server re-checks: delegation `ACTIVE` (and the flag and `maxLevel` permit Bookings), the booking is still `PENDING` and owned by the delegation's principal, and the token has not expired (the booking's end time, or 14 days, whichever is first). Unknown or ended state returns a neutral "no longer available" page.
- **Unfurl safety**: `GET /assistant/chat-action?token=…` renders a page with a single confirm button; only the `POST` performs the change. Chat clients that pre-fetch links therefore cannot confirm. This is still "one click" for the person. Decline from chat has no reason field (an optional one is allowed on the page).
- **First wins**: the confirm is conditional on `status = PENDING`; later clicks see "already handled".
- **Attribution**: runs the booking confirm/decline service with the assistant's identity and `channel = assistant_chat`.
- **Alternatives**: GET-triggered (as `/api/link` does, with the unfurl and CSRF risks); a per-token DB row (more state, though revocation is already guaranteed by the delegation check).

### D14. Provider formatting (FR-028/029)
- One pure formatter per product producing the JSON body: Slack (Block Kit with action `url` buttons), Google Chat (cardsV2), Teams (MessageCard/Adaptive Card via webhook), Mattermost and Rocket.Chat (Slack-compatible attachments), Zulip (incoming webhook `content` Markdown; Zulip's generic webhook takes `topic` and `content`), generic JSON (a documented schema). `escape.ts` truncates fields (title 150, answers 300 chars, 10 answers max) and escapes per product: Slack `& < >`, Markdown control characters for Mattermost, Rocket.Chat and Zulip, and plain text for Google Chat and Teams. Formatters are pure, so unit-testable against fixtures.
- "show in notifications" answers: booking-question fields get a per-field visibility flag. If one is not already present, the booking field config (JSON) gains an optional `showInNotifications` boolean, which defaults to false. The UI toggle goes in the existing booking question editor (a small change, listed as a task).

### D15. Daily digest (FR-037)
- **Decision**: hourly cron (`api/cron/assistant/digest`). For each assistant with at least one `ACTIVE` delegation and `digestEnabled`, compute `localNow` in the assistant's `timeZone`. If the local hour is 7 and `lastDigestLocalDate != today`, build the digest. If it is non-empty, send one email, and in all cases stamp `lastDigestLocalDate` (stored on the delegation row as `digestLastSentOn`, using the per-assistant maximum, so that a changed time zone follows the new zone from the next day). Content: per principal, pending requests plus that day's bookings in the principal's time zone. A digest with no content is not sent (and no email is created).
- **Time-zone drift**: an hourly schedule finds 07:00 for zones with whole-hour offsets. For 30/45-minute offsets (India, Nepal), the cron runs at `:00` and treats `local hour == 7` as the send window, so those users get it at 07:30 or 07:45 local. This is an accepted deviation, documented in the quickstart.
- **Accept/Decline in the digest**: digest entries carry the same booking- and delegation-bound tokens as chat messages (D13).
- **Alternatives**: per-assistant scheduled jobs (more moving parts); a 15-minute cron (exact for :30 and :45 zones but 4× the invocations, which can be an upgrade later).

### D16. Lifecycle and revocation (FR-024/025/026/027)
- Removal and leaving: `status = REVOKED | LEFT`, `revokedAt`, and the secrets and chat URL are nulled in the same statement (FR-027). Emails go to the other party. Outbox rows for the delegation are cancelled. Chat tokens fail because the delegation check fails (FR-026).
- **Account deletion** cascades, so the FK is `onDelete: Cascade` for both users. A locked account is handled by the per-request resolver check, and a periodic cleanup is unnecessary because delegation access is always re-derived. When a user is locked, an `ACTIVE` row stays but grants nothing, and the next sweep of the outbox cron marks delegations whose principal or assistant is locked as `REVOKED` (idempotent housekeeping).
- **Flag off**: every resolver and middleware path returns "no access", and data is kept (spec assumption).
- **Admin lowers `maxLevel`**: no data change, because the effective level is a `min()` at read time (US6 scenario 3). Raising it later cannot exceed the granted level.

### D17. Telemetry (FR-043/044)
- Structured logs through `logger.getSubLogger({ prefix: ["assistant-access"] })` with events `invite_created`, `join_accepted` (`via: "link" | "code"`), `join_throttled`, `act_as_started`, `delegation_revoked`, `delegation_left`, `notification_delivered` (status, latency). Secrets are never passed to the logger. FR-044 measures are derivable from the delegation timestamps (`createdAt`, `acceptedAt`, `acceptedVia`), `inbox_action` and `chat_confirm` log events, and `Booking.createdAt → BookingAudit(accepted).timestamp` for time-to-confirm. `acceptedVia` is a stored enum column.

### D18. Admin settings UI
- The Settings → Admin sidebar (`(admin-layout)`) gets an `assistant-access` page, an admin-only tRPC router `viewer.admin.assistantAccessSettings.{get,update}` (it uses `authedAdminProcedure`). The allow-list entries are validated (hostname pattern or CIDR) and the maximum must be one of the three levels.

## Resolved clarifications (no `NEEDS CLARIFICATION` remains)

| Question | Resolution |
|---|---|
| Where is the instance-admin config stored? | D10: `AssistantAccessSettings` single-row table plus the `Feature` row. |
| How are levels enforced everywhere? | D3: default-deny registry plus coverage test. |
| Throttling when the rate limiter is disabled? | D8: a DB-backed throttle. |
| Retry mechanism with and without Trigger.dev? | D12: DB outbox and cron. |
| Digest at 07:00 local? | D15: an hourly cron with per-day dedupe. |
| Unfurl-safe one-click? | D13: GET shows a confirm page, POST acts. |
| Is `Cancelled` a status? | D1: added `CANCELLED`. |
