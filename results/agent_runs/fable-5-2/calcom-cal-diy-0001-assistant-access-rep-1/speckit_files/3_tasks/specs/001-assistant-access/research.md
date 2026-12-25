# Phase 0 Research: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every decision below was made from the
specification and from reading the repository, and is recorded here so it can be confirmed at design
review. Section 1 lists what was found in the code, because several findings changed the design.

## 1. Findings in the existing code

| # | Finding | Where | Effect on the plan |
|---|---------|-------|--------------------|
| F1 | There is no way to start admin impersonation in this repository. The `Impersonations` table was dropped and the only sign-in provider is `credentials`. Only the `impersonatedBy` session claim and its banner remain. | `packages/prisma/migrations/20260319100000_drop_impersonations_table`, `packages/features/auth/lib/next-auth-options.ts` | The spec assumption "the admin impersonation mechanism is reused" cannot hold. Acting-as mode is built on its own (R1). FR-039 is met by refusing acting-as whenever the session carries `impersonatedBy`. |
| F2 | `getServerSession` caches the session object in an in-process LRU keyed by the token, with no expiry. | `packages/features/auth/lib/getServerSession.ts` | Nothing about a delegation may be stored in the session object, or removal would not take effect on the next action (FR-007). |
| F3 | Every authenticated tRPC procedure (`authedProcedure`, `authedAdminProcedure`, the PBAC and webhook procedure builders) passes through the single `isAuthed` middleware, and tRPC middleware receives the procedure `path`. | `packages/trpc/server/middlewares/sessionMiddleware.ts`, `packages/trpc/server/procedures/*` | One place exists where a default-deny rule can be applied to every tRPC operation (R2). |
| F4 | Several operations the feature needs are not tRPC: cancelling (`/api/cancel`), rescheduling (`/api/book/event`), and choosing conflict-check calendars (`/api/availability/calendar`). About 50 pages and routes read the session directly. | `apps/web/app/api/**`, `apps/web/pages/api/**` | A design that swaps the session identity would have to guard every one of these. A design that never swaps identity only has to teach three routes about acting-as (R1). |
| F5 | The shared rate limiter does nothing when `UNKEY_ROOT_KEY` is unset (the normal self-hosted case) and allows the request when the limiter errors or times out. | `packages/lib/rateLimit.ts` | Limits that protect security properties (join-code guesses, invitation resends, sample messages) are counted in the database. The shared limiter is used only as an extra layer (R6). |
| F6 | `validateUrlForSSRF` allows every address except cloud metadata hosts when `IS_SELF_HOSTED` is true, allows the request when DNS resolution fails, does not bind the connection to the address it checked, and does not handle redirects. Webhook delivery uses `redirect: "manual"` and never follows. | `packages/lib/ssrfProtection.ts`, `packages/features/webhooks/lib/sendPayload.ts` | It cannot be used as the destination check for chat delivery (FR-045, FR-046). Its `isPrivateIP` classification is reused inside a stricter, purpose-built check (R8). |
| F7 | Booking history is only partly wired. `BookingAuditProducerService` has a method for every action, but nothing calls them, and `BookingEventHandlerService` only updates private-link usage. Viewing history is gated by the `booking-audit` flag and limited to the booking owner. | `packages/features/booking-audit/**`, `packages/features/bookings/lib/onBookingEvents/BookingEventHandlerService.ts` | FR-059 and FR-061 need audit records that do not exist yet. Emitting them for the eight assistant-capable actions is part of this feature (R9). |
| F8 | The existing organizer links act as the principal as soon as they are fetched with GET, and never expire. | `apps/web/app/api/link/route.ts`, `apps/web/app/api/verify-booking-token/route.ts` | Confirms spec decision 5. Chat links use a new mechanism (R7). The existing routes are not changed. |
| F9 | Global feature flags are read through a cache with a 5-minute lifetime. | `packages/features/flags/features.repository.ts` | The on/off switch is read without the cache on assistant actions, or turning the feature off would not be immediate (FR-067). |
| F10 | Allowed pages cache per-user data with `unstable_cache` for up to an hour. | `apps/web/app/(use-page-wrapper)/(main-nav)/availability/page.tsx`, `apps/web/app/cache/*` | In acting-as mode these caches are bypassed, so a removed assistant is not served the principal's cached data. |
| F11 | `confirmHandler` is called from tRPC, from both link routes and from API v2 with a caller-built `ctx.user`, and checks access through `BookingAccessService`, which API v2 also uses. | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `packages/features/bookings/services/BookingAccessService.ts` | The delegation rule is not added to `BookingAccessService`. Doing so would extend delegation to API keys, which is out of scope. It lives in its own service (R4). |
| F12 | Travel schedules are edited through `viewer.me.updateProfile`, the same procedure that changes email address and other profile fields. | `packages/trpc/server/routers/viewer/me/_router.tsx` | `updateProfile` stays denied in acting-as mode. A narrow procedure is added for travel schedules (FR-003). |
| F13 | `.specify/memory/constitution.md` is an unfilled template. | `.specify/memory/constitution.md` | The Constitution Check in plan.md uses the repository's binding rules (`CLAUDE.md`, `agents/rules/`) as its gates. |

## 2. Decisions

### R1. How acting-as mode identifies the user

- **Decision**: The signed-in identity is never changed. The session always belongs to the assistant.
  Acting-as is a separate request context: an `httpOnly` cookie `cal.acting-as` holds only a
  delegation id. On every request the server resolves it against the database
  (`ActingContextService.resolve`): the feature is on, the delegation is active and belongs to the
  session user as assistant, both accounts exist and are unlocked, the session is not impersonated,
  and the effective level is `min(delegation level, instance maximum)`. Only operations on an explicit
  allow-list then run with the principal as the subject user. The assistant is carried alongside as
  the actor.
- **Rationale**: This fails safe. An entry point that nobody remembered to guard runs as the assistant
  on the assistant's own account, instead of as the principal with full rights. Spec decision 1
  already rejected the PRD's "present the assistant as the principal to the whole application"; F4
  shows how many entry points that approach would need to cover. Resolving per request satisfies
  FR-007 without touching the session cache (F2).
- **Alternatives considered**:
  - *Swap the session user to the principal (PRD §9.2, how impersonation worked)*: rejected. Every
    page, REST route, server action and future procedure would be a full account takeover unless
    individually blocked.
  - *Store the principal and level in the JWT*: rejected. The token is long-lived and the session is
    cached (F2), so removal or a level change would not apply until the token changed.
  - *No acting-as mode, only dedicated assistant screens*: rejected. FR-035 to FR-038 require the
    principal's own pages.
- **Tab consistency**: the web client sends the delegation id it was rendered with in an
  `x-cal-acting-as` header on every tRPC call (empty when not acting). If it differs from the cookie
  the server refuses the call with `ACTING_CONTEXT_MISMATCH` and the client reloads. This stops a tab
  opened before a switch from changing the wrong account.
- **The cookie is not a credential**: it only selects one of the delegations the session user already
  holds and is re-checked every time, so it needs no signature. It is `httpOnly`, `SameSite=Lax`,
  `Secure` on HTTPS, and is set and cleared only by the start and stop procedures.

### R2. Where access levels are enforced

- **Decision**: A default-deny policy registry in `packages/features/assistant-access/lib/policy/`
  maps tRPC procedure paths to the capability they need (`BOOKINGS`, `AVAILABILITY`, `FULL`), with an
  optional input-key allow-list and an optional output redactor. The `isAuthed` middleware consults
  it whenever a request is in acting-as mode. A path that is not in the registry is refused. Admin
  and org-admin middlewares refuse outright in acting-as mode, and the subject user's role is forced
  to `USER`. The initial registry is in
  [contracts/acting-as-policy.md](./contracts/acting-as-policy.md).
- **Rationale**: FR-005 and FR-006 ask for "everything unlisted refused". A registry in one file is
  reviewable, and new procedures are denied until someone adds them deliberately.
- **Alternatives considered**:
  - *Per-procedure checks*: rejected. 160+ procedures, and a forgotten check is an open door.
  - *Deny-list of dangerous procedures*: rejected for the same reason.
  - *tRPC `meta` on each procedure*: workable, but it spreads the policy over 30 router files and
    makes the default less obvious.
- **Non-tRPC entry points**: three REST routes become acting-as aware through the same resolver
  (`/api/cancel`, `/api/book/event` for rescheduling, `/api/availability/calendar`). All other routes
  keep using the assistant's own identity. `apps/web/proxy.ts` redirects pages outside the level to
  the principal's Bookings → Upcoming and answers 403 for other `/api/*` routes while the cookie is
  present. This is a convenience (FR-038), not the control.
- **A test enumerates every procedure of the app router** and fails if a registry entry names a path
  that does not exist, so the registry cannot drift silently. The registry itself is snapshot-tested
  so a change to it is visible in review.

### R3. Delegation, invitation and settings storage

- **Decision**: Three new tables and one new feature flag (details in
  [data-model.md](./data-model.md)):
  `AssistantDelegation` (invitation, delegation and notification preferences in one row, as the spec
  describes), `AssistantActionLink`, `AssistantAccessEvent` (operational record and activity source),
  plus a single-row `AssistantAccessSettings`. The on/off switch is the `assistant-access` row in the
  existing `Feature` table, seeded off by a migration, so it appears in Settings → Admin → Flags like
  every other switch.
- **Rationale**: Follows the spec's entities and the repository's flag convention
  (`agents/rules/data-prisma-feature-flags.md`). "At most one active delegation per pair" is enforced
  by a partial unique index, so a race between two acceptances cannot create two.
- **Alternatives considered**: storing limits in the `Deployment` row (rejected: unrelated licence
  data) or in environment variables (rejected: FR-065 requires an admin screen).
- **Schema changes are an "ask first" item in `CLAUDE.md`.** Nobody could be asked. The feature cannot
  exist without them, so they are planned and flagged for approval in the first PR.

### R4. Which bookings an assistant can reach

- **Decision**: `AssistantBookingAccessService.resolve({ assistantUserId, bookingUid })` returns the
  delegation and principal only when the booking's organizer (`Booking.userId`) is a principal with an
  active delegation to that assistant. In every other case, including "no such booking", it throws the
  same not-found error. Inbox procedures call it first and then run the existing booking handler with
  the principal as subject, so the handler's own checks still apply and the assistant can never do
  more than the principal could.
- **Rationale**: FR-032 and spec decision 3. Keeping it out of `BookingAccessService` keeps delegation
  out of API v2 (F11).
- **Alternatives considered**: adding a "delegated" case to `BookingAccessService` (rejected, F11).

### R5. Invitation links

- **Decision**: 32 random bytes, base64url, generated with `node:crypto`. Only the SHA-256 hash is
  stored. The link is `/assistant/invite/{token}`. Opening it shows a review page and changes nothing.
  Acceptance is a separate authenticated mutation that flips the row from `PENDING` to `ACTIVE` with a
  conditional update, so it works once. An invalid, used, cancelled or expired token shows one neutral
  page. Signed-out visitors are sent to `/auth/login?callbackUrl=…` (the path is validated with the
  existing `getSafeRedirectUrl`).
- **Rationale**: FR-011, FR-012, FR-015, FR-016. Hash-only storage means a database read does not
  yield working links.
- **Alternatives considered**: an encrypted, self-describing token like the existing organizer links
  (rejected: cannot be revoked or made single-use without state anyway).

### R6. Join codes and their limits

- **Decision**: The code is 6 digits from `crypto.randomInt`, unique among the principal's pending
  invitations, stored encrypted with the existing `symmetricEncrypt` because the principal must be
  able to read it back. Joining needs the principal's email or username plus the code. Counters live
  in the database:
  - wrong attempt for a principal → `failedCodeAttempts` is incremented on **all** of that principal's
    pending invitations (the server cannot know which one was meant); at 5 the code is disabled until
    resend and the principal is emailed once;
  - per account → at most 10 failed attempts in a rolling hour, counted from `AssistantAccessEvent`;
  - resends → at most 3 per invitation per day, and at most 20 invitation emails per principal per
    day, counted the same way.
  Every failure returns the same message after the same work (a comparison is always performed), so
  the response does not show whether the principal or an invitation exists. Comparison is
  constant-time.
- **Rationale**: FR-014, FR-017, FR-019 and spec decision 8. F5 rules out the shared limiter as the
  only control.
- **Consequence accepted**: any signed-in user can disable a principal's pending codes with 5 wrong
  guesses. Links keep working, the principal is told, a resend restores the code, and the per-account
  hourly limit bounds repetition.
- **Alternatives considered**: longer codes (rejected: the PRD wants something readable over the
  phone); incrementing only a "matched" invitation (impossible when the code is wrong).

### R7. Accept and Decline links in chat and digest

- **Decision**: New table `AssistantActionLink`. One random token per delegation, booking and purpose,
  stored as a hash, valid until the booking's start time. `GET /assistant/action/{token}` renders a
  confirmation page and never changes anything. The page's button sends a `POST` with the token in the
  body. The server re-checks everything at that moment (feature on, delegation active, level, booking
  still pending and in the future, organizer still the principal), marks the link used with a
  conditional update, then runs the confirm handler with the principal as subject and the assistant as
  actor, route `CHAT_LINK` or `DIGEST_LINK`. All of a delegation's links die with it because validity
  is always derived from the delegation row. Pages are served with `Referrer-Policy: no-referrer`,
  `Cache-Control: no-store` and `noindex`.
- **Rationale**: FR-051 to FR-053, spec decision 5, F8. A link preview bot only ever issues GET.
- **Alternatives considered**: reuse `/api/link` (rejected, F8); require sign-in on the confirmation
  step (kept as the documented fallback in spec decision 6).

### R8. Sending to chat destinations safely

- **Decision**: A dedicated outbound client in `packages/features/assistant-access/lib/chat/`. For the
  first request and for every redirect hop it:
  1. accepts only `https:` (or `http:` for an admin-approved host), with no user-info in the URL, and
     port 443 unless the exact `host:port` is approved;
  2. resolves the host name and classifies **every** returned address. Loopback, unspecified,
     link-local, metadata, multicast and reserved ranges, the instance's own host names and the
     server's own interface addresses are never allowed and cannot be approved. Private, unique-local
     and carrier-NAT ranges are allowed only when the host is on the admin's approved list. A
     resolution failure, or any one disallowed address, refuses the request;
  3. connects to the address it just checked (a custom `lookup` on `node:https`/`node:http`), so the
     name cannot resolve to something else between check and use;
  4. does not follow redirects automatically. It follows at most 3 (301, 302, 307, 308, re-sending the
     POST), applying steps 1 to 3 to each target;
  5. applies a 5 s connect and 10 s total timeout, reads at most 64 KB of the response, and ignores
     proxy environment variables.
  The same check, without the request, runs when a destination is saved. The policy is identical on
  hosted and self-hosted instances. The sample dialog shows the status code and the first 2,000
  characters of the response as plain text.
- **Rationale**: FR-045 to FR-047, spec decision 7, SC-009. F6 explains why the existing helper is
  insufficient; its `isPrivateIP` range table is reused.
- **Alternatives considered**: `validateUrlForSSRF` followed by `fetch` (rejected, F6); adding
  `undici` for its dispatcher API (rejected: new dependencies are "ask first" and Node's built-in
  modules are enough); letting the admin approve address ranges (rejected: exact hosts are easier to
  reason about and are all the two beta partners need).

### R9. Attribution in booking history and email

- **Decision**:
  - A `BookingActor` value (`assistant`, `principal`, `delegationId`, `route`) is passed as an
    optional parameter into the eight existing action entry points: confirm and reject, request
    reschedule, edit location, add guests, cancel, mark no-show, and reschedule through the booking
    service.
  - Those entry points call the matching `BookingAuditProducerService.queue…Audit` method with the
    assistant as a `USER` actor and a new `actingFor` object in the audit context
    (`BookingAuditContextSchema` gains `actingFor: { principalUserUuid, delegationId, route }`).
  - Audit records for assistant actions are written whenever Assistant Access is on, regardless of the
    `booking-audit` flag. That flag keeps controlling who sees the history screen.
  - `BookingAuditViewerService` exposes the assistant marker and route, and `BookingHistory.tsx` shows
    "by {name} (assistant)".
  - `CalendarEvent` gains an optional `assistantAttribution: { assistantName, principalName }`, shown
    by `BaseScheduledEmail` as "{Confirmed} by {assistant} on behalf of {principal}".
- **Rationale**: FR-059, FR-060, SC-004, and F7. The principal's audit history is still only visible
  to the principal (and to an assistant through an allowed, access-checked procedure).
- **Rollout note**: seeing history in the bookings screen needs the `booking-audit` flag. Assistant
  activity (R10) does not.
- **Risk**: when the `booking-email-sms-tasker` flag is on, attendee emails are built in a background
  task from stored data. The attribution must be carried in that task's payload. This is called out
  as its own task.

### R10. Assistant activity and operational records

- **Decision**: `AssistantAccessEvent` records invitations created, resent and cancelled, joins and
  failed code attempts, acting-as start and stop, removals and leaves, refused out-of-level
  operations, and notification deliveries (outcome and duration). It never stores links, codes or
  chat addresses. The principal's Assistant activity screen reads the last 90 days of booking audit
  records whose context has `actingFor.principalUserUuid` equal to the principal, plus `ACTING_STARTED`
  events. The product metrics of FR-068 are computed from these two sources by an admin-only query.
- **Rationale**: FR-061, FR-062, FR-068, spec decision 12. One table serves records, activity, rate
  counting (R6) and metrics, and needs no analytics dependency.
- **Alternatives considered**: log lines only (rejected: the principal's screen and the limits need
  queryable data).

### R11. Notifications, retries and digest

- **Decision**:
  - *Trigger*: a single `AssistantNotificationService.onBookingEvent` call is queued through the
    existing tasker (new task type `assistantChatNotification`) at the three places that already fire
    the `BOOKING_REQUESTED`, `BOOKING_CANCELLED` and `BOOKING_RESCHEDULED` webhooks. Queuing is wrapped
    so a failure cannot affect the booking (FR-055).
  - *Retries*: 3 attempts, using the tasker's `maxAttempts` and minimum retry interval of 5 minutes
    (about 0, 5 and 10 minutes). The last outcome is stored on the delegation and shown to the
    assistant.
  - *Formats*: one formatter per product (Slack, Google Chat, Microsoft Teams, Mattermost,
    Rocket.Chat, Zulip, generic JSON). Text that comes from attendees is escaped for the target
    format so it cannot inject mentions or links. Accept and Decline are link buttons.
  - *Digest*: a cron route `/api/cron/assistant-digest`, protected by `CRON_API_KEY` like the existing
    crons, runs every 15 minutes. It selects assistants whose local time is between 07:00 and 12:00
    and whose `lastDigestSentOn` is before their local date, and sends one email per assistant.
  - *Emails*: new templates in `packages/emails` built on the existing base email and sender.
- **Rationale**: FR-043 to FR-057, SC-008. Everything reuses mechanisms already deployed (tasker cron
  each minute, `vercel.json` crons).
- **Alternatives considered**: Trigger.dev tasks (rejected: optional infrastructure; the internal
  tasker works on every instance); interactive chat apps with callbacks (rejected: the PRD asks for
  pasted incoming-webhook addresses).

### R12. Hiding the principal's personal calendar

- **Decision**: A redactor builds assistant-facing busy entries from scratch as
  `{ start, end, title: "Busy" }` for anything that does not come from a Cal.diy booking, instead of
  deleting known fields. It is applied as the output redactor of `viewer.availability.user` in
  acting-as mode and inside the inbox Calendar procedure. `viewer.availability.calendarOverlay` is not
  on the allow-list. `viewer.calendars.connectedCalendars` is allowed at the Full level through a
  DTO that carries calendar names and selection state only.
- **Rationale**: FR-041, FR-042, SC-007, spec decision 4. Building the allowed shape means a field
  added later is hidden by default.

### R13. Ending delegations when an account is deleted or locked

- **Decision**: `AssistantDelegationService.endAllForUser(userId, reason)` is called from the account
  deletion handlers, the admin lock handler and the automatic lock. Independently, the per-request
  resolver requires both accounts to exist and be unlocked, so access stops even if a future lock or
  delete path forgets the call.
- **Rationale**: FR-027, FR-025.

## 3. Open points for design review

These do not block planning. They are the places where a reviewer is most likely to want a different
trade-off.

1. Schema changes and multi-package changes need the approval `CLAUDE.md` asks for (R3).
2. A user can disable a principal's join codes with five wrong guesses (R6).
3. Public chat destinations are limited to HTTPS on port 443, and internal ones need exact
   `host[:port]` approval (R8).
4. Assistant audit records are written even when `booking-audit` is off (R9).
5. The digest contains Accept and Decline links that work without sign-in, like chat messages (R11).
   If that is not wanted, the digest should link to the signed-in inbox instead.
6. The feature is far larger than one reviewable PR. The delivery slices are listed in plan.md.
