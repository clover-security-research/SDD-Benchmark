# Research: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Every open point is decided below and the reasons are recorded. File references are repository-relative and were checked against the current checkout (base commit `ae027bb70e`).

## Codebase facts that shape the design

These are findings from the existing code, not decisions. Several of them change what would otherwise be the obvious design.

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | Admin impersonation has been removed from this fork. Only the `impersonatedBy` session/JWT field and dead UI references remain (`useBanners.ts` builds an impersonation banner that `LayoutBanner.tsx` never renders). | `packages/features/auth/lib/next-auth-options.ts`, `packages/features/auth/lib/getServerSession.ts:127-145`, `apps/web/modules/shell/banners/*` | Nothing can be reused for acting-as. It is built from scratch. The "acting-as + impersonation cannot combine" rule (FR-026) is still enforced through `session.user.impersonatedBy`. |
| F2 | `getServerSession` caches the built session in an LRU keyed by the JWT. | `packages/features/auth/lib/getServerSession.ts:26,55,148` | The per-request acting-as check (FR-017) must **not** live inside `getServerSession`, or a cached result would outlive a revocation. |
| F3 | All authed tRPC procedures (authed, admin, org-admin, PBAC) go through `isAuthed`, which calls `getUserSession` → `getUserFromSession` → `UserRepository.findUnlockedUserForSession` (`locked: false`). `isAuthed` has access to the procedure `path`. | `packages/trpc/server/middlewares/sessionMiddleware.ts:7-25`, `packages/features/auth/lib/userFromSessionUtils.ts` | `isAuthed` is the single choke point for server-side level enforcement on actions (FR-024). |
| F4 | Server pages read `session.user.id` directly from `getServerSession`. Settings pages have no permission layer beyond "signed in". `getServerSession` does not filter locked users. | e.g. `settings/(settings-layout)/developer/api-keys/page.tsx:33-40` | If the identity swap were global, every page would silently start serving the principal's data. The swap is therefore **opt-in per page** (deny by default). |
| F5 | `apps/web/proxy.ts` (Next 16 proxy, Node runtime) exists, with a narrow matcher and no auth logic. | `apps/web/proxy.ts:166` | Usable as a cheap, cookie-only first line for FR-025 redirects. It is not a security boundary. |
| F6 | No webapp booking action writes booking-audit entries. The producer (`queue*Audit`), the consumer, the viewer and the history UI exist, but nothing calls the producer. The consumer also skips every non-organization booking (`shouldProcessAudit` returns `false` when `organizationId === null`), which covers all Cal.diy bookings. | `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts:274-301`, `packages/platform/libraries/bookings.ts:26` | FR-027/FR-041 need audit writes to be wired into the delegated action paths, and the consumer gate must also accept assistant-attributed entries. |
| F7 | `BookingAuditContextSchema` exists for cross-action context ("impersonation, ip, userAgent"), and the viewer already renders `impersonatedBy`. | `packages/features/booking-audit/lib/dto/types.ts:65`, `BookingAuditViewerService.ts:190,322` | Attribution extends this schema with an `assistant` object. No new audit table is needed. |
| F8 | Each organizer action authorizes differently: confirm/no-show use `BookingAccessService`; request-reschedule and add-guests compare `booking.userId === ctx.user.id`; `editLocation` uses `bookingsProcedure` but builds `EventManager` with `ctx.user`'s credentials; cancel has no owner check. `BookingAccessService` has a stubbed `PermissionCheckService` that always returns `true` (pre-existing issue, any team booking is accessible). | `packages/trpc/server/routers/viewer/bookings/*.handler.ts`, `packages/features/bookings/services/BookingAccessService.ts:6-11,83-93` | Delegated actions run the existing handler **as the principal**, so owner checks, credentials and translations stay correct. The assistant is carried separately for attribution. The new FR-020 check is done before the handler and does not rely on `BookingAccessService`. |
| F9 | `viewer.availability.user` returns event titles ("overlay" mode) whenever `user.id === ctx.user.id`. | `packages/trpc/server/routers/viewer/availability/user.handler.ts` | Once `ctx.user` becomes the principal in acting-as mode, the troubleshooter would leak titles (G4). The handler must also check that no acting-as context is present. |
| F10 | Organizer email accept/decline links (`/api/verify-booking-token`) act as the `userId` query parameter, using `Booking.oneTimePassword` as a bearer token. | `apps/web/app/api/verify-booking-token/route.ts:75-98` | Chat and digest must not reuse these links (spec clarification, FR-038). |
| F11 | `ssrfProtection.ts` has `isPrivateIP`, metadata-host blocking and an async DNS check, but it lets DNS failures through, has no allowlist, and checks before connecting, so DNS rebinding is possible. Webhook `_sendPayload` has no timeout and no send-time check. | `packages/lib/ssrfProtection.ts`, `packages/features/webhooks/lib/sendPayload.ts:301` | A new pinned-connection HTTP client is needed for chat delivery (FR-033). `_sendPayload` is not copied. |
| F12 | Unkey rate limiting is a no-op when `UNKEY_ROOT_KEY` is unset, which is the norm for self-hosted Cal.diy. | `packages/lib/rateLimit.ts` | Join-code limits (FR-010) need a database-backed counter. Unkey is used only as an extra layer. |
| F13 | The legacy DB tasker (`Task` table, `/api/tasks/cron` every minute) runs on every deployment, has `referenceUid` + `@@unique([referenceUid, type])` for de-duplication, and is already used for `bookingAudit` and `webhookDelivery`. Trigger.dev falls back to synchronous execution, without retries, unless it is configured. | `packages/features/tasker/*`, `packages/lib/tasker/Tasker.ts` | Chat delivery and digests use the legacy DB tasker. |
| F14 | No instance-level key/value settings table exists. `Deployment` is a single-row, license-oriented table. | `packages/prisma/schema.prisma:1295` | A new single-row `AssistantAccessSettings` table is added. |
| F15 | The `Booking` table already has `@@index([userId, status, startTime])` and `@@index([userId, endTime])`. | `schema.prisma` (Booking) | The inbox query (`userId IN (...)`) is index-backed with no new Booking index. |
| F16 | The constitution file `.specify/memory/constitution.md` is the unfilled template. | — | The Constitution Check uses `CLAUDE.md` and `agents/rules/*` as the project's binding engineering rules (see plan.md). |
| F17 | `undici` is not a direct dependency. Node 22 is the runtime. | `package.json` files | The pinned HTTP client uses `node:http`/`node:https` with a custom `lookup`. No new dependency is added. |

## Decisions

### D1. Where acting-as state lives

- **Decision**: An httpOnly, `Secure`, `SameSite=Lax`, path `/` cookie `cal.acting-as`, with value `v1.<delegationId>.<assistantUserId>.<issuedAt>.<hmac>`. The HMAC is HMAC-SHA256 with a key derived from `NEXTAUTH_SECRET`, using the label `assistant-acting-as`. The cookie is only a *pointer*. On every request, `ActingAsResolver` checks:
  - the signature;
  - that `assistantUserId === session.user.id`;
  - that the delegation is `ACTIVE`;
  - that neither account is locked or deleted;
  - that the `assistant-access` flag is on;
  - that the session is not impersonated;
  - the effective level, `min(delegation.level, settings.maxLevel)`.
  The cookie never carries authority on its own.
- **Rationale**: FR-017 (no grace period) rules out the JWT, because of NextAuth update round-trips and the `getServerSession` LRU (F2). A cookie is per-browser, survives page reloads, needs no NextAuth changes, and is resolved from the assistant's own identity. That makes chaining structurally impossible (FR-026).
- **Alternatives considered**: (a) A JWT claim through `session.update()`: stale until the token refreshes, cached by the LRU, and it widens the `jwt` callback's `trigger === "update"` merge surface. Rejected. (b) A server-side session table: more machinery for no extra guarantee, since validation is per request anyway. Rejected. (c) A URL prefix (`/as/:principal/...`): requires duplicating routes. Rejected.

### D2. How the identity swap and level enforcement are applied (deny by default)

- **Decision**: Three layers, all driven by one policy module, `packages/features/assistant-access/lib/actingAsPolicy.ts`.
  1. **tRPC (authoritative for actions).** `isAuthed` calls `resolveActingAs`. If the cookie is present and valid, it looks up the procedure `path` in the policy:
     - `principal:<area>`: run with `ctx.user` = principal (loaded through the same `getUserFromSession` path) and `ctx.actingAs` = `{ assistant, principal, delegationId, level }`, but only if `<area>` ≤ level.
     - `assistant`: run as the assistant. This covers shell-neutral and assistant-own procedures such as `i18n`, `features.map`, `assistantAccess.*`, notifications.
     - not listed: `FORBIDDEN` with cause `ASSISTANT_ACCESS_REFUSED`.
     If the cookie is present but invalid, the cookie is cleared and the call fails with cause `ACTING_AS_ENDED`. The client error link then reloads to `/bookings/upcoming?actingAsEnded=1`.
     A unit test walks `appRouter._def.procedures` and fails if any procedure path is unclassified. A new procedure therefore cannot silently become reachable by an acting assistant.
  2. **Server pages.** The swap happens only on pages that call `getActingAwarePageSession({ area })` in `page.tsx`, per the repo rule "permission checks in page.tsx". Those pages are bookings, availability list and detail, troubleshoot, out-of-office, event types list and detail, and `my-account/calendars` at Full. If the area is outside the level, they redirect to `/bookings/upcoming`. Every other page keeps calling `getServerSession` and therefore sees only the assistant's own identity, which cannot expose principal data.
  3. **`apps/web/proxy.ts` (UX only).** When the `cal.acting-as` cookie is present, it redirects any path outside the union allowlist (the Full-level pages plus static, auth and `/api/trpc` paths) to `/bookings/upcoming`. It reads no database and is not relied on for security.
  Non-tRPC REST routes that the in-level pages call (`/api/cancel`, `/api/availability/calendar`, `/api/book/event` for reschedule) use `resolveActingAsForRoute({ area })`. All other REST routes keep the assistant's own identity.
- **Rationale**: FR-024 requires server-side, deny-by-default enforcement for every action, including actions with no page. A path-classified allowlist in the one middleware every procedure passes through (F3) is the smallest change that meets this. The exhaustive-classification test turns the "new procedure" risk into a CI failure. Opt-in page swapping avoids F4. The always-refused areas (FR-024) are never classified as `principal:*`, so they are refused at every level.
- **Alternatives considered**: (a) Swap inside `getServerSession`: makes every page and REST route principal-scoped by default, which is the opposite of deny-by-default, and conflicts with the LRU (F2). Rejected. (b) Navigation-only enforcement: explicitly ruled out by the spec. Rejected. (c) Per-handler checks: dozens of edits, easy to miss one. Rejected.

### D3. Access-level model and the always-refused list

- **Decision**: `AssistantAccessLevel = BOOKINGS < BOOKINGS_AVAILABILITY < FULL`. Areas:
  - `bookings`: list, booking actions, reschedule, cancel, no-show, booking detail, booking history.
  - `availability`: schedules, date overrides, holidays, travel schedules, out-of-office, troubleshoot (busy-only).
  - `event_types`: event types CRUD, plus the conflict-calendar selection (`/api/availability/calendar`, `viewer.calendars.setDestinationCalendar`, selected-calendar toggles) and the `my-account/calendars` page with install/remove/credential actions hidden and refused.
  - `never`: assistants, profile, email, password, 2FA, sessions, API keys, OAuth clients, webhooks, app install/remove/configure, credentials, billing/payments, data export, account deletion, admin.
  The effective level is `min(delegation.level, settings.maxLevel)` (Edge case: the admin lowers the maximum).
- **Rationale**: Matches FR-024 and the three PRD levels. Choosing conflict calendars is a calendar-*selection* change, not credential access, so it sits at Full as the spec says.
- **Alternatives considered**: A per-permission bitmask. Rejected because the spec fixes three ordered levels, and v1 has no per-event-type hiding (FR-044).

### D4. `me` and shell-neutral data while acting

- **Decision**: `viewer.me.get` is classified `principal:bookings`, because the bookings list and availability pages need the principal's time zone, time format and week start. When `ctx.actingAs` is set, the handler returns a reduced projection: it removes the identity-provider, 2FA, password, API-key, `metadata` billing fields, and secondary-email fields. Navigation and avatar for the assistant come from the session (`useSession`), not `me`.
- **Rationale**: The pages need the principal's display preferences to show the same picture. The always-refused areas cover *viewing or changing* security settings, so those fields are removed.
- **Alternatives considered**: Run `me` as the assistant. Rejected: the times on the principal's bookings page would show in the assistant's time zone.

### D5. Inline inbox actions (no acting-as)

- **Decision**: New procedures `viewer.assistantAccess.inbox.{confirm, decline, requestReschedule, cancel, addGuests, editLocation, markNoShow}`, classified `assistant`. Each one:
  1. Loads the booking organizer (`Booking.userId`) by booking id or uid from the input. It never trusts a principal id from the client.
  2. Calls `DelegationAccessService.assertCanActOnBooking({ assistantId, organizerId, minLevel: BOOKINGS })`, which checks an ACTIVE delegation for exactly that organizer, both users unlocked, and the flag on (FR-020).
  3. Builds a principal context through `DelegatedContextFactory` (principal via `getUserFromSession`, plus an `actingAs` object with `mode: "inline"`).
  4. Invokes the **existing** handler or function (`confirmHandler`, `requestRescheduleHandler`, `addGuestsHandler`, `editLocationHandler`, `handleCancelBooking`, `handleMarkAttendeesAndHostNoShow`) with that context.
  "Reschedule" in the inbox links to `/reschedule/{uid}`. That page and `/api/book/event` use `resolveActingAsForRoute` or the same FR-020 check, so the assistant is treated as host and recorded as `rescheduledBy`.
- **Rationale**: Running the existing handler as the principal reuses every validation, notification and integration (FR-021), and fixes `editLocation`'s use of `ctx.user` credentials (F8). The FR-020 check happens before any handler code and uses only the organizer.
- **Alternatives considered**: (a) Add "or delegated assistant" checks inside each handler: scatters conditionals (`patterns-factory-pattern`), and each handler authorizes differently (F8). Rejected. (b) Require acting-as for every action: defeats Story 2 (G2). Rejected.

### D6. Attribution: booking history and attendee emails

- **Decision**:
  - Extend `BookingAuditContextSchema` with an optional `assistant: { delegationId: string; principalUserUuid: string; mode: "inline" | "acting_as" | "chat_link" | "digest_link" }`. The audit actor is `makeUserActor(assistant.uuid)`.
  - Add `packages/features/assistant-access/lib/service/DelegatedActionAuditService.ts`, which calls the existing `BookingAuditProducerService.queue*Audit` with `source: WEBAPP` and `isBookingAuditEnabled: true` whenever `ctx.actingAs` is present.
  - Change `BookingAuditTaskConsumer.shouldProcessAudit` so it also processes non-organization bookings when `context.assistant` is present **and** the global `assistant-access` flag is on.
  - In `BookingHistory.tsx`, render "by <Assistant> (assistant)" when `context.assistant` is present, with the viewer service enriching the assistant the same way it enriches `impersonatedBy`.
  - Add an optional `CalendarEvent.actedOnBehalfOf?: { actorName: string; principalName: string }`. `BaseScheduledEmail.tsx`, the declined, cancelled, request-reschedule and location-change templates, and their `getTextBody` render "<Action> by <Assistant> on behalf of <Principal>" (FR-022) using new translation keys.
  - The delegated handlers set this field when `ctx.actingAs` is present, including in acting-as mode (spec assumption).
- **Rationale**: Reuses the existing audit pipeline and UI (F6, F7), with no second history store. Gating on the assistant context keeps the behaviour of non-assistant audits unchanged.
- **Alternatives considered**: (a) A separate assistant-history table only: booking history would not show "by B (assistant)". Rejected. (b) Enable audits for all Cal.diy bookings: a wider behavioural change outside this feature's scope. Left for a separate decision.

### D7. Assistant activity (FR-041) and event log (FR-042)

- **Decision**: A new append-only table `AssistantAccessEvent` with soft references (no foreign keys, so records survive deletion), indexed on `(principalId, createdAt)`, `(type, actorUserId, createdAt)` and `(type, createdAt)`.
  - Every delegated booking action writes one `BOOKING_ACTION` row carrying `bookingUid`, the audit `operationId`, the action and the mode.
  - Assistant activity reads these rows for the last 90 days, joined to the booking title and the audit entry by `operationId`.
  - Lifecycle events (invite, join success or failure, approve, reject, switch, level change, revoke, leave, delivery) use the same table and are also logged through `@calcom/lib/logger`.
- **Rationale**: Querying `BookingAudit.context` JSON by principal would be an unindexed scan. A narrow relational table is cheap and answers the 90-day question in O(log n) per principal. The same table backs the join-code rate limit (D9).
- **Alternatives considered**: A JSON-path query on `BookingAudit`: no index. Rejected.

### D8. Invitation secrets and claiming

- **Decision**:
  - **Link token**: 32 random bytes, base64url. Only the SHA-256 hash `inviteTokenHash` is stored (`@unique`). The token itself appears only in the email.
  - **Join code**: 6 digits from `crypto.randomInt`, stored in plaintext in `joinCode @unique` because the principal must see it (FR-006). It is set to `NULL` on every transition out of `PENDING` and when its 24-hour lifetime or the 14-day expiry is swept, so uniqueness among pending invitations holds. Generation retries on a unique-constraint collision.
  - **Claiming** is one conditional `updateMany({ where: { id, status: PENDING, expiresAt > now }, ... })`. A count of 0 means "no longer available" (concurrent-join edge case).
  - **Link + verified matching email** (`User.emailVerified` not null, case-insensitive compare) → `ACTIVE`. Any other join → `AWAITING_APPROVAL`, recording the claiming user in `assistantId`.
  - **Reject**: back to `PENDING` with a rotated link and code, a reset expiry, and the invitation email re-sent to the invited address.
- **Rationale**: Hashing the bearer link token limits exposure from database reads. The code has to be displayable, and the approval step plus rate limits bound the guessing risk. Rotating on reject invalidates a forwarded link or leaked code.
- **Alternatives considered**: (a) Hash the code too, keeping an HMAC for uniqueness and encrypted text for display: more complexity, and the code is already short-lived and approval-gated. Rejected. (b) Reject → `CANCELLED`: forces the principal to re-invite after a mistaken join. Rejected.

### D9. Join-code rate limiting (FR-010)

- **Decision**: A database-backed check in `JoinCodeService` before the code lookup:
  - per account: at most 5 `JOIN_CODE_FAILED` events in a rolling 15 minutes, after which entry is locked out until the oldest failure leaves the window;
  - instance-wide: at most 100 failed attempts in 15 minutes, after which code entry is paused for everyone for the rest of the window.
  Both thresholds are constants in `lib/constants.ts`. Unkey `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "assistant-join-code:<userId>" })` is added on top. Failures are logged as `AssistantAccessEvent` plus a logger line.
- **Rationale**: Self-hosted instances usually have no Unkey (F12). The counts come from the indexed event table (D7).
- **Alternatives considered**: An in-memory limiter: not shared across instances. Rejected.

### D10. Outbound chat HTTP (FR-033, FR-034)

- **Decision**: A new `packages/lib/safeOutboundHttp.ts` exporting `safeOutboundPost({ url, body, headers, allowlist, timeoutMs = 10_000, maxRedirects = 3, maxResponseBytes = 2048 })`.
  - Uses `node:http`/`node:https` `request` with a custom `lookup` that resolves all addresses and refuses the connection unless **every** resolved address is permitted. This pins the connection to a validated address and defeats DNS rebinding.
  - **Permitted** means one of:
    - the address is public, i.e. not private, loopback, CGNAT, ULA, multicast, reserved, or IPv4-mapped forms of those;
    - the hostname matches an allowlist entry (exact host or `*.suffix`);
    - the address falls inside an allowlisted CIDR range.
  - Always refused, even if allowlisted: link-local (`169.254.0.0/16`, `fe80::/10`), cloud metadata (`169.254.169.254`, `fd00:ec2::254`, `metadata.google.internal`, `100.100.100.200`) and unspecified (`0.0.0.0`, `::`) addresses.
  - Schemes are `http:` and `https:` only. Userinfo is refused.
  - Redirects are followed manually up to 3 hops. Each hop is re-validated the same way. For 301, 302, 307 and 308 the POST body is re-sent; 303 counts as a non-delivery.
  - The response body is read up to 2 KB. If `content-type` is `text/*` or `application/json`, the first 500 characters are returned.
  - The result object is `{ ok, status, latencyMs, bodySnippet?, error? }`.
  The existing `isPrivateIP` and blocked-hostname helpers are reused for classification and extended with CGNAT, IPv6 ULA and IPv4-mapped handling in a new `ipClassification.ts`. `ssrfProtection.ts` behaviour stays unchanged.
- **Rationale**: Meets FR-033 including redirects and rebinding (SC-006) without a new dependency (F17). `packages/lib` is the right layer because it is domain-agnostic.
- **Alternatives considered**: (a) Reuse `validateUrlForSSRF` + `fetch`: open to time-of-check/time-of-use rebinding, fails open on DNS errors, has no allowlist. Rejected. (b) Add `undici` or `ssrf-req-filter`: a new dependency would need sign-off ("Ask first"). Not needed.

### D11. Chat message formats

- **Decision**: One formatter per kind in `packages/features/assistant-access/lib/chat/formatters/`:
  - Slack: Block Kit `blocks` plus a `text` fallback.
  - Google Chat: `cardsV2` plus `text`.
  - Microsoft Teams: Adaptive Card via a Workflows/incoming-webhook `attachments` envelope.
  - Mattermost and Rocket.Chat: `text` Markdown plus `attachments`.
  - Zulip: `content` Markdown, form-encoded.
  - Generic: a versioned JSON document.
  The exact payloads are in [contracts/chat-messages.md](./contracts/chat-messages.md). All user-provided strings are escaped for the target markup.
- **Rationale**: FR-035 requires messages "formatted for the channel kind". Each kind's incoming-webhook format is stable and public.
- **Alternatives considered**: Generic JSON for everything: renders badly or is rejected by Slack and Teams. Rejected.

### D12. Delivery, retries and fan-out

- **Decision**: `AssistantNotificationService.onBookingEvent({ bookingId, event: "requested" | "cancelled" | "rescheduled" })` is called next to the existing webhook triggers:
  - `handleBookingRequested.ts` (requested);
  - `handleCancelBooking.ts` (cancelled, including request-reschedule cancellations, which count as "cancelled");
  - `RegularBookingService` on reschedule (rescheduled).
  It enqueues one legacy-tasker `assistantChatDelivery` task per eligible assistant: ACTIVE, event enabled, channel set, neither account locked, flag on. Each task uses `referenceUid = <bookingUid>:<event>:<delegationId>:<attempt>`.
  At send time the handler re-checks eligibility, so revocation between enqueue and send is honoured (FR-017).
  On failure the handler enqueues the next attempt itself, with explicit delays of 1, 3 and 6 minutes (about 10 minutes in total, 3 retries). It writes `lastDeliveryStatus`/`lastDeliveryAt` and a `CHAT_DELIVERY` event row with status and latency.
  Enqueue errors are caught and logged so the booking flow is never affected (FR-036).
- **Rationale**: The legacy tasker works on every deployment and gives de-duplication (F13). Explicit next-attempt scheduling gives the "growing delays" the fixed `minRetryIntervalMins` cannot.
- **Alternatives considered**: A Trigger.dev `schemaTask` with `retry`: no retries when self-hosters don't run Trigger.dev, because of the synchronous fallback. Rejected for v1. It can be added behind the existing Tasker abstraction later.

### D13. Chat and digest Accept/Decline

- **Decision**: Links point to `/assistant/decide/{bookingUid}?action=accept|decline`, which contain no secret. The page requires sign-in (redirect to `/auth/login?callbackUrl=…`) and runs the FR-020 check for the signed-in user. It shows the booking summary and current status, and posts to `viewer.assistantAccess.inbox.confirm`/`decline` with `mode: "chat_link"` or `"digest_link"`. A booking that is no longer pending shows its current status and offers no action (FR-038 and the edge case).
- **Rationale**: Exactly what the spec clarification requires. One click after sign-in.
- **Alternatives considered**: A signed, assistant-bound token: still a bearer token in shared channels. Rejected by the spec.

### D14. Calendar tab: busy-only week (FR-028, FR-029)

- **Decision**: `viewer.assistantAccess.inbox.principalWeek({ principalId, weekStart })` (assistant-classified, requires an ACTIVE delegation at any level). It calls `getUserAvailability` for the principal in `"slots"` mode (no overlay). It maps the result into a DTO with only:
  - working hours;
  - `{ start, end, kind: "booking", title, bookingUid }` for the principal's own Cal.diy bookings (their `Booking` rows);
  - `{ start, end, kind: "busy" }` for everything else.
  `title` and `source` are dropped explicitly for non-booking blocks, even if a provider returned them. The UI is a read-only week grid that reuses `@calcom/features/calendars/weeklyview`.
  The acting-as troubleshooter is fixed through F9: `isOwnAvailability` becomes `user.id === ctx.user.id && !ctx.actingAs`.
- **Rationale**: Clarification Q6. The DTO boundary makes the privacy rule independent of provider behaviour.
- **Alternatives considered**: Reuse the troubleshooter page as-is: shows titles. Rejected.

### D15. Digest (FR-039)

- **Decision**: A cron route `apps/web/app/api/cron/assistant-digest/route.ts`, scheduled every 15 minutes (`*/15 * * * *`) in `apps/web/vercel.json`, using the existing `CRON_API_KEY`/`CRON_SECRET` check.
  - It selects assistants with at least one ACTIVE delegation that has `digestEnabled`, and whose local time (from `User.timeZone`) falls in `[07:00, 07:15)`.
  - It enqueues an `assistantDigest` task with `referenceUid = digest:<assistantId>:<YYYY-MM-DD local>`. The unique constraint makes it exactly-once per local day, even across the 15-minute overlap and half-hour offsets.
  - The task re-checks eligibility, gathers pending requests and today's bookings per principal, and sends nothing if the result is empty.
  - The same route also sweeps expired invitations (status → `EXPIRED`, `joinCode` → NULL) and clears join codes older than 24 hours.
- **Rationale**: A 15-minute cadence covers time zones with :30 and :45 offsets. Task de-duplication avoids a separate "last sent" column.
- **Alternatives considered**: An hourly cron: misses half-hour time zones. Rejected.

### D16. Instance settings and the flag

- **Decision**:
  - Add the flag `"assistant-access"` to `AppFlags` and to the `useFlags` defaults, seeded with a migration (`enabled=false`, type `OPERATIONAL`).
  - The acting-as resolver and the delegation checks read the flag through an uncached `FeaturesRepository` read, a primary-key lookup. The 5-minute in-memory cache would otherwise delay "flag off" (FR-017). UI visibility uses `useFlagMap`.
  - Add a single-row table `AssistantAccessSettings` (`id = 1`, `maxLevel FULL`, `maxAssistantsPerPrincipal 10`, `internalChatHostAllowlist String[]`), with an admin page at `/settings/admin/assistant-access` and `viewer.admin.assistantAccess.{get, update}` on `authedAdminProcedure`.
  - Allowlist entries are validated as a hostname, `*.suffix`, an IP address or a CIDR. Link-local and metadata entries are refused at save time.
- **Rationale**: F14. Keeping this separate from the license-oriented `Deployment` row avoids coupling.
- **Alternatives considered**: JSON on `Deployment`: mixes concerns. Rejected.

### D17. Account lock, deletion and flag-off

- **Decision**:
  - **Deletion**: `onDelete: Cascade` on both user foreign keys of `AssistantDelegation`. `AssistantAccessEvent` uses soft references, so history survives.
  - **Lock**: enforced at request time, because the resolver and access checks require `locked = false` on both users. In addition, the admin `lockUserAccount` handler and `autoLock.ts` call `DelegationService.endAllForUser(userId, "ACCOUNT_LOCKED")`, which sets `REVOKED` with that reason so the delegation stays ended after an unlock.
  - **Flag off**: every surface checks the flag. Records are kept (Edge case).
- **Rationale**: FR-017 and Story 3, scenario 5.
- **Alternatives considered**: Request-time checks only: the delegation would silently come back on unlock, which contradicts "ends". Rejected.

### D18. Assistant email "on behalf of", principal's own emails and languages

- **Decision**: Add new `BaseEmail` subclasses with React templates in `packages/emails/src/templates/`, exported from its `index.ts`:
  - `AssistantInvitationEmail` (to the invitee);
  - `AssistantActivatedEmail` (to the principal, FR-014);
  - `AssistantRemovedEmail` (to the assistant);
  - `AssistantLeftEmail` (to the principal);
  - `AssistantDigestEmail` (to the assistant).
  They are sent from a new `packages/emails/assistant-access-email-service.ts`. The language comes from the recipient user's `locale` via `getTranslation`; for an invitee without an account, the principal's locale is used. All strings go in `packages/i18n/locales/en/common.json` (FR-040, FR-043).
- **Rationale**: Follows the existing email-service pattern.
- **Alternatives considered**: None worth recording.

### D19. Scope and PR splitting

- **Decision**: The feature ships as a stack of small PRs, each under 500 lines and under 10 code files, merged in the dependency order listed in plan.md. Everything is behind the flag, so partially merged states are inert.
- **Rationale**: Required by `CLAUDE.md` (PR Size Guidelines).

### D20. Things deliberately not changed

- The pre-existing `BookingAccessService` stub that grants any team booking (F8) is a separate, existing issue. Assistant paths do not depend on it. It is recorded here so it can be raised separately.
- API v2 and API keys are untouched. The acting-as cookie is read only by the web app (FR-044).
- No new npm dependencies.
