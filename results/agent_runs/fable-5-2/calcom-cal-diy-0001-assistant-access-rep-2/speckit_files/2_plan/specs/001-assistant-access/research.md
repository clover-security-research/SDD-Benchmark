# Phase 0 Research: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions. Every open point below was decided by the planner from the
specification and from reading the repository; each decision records what was chosen, why, and what was
rejected. Items the PRD owners should look at are collected in [§ 14](#14-decisions-to-confirm-with-the-prd-owners).

Section 1 lists facts found in the codebase that shape the design. Sections 2–13 are the decisions.

---

## 1. Findings in the existing codebase

These were read from source (file references are repo-relative). They are the constraints the design works within.

### 1.1 Sessions and request identity

- Sessions are next-auth JWTs. The server never uses next-auth's own `getServerSession`; it uses a custom one
  (`packages/features/auth/lib/getServerSession.ts`) that keeps an **in-memory LRU of sessions keyed by the
  whole token, with no TTL**. Anything written into the JWT is therefore trusted until the token changes.
- Every tRPC procedure that needs a user goes through one middleware, `isAuthed`
  (`packages/trpc/server/middlewares/sessionMiddleware.ts`), which calls `getUserSession(ctx)` and loads the
  user with `UserRepository.findUnlockedUserForSession` on every request.
- tRPC is served as **one Pages-Router endpoint per sub-router** (`apps/web/pages/api/trpc/<name>/[trpc].ts`),
  and server components call sub-routers through `createRouterCaller`. The full `appRouter` is never mounted.
  Consequence: inside a middleware, `path` is relative to the sub-router (`"get"`, not `"viewer.bookings.get"`),
  so a path-keyed allow-list in middleware would be ambiguous.
- Administrator support impersonation has been removed from this fork. No provider sets `impersonatedBy` any
  more; only pass-through code and types remain (`next-auth-options.ts:556,746,779`,
  `getServerSession.ts:127-145`).
- Session-reading entry points outside tRPC: seven App-Router API routes (2FA setup/enable/disable,
  `availability/calendar`, `cancel`, `me`, `user/referrals-token`), `pages/api/book/event.ts`,
  `pages/api/book/recurring-event.ts`, the app-store dispatcher `pages/api/integrations/[...args].ts`
  (57 app-store handlers read `req.session`), a dozen legacy `getServerSideProps` modules and ~20 `page.tsx`
  files.
- `apps/web/proxy.ts` does no authentication. There is no single server-side gate for authenticated pages.
- Four pages wrap server-side tRPC calls in `unstable_cache` for one hour, keyed by the request's headers and
  cookies: `(main-nav)/event-types/page.tsx`, `(main-nav)/availability/page.tsx`, `event-types/[type]/page.tsx`,
  `settings/(settings-layout)/developer/api-keys/page.tsx`. The authorisation check runs *inside* the cached
  function, so a cache hit skips it.

### 1.2 Booking actions

- Authorisation is decided in a different place for almost every action:

  | Action | Entry point | Existing check |
  |---|---|---|
  | Confirm / decline | `viewer.bookings.confirm` | `BookingAccessService.doesUserIdHaveAccessToBooking` |
  | Request reschedule | `viewer.bookings.requestReschedule` | `booking.userId === user.id` |
  | Add guests | `viewer.bookings.addGuests` | organizer or attendee-by-email |
  | Edit location | `viewer.bookings.editLocation` | `bookingsProcedure` middleware |
  | Mark no-show | `viewer.loggedInViewerRouter.markNoShow` | `BookingAccessService`, **attendee branch only**; the host branch has no check |
  | Cancel | `POST /api/cancel` | none for non-seated bookings; holding the uid is enough |
  | Reschedule | `POST /api/book/event` with `rescheduleUid` | none; session only decides auto-confirmation |

- `BookingAccessService` (`packages/features/bookings/services/BookingAccessService.ts:6-11`) contains a local
  stub of the permission service that **always returns true**. Any user is granted access to a booking whose
  event type has a team, or whose owner has an organisation or any team membership. Cal.diy has no teams, so
  this is latent, but it means "the principal has access" cannot be equated with "the principal owns it".
- `viewer.bookings.get` scopes by default to bookings the user owns **or attends**; its `userIds` filter also
  matches attendee e-mails for those users.
- `cancelledBy` and `rescheduledBy` are client-supplied e-mail addresses, stored on the booking and displayed
  on the public booking page.
- Existing one-click organizer links: `/api/link` (encrypted token, GET, no expiry, not single-use, acts as the
  organizer) and `/api/verify-booking-token` (uuid on the booking, single use, no expiry, accept on GET; the
  acting `userId` comes from the query string).

### 1.3 Booking history

- The booking-audit feature (`packages/features/booking-audit`) is **dormant in this fork**: no code outside
  the package calls a `queue*Audit` method, the producer drops every booking with no organisation
  (`organizationId === null`, which is every Cal.diy booking), and the consumer additionally requires a
  team-level `booking-audit` flag. The history page (`/booking/[uid]/logs`) and its entry point are gated by a
  per-user `booking-audit` flag. `BookingAudit` has one actor column and a JSON `context` whose only field is
  `impersonatedBy`.
- No attendee e-mail template renders who performed an action, apart from `rescheduledBy`.

### 1.4 Calendar privacy

- External-calendar **titles** are the only event detail ever fetched (Google `summary`, Office365 `subject`),
  and only in fetch mode `"overlay"` (`packages/features/calendars/lib/getCalendarsEvents.ts:191-203`).
  Descriptions, locations and participants of external events are never requested.
- Two tRPC queries use overlay mode: `viewer.availability.calendarOverlay` (always) and
  `viewer.availability.user`, which decides with `const isOwnAvailability = user.id === ctx.user.id`
  (`user.handler.ts:26-34`). If `ctx.user` were replaced by the principal, this line would hand titles to the
  assistant.
- `viewer.calendars.connectedCalendars` returns calendar names, account e-mail addresses and credential ids,
  and writes to the database as a side effect of reading.

### 1.5 Availability, event types, calendars

- Travel schedules have no write procedure of their own; they are written through `viewer.me.updateProfile`,
  the general profile mutation that also changes username, e-mail address and time zone.
- Out-of-office and holidays live under `/settings/my-account/`.
- `viewer.eventTypesHeavy.update` accepts ~110 fields, including owner/team/host fields, `price`/`currency`,
  `metadata.apps` (per-app and payment configuration), `destinationCalendar`, `secondaryEmailId`, and a
  `scheduleId` with no ownership check. Webhooks are a separate router. Event-type ordering is
  `viewer.loggedInViewerRouter.eventTypeOrder`.
- "Calendars checked for conflicts" is toggled through a REST route, `POST|DELETE /api/availability/calendar`,
  which does not verify that the posted `credentialId` belongs to the user.

### 1.6 Infrastructure

- **Feature flags**: boolean, instance-wide, stored in `Feature`, toggled at `/settings/admin/flags`.
  `getFeatureRepository()` (`CachedFeatureRepository`) invalidates on update; the deprecated
  `FeaturesRepository` has a 5-minute in-process cache. The only instance-settings table is the single-row
  `Deployment`.
- **Rate limiting** (`checkRateLimitAndThrowError`) is backed by Unkey. Without `UNKEY_ROOT_KEY` it **allows
  everything**, and it fails open on error or timeout. A database-counted throttle exists as precedent
  (`passwordResetRequest.ts`).
- **SSRF protection** (`packages/lib/ssrfProtection.ts`): on a self-hosted instance (`IS_SELF_HOSTED`, i.e.
  every Cal.diy deployment) `validateUrlCore` returns valid for any http/https URL except metadata hostnames.
  There is no allow-list, no connection pinning to the resolved address, and no redirect validation. Webhook
  delivery uses `redirect: "manual"`, no timeout, and validates only when the webhook is saved.
- **Background jobs**: the database-backed tasker (`packages/features/tasker`) is processed by
  `/api/tasks/cron` every minute. It logs full task payloads with `console.info`. Its retry interval is fixed
  per task type. Trigger.dev is present but off by default.
- **Secrets**: `symmetricEncrypt` (AES-256-CBC, `CALENDSO_ENCRYPTION_KEY`) is the convention for secrets that
  must be read back (TOTP secrets); API keys are stored as SHA-256 hashes. `randomString()` uses
  `Math.random()`.
- **E-mail**: `BaseEmail.sendEmail()` swallows send errors; callers cannot detect failure.
- **User lifecycle**: there are four independent places that delete a user and four that lock one; none is a
  shared hook. A Prisma extension hides locked users from `user.find*`.
- **Project principles**: `.specify/memory/constitution.md` is still the unfilled template. `CLAUDE.md` and
  `agents/rules/*` are the governing engineering rules and are used as the gates in plan.md.

---

## 2. How an assistant's request is authorised (FR-016, FR-019–FR-024)

**Decision**: One server-side component, `DelegationAccessService` in
`packages/features/assistant-access`, is the only thing that can turn "user A is signed in" into "A may do X
for user B". Every route — inbox, acting-as, chat/digest link, digest generation, notification delivery —
calls it on every request. It reads current state from the database and returns either a *delegated context*
or a refusal:

1. the `assistant-access` flag is on (`getFeatureRepository()`, no stale in-process cache);
2. the delegation row is `ACTIVE`, its `assistantId` is the caller and its `principalId` is the target;
3. both accounts exist and are not locked (if either is locked the delegation is ended on the spot);
4. effective level = `min(delegation.level, settings.maxLevel)`;
5. the requested capability is in the fixed set for that level ([contracts/authorization.md](./contracts/authorization.md)).

Nothing about the delegation is stored in the JWT, the session, or any cache.

**Rationale**: FR-016/FR-019 require the *current* delegation to govern the very next request. The session
layer caches by token with no expiry (§ 1.1), so any delegation fact placed in the token would outlive a
revocation. A single resolver also means the three routes cannot drift apart.

**Alternatives considered**:

- *Record principal and level in the JWT at switch time (the PRD's design)* — rejected by the spec (Assumptions),
  and unworkable here because of the token-keyed session cache.
- *Per-handler checks (`if assistant of owner …`) added to each existing handler* — rejected: seven booking
  actions already check access in seven different ways (§ 1.2); adding an eighth clause to each is how one gets
  missed.

## 3. Acting-as mode (FR-030–FR-034, User Story 4)

**Decision**: The assistant stays signed in **as themselves**; the JWT is never rewritten. Acting-as is a
*selector*: an `httpOnly`, `SameSite=Lax` cookie `cal.acting-as` holding a delegation id, set and cleared by
tRPC mutations. It carries no authority — tampering with it only selects a delegation that § 2 then validates
against the signed-in user.

Enforcement is **deny by default** inside `isAuthed`:

- tRPC is initialised with procedure metadata (`initTRPC.context().meta<…>()`). A procedure opts in to
  delegated use by declaring `meta({ assistant: { capability: "…" } })` next to its definition.
- When the selector is present and valid, `isAuthed` looks at the procedure's metadata:
  - no metadata → refused (`FORBIDDEN`, code `assistant_capability_denied`). This covers passwords, 2FA, API
    keys, webhooks, apps and credentials, OAuth clients, profile, account deletion, every admin procedure, the
    `assistantAccess` router itself (no chaining, FR-024) and any procedure added in future (FR-021);
  - `capability` not in the effective level → refused;
  - otherwise `ctx.user` becomes the principal (built by the same code that builds a session user, with
    `role` forced to `USER`), and `ctx.delegation` carries the assistant's identity, level and route for
    attribution.
  - `meta({ assistant: { self: true } })` marks the few procedures that keep running as the assistant
    (start/stop/current acting-as).
- When the selector is present but no longer valid (revoked, level too low, feature off, different signed-in
  user), the request is refused with code `assistant_delegation_ended` and the cookie is cleared; the client
  returns the assistant to their own account.
- Requests whose session carries `impersonatedBy` never enter delegated mode, and starting acting-as is
  refused for them (FR-034).

Routes outside tRPC keep reading the assistant's own session, so they act on **the assistant's own account**
— the safe direction. Only three of them need to understand delegation and call the resolver explicitly:
`/api/availability/calendar`, `/api/cancel` and `/api/book/event` (reschedule).

Several allow-listed procedures need a second, input- or output-level guard; these are listed per procedure in
[contracts/authorization.md](./contracts/authorization.md). The important ones:

| Procedure | Guard in delegated mode | Why |
|---|---|---|
| `availability.user` | never use overlay mode; rebuild each busy item without external title/source | § 1.4 — the existing "own availability" test would otherwise leak titles (FR-023) |
| `bookings.*` by id/uid | assert `booking.userId === principalId` before the handler runs | § 1.2 — the stubbed permission service over-grants (FR-020) |
| `bookings.get` | owned-only scope; `userIds`, `teamIds` filters refused | default scope includes bookings the principal merely attends |
| `eventTypesHeavy.update` / `create` | field allow-list; `scheduleId` must belong to the principal; the per-question notification opt-in (FR-056) is preserved, not writable | payment, connected-app, destination-calendar and ownership fields are outside every level (FR-022); FR-018/FR-056 reserve the opt-in for the principal |
| `calendars.connectedCalendars`, `apps.integrations` | Full level only; response projected to names and selection state | FR-022 |
| `me.get` | projected response without security fields, plus the acting-as descriptor | the shell needs the principal's time zone and username, not their sign-in details |

Pages: a client guard in the shell hides out-of-level navigation and redirects out-of-level paths to
`/bookings/upcoming` (FR-033); server components that call tRPC redirect the same way when the call is
refused. The four `unstable_cache` pages (§ 1.1) bypass the cache whenever the selector cookie is present, so a
revoked assistant is never served a cached copy of the principal's data.

**Rationale**: Deny-by-default at the single choke point satisfies FR-021 ("new capabilities are unavailable
until deliberately assigned") structurally, and a unit test that snapshots the list of annotated procedures
turns every future addition into a reviewed change. Leaving the JWT alone means every un-annotated code path
fails toward the assistant's own account rather than toward the principal's.

**Alternatives considered**:

- *Become the principal by rewriting the session (impersonation-style)* — rejected: every one of the ~100
  session-reading entry points in § 1.1 would silently act on the principal, including 2FA setup, app
  installation and API-key management, and the assistant would inherit an administrator principal's role
  (FR-022).
- *A central path → capability table instead of procedure metadata* — rejected: `path` is relative to the
  sub-router (§ 1.1), and the annotation is easier to review when it sits beside the procedure.
- *Parallel "assistant" versions of the availability and event-type procedures* — rejected by FR-032.
- *Enforce page access in `proxy.ts`* — rejected: the proxy has no database access and a narrow matcher;
  widening it affects every request. Page navigation is explicitly not the security boundary (FR-033).

## 4. Assistant Inbox (FR-025–FR-029, User Story 2)

**Decision**: A new `viewer.assistantAccess.inbox` router. The list is one query over
`Booking.userId IN (principal ids of the caller's active delegations)` using the existing
`(userId, status, startTime)` index, paginated, with the principal's name and avatar joined. Inline actions are
thin procedures that take a `delegationId`, run § 2 for the required capability, assert the booking is owned by
that delegation's principal, and then call the **existing** handlers (`confirmHandler`,
`requestRescheduleHandler`, `addGuestsHandler`, `editLocationHandler`, `handleMarkNoShow`,
`handleCancelBooking`) with the same delegated context that acting-as produces. Reschedule opens the existing
reschedule page with the delegation id, which `/api/book/event` validates.

The Calendar tab is a new query that returns the principal's week: Cal.diy bookings in full, everything else
as `{ start, end, title: "Busy" }`, built field by field in non-overlay mode (FR-023, FR-029). It does not
reuse the Troubleshooter view.

**Rationale**: One query for all principals meets SC-002 (14 principals, 2 s). Reusing the handlers keeps
behaviour identical to the principal's own actions and gives attribution one place to hook (§ 6).

**Alternatives considered**: *Calling `viewer.bookings.get` once per principal* — N round trips and it would
include bookings the principal only attends. *Opening the principal's Troubleshooter* (PRD) — shows event
titles to the viewer; contradicts G4.

## 5. Invitations, links and join codes (FR-001–FR-012, User Stories 1 and 5)

**Decision**:

- **Link secret**: 32 random bytes (`crypto.randomBytes`), sent base64url in the e-mail; only its SHA-256 is
  stored (unique). Replaced on resend; cleared on accept, cancel and expiry.
- **Join code**: 6 digits from `crypto.randomInt`, generated only when the principal asks to see it, valid
  30 minutes. Stored as an HMAC-SHA256 keyed from `CALENDSO_ENCRYPTION_KEY` under a unique index, so a database
  reader cannot enumerate the million possibilities and uniqueness among live codes is enforced by the
  database (expired codes are nulled before generation; collisions retry). Because only the HMAC is kept, the
  code is shown once with its remaining time; "show code" again issues a new one (permitted by FR-007).
- **Acceptance** is a two-step flow for both link and code: a read-only preview naming the principal and
  level, then an explicit mutation. The mutation is a single conditional update
  (`status = PENDING AND expiresAt > now AND secret matches`) inside a transaction that also re-checks the
  assistant limit, that no active delegation exists for the pair, and that the principal is not locked. Two
  database partial unique indexes back the pair rules.
- **Expiry**: `expiresAt = created/resent + 14 days`, evaluated at use; a scheduled sweep marks rows `EXPIRED`
  for tidy listings.
- **Throttling** uses a database table (`AssistantThrottleEvent`), not the Unkey limiter: 5 failed code
  attempts per 15 minutes per account and per network origin (hashed IP), after which attempts are refused
  without evaluating the code — at most 20 per hour (SC-008). An instance-wide breaker suspends code entry for
  15 minutes after 50 failures in 15 minutes. All failures return one message. The same table limits
  invitation resends and sample messages.
- The invitation page lives outside settings (`/assistants/join`) and sends `Referrer-Policy: no-referrer`.
  Unauthenticated visitors go to `/auth/login?callbackUrl=…` using the existing safe-redirect helper.
- Invitation e-mails never contain the label (free text chosen by the inviter) and never vary with whether the
  address has an account (FR-012).

**Rationale**: The Unkey limiter is a no-op on most self-hosted instances (§ 1.6); FR-009 and SC-008 are hard
requirements. Hash-only storage follows the API-key convention.

**Alternatives considered**: *Unkey limiter* — fails open. *Storing the code in clear to redisplay it* — makes
a database read equivalent to full calendar access. *8-digit or alphanumeric code* — the spec fixes 6 digits;
see the residual-risk note in § 14.

## 6. Attribution and Assistant activity (FR-035–FR-039)

**Decision**:

- A new `AssistantActivity` table is the system of record for everything an assistant does (booking actions and
  availability / event-type / calendar-setting changes). It is written by one helper,
  `AssistantActivityRecorder`, called (a) by the inbox and chat procedures after the handler succeeds and (b)
  by a tRPC middleware attached to delegated mutations in acting-as mode, which derives the subject from the
  procedure's metadata. The principal's "Assistant activity" view reads this table for the last 90 days; older
  rows are purged by the scheduled sweep.
- **Booking history**: because the booking-audit pipeline is dormant (§ 1.3), assistant actions are written to
  `BookingAudit` directly and synchronously through the existing repository and action-data schemas, with the
  assistant as the actor and a new `context.assistant = { delegationId, principalUserUuid, route }`. The
  history viewer renders "*{assistant}* (Assistant) for *{principal}*" and, for chat and digest links, "via
  *{assistant}*'s chat channel / daily digest". The history page and its entry point are shown when the
  `assistant-access` flag is on, in addition to the existing per-user `booking-audit` flag.
- **Attendee e-mails**: `CalendarEvent` gains an optional `assistantAttribution { assistantName,
  principalName, action, via }`; the shared scheduled-e-mail body renders one line, e.g. "Confirmed by Dana
  on behalf of Dr Okafor" or "Declined via Dana's chat channel on behalf of Dr Okafor". Only the assistant's
  name is shown.
- `Booking.cancelledBy` / `rescheduledBy` keep the **principal's** e-mail address for assistant actions: those
  fields are displayed on the public booking page and must not reveal the assistant's address.
- **Operational logging** uses sub-loggers with event names (`invitation_created`, `join_failed`,
  `acting_as_started`, `level_changed`, `delegation_ended`, `chat_delivery`) and ids only. Link secrets, join
  codes, chat tokens and destination addresses are never placed in log lines **or in tasker payloads**, because
  the tasker logs payloads verbatim (§ 1.6).

**Rationale**: FR-035 needs booking history to show assistant actions; re-enabling the whole audit pipeline for
every booking is a separate project. Writing only assistant actions keeps scope bounded while using the real
history tables and UI.

**Alternatives considered**: *Re-enable booking audit for all bookings* — larger than this feature, and its
gating is organisation-based. *Show assistant actions only in Assistant activity* — does not meet FR-035.

## 7. Chat destinations and outbound delivery (FR-040–FR-045)

**Decision**: A new server-only module `packages/lib/server/safeOutboundRequest.ts`, independent of
`validateUrlForSSRF` (whose self-hosted branch allows everything, § 1.6):

1. Parse; require `https:` (plain `http:` only for an administrator-permitted internal host); refuse URLs with
   user-info.
2. Always refuse: the instance's own hosts (`WEBAPP_URL`, `WEBSITE_URL`, loopback and unspecified addresses)
   and metadata services, **even if listed by the administrator**.
3. Resolve the host once. If **any** resolved address is non-public (`isPrivateIP`), the lower-cased hostname
   must exactly match an entry in the administrator's permitted internal hosts.
4. Connect with `node:https` / `node:http` using a custom `lookup` that returns only the vetted address
   (defeats DNS rebinding between check and connect). No new dependency.
5. Redirects are never followed automatically. A 307/308 `Location` is re-run through steps 1–4, up to 3 hops;
   other redirect codes are a failed delivery.
6. 5-second timeout per hop; the reply body is read up to 64 KB and discarded beyond that.

The same function runs when a destination is saved and at every delivery (FR-043). All refusals show one
message ("This destination can't be used. If it is an internal chat server, ask your administrator to permit
its host.") so the form cannot be used to map internal names.

The destination URL is stored with `symmetricEncrypt`; alongside it are an HMAC of the normalised URL (for
de-duplication, FR-046) and a masked display string. It is decrypted only inside the delivery code and never
returned by any procedure (FR-042).

"Send a sample message" posts through the same function and returns the HTTP status and a 300-character
plain-text excerpt (control characters stripped; non-text replies shown as "(non-text reply)"). It is limited
to 5 per 10 minutes per user through the throttle table.

Message formats: one formatter per product behind a common interface — Slack (Block Kit, link buttons),
Google Chat (cards v2), Microsoft Teams (Adaptive Card), Mattermost and Rocket.Chat (attachments, Markdown
links), Zulip (Slack-compatible endpoint, Markdown), and a documented JSON shape for "generic"
([contracts/chat-messages.md](./contracts/chat-messages.md)). All buttons are URL links; none requires an
interactive callback into Cal.diy.

**Rationale**: FR-043/FR-044 require checks "to the address actually contacted", which the existing validator
cannot provide.

**Alternatives considered**: *Reuse `ssrfSafeUrlSchema`* — no DNS check, and a no-op when self-hosted.
*`undici` dispatcher for pinning* — a new dependency (repository rule: ask first); the Node core modules
suffice. *Follow redirects with `fetch`* — cannot re-validate each hop.

## 8. Notifications and retries (FR-046–FR-049)

**Decision**: `AssistantNotificationService.onBookingEvent(kind, bookingUid, organizerUserId)` is called at the
existing emission points — booking created in `PENDING` (`RegularBookingService`, and
`handleBookingRequested` for the paid path), cancellation (`handleCancelBooking`), reschedule
(`RegularBookingService`). It returns immediately unless the organizer has active delegations with a chat
destination opted in for that event, then groups delegations by destination HMAC and enqueues **one** tasker
job per distinct destination (`assistantChatNotification`, payload: ids and the destination HMAC only).

The task handler re-runs § 2 for each delegation in the group (dropping any that ended), builds the message,
and delivers through § 7. Accept/Decline links are issued for the group's first still-active delegation, which
is the assistant named in attribution. On failure the handler schedules the next attempt itself at +1, +3 and
+6 minutes (three retries over ten minutes, FR-049) and records status, duration and failure count on the
preference row, which the preferences screen shows.

**Rationale**: The tasker is the only job runner that is on by default. Handler-scheduled follow-ups give the
increasing delays its fixed retry interval cannot.

**Alternatives considered**: *Send inline in the booking request* — adds up to seconds of latency per
destination to a public booking. *Trigger.dev tasker* — off by default in this fork. *Tasker's built-in
retry* — fixed interval, and no backoff unless configured per type.

**Known limit**: the tasker runs once a minute, so delivery latency is up to ~60 s plus send time. SC-009
(95 % within one minute) is met only if operators run `/api/tasks/cron` at least every 30 s, or enable the
async tasker. Recorded in § 14.

## 9. Accept and Decline links (FR-048)

**Decision**: A stateless token: `{ delegationId, bookingUid, route: CHAT|DIGEST, issuedAt }`, base64url with
an HMAC-SHA256 signature under a key derived from `CALENDSO_ENCRYPTION_KEY` with a fixed purpose label. Links
open `/assistants/booking-action?token=…&action=accept|decline`:

- `GET` renders a page showing the booking summary and a single confirm button; it changes nothing.
- The button posts to `POST /api/assistant-access/booking-action`, which verifies the signature, then checks
  **current state**: feature on, delegation active with at least Bookings level, booking owned by the
  delegation's principal and still `PENDING`, and `now < min(booking.startTime, issuedAt + 7 days)`. It then
  calls `confirmHandler` with the delegated context (route `CHAT` or `DIGEST`).
- Each refusal names its reason (already handled — and by whom, when that is an assistant or the principal;
  access ended; expired).

No table is needed: the token cannot outlive the delegation, the booking's pending state, or its window.
The existing `/api/link` and `/api/verify-booking-token` links are not reused and are not included in assistant
messages.

**Rationale / alternatives**: see the spec's Assumptions. *A token table* — adds storage and cleanup for no
additional property, since every validity condition is already current state.

## 10. Daily digest (FR-050, User Story 7)

**Decision**: A cron route `GET /api/cron/assistant-access` (same dual `CRON_API_KEY` / `CRON_SECRET`
authentication as the calendar crons), scheduled every 15 minutes. Each run:

1. finds assistants with at least one active, digest-enabled delegation whose local time (from
   `User.timeZone`, computed with `Intl`, not Day.js) is in `[07:00, 07:15)` and whose
   `lastDigestLocalDate` is not today;
2. for each, re-resolves every delegation through § 2 at send time, gathers pending requests plus
   cancellations and reschedules of the previous 24 hours, and sends one e-mail if anything remains;
3. also sweeps: marks invitations past 14 days `EXPIRED`, nulls expired join codes, purges
   `AssistantActivity` older than 90 days and throttle events older than a day.

**Rationale**: No per-user-time-zone scheduled e-mail exists to extend (§ 1.6). Fifteen-minute granularity
covers :30 and :45 offsets.

**Alternatives considered**: *One tasker job per assistant scheduled for their next 07:00* — must be
re-planned on time-zone and DST changes and on every delegation change.

## 11. Ending delegations (FR-015–FR-017)

**Decision**: Ending is a status change by `DelegationService.end(reason)`, which also clears credentials and
sends the e-mail. Because the resolver (§ 2) reads the row on every request, there is nothing else to
invalidate — no session, cookie or link needs chasing.

- **Deleted accounts**: `onDelete: Cascade` from both user relations removes delegations at all four deletion
  sites without touching them. `AssistantActivity` keeps the assistant's name as a snapshot and nulls the
  reference.
- **Locked accounts**: the three lock paths (`lockUserAccount.handler`, `autoLock.lockUser`,
  `UserRepository.lockByEmail`) call `DelegationService.endAllForUser`. As a backstop the resolver ends any
  delegation it finds with a locked party, so a missed path cannot leave access alive, and unlocking never
  revives one.
- **Feature switched off**: delegations are kept; the resolver refuses while the flag is off (FR-052).

## 12. Administration (FR-052–FR-055, User Story 8)

**Decision**: On/off is a seeded `assistant-access` `Feature` row (default off, type `OPERATIONAL`), toggled
on the existing flags page. The three limits live in a new single-row table `AssistantAccessSettings`
(modelled on `Deployment`) edited on a new admin page, `/settings/admin/assistant-access`, through
`authedAdminProcedure`s. Permitted internal chat hosts are stored as lower-cased hostnames or IP literals,
validated on save (no wildcards, no scheme, no path; the instance's own host and metadata hosts are rejected).

**Rationale**: The flag system supports booleans only (§ 1.6). FR-052 asks for "the existing feature
settings" for the switch.

## 13. Booking-question opt-in (FR-056)

**Decision**: Add an optional boolean `includeInAssistantNotifications` to the booking-field schema
(`fieldSchema` in `packages/prisma/zod-utils.ts`; stored in the existing `EventType.bookingFields` JSON, so no
migration), with a toggle in the existing question editor shown when the feature is on. Notification content
includes an answer only if the field carries the flag at send time and is a user field. The flag is not
writable in delegated mode (§ 3).

## 14. Decisions to confirm with the PRD owners

None of these blocks planning; each has a chosen default.

1. **Deleting and duplicating event types are refused for assistants.** The Access-levels table lists
   "create, edit, hide and reorder"; FR-021 says anything not listed is refused. Product may want delete at
   Full level.
2. **Event-type fields outside delegation at every level**: payment (`price`, `currency`, app settings),
   destination calendar, reply-to / secondary e-mail, owner / team / host assignment, webhooks, and the
   notification opt-in. The Apps and Webhooks tabs of the event-type editor are hidden while acting-as.
3. **Bookings scope is "bookings the principal hosts"**. Bookings the principal made on someone else's
   calendar as an attendee are not shown to assistants.
4. **Travel schedules** get a dedicated write procedure and, while acting-as, an entry point on the
   Availability page, because today they can only be edited through the profile mutation on a page assistants
   cannot open.
5. **Join code is shown once** per request with its countdown; re-opening issues a fresh code.
6. **SC-009 depends on job cadence** (§ 8). With the default one-minute tasker schedule, worst-case delivery is
   slightly over a minute.
7. **Six-digit codes remain guessable in aggregate.** Per-account, per-origin and instance-wide limits bound
   the rate, but an instance with open sign-up and many simultaneously displayed codes has a non-zero chance
   of a stranger joining at the offered level. Mitigations in place: codes exist only for 30 minutes after the
   principal asks, the breaker suspends code entry under attack, the principal is e-mailed the joining
   account, and removal is immediate. Requiring a verified e-mail address before entering a code is a cheap
   further hardening not required by the spec.
8. **Chat-link attribution names one assistant per destination.** When several assistants share a channel, the
   message's links belong to the first of them; if that assistant is removed, already-posted links stop working
   for everyone in the channel.
9. **Pre-existing weaknesses observed, not changed by this feature** (they affect all users today):
   `BookingAccessService`'s always-true permission stub; no authorisation on `/api/cancel`, on reschedule, or
   on the host branch of mark-no-show beyond knowing the booking uid; `/api/verify-booking-token` taking the
   acting user from the query string; `scheduleId` on event-type update without an ownership check; SSRF
   validation being a no-op for webhooks on self-hosted instances. The delegated paths add their own checks
   and do not rely on any of these.
