# Research: Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout. Dependencies are not installed in it, so nothing here was confirmed by
running code; items that need a runtime check are listed in [Checks to run first](#checks-to-run-first).

## What the code does today

These facts drive the decisions below.

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | `getServerSession` caches whole sessions in an LRU keyed by the token, with no expiry. | `packages/features/auth/lib/getServerSession.ts` | Nothing about a delegation may live in the token or this cache. |
| F2 | About 60 files (pages, REST routes, app callbacks) use `getServerSession`, including the 2FA enable/disable routes. | `apps/web/app/api/auth/two-factor/totp/*`, `packages/app-store/*/api/*` | Returning the principal from it would open account takeover by default. |
| F3 | Each tRPC router is mounted on its own endpoint, so a middleware sees `path = "confirm"`, not `viewer.bookings.confirm`; server-side callers do the same. | `apps/web/pages/api/trpc/*`, `apps/web/app/_trpc/context.ts` | A policy keyed by path is ambiguous. |
| F4 | Three pages cache tRPC results with `unstable_cache`, keyed by headers and cookies. | `(main-nav)/availability/page.tsx`, `(main-nav)/event-types/page.tsx`, `event-types/[type]/page.tsx` | After removal, the same cookies would still return the principal's cached data. |
| F5 | Booking history drops every event whose `organizationId` is null. This fork has no organizations, and no booking action calls the producer. | `BookingAuditTaskerProducerService.queueTask`, `BookingAuditTaskConsumer.shouldProcessAudit` | History is effectively empty today. |
| F6 | The permission stub in `BookingAccessService` always returns `true`, so any user passes for a team booking or for a booking whose owner is in a team. | `packages/features/bookings/services/BookingAccessService.ts` | It cannot be used to authorize assistants. |
| F7 | `confirmHandler` rejects only `ACCEPTED` bookings, and `handleConfirmation` creates calendar events and sends emails before it writes the status. | `confirm.handler.ts`, `handleConfirmation.ts` | Two people acting together can both succeed; a declined request can be confirmed. |
| F8 | Series updates in confirm, decline and cancel match on `recurringEventId` only, not on the organizer. | `confirm.handler.ts`, `handleConfirmation.ts`, `handleCancelBooking.ts` | They can touch other people's bookings. |
| F9 | `handleCancelBooking` does no access check (holding the uid is enough) and trusts `cancelledBy` from the body. `rescheduledBy` is also taken from the client. Host no-show has no access check. | `handleCancelBooking.ts`, `RegularBookingService.ts`, `handleMarkNoShow.ts` | Assistant routes must check access and set these values themselves. |
| F10 | `cancelledBy` and `rescheduledBy` are shown on the public booking page. | `bookings-single-view.tsx` | They must not hold the assistant's email address. |
| F11 | `validateUrlForSSRF` accepts any address on self-hosted instances, does not pin the resolved address, and ignores DNS errors. | `packages/lib/ssrfProtection.ts` | It does not meet FR-035 to FR-037. |
| F12 | The tasker logs and stores payloads in clear text, does not claim tasks, and runs once a minute. | `packages/features/tasker/*` | Payloads may hold only ids; delivery needs its own claim and an immediate first attempt. |
| F13 | Without `UNKEY_ROOT_KEY` the rate limiter always allows. | `packages/lib/rateLimit.ts` | Limits must be kept in the database. |
| F14 | `FeaturesRepository` caches flags for 5 minutes per process; `CachedFeatureRepository` caches too. | `packages/features/flags/*` | The kill switch must use the uncached `PrismaFeatureRepository`. |
| F15 | Users are locked in 3 places and deleted in 3 (`deleteUser`, the admin router, the auth adapter). | `lockUserAccount.handler.ts`, `UserRepository.lockByEmail`, `autoLock.ts` | Deletion must be handled by the database, and a missed lock site must still be safe. |
| F16 | Travel schedules are saved through `me.updateProfile`, together with email, name and other profile fields. | `updateProfile.handler.ts` | A separate procedure is needed. |
| F17 | Conflict calendars are switched through a REST route that does not check who owns the credential. | `apps/web/app/api/availability/calendar/route.ts` | This route needs explicit acting-as support and an ownership check. |
| F18 | The existing email accept link acts on GET, as the organizer. | `apps/web/app/api/link/route.ts`, `verify-booking-token/route.ts` | It cannot be reused for chat or digests. |
| F19 | New-request events are not fired for recurring bookings; paid requests become visible only after payment. | `RegularBookingService.fireBookingEvents`, `handlePaymentSuccess.ts` | Both cases need their own notification trigger. |

## Decisions

### D1. Acting-as state: a cookie that only selects, checked on every request

- **Decision**: An HTTP-only cookie holds a delegation id. On each request the server looks up that delegation and
  accepts it only if the real signed-in user is its assistant, it is active, neither account is locked and the flag is
  on. The effective level is the lower of the delegation level and the instance maximum. Nothing is cached.
- **Rationale**: Removal, level changes and the kill switch apply on the next request (FR-013, FR-055, FR-057). A
  forged or copied cookie grants nothing, and signing in as someone else makes it inert.
- **Alternatives**: Level in the JWT, as in the PRD (stale because of F1; needs a re-sign to change). A server-side
  session table (the same lookup, plus rows to clean up).

### D2. `getServerSession` keeps returning the real user

- **Decision**: Acting-as is applied only in `isAuthed` (tRPC), in a helper used by permitted pages, and in three REST
  routes: conflict calendars, cancel, and book (reschedules only).
- **Rationale**: Code that is unaware of the feature works on the assistant's own account, so new code is safe by
  default (FR-027, FR-028). This also keeps impersonation and "whose identity counts" questions simple (FR-023).
- **Alternatives**: Swap inside `getServerSession` (unsafe because of F2).

### D3. Access levels: metadata on each procedure, refused when absent

- **Decision**: Add typed tRPC `meta`. A procedure is usable while acting-as only if it declares
  `assistantAccess: { level }`, or `"self"` when it always runs as the assistant. Everything else returns `FORBIDDEN`.
  Every permitted mutation must also declare the activity it records. A test walks the whole router and compares it
  with a reviewed list.
- **Rationale**: One enforcement point, new functions are refused automatically, and the check does not depend on
  paths (F3).
- **Alternatives**: Path allow-list (F3). Checks in each handler (easy to forget). Separate assistant copies of
  every procedure (duplication, and every existing screen would need rewiring).

### D4. Input and output limits inside permitted procedures

- **Decision**: Where a permitted procedure accepts or returns more than the level allows, it gets an explicit input
  guard or output projection, listed in [contracts/acting-as-policy.md](./contracts/acting-as-policy.md). The principal's
  role is forced to `USER`, and team, organization and other-user filters are refused.
- **Rationale**: A level check alone would still let an event-type update change payment apps, or `me.get` return the
  principal's email and 2FA state.

### D5. Inbox actions: own authorization, existing handlers

- **Decision**: Inbox procedures run as the assistant. `AssistantBookingAuthorizer` loads the booking, requires an active
  delegation from its **current organizer**, then calls the existing handler as that organizer with server-built
  input. The client sends a booking uid and action fields only. Series updates are also limited to the organizer's
  own bookings, by adding `userId` to the queries in F8.
- **Rationale**: Existing event-type and payment rules keep applying (FR-022), and the assistant's own account gains no
  new booking access (FR-021).
- **Alternatives**: Extend `BookingAccessService` with delegations (would open every function that uses it, and F6).

### D6. No double processing: a short database claim

- **Decision**: Insert a `BookingActionClaim` row keyed by booking or series before confirming or declining, re-read the
  status, act, then delete the row. A claim older than 2 minutes can be taken over. `confirmHandler` takes the claim for
  **all** callers. All assistant actions take it, and decisions also require `PENDING`.
- **Rationale**: F7 means a status check is not enough, and the principal may be acting at the same moment.
- **Alternatives**: Write the status first (breaks the series logic, which looks for `PENDING`). Hold a row lock during
  calendar calls (long transactions).

### D7. History and activity: one recorder for all three routes

- **Decision**: `AssistantActivityRecorder.run(entry, fn)` writes an `AssistantActivity` row as `STARTED`, runs the action,
  then sets `SUCCEEDED` or `FAILED`. For booking actions it also writes `BookingAudit` directly and synchronously, with the
  assistant as actor and `context.onBehalfOf = { delegationId, principalUuid, route }`. Assistant entries bypass the
  organization and `booking-audit` flag checks; other entries behave as they do today.
- **Rationale**: Meets FR-049 to FR-053 without depending on cron. Writing first means an action cannot go unrecorded.
  Names are stored on the activity row, so they survive account deletion.
- **Scope note**: General booking history for non-assistant actions stays off. The spec requires only assistant actions.
- **Alternatives**: Use the tasker producer (F5, F12). Add audit calls to each handler (many edits, easy to miss one).

### D8. Attribution in emails

- **Decision**: Add an optional, server-only `actedBy { assistantName, principalName, via }` to `CalendarEvent`, shown by the
  shared email layout. Remove it before webhook payloads and calendar descriptions are built. `cancelledBy` and
  `rescheduledBy` are set to the principal's email.
- **Rationale**: FR-051 and F10. Host checks compare these fields with the organizer, so existing rules still work.

### D9. Invitations

- **Decision**: Links carry 32 random bytes, stored only as a SHA-256 hash. The 6-digit code comes from `crypto.randomInt`
  and is stored encrypted, because principals must be able to read it again. Acceptance is a conditional update in a
  transaction that locks the principal's row. A partial unique index allows one active delegation per pair.
- **Rationale**: FR-002, FR-009 and "exactly one succeeds".

### D10. Limits in the database

- **Decision**: Each code attempt first increments a counter on all of that principal's pending invitations, and only then
  compares; a code works only while its counter is 5 or less. Per-user limits (10 failed codes an hour, 20 invitation
  emails a day, 10 samples an hour) use an `AssistantAccessRateEvent` table under a per-user advisory lock.
- **Rationale**: F13. A successful join gives the attempt back to the other invitations. Counting before comparing stops parallel guesses. With 5 tries per code, a guess succeeds at most
  about 1 time in 200,000 per invitation.
- **Accepted risk**: Someone who knows a principal's email can disable their codes. Links keep working, the principal is
  told, and the per-account limit slows it down. The spec requires this cut-off.

### D11. Accept and decline links: signed, stateless, checked live

- **Decision**: The token is `base64url(payload).base64url(HMAC-SHA256)`, holding booking uid, start time, decision,
  delegation id and route. The key is derived with HKDF from `CALENDSO_ENCRYPTION_KEY` for this purpose only. GET renders a
  page. POST re-checks delegation, organizer, status and start time, then decides through D5 and D6.
- **Rationale**: Nothing to store, retry or clean up. Because state is checked live, every case in FR-046 is covered.
- **Alternatives**: Stored one-time tokens (extra table, no gain). Existing links (F18).

### D12. Chat delivery: a new outbound client

- **Decision**: `ChatDeliveryClient` uses `node:http(s)`. For every hop it parses the URL, resolves the name once, checks
  **all** resolved addresses, and connects to a checked address by overriding `lookup`. It re-sends the same POST body for
  up to 3 redirects, times out after 10 seconds and reads at most 4 KB. Rules are in
  [contracts/chat-notifications.md](./contracts/chat-notifications.md).
- **Rationale**: F11. Pinning closes the gap between check and connection.
- **Alternatives**: `fetch` after `validateUrlForSSRF` (rebinding, open on self-hosted). Changing the shared helper (would
  break existing internal webhooks).

### D13. Delivery: immediate first attempt, tasker for retries

- **Decision**: Create a delivery row and a tasker task due in 5 minutes, both holding ids only, then try at once without
  blocking the response (`waitUntil`, as in `next-auth-options.ts`). Attempts at about 0, 5 and 10 minutes claim the row
  first and re-check delegation, preferences and booking state. A unique key prevents duplicates.
- **Rationale**: Cron alone cannot reliably meet SC-008. F12 rules out relying on the tasker for claims.
- **Triggers**: `BookingEventHandlerService` (created, rescheduled), `handleBookingRequested` (paid requests), the recurring
  path (once per series), `handleCancelBooking` and `requestRescheduleHandler`.

### D14. Digest

- **Decision**: A cron route runs every 15 minutes and selects assistants whose local time is between 07:00 and 10:00 with
  no run for that local date. A unique `(assistantUserId, localDate)` row is claimed before sending.
- **Rationale**: Covers half-hour time zones, daylight saving and a missed run, without sending twice.

### D15. Locks and deletions

- **Decision**: Foreign keys handle deletion: deleting the principal removes delegations; deleting the assistant clears the
  reference and removes preferences, including the chat address. All three lock sites call `endAllForUser`. If the
  resolver or the digest job finds an active delegation with a locked account, it ends it as well.
- **Rationale**: F15 and FR-015. A lock site added later is still caught, unless the account is unlocked before anyone
  uses the delegation; a test covers the known sites.

### D16. Pages and browser tabs

- **Decision**: `proxy.ts` redirects any page outside a fixed list when the cookie is present, without a database call.
  Each permitted `page.tsx` then checks the level. The browser sends `x-cal-acting-as` with the account the page was
  rendered for; a mismatch with the server state is refused with `CONFLICT`. Switching does a full page load. The caches in
  F4 are bypassed while acting-as, and their keys include the effective user id.
- **Checked (T003)**: Next.js 16.4.3 applies the matcher `has: [{ type: "cookie", key }]` in `proxy.ts`. Requests to `/apps` and to
  a public page reached the proxy with `calcom.acting-as` or `__Secure-calcom.acting-as`, and did not reach it without a cookie or
  with another one. No fallback matcher is needed. The matcher must be a literal, so the names are repeated there and a
  test compares them with the constant. The proxy also reads the session token, without a database call, so that a leftover
  cookie does not redirect someone who is signed out or an admin who impersonates a user.
- **Rationale**: FR-024 to FR-026 and FR-031. Repository rules place permission checks in `page.tsx`, not layouts.

### D17. Calendar tab and busy times

- **Decision**: A new procedure calls the same service as the troubleshooter, then builds a new object holding only start
  and end for busy blocks, plus uid and title for the principal's own Cal.diy bookings. The troubleshooter page is not
  available while acting-as; the Calendar tab replaces it.
- **Rationale**: FR-030. Building the output from an allowed list cannot leak a field added later.

### D18. Data stored where, and new dependencies

- **Decision**: A single-row `AssistantAccessSettings` table holds instance limits. Chat addresses use `symmetricEncrypt`
  with `CALENDSO_ENCRYPTION_KEY`. No new npm packages.
- **Rationale**: Every instance already has that key; the newer keyring needs extra variables. `ipaddr.js` is already used.

## Smaller choices made without a reviewer

- An assistant who is also an **attendee** of the booking is treated as the attendee on the manage pages, unless acting-as.
- `Declined` requests do not trigger chat messages; the spec lists new request, cancellation and reschedule only.
- Assistants also receive messages about changes they made themselves, because channels may be shared.
- An allowed chat server without a port covers ports 80 and 443 only. Mattermost on 8065 is listed as `chat.firm.local:8065`.
- The instance's own host is recognised by loopback, its network interfaces and the `WEBAPP_URL` hostname. A chat server that
  shares a reverse-proxy IP address with Cal.diy under a different name still works.
- When the maximum number of assistants is lowered, acceptance is blocked once **active** assistants reach it.
- Assigning the default schedule to many event types changes event types, so it needs Full.

Added during implementation:

- **Requests**: `NEW_REQUEST` is sent only while a booking is `PENDING`. A paid request is announced after payment. A series
  causes one message, and its Accept and Decline links apply to the whole series.
- Asking an attendee to reschedule cancels the booking, so assistants receive it as a cancellation.
- Assistants can cancel a pending request as well as decline it, as principals can.
- Answers to the built-in questions (such as notes and phone number) are never in notifications, even if marked for it.
- The page behind an Accept or Decline link says that the link no longer works while the flag is off, instead of "not found",
  because people arrive there from old messages.
- **Digest**: sent between 7:00 and 9:59 in the assistant's time zone, so that a missed cron run or a failed email is caught up the
  same morning. "Changes" are cancellations and new or moved confirmed bookings since the last run. Each section has at most 50 entries.
- **Calendar tab**: working hours are the free hours of each day of the shown week, including overrides and out-of-office. Busy times
  include Cal.diy bookings. The times are in the principal's time zone, which the tab names. Small screens show a list of days,
  because the weekly view does not support them.
- **Acting-as**: `me.get` returns neutral values for fields outside the projection, because the interface expects them. Private links
  and prices are left out of event types. Payment pages of attendees stay available, and video pages are sent back.
- The conflict calendar list includes each calendar's `externalId`, which is needed to switch it. For some providers this is an
  email address of the calendar.
- **Metrics**: inbox actions are averaged over days on which an assistant did something; "from chat" counts the route `CHAT`;
  weeks start on Monday, UTC. The admin page shows 12 weeks.
- The activity list links each booking to its history page, so principals can read it without the `booking-audit` and
  `bookings-v3` flags.
- `errorConversionMiddleware` never converted anything, because tRPC returns errors of later steps instead of throwing them. So
  every `ErrorWithCode` reached clients as an internal error. It was fixed for all routers.
- `ipaddr.js`, which `packages/lib` already uses, was added to `packages/features` to classify addresses.
- Several tests named `*.test.ts` in tasks.md are `*.integration-test.ts`, because they need the database.

## Existing problems found on the way

| Problem | Handling |
|---|---|
| F8, unscoped series updates | Fixed here for everyone; FR-020 needs it. |
| F7, double confirmation | Fixed here for everyone through the claim. |
| F6, permission stub always true | Not fixed here. Assistant code avoids it. **Needs its own security issue.** |
| F9, no access check for cancel by uid and host no-show | Not changed for current callers. Assistant routes check access. Report separately. |

### For a maintainer: two reports to file privately

Both problems exist without Assistant Access and are not changed by it. Please file them as private security issues.

**1. Booking permission checks always pass (F6)**

- **Where**: `packages/features/bookings/services/BookingAccessService.ts`, through the stubbed `PermissionCheckService`, whose
  permission checks always return `true`.
- **Effect**: any signed-in user passes the access check for a booking of a team event type, or whose organizer belongs to a team.
  Callers of the service that load or change a booking by its uid are affected.
- **Limits**: the uid has to be known. Instances without teams are not affected, because the check then compares the organizer.
- **Suggested fix**: replace the stub by a membership check: the user must be the organizer or an admin or owner of the event type's
  team. Add a test in which a stranger is refused for a team booking.
- **In this feature**: assistants are checked by `AssistantBookingAuthorizer`, which only accepts bookings organized by the principal.

**2. Cancelling and host no-show without an access check (F9)**

- **Where**: `packages/features/bookings/lib/handleCancelBooking.ts` (reached through `/api/cancel`), `RegularBookingService.ts` and
  `packages/features/handleMarkNoShow.ts`.
- **Effect**: anyone who knows a booking's uid can cancel it, and the caller chooses the values of `cancelledBy` and `rescheduledBy`, which
  are shown on the booking page and stored. So a cancellation can be attributed to someone else. Marking the host as absent does
  not check that the caller is the host.
- **Limits**: the uid is random, but it is part of links in emails, calendar events and webhooks. Cancelling with the uid is intended for
  attendees, who have no account; the missing part is that the server does not find out who is acting.
- **Suggested fix**: derive `cancelledBy` and `rescheduledBy` on the server from the session or a seat reference, and ignore or refuse the
  values from the client. Require the organizer, a host or a team admin for host no-show.
- **In this feature**: assistant routes check access and set these values themselves, and never put the assistant's address in them.

## Checks to run first

1. tRPC `11.0.0-next-beta.222` passes `meta` to a middleware defined on a base procedure, for HTTP and server callers.
2. Next `16.4.3` applies `has: [{ type: "cookie" }]` in the `proxy.ts` matcher.
3. Current vendor formats for Slack, Google Chat, Teams, Mattermost, Rocket.Chat and Zulip webhooks. The payload rules were
   written from general knowledge, not checked against vendor documentation.

### Results

**Baseline (T001)**, before any change: the type check passes. The unit tests have 10 failures, all in
`apps/web/app/api/webhooks/calendar-subscription/[provider]/__tests__/route.test.ts`. The integration test
`getEventTypesFromGroup.integration-test.ts` fails without seeded data.

**1. `meta` in a middleware (T002)**: works for HTTP and server callers.

**2. Cookie matcher (T003)**: works; see D16.

**3. Webhook formats (T004)**: compared with the vendors' documentation, and the table in
[chat-notifications.md](./contracts/chat-notifications.md#adapters) was corrected. No message was sent to a real workspace.

| Product | Source | What it settled |
|---|---|---|
| Slack | [Incoming webhooks](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks) | `text` beside `blocks` is used for notifications; success is `200 ok`; errors are 400, 403 and 404, which are not retried |
| Google Chat | [Webhooks](https://developers.google.com/workspace/chat/quickstart/webhooks), [cards](https://developers.google.com/workspace/chat/api/reference/rest/v1/cards) | `cardsV2`; limited HTML in text; about one request per second and space, so 429 is retried |
| Microsoft Teams | [Webhooks and connectors](https://learn.microsoft.com/microsoftteams/platform/webhooks-and-connectors/how-to/connectors-using) | Adaptive Card in a `message`; 28 KB limit; Workflows addresses replace the retired connectors and accept the same format |
| Mattermost | [Attachments](https://developers.mattermost.com/integrate/reference/message-attachments), [incoming webhooks](https://developers.mattermost.com/integrate/webhooks/incoming/) | Attachment `fields` accept Markdown, and mentions in them notify people, so they are broken up |
| Rocket.Chat | [Integrations](https://docs.rocket.chat/docs/integrations) | `text` with `attachments`, similar to Mattermost |
| Zulip | [Slack-compatible webhook](https://zulip.com/integrations/slack_incoming) and its source (`zerver/webhooks/slack_incoming/view.py`, `zerver/data_import/slack_message_conversion.py`) | `actions` blocks are dropped, and Slack formatting is converted even inside addresses, which broke signed links |
