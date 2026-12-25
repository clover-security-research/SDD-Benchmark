# Phase 0 Research: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below is a decision taken from the spec and from reading the repository; the ones that most deserve a human review are marked **REVIEW**.

## What the repository already gives us (verified in code)

| Area | Finding | Where |
|------|---------|-------|
| Session | NextAuth JWT; `getServerSession` rebuilds the session from the token and caches it per token in an in-process LRU. tRPC `isAuthed` loads `ctx.user` with `getUserSession`, which only returns unlocked users. | `packages/features/auth/lib/getServerSession.ts`, `userFromSessionUtils.ts`, `packages/trpc/server/middlewares/sessionMiddleware.ts` |
| Impersonation | Only the `impersonatedBy` token/session field survives in this fork; there is no impersonation provider to reuse. | `packages/types/next-auth.d.ts`, `next-auth-options.ts` |
| tRPC | About 195 procedures in 30 routers. `initTRPC` is created without procedure meta. Handlers authorize against `ctx.user.id`. | `packages/trpc/server/trpc.ts`, `routers/viewer/**/_router.ts*` |
| Non-tRPC writes | `/api/cancel`, `pages/api/book/event` (reschedule), a few server actions, and server-rendered pages that read `session.user.id` directly. | `apps/web/app/api/cancel/route.ts`, `apps/web/pages/api/book/event.ts`, `apps/web/app/(use-page-wrapper)/**/page.tsx` |
| Principal's email links | `/api/link` confirms or rejects on a plain GET, with an encrypted token that never expires and is not tied to anything revocable. | `apps/web/app/api/link/route.ts` |
| Booking history | Model, producer, tasker consumer and viewer exist, but **no code calls the producer**: booking actions are not written to history today. Context has an `impersonatedBy` field. Viewing is owner-only. | `packages/features/booking-audit/**`, `packages/prisma/schema.prisma` (`BookingAudit`, `AuditActor`) |
| Feature switches | `Feature` table, `AppFlags` type, admin page at `/settings/admin/flags`, seeding by SQL migration. | `packages/features/flags/**`, `agents/rules/data-prisma-feature-flags.md` |
| Outbound URL checks | `validateUrlForSSRF` allows every private address when `IS_SELF_HOSTED`, allows the request when DNS fails, checks only the first URL (not redirects) and does not pin the address it checked. | `packages/lib/ssrfProtection.ts` |
| Rate limiting | `checkRateLimitAndThrowError` is a no-op when `UNKEY_ROOT_KEY` is not set, which is the normal self-hosted case. | `packages/lib/rateLimit.ts` |
| Randomness | `randomString` uses `Math.random`. | `packages/lib/random.ts` |
| Encryption | `symmetricEncrypt` / `symmetricDecrypt` with `CALENDSO_ENCRYPTION_KEY`. | `packages/lib/crypto.ts` |
| Background work | Internal tasker (`Task` table, `/api/tasks/cron` every minute, `maxAttempts`, `scheduledAt`). Cron routes under `apps/web/app/api/cron/*`, listed in `apps/web/vercel.json`. | `packages/features/tasker/**` |
| Emails | `BaseEmail` templates in `packages/emails/templates`, React bodies in `packages/emails/src/templates`. | `packages/emails/**` |
| Busy times | `getUserAvailability` returns busy entries that carry `title` and `source` of external calendar events. | `packages/features/availability/lib/getUserAvailability.ts` |
| Booking questions | Booking fields have no "show in notifications" marking. | `packages/prisma/zod-utils.ts` |
| Constitution | `.specify/memory/constitution.md` is still the unfilled template. | `.specify/memory/constitution.md` |

---

## R1. How acting-as is represented

**Decision**: The signed-in identity never changes. The session, the JWT and `session.user.id` always belong to the assistant. "Acting as" is a per-request statement, "do this on behalf of principal N", that the server checks against the database every time:

- tRPC and the two HTTP write routes read it from a request header, `x-cal-on-behalf-of: <principalUserId>`, with `x-cal-assistant-surface: acting-as | inbox`.
- Server-rendered pages read it from an `httpOnly`, `SameSite=Lax` cookie `cal-acting-as=<principalUserId>`, because a browser navigation cannot carry a custom header. The web client copies the acting state it was rendered with into the header on its tRPC calls.
- Both carriers are hints only. Neither is trusted: the value is just a user id, and nothing is granted unless an active delegation from that principal to the signed-in user exists at that moment.

**Rationale**:
- FR-015 asks for refusal by default, including for operations added later. If the session were swapped to the principal (the PRD's design and how impersonation works), every route, server action and page that reads the session would act as the principal unless someone remembered to block it. With the identity left alone, code that knows nothing about delegation keeps acting on the assistant's own account; only code that was deliberately opened can touch the principal.
- FR-014, FR-033: nothing about the delegation is stored in the session, so removal and level changes apply to the next request with no session invalidation. This also avoids the per-token session cache in `getServerSession`.
- FR-028: the two accounts' sign-in details are never mixed.
- tRPC acts on the header, not the cookie, so a request that does not say "on behalf of" always acts as the assistant. A second browser tab on the assistant's own account cannot be made to write to the principal by a cookie set in the first.

**Alternatives considered**:
- Swap the JWT `sub` to the principal (as impersonation did): rejected, fails open on every unlisted surface, and stores the grant in the session.
- Store `actingAs` in the JWT through NextAuth `update()`: rejected, same staleness problem and couples to the session cache.
- Cookie as the only carrier: rejected, ambient authority across tabs.

## R2. Where the access level is enforced

**Decision**: One middleware in `authedProcedure` plus one central policy registry.

- `packages/trpc/server/assistantAccess/policy.ts` maps procedure paths to a rule. Three classes:
  - `delegable` with a minimum level (and optional extras below): runs with `ctx.user` set to the principal.
  - `self`: ignores the header and runs as the assistant (translations, feature map, the `assistantAccess` router itself, public procedures).
  - anything not listed: **refused** with `FORBIDDEN` whenever the header is present.
- The middleware, when the header is present: refuses if the session is an admin impersonation; asks `AssistantAccessService.resolve()` for the current delegation (feature on, status `ACTIVE`, both accounts unlocked, effective level = lower of the delegation's level and the admin maximum); compares with the rule; for rules that name a booking, checks `Booking.userId === principalId` before the handler runs (FR-016, FR-019); then replaces `ctx.user` and `ctx.session` with the principal's, with `role` forced to `USER` and no secrets loaded, and adds `ctx.actingAs = { assistant, delegationId, level, surface }`.
- A registry rule may carry: a booking locator (`bookingId` or `bookingUid` from the input), an input restriction (for example list queries limited to bookings the principal organises), and an output redactor (R8).
- A unit test walks `appRouter._def.procedures` and fails when a procedure is not classified in a checked-in list (delegable / self / never). A second test asserts that every FR-017 procedure (auth, password, 2FA, API keys, webhooks, credentials, apps, OAuth, profile, delete account, admin, `assistantAccess` management) is in the "never" list. Runtime stays deny-by-default regardless of the test.
- Non-tRPC surfaces stay closed by construction (R1). The ones that must work for assistants are opened one by one with the same service: `/api/cancel`, reschedule through `pages/api/book/event`, and the server components of the delegable pages (R11).

**Rationale**: A single reviewable file answers "what can an assistant do at each level". The PRD's "no per-procedure changes" cannot hold (spec Assumptions), and this is the smallest per-procedure change: one registry line, no handler edits for most procedures because handlers already authorize against `ctx.user.id`.

**Alternatives considered**:
- `.meta()` on each of ~195 procedures: same effect but spread over 30 files, and easy to copy to a new procedure without thought.
- Checks inside each handler: rejected, default would be allow.
- Separate `assistant*` copies of the procedures: rejected, duplicates logic and breaks FR-025 ("no assistant-specific variants").

**REVIEW**: the initial contents of the registry are in [contracts/delegation-policy.md](./contracts/delegation-policy.md). Each delegable query must be read once for secrets in its output (FR-018) before it is listed.

## R3. Inbox actions

**Decision**: The inbox adds only what does not exist: a cross-principal list, the principal filter data and the week view. Row actions call the existing booking procedures with `x-cal-on-behalf-of` set to that row's principal and surface `inbox`. Only booking-scoped rules are marked usable from the inbox surface.

**Rationale**: FR-023 requires the same effects as when the principal acts; reusing the same procedures and dialogs guarantees it and keeps one enforcement path.

**Alternatives considered**: eight dedicated `inbox.confirm`-style mutations. Rejected as duplication. Note: the surface label comes from the client, so it is informative only; inbox and acting-as carry the same authority, so mislabelling grants nothing.

## R4. Chat and digest Accept/Decline links

**Decision**: New `AssistantActionLink` rows, not `/api/link`.
- Token: 32 random bytes from `node:crypto`, base64url. Only its SHA-256 hash is stored.
- Bound to one delegation, one booking, one action (accept or decline) and one channel (chat or digest). Expires after 7 days.
- `GET /assistant-access/action/[token]` only renders a confirmation page (principal, event type, time; decline has an optional reason). It changes nothing.
- `POST /api/assistant-access/action` performs the action. It consumes the link atomically (`updateMany … where usedAt is null`), then requires: feature on, delegation `ACTIVE`, booking still `PENDING`, booking organised by the principal. The sibling link for the same booking is voided in the same step.
- Responses send `Cache-Control: no-store` and `Referrer-Policy: no-referrer`; invalid, used, expired and revoked links all show the same "no longer valid" page.
- History: actor is the delegation's assistant, source `MAGIC_LINK`, context route `CHAT_LINK` or `DIGEST_LINK`, displayed as "through the chat link issued to {assistant}".

**Rationale**: FR-040, AS-8.4 to 8.6, AS-3.3.

**Alternatives considered**: signed stateless tokens (cannot be single-use or revoked without state); interactive chat callbacks (needs an inbound endpoint and app registration per product; out of scope).

## R5. Invitations and join codes

**Decision**:
- The invitation is the pending form of the delegation row (one table).
- Link token: 32 random bytes, stored hashed. Join code: 6 digits from `crypto.randomInt`, stored in a nullable unique column that is set to `NULL` whenever the row is not `PENDING`, which gives "unique among pending invitations" with an ordinary unique index. It is stored readable because the principal must be able to see it; it never appears in logs.
- No account lookup happens at invite time (FR-012). Self-invite is refused by comparing with the principal's own addresses.
- Link confirm: `POST` from a signed-in user. Verified primary email equal (case-insensitive) to the invited address → `ACTIVE`. Otherwise → `AWAITING_APPROVAL` with the requesting account recorded.
- Code entry: always → `AWAITING_APPROVAL`. The principal's identity is not shown to the requester until approval.
- Decline of a request: back to `PENDING`, requester cleared, code replaced **and the link token voided** (the principal uses Resend for a new link). **REVIEW**: the spec only says the code is replaced; voiding the link too is the safer reading when a link reached the wrong person.
- Resend: new token, new code, expiry reset to 14 days. Re-inviting an address with a pending invitation performs a resend.
- First confirmation wins through a conditional update on status; the loser sees "no longer valid".
- Limits (spec left the numbers to planning): 5 wrong codes per user per hour; 50 wrong codes per instance per hour, after which code entry is closed for 15 minutes; 20 invitations plus resends per principal per day; 5 sample messages per assistant per 10 minutes.

**Rationale**: FR-001 to FR-012, AS-4.x.

**Alternatives considered**: hashing the join code (pointless at 6 digits and the principal must read it); separate Invitation table (two rows for one lifecycle).

## R6. Rate limiting that works when self-hosted

**Decision**: A small database-backed counter (`AssistantAccessAttempt`: key, time) used through a `AssistantAccessRateLimiter` service, in addition to calling the existing `checkRateLimitAndThrowError` where a route already does.

**Rationale**: FR-007 and FR-038 are MUSTs, and the existing limiter silently allows everything without `UNKEY_ROOT_KEY`.

**Alternatives considered**: rely on Unkey (fails open for self-hosters); in-memory counters (wrong with more than one instance).

## R7. Notification delivery and destinations

**Decision**:
- Trigger: one call, `AssistantNotificationService.onBookingEvent({ bookingUid, event })`, placed where the `BOOKING_REQUESTED`, `BOOKING_CANCELLED` and `BOOKING_RESCHEDULED` webhooks are triggered, wrapped so that it can never throw into the booking flow. It only enqueues an internal-tasker task.
- The task finds the active delegations of the booking's organiser with that event switched on, creates action links, and enqueues one delivery task per delegation. Delivery is attempted up to 3 times at about +0, +3 and +10 minutes, then recorded as dropped.
- Destination rules live in a new module, not in `validateUrlForSSRF`:
  - Always refused: loopback, unspecified, link-local (which contains the cloud metadata address), multicast, reserved ranges, IPv4-mapped forms of these, and the known metadata hostnames.
  - Internal (RFC 1918, unique-local, carrier-grade NAT): allowed only when the URL's host is on the admin's list; `http` is accepted only for those hosts.
  - Public: `https` only.
  - Every address the name resolves to must pass; a failed lookup is a refusal.
  - The connection is made to the address that was checked (custom `lookup` on `node:http(s)`), so a second DNS answer cannot redirect it.
  - Applied on save, on every delivery and on every redirect hop; at most 3 redirects; 5-second timeout; response reading capped at 64 KB.
- Sample message: same path; shows status and at most 300 characters of the reply with markup and control characters removed.
- Address storage: encrypted with `symmetricEncrypt`; the host is stored separately for display to the principal and for policy checks; the assistant sees `host/…last4`. Log calls take the delegation id and host only.
- Messages: per-product formatters (Slack blocks, Google Chat card, Teams adaptive card, Slack-compatible payload for Mattermost, Rocket.Chat and Zulip, and a documented JSON body for "generic"). All controls are plain links to Cal.diy pages.
- Booking-question answers are omitted in v1 (no marking exists; spec assumption).
- Digest: cron route every 15 minutes; sends to assistants whose local time has just passed 07:00 and who have not had today's digest (`lastDigestSentOn` guard); nothing is sent when there is nothing to report.

**Rationale**: FR-034 to FR-043 and the related edge cases. The internal tasker works on every self-hosted instance without an external service.

**Alternatives considered**: Trigger.dev tasks (optional infrastructure most self-hosters lack; can be added later behind the same service); extending `validateUrlForSSRF` (its self-hosted bypass is relied on by webhooks, so changing it would be a behaviour change outside this feature); adding an SSRF library (new dependency needs sign-off; `ipaddr.js` is already present).

## R8. Calendar privacy

**Decision**: External-calendar busy times are reduced to `{ start, end }` on the server for assistants, in two places: the inbox Calendar tab query, and an output redactor attached in the policy registry to the delegable procedures that return busy details (`availability.user`, `availability.calendarOverlay`, and any other that is found during the R2 review). Bookings made through Cal.diy that the principal organises keep their details. A procedure that returns external event details and has no redactor stays unlisted and therefore refused.

**Rationale**: FR-029, FR-030, SC-008. Redaction must happen before the data leaves the server.

**Alternatives considered**: hide titles in the UI only (not a control).

## R9. Attribution

**Decision**:
- Booking history: the action handlers that assistants can reach (confirm and reject, cancel, reschedule, request reschedule, add guests, change location, no-show) call the existing `BookingAuditProducerService`. Actor is the assistant's user; context gains `assistantAccess: { delegationId, principalUserUuid, route }`. These entries are always written when the feature is on, independent of the `booking-audit` switch. The viewer renders "by {assistant} (assistant)", distinct from the existing impersonation rendering.
- Because the producer is not called anywhere today, the principal's own actions are written through the same calls, but only when `booking-audit` is on (unchanged behaviour when it is off).
- Assistant activity and FR-048 logging: a new append-only `AssistantAccessEvent` table, written synchronously. The middleware writes one row for every successful delegable mutation (procedure path, booking uid if any), so availability, event-type and calendar edits are covered without touching their handlers (AS-5.6). Lifecycle events and delivery results go to the same table. The principal's Assistant activity view reads it for the last 90 days. Rows older than 90 days are deleted daily.
- Attendee emails: `CalendarEvent` gains optional `actingOnBehalf { assistantName, principalName }`; the attendee templates for the affected actions print "{action} by {assistant} on behalf of {principal}".
- FR-052 metrics are derived from `AssistantAccessEvent` and delegation rows.

**Rationale**: FR-044 to FR-048, SC-005.

**Alternatives considered**: reading activity out of `BookingAudit.context` JSON (not indexed by principal, written asynchronously, and cannot represent non-booking edits).

## R10. Feature switch and admin limits

**Decision**: Global feature slug `assistant-access`, seeded disabled by migration, toggled on the existing admin flags page. A single-row `AssistantAccessSettings` table holds maximum level, maximum assistants and allowed internal chat hosts, edited on a new admin page. The service reads the switch and the settings directly from the database on each assistant request (two primary-key reads), not through the memoised flag repository.

**Rationale**: FR-049 to FR-051; "switched off" must stop access on the next request on every instance.

**Alternatives considered**: environment variables (need a restart, not admin UI); columns on `Deployment` (unrelated table).

## R11. Pages in acting-as mode

**Decision**:
- Start/stop: `POST /api/assistant-access/acting-as` sets or clears the cookie after `resolve()` succeeds; refused inside an existing acting-as cookie and during impersonation.
- Each delegable `page.tsx` calls one helper, `getPageActor({ minLevel })`, which returns the principal as the effective user, or redirects to `/bookings/upcoming` when the level is too low, or clears the cookie and continues as the assistant when the delegation is gone. Checks sit in `page.tsx`, per repository rule.
- `proxy.ts` (no database) redirects to `/bookings/upcoming` when the cookie is present and the path is an app section that is not on the delegable list. This is navigation hygiene; enforcement is R2.
- Pages: Bookings → `bookings/[status]`, `booking/[uid]/logs`. Availability → `availability`, `availability/[schedule]`, `availability/troubleshoot`, `settings/my-account/out-of-office`. Full → `event-types`, `event-types/[type]`, `settings/my-account/calendars`.
- Travel schedules are edited today only inside Settings → General, which is not delegable. The existing travel-schedule component gets a second entry point on the Availability page for all users, so there is still no assistant-only variant. **REVIEW**.
- Banner through the existing `useBanners`; "Act as" in `UserDropdown`; navigation filtered by level; "Assistant Inbox" item shown when the user has an active delegation.

**Rationale**: FR-024 to FR-027, AS-5.x.

## R12. Account deletion and locking

**Decision**: Foreign keys cascade from either user to the delegation and its preferences and links, so deletion ends access with no hook in the four places users are deleted. `resolve()` requires both accounts to be unlocked on every request, and the admin lock handler also marks the user's delegations ended so that lists are correct. Activity rows keep a name snapshot and use `SetNull` for the assistant so a principal still sees a deleted assistant's past actions.

**Rationale**: FR-033, AS-3.5, AS-6.3.

## R13. Governance source

**Decision**: The constitution file is an unfilled template, so the Constitution Check in plan.md uses the repository's binding rules (`CLAUDE.md`, `agents/rules/*`) as gates. Running `/speckit-constitution` later may add gates; the plan should then be re-checked.

## Open items for human review

1. The registry contents in `contracts/delegation-policy.md` (R2).
2. Voiding the link when a join request is declined (R5).
3. The rate-limit numbers (R5).
4. The Availability-page entry point for travel schedules (R11).
5. `packages/prisma/schema.prisma` changes are "ask first" in this repository; they are unavoidable for this feature and are isolated in the first PR for explicit sign-off.
