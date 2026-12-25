# Research: Assistant Access

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from reading this repository, except where an external source is linked. Dependencies are not
installed in this checkout, so nothing here was confirmed by running the product.

## Repository facts that shape the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | `getServerSession` caches sessions by token with no expiry; sessions last up to 30 days | `packages/features/auth/lib/getServerSession.ts` | Level and status can never live in the session (R1) |
| F2 | The `update` branch of the JWT callback copies client-supplied values, including `email`, into the token | `packages/features/auth/lib/next-auth-options.ts` | The acting claim needs its own verified path (R1). See also "Existing issue" below |
| F3 | API handlers are mounted per router, so a middleware's `path` is `get`, not `viewer.bookings.get` | `apps/web/pages/api/trpc/*` | A path allowlist would be ambiguous; use procedure metadata (R2) |
| F4 | `FeaturesRepository` caches flags in process for 5 minutes | `packages/features/flags/features.repository.ts` | Switch-off would not be immediate; read the flag uncached (R3) |
| F5 | Three pages wrap session-dependent reads in `unstable_cache` for an hour, keyed by headers and cookies | `availability/page.tsx`, `event-types/page.tsx`, `event-types/[type]/page.tsx` | A removed assistant could still be served the principal's data; bypass the cache while acting (R3) |
| F6 | `availability.user` returns event titles when `user.id === ctx.user.id` | `availability/user.handler.ts` | True while acting, so titles would leak (R8) |
| F7 | Audit recording is skipped when `organizationId` is null, in both producer and consumer. No booking action calls the producer | `packages/features/booking-audit/lib/service/` | This product has no organizations: nothing is ever recorded today (R7) |
| F8 | `confirmHandler` only refuses `ACCEPTED`, and reads status long before writing it | `bookings/confirm.handler.ts` | Two people can both decide a request (R6) |
| F9 | `cancelledBy` and `rescheduledBy` come from the request body; a matching organizer email is treated as the host | `handleCancelBooking.ts`, `RegularBookingService.ts` | Attribution can be forged (R7) |
| F10 | `/api/link` changes the booking on GET, and its token never expires | `apps/web/app/api/link/route.ts` | Not reusable for chat (R9) |
| F11 | `rateLimiter()` allows everything when `UNKEY_ROOT_KEY` is unset | `packages/lib/rateLimit.ts` | Limits must be stored in PostgreSQL (R5) |
| F12 | On self-hosted instances SSRF validation allows private addresses, ignores DNS failures, and is separate from the connection | `packages/lib/ssrfProtection.ts` | A dedicated outbound client is needed (R10) |
| F13 | The task processor logs entire tasks including payload; runs once a minute; has no locking | `packages/features/tasker/` | Payloads carry identifiers only; deliveries are claimed atomically (R11) |
| F14 | `bookings.get` includes bookings where the user is only an attendee; `BookingAccessService` also admits hosts | `bookings/get.handler.ts`, `BookingAccessService.ts` | Delegated reads need an organizer-only rule (R4) |
| F15 | Travel schedules can only be changed through `me.updateProfile`, together with email and username | `me/updateProfile.handler.ts` | Needs its own procedure (R4) |
| F16 | Loading connected calendars also writes default destination calendars | `getConnectedDestinationCalendars.ts` | A read by an assistant could change where bookings go; needs a read-only path (R4) |
| F17 | Accounts are locked in three places: admin handler, `autoLock.ts`, `UserRepository.lockByEmail`; deleted in three | see plan | All must end delegations (R3) |

### Existing issue to fix first

F2 combined with `apps/api/v2/.../next-auth.strategy.ts`, which finds the user by the token's `email`, appears to
let any signed-in user act as another account on API v2 where it shares the web session secret and cookie. This
was found by reading and has not been reproduced. It predates this feature but would defeat FR-018, so the plan
includes resolving API v2 users by token `sub` as a prerequisite. **It deserves separate, prompt security triage.**

## Decisions

### R1. How acting-as is represented

- **Decision**: The session token keeps the assistant as its subject and gains one claim, `actingAs: { delegationId }`.
  It is set only in the JWT callback, from `update({ assistantSwitch: { delegationId } })`, after checking the
  delegation in the database against `token.sub` and refusing impersonation sessions. The claim is a pointer:
  principal, status and level are read from the database on every request.
- **Decision**: `getServerSession` returns `null` when the claim is present unless the caller passes
  `allowActingAs: true`. Callers that opt in receive the assistant's identity plus the claim, never a principal's
  identity disguised as an ordinary session.
- **Decision**: While acting, browser requests carry `x-cal-acting-context: <delegationId>`, rendered into the page. The server
  requires it on mutations and refuses a mismatch on any request. It is a consistency check, not an authority.
- **Rationale**: Sign-out clears the claim with no extra work. About 60 files call `getServerSession`; the null
  default makes two-factor, app-install and future routes refuse by default. The header stops a stale tab showing
  principal A from saving into principal B, and also blocks cross-site mutations.
- **Alternatives**: Replacing the session user with the principal (every unaware route would grant full access);
  a separate cookie (survives sign-out, needs its own signing); level in the token (outlives changes, FR-030).

### R2. Enforcing access levels

- **Decision**: Add tRPC metadata `assistantAccess`. `isAuthed` resolves the claim and refuses with `FORBIDDEN`
  when the procedure has no `assistantAccess` or the effective level is too low. Base procedures never set it,
  because [metadata merges down the chain](https://trpc.io/docs/server/metadata).
- When permitted, `ctx.user` is the principal with role forced to `USER`, no organization role and the principal's
  personal profile; `ctx.actingAs` holds the assistant, delegation and level.
- A contract test walks `appRouter` and compares every annotated procedure with a checked-in list, so a new grant
  always shows up in review.
- **Rationale**: Refusal is the default, including for procedures added later (FR-014).
- **Alternatives**: Path allowlist (F3); checks in each handler (easily missed); redirects only (rejected in A1).

### R3. Immediate effect of changes

- **Decision**: `AssistantAccessResolver` reads the flag, settings, delegation and both users' lock state from the
  primary database on each delegated request, with no cache. Effective level is the lower of granted and instance
  maximum. An invalid claim is an error, never a fallback to the assistant's own account.
- **Decision**: One `endDelegation` operation sets the state, erases the chat address, deletes action links and
  cancels deliveries in a transaction. Every lock and delete path calls it. The resolver also ends a delegation it
  finds locked, and the 15-minute job reconciles the rest, so unlocking does not restore access.
- **Decision**: Pages skip `unstable_cache` while acting.
- **Alternatives**: Short-lived cache (violates "next request"); database trigger on `users` (not a pattern here).

### R4. Boundaries within allowed sections

- Delegated booking operations require `booking.userId === principalId`, checked centrally from metadata naming the
  booking input. Lists use an organizer-only filter.
- `me.get` returns a reduced object while acting: display fields only, with email, sign-in, two-factor, secondary
  email and metadata fields neutral.
- Event-type updates refuse changes to the destination calendar, secondary email, hosts, children, credentials the
  principal does not own, and "show in notifications" (the spec reserves that to the principal).
- **Deleting** event types is refused: the level says create, edit, hide and reorder.
- `bulkUpdateToDefaultAvailability` edits event types, so it needs Full despite living in the availability router.
- Travel schedules move to a service with its own procedure; `updateProfile` calls the same service.
- Connected calendars gain a read-only mode that does not write defaults.

### R5. Invitations, codes and limits

- **Decision**: Link secret: 32 random bytes, stored as SHA-256. Code: `crypto.randomInt`, stored encrypted for
  display and as a keyed HMAC for lookup, under a unique index. A plain hash of a 6-digit code is trivially reversed.
- Codes last 60 minutes and are replaced when the list is loaded with under 10 minutes left. The old code then
  stops working; the page shows the new one.
- **Decision**: `AssistantThrottle` rows in PostgreSQL, locked during each attempt so parallel guesses cannot
  exceed a limit. Used for codes (5 per user, 50 per instance), samples (10 per hour) and invitation emails
  (20 per principal per hour, added here to prevent mail abuse).
- **SC-011 check**: at most 50 guesses an hour gives about 1,250 a day. With 5 codes in 1,000,000 that is about 0.6%.
- Acceptance is one conditional update on state and secret, backed by a partial unique index on active pairs.
- **Alternatives**: Unkey (F11); in-memory counters (lost on restart, not shared between processes).

### R6. Simultaneous decisions

- **Decision**: `BookingDecisionLock`, a short database lease keyed by recurring series or booking. `confirmHandler`
  takes it for every caller, then re-reads the booking. Cancel and request-reschedule take it for pending bookings.
  Assistant paths additionally require `PENDING` and a future start.
- **Rationale**: Confirming calls external calendars, so a database transaction cannot span it. Applying the lease
  to all callers also covers a principal and an assistant acting at once.
- **Alternatives**: Conditional status update first (would mark accepted before the calendar work, changing
  behaviour for everyone); a new booking status (affects API consumers).

### R7. Attribution and history

- **Decision**: A server-built `AssistantAttributionDto` passes through the existing handlers. It is never part of an
  input schema. It adds a line to attendee emails and is removed from webhook payloads.
- `cancelledBy` and `rescheduledBy` are derived on the server. For anonymous callers only an address already on the
  booking as an attendee is kept; the organizer's address is discarded.
- **Decision**: Assistant actions are written to `BookingAudit` directly after the change, not queued, and bypass the
  organization condition. `BookingAudit` gains an indexed `delegationId`; route goes in its `context`.
  Recording for other users' actions stays as it is.
- **Rationale**: The task queue needs an external scheduler that a self-hosted instance may lack. A direct write
  removes that dependency. If the write fails after the booking changed, it is retried through the queue and alerted.
- Names come from the live user record, then from a copy on the delegation if the account was deleted.

### R8. Calendar privacy

- **Decision**: A new `PrincipalCalendarService` returns only start, end, and a booking title when the booking is
  organized by the principal. It builds new objects from named fields rather than removing fields. It serves both
  the inbox Calendar tab and the Troubleshooter while acting.
- `availability.user` and `calendarOverlay` stay unannotated, so are refused while acting. `availability.user` also
  stops requesting titles whenever `ctx.actingAs` is set.
- Out-of-office reasons and notes are omitted, since Bookings-level assistants have no access to that section.

### R9. Links in chat and digest

- **Decision**: `AssistantActionLink` stores a hash of a 32-byte token with booking, action and delegation. GET shows
  a page; a POST from its button acts. Authorization runs again at POST. Tokens are created per send attempt, and
  earlier ones stay valid because a timed-out message may have arrived.
- Links from the digest are recorded and displayed as the digest route, not as chat.

### R10. Outbound chat requests

- **Decision**: A small client on `node:http`/`node:https` whose `lookup` hook validates every resolved address and
  connects to exactly that address. No new dependency. IP literals are checked directly because `lookup` is not
  called for them. Redirects (up to 3) are followed manually, repeating the POST and all checks; 10 seconds per hop.
- Public means `ipaddr.js` range `unicast` after unwrapping mapped addresses, over HTTPS. Everything else needs an
  approved host. Never allowed: loopback, unspecified, link-local, the server's own interfaces, the web app's own
  host, and known metadata addresses, including ones outside link-local (`fd00:ec2::254`, `100.100.100.200`,
  `168.63.129.16`, `192.0.0.192`).
- An approval is `host` (ports 80 and 443) or `host:port`, so approving a chat server does not expose other services
  on it. Mattermost on 8065 needs `host:8065`. Private certificate authorities use `NODE_EXTRA_CA_CERTS`.
- **Alternatives**: `validateUrlForSSRF` then `fetch` (F12; the name can resolve differently on connection).

### R11. Delivery and scheduling

- **Decision**: A delivery row plus the existing Tasker. The first attempt runs in process without being awaited;
  tasks cover attempts at about +5 and +10 minutes. Claiming attempt *n* and creating the task for *n+1* is one
  transaction, so a crash cannot lose or duplicate an attempt.
- **Rationale**: The queue alone runs once a minute, leaving no margin for SC-009. An in-process attempt
  also works without a scheduler, though retries and the digest still need one.
- **Digest**: `/api/cron/assistant-digest` every 15 minutes, because some zones are offset by 30 or 45 minutes. A
  unique (assistant, local date) row prevents duplicates; missed runs are caught up until 09:00 local time.

### R12. Chat formatting

| Product | Approach for attendee text |
|---|---|
| Slack | Block Kit `plain_text` objects; [`&`, `<`, `>` escaped](https://docs.slack.dev/messaging/formatting-message-text) in the fallback text, `parse: "none"` |
| Teams | Adaptive Card `RichTextBlock`, which [does not support Markdown](https://learn.microsoft.com/en-us/adaptive-cards/authoring-cards/text-features) |
| Google Chat | Cards with HTML escaped and links broken up, because [plain URLs are linked automatically](https://developers.google.com/workspace/chat/format-messages) |
| Mattermost, Rocket.Chat, Zulip | Inline code with a fence longer than any backtick run in the text |
| Generic | JSON string fields; the receiver is responsible for rendering |

All values first lose control, line-break and bidirectional characters and are truncated. Zulip uses its
[Slack-compatible endpoint](https://zulip.com/integrations/doc/slack_incoming), whose exact conversion is not
documented there. **Rendering must be checked against a real instance of each product before beta.**
Buttons are links everywhere; Mattermost's interactive buttons would need its server to call Cal.diy.

### R13. Metrics

- **Decision**: `AssistantAccessEvent` rows serve FR-053 and FR-054, with a structured log line for each.
- **Risk to SC-004**: bookings do not store when they were confirmed, so no baseline exists. Request decisions by
  *anyone* must be recorded at least four weeks before a partner adopts the feature. This ships first, in slice 0.

## Unresolved clarifications

None. Decisions for the owners named in the spec to confirm: refusing event-type deletion (R4), ports in host
approvals (R10), and the digest catch-up window (R11).
