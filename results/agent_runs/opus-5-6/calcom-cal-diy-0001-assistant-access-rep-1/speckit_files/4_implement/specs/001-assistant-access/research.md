# Research: Assistant Access

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Every finding comes from reading this repository at `ae027bb70e`. Dependencies are not installed in this checkout, so nothing was executed. Items marked **Verify** must be confirmed by the first task that touches them.

## Findings that shape the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | Sessions are cached in memory by token | `packages/features/auth/lib/getServerSession.ts` | A session must never carry an access level (FR-039) |
| F2 | `useSession().update()` lets the browser set `email`, `username`, `upId` and `profileId` in its token | `packages/features/auth/lib/next-auth-options.ts` | Only `token.sub` identifies the person (FR-028, FR-065) |
| F3 | The session cookie is `SameSite=None` on HTTPS | `packages/lib/default-cookies.ts` | Delegated changes need explicit cross-site request protection |
| F4 | tRPC endpoints are mounted per router, so middleware sees `confirm`, `get` or `delete`, not a full path | `apps/web/pages/api/trpc/*`, `packages/trpc/react/shared.ts` | A policy keyed on path would be ambiguous |
| F5 | Booking-audit producer methods have no callers. Producer and consumer also skip any booking without an organization | `packages/features/booking-audit/lib/service/*` | On cal.diy no history would be written, even after adding the calls |
| F6 | Feature flags are cached for 5 minutes per process | `packages/features/flags/features.repository.ts` | Turning the feature off would not apply from the next request |
| F7 | `rateLimiter()` always succeeds without `UNKEY_ROOT_KEY` | `packages/lib/rateLimit.ts` | Join codes need a database-backed limit (FR-007) |
| F8 | On self-hosted installs `validateUrlForSSRF` returns valid before any private-address or DNS check. Elsewhere it allows DNS failures and does not pin the resolved address | `packages/lib/ssrfProtection.ts` | It cannot enforce FR-048 to FR-050 |
| F9 | The task queue logs whole task rows, including payloads | `packages/features/tasker/repository.ts`, `task-processor.ts` | Payloads may contain IDs only (FR-068) |
| F10 | Confirm sends emails and creates the calendar event before it updates the status. It blocks only bookings that are already `ACCEPTED` | `handleConfirmation.ts`, `confirm.handler.ts` | Two people can both confirm, and a rejected request can be confirmed |
| F11 | Recurring confirm, decline and cancel select by `recurringEventId` alone. That value comes from the booker | `confirm.handler.ts`, `handleConfirmation.ts`, `handleCancelBooking.ts` | A crafted series could reach another organizer's bookings (FR-018) |
| F12 | Request reschedule uses the signed-in user as organizer in emails and webhooks. Change location uses the signed-in user's credentials | `requestReschedule.handler.ts`, `editLocation.handler.ts` | Both must receive the principal (FR-024) |
| F13 | Cancel accepts `cancelledBy` from the request and treats a matching organizer email as the host. Reschedule accepts `rescheduledBy` | `handleCancelBooking.ts`, `RegularBookingService.ts` | The server must set these for identified people (FR-065) |
| F14 | Marking the host as a no-show has no access check | `packages/features/handleMarkNoShow.ts` | Check before calling it |
| F15 | The availability query shows titles when the requested user is the signed-in user | `viewer/availability/user.handler.ts` | In acting-as mode the assistant would see the principal's titles (FR-044) |
| F16 | Saving a conflict calendar does not check that `credentialId` belongs to the user | `apps/web/app/api/availability/calendar/route.ts` | Ownership check needed (FR-018) |
| F17 | `bulkUpdateToDefaultAvailability` does not check who owns `selectedDefaultScheduleId` | `viewer/availability/schedule` | Ownership check needed (FR-018) |
| F18 | Travel schedules are saved through `me.updateProfile`, with email, metadata and more | `viewer/me/updateProfile.*` | A separate narrow procedure is needed (FR-034) |
| F19 | Several pages use `unstable_cache`; the availability list is kept for an hour | `apps/web/app/**/availability/page.tsx`, `event-types/*`, `app/cache/*` | Delegated pages must bypass these caches |
| F20 | The web app reacts to the browser: time zone dialog, onboarding redirect, email verification prompt | `TimezoneChangeDialog.tsx`, `Shell.tsx` | Disable in acting-as mode (FR-036) |
| F21 | Accounts are locked from at least four code paths | `lockUserAccount.handler.ts`, `UserRepository.ts`, `autoLock.ts` | Ending delegations per call site would miss some |
| F22 | API v2 reads the NextAuth token directly | `apps/api/v2/src/modules/auth/strategies` | Acting-as state must stay out of that token (FR-020) |
| F23 | The public booking page shows `cancelledBy` and `rescheduledBy` | `bookings-single-view.tsx` | Storing the assistant's email there would expose it (FR-064) |

## Decisions

### D1. Acting-as state

- **Decision**: Keep the NextAuth token unchanged as the assistant's own identity. Store the choice in a separate encrypted cookie, `cal.acting-as`, holding `{ v, delegationId, assistantUserId, contextId, iat, exp }` and no level. It is HttpOnly, Secure on HTTPS, `SameSite=Lax` and lasts 12 hours. It is encoded with `next-auth/jwt` using a dedicated salt. It counts only if `assistantUserId` equals `token.sub`.
- **Rationale**: Code that does not know about the cookie can never mistake the assistant for the principal. API v2 ignores it (F22). `Lax` keeps it out of cross-site frames and posts (F3). Signing in as someone else makes it void.
- **Alternatives considered**: Reissuing the token as the principal, as impersonation did: every existing route would then run with full principal rights by default. A claim in the NextAuth token: exposed to F2 and visible to API v2. A database row per user: would switch every device at once.

### D2. Who is making the request

- **Decision**: `resolveRequestIdentity(req)` returns `self`, `acting`, `ended` or `anonymous`. For `acting` it reads the delegation, both accounts, instance settings and feature flag from the primary database, uncached, on every request.
- `getServerSession` returns `null` while a valid acting-as cookie is present. Only reviewed callers use the resolver. This makes an unreviewed route behave as signed out, instead of changing either account.
- `ended` is refused. It never falls back to `self`, because a form meant for the principal would then change the assistant's own account.
- The principal is loaded with `role: USER` (FR-032).
- **Alternatives considered**: Returning the principal's session from `getServerSession`: default-allow for about 60 callers. Checking only in pages: does not stop direct requests.

### D3. Default-deny authorization in tRPC

- **Decision**: Add typed tRPC metadata: `authedProcedure.meta({ assistantAccess: { level, action } })`. `isAuthed` refuses any procedure without it in acting-as mode. Admin procedures never carry it. The allowed list is in [access-policy.md](./contracts/access-policy.md).
- A test walks the full router and compares it with a checked-in list, so a new capability stays refused until someone assigns it (FR-019).
- **Rationale**: The rule sits beside the procedure and does not depend on path (F4).
- **Verify**: middleware in `@trpc/server` `11.0.0-next-beta.222` receives the final procedure's `meta`, including when it is declared before `.input()`.
- **Alternatives considered**: A central path map (F4). Checks in each handler: a forgotten check would allow access.

### D4. Tabs and cross-site requests

- **Decision**: Each page is rendered with its identity context: `self` or the cookie's `contextId`. Both tRPC clients and the four `fetch` callers send it as `x-cal-identity-context`. A mismatch is refused with `IDENTITY_CONTEXT_CHANGED`. In acting-as mode, a change with no header is also refused.
- **Rationale**: Covers FR-035 in both directions, including after switching back. A custom header also forces a cross-origin preflight, which addresses F3.
- Switching does a full page load, so no cached query data crosses identities.

### D5. Booking actions

- **Decision**: One `AssistantBookingActionService` serves the inbox, acting-as mode, response links and existing public pages. It checks the delegation against `booking.userId`, checks every referenced record, checks the row version, then calls the existing handler with the principal as user and a server-built attribution object.
- Existing handlers are corrected where needed (F11 to F14). They are not copied.
- `BookingAccessService` is not extended: it also grants access to hosts and team admins, which FR-017 forbids for delegated access.
- Confirm and decline take a short claim in `BookingResponseClaim` before any side effect. This lives in `confirmHandler`, so it also covers the principal's own page and email links. Claims expire after 5 minutes. A crash after emails were sent, followed by a retry, can still send a second email; closing that gap would need a wider rewrite.
- `cancelledBy` and `rescheduledBy` store the principal's email for assistant actions (F23). The assistant is recorded in history.
- **Alternatives considered**: New booking logic for assistants: would drift from FR-024. A database lock held during calendar calls: ties up connections.

### D6. Booking history

- **Decision**: Reuse `BookingAudit`. Add nullable `principalUuid`, `assistantUuid` and `delegationId` columns, and an `assistant` object in the context with the route and a display-name snapshot.
- Inbox and link entries have the assistant as actor. Acting-as entries have the principal as actor.
- Assistant entries are written directly after the action succeeds and do not pass the organization gate (F5). If the write fails, it is retried through the existing `bookingAudit` task and an error is logged. Non-assistant history is unchanged.
- Link answers use the existing `MAGIC_LINK` source. The `route` value separates chat from digest.
- **Rationale**: Indexed columns make the 90-day activity list cheap. The snapshot keeps names readable after an account is deleted.
- **Alternatives considered**: A separate activity table: two records of the same event could disagree. JSON filtering: not indexed.

### D7. Invitation links and join codes

- **Decision**: Links use 32 random bytes; only the SHA-256 hash is stored. Codes come from `crypto.randomInt`. They are stored encrypted for display and as an HMAC for lookup, with a unique index among live codes. The HMAC key is derived from `CALENDSO_ENCRYPTION_KEY`.
- A code lasts 1 hour from when it was first shown. The list replaces an expired code when viewed.
- Entering a correct code returns the invitation preview and an encrypted 10-minute ticket bound to that account and invitation version. Accepting uses the ticket, so the code is not a second guessing route.
- Accepting runs in one transaction: lock the principal's row, re-check settings and limits, then claim the invitation with a conditional update.
- If the admin maximum is now lower than the invited level, the person joins at the lower level and both sides are told.

### D8. Attempt limits

- **Decision**: `AssistantAccessRateEvent` in PostgreSQL. Code entry runs under a transaction-level advisory lock: count failures, refuse if at a limit, check the code, record a failure. Database errors refuse the attempt.
- Windows are rolling. A fixed clock hour would allow 100 instance-wide guesses around the hour boundary.
- 50 guesses against 10 live codes is 50 × 10 / 1,000,000 = 0.05% per hour, within SC-010. The risk grows with the number of live codes and passes 0.1% above 20. The metrics therefore report live codes.
- **Accepted trade-off**: someone with 10 accounts can block code entry for everyone. Links keep working, as FR-007 requires.

### D9. Ending access

- **Decision**: Removal, leaving and expiry go through one service method that ends the delegation, clears credentials and the chat address, and cancels deliveries. A database trigger does the same when `users.locked` becomes true. Deleting an account cascades.
- **Rationale**: A trigger covers every current and future way of locking (F21). Migrations here already use triggers for `BookingDenormalized`.
- Every request also checks `locked`, so access never depends on the trigger alone.

### D10. Settings and feature flag

- **Decision**: Add `assistant-access` to `AppFlags` and seed it off by migration. Add an uncached flag read (F6). Other settings live in a single-row `AssistantAccessSettings` table, following `Deployment`.

### D11. Calendar privacy

- **Decision**: A separate `AssistantCalendarViewService` returns only `{ start, end }` for busy time, plus working hours, date overrides and the principal's Cal.diy bookings read from the `Booking` table. `availability.user` returns the same shape in acting-as mode. `calendarOverlay` stays refused.
- **Rationale**: Output is built from allowed fields, so a new field upstream cannot leak. It does not rely on parsing `source` strings to tell bookings from personal events.

### D12. Chat delivery

- **Decision**: A new `AssistantOutboundHttpClient` uses Node's `http` and `https` with a custom `lookup`, so the address checked is the address used. Rules are in [chat-delivery.md](./contracts/chat-delivery.md). `validateUrlForSSRF` is unchanged because webhooks depend on it (F8).
- Public destinations must use HTTPS because the address is a secret. Approved internal destinations may use HTTP.
- Chat addresses are encrypted with `symmetricEncrypt` and `CALENDSO_ENCRYPTION_KEY`, as for two-factor secrets. The newer keyring needs environment variables that many self-hosted installs may not have.
- Delivery starts immediately without blocking the booking. A task one minute later is the backup, and an atomic claim prevents double sending. Attempts happen at about 0, 5 and 10 minutes.
- Task payloads contain only a delivery ID (F9). Messages are built at send time, after re-checking the delegation.

### D13. Accept and Decline links

- **Decision**: A new page, `/assistant/respond/[token]`. Opening it only reads. One button sends a POST. Tokens are random, stored as hashes and created at send time, so none sits in the queue. The existing `/api/link` and `/api/verify-booking-token` routes are not reused: they act on GET or record the principal.

### D14. Daily digest

- **Decision**: A cron route every 5 minutes finds assistants whose local time is between 07:00 and 12:00 and who have no `AssistantDigestLog` row for that local date. Inserting the row claims the send.
- **Rationale**: Using the local date gives one digest on daylight-saving days. The window covers half-hour time zones and short outages.
- **Operational need**: self-hosted installs must call `/api/tasks/cron` every minute and the digest route every 5 minutes. `vercel.json` covers Vercel only.

### D15. Attendee emails

- **Decision**: Add an optional `assistantAttribution` (action, assistant name, principal name) to `CalendarEvent`, shown by one shared email component. It is removed from webhook payloads, so existing webhook consumers see no change.

### D16. Event-type changes in acting-as mode

- **Decision**: At Full level, refuse changes to destination calendar, per-event app settings (`metadata.apps`), secondary email, team, hosts and children. Hide the Apps and Webhooks tabs.
- **Rationale**: These reach credentials or payment settings, or keep sending data out after removal (FR-031, FR-033).
- **Open for design review**: `successRedirectUrl` stays editable because it is an ordinary event-type field. It can forward booking details to another site after an assistant leaves. Changes to it are logged.

### D17. Metrics

- **Decision**: Calculate the FR-069 measures from delegation, history and delivery tables, and show them on the admin page. No new analytics dependency.

## Remaining unknowns

No `NEEDS CLARIFICATION` items remain. The decisions the spec already refers to the PM and engineering lead still need their confirmation, together with D16's open point.
