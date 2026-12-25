# Contract: Pages, HTTP routes and e-mails

**Feature**: `001-assistant-access`

## New pages (`apps/web/app`)

Permission checks live in each `page.tsx`, not in layouts (repository rule). All pages return "not found" when
the `assistant-access` flag is off.

| Path | Who | Purpose |
|---|---|---|
| `/settings/my-account/assistants` | Signed-in user, not acting-as | "My assistants" (list, add, level, label, remove, pending invitations, show join code), "People I assist" (leave, notification preferences per principal), "Join with a code", link to Assistant activity. |
| `/settings/my-account/assistants/activity` | Signed-in user, not acting-as | Assistant activity, last 90 days. |
| `/assistant-inbox` | Signed-in user with ≥ 1 active delegation, not acting-as | Combined inbox with filters, inline actions, and a Calendar tab per principal. Others are redirected to `/bookings/upcoming`. |
| `/assistants/join?token=…` | Any signed-in user | Invitation preview and explicit Accept. Not signed in → `/auth/login?callbackUrl=<this URL>`; sign-up returns here the same way. Response header `Referrer-Policy: no-referrer`. Rendering the page changes nothing (FR-004). |
| `/assistants/booking-action?token=…&action=accept\|decline` | Anyone holding the link (no sign-in) | Shows event type, time (principal's time zone), attendee name, and the principal and assistant names, with one confirm button (and a reason field for decline). Rendering changes nothing (FR-048, User Story 6 scenario 7). `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`. If the link is not usable, the page says why and offers no button. |
| `/settings/admin/assistant-access` | Instance administrator | Maximum level, maximum assistants per principal, permitted internal chat hosts; shows whether the feature flag is on with a link to the flags page. |

Shell changes: an "Assistant Inbox" navigation entry (shown when `inbox.count` reports active delegations),
"Act as" in the avatar menu, the acting-as banner, and the acting-as route guard
([authorization.md](./authorization.md) § 6).

## New HTTP routes

### `POST /api/assistant-access/booking-action`

Performs an Accept or Decline from a chat message or digest. No session.

Request (form or JSON): `{ token, action: "accept" | "decline", reason? }`

Processing order:

1. Verify the token's signature and structure. Failure → 400 `invalid_link`.
2. Feature flag on; delegation `ACTIVE` with effective level ≥ Bookings; both accounts unlocked. Failure →
   403 `access_ended`.
3. Booking exists and `userId` equals the delegation's principal. Failure → 403 `access_ended` (same as 2).
4. `now < min(booking.startTime, token.issuedAt + 7 days)`. Failure → 410 `link_expired`.
5. Booking status is `PENDING`. Otherwise → 409 `already_handled` with who handled it when known.
6. Call the confirm handler with the delegated context (route from the token: `CHAT` or `DIGEST`); record
   Assistant activity and booking history; attendee e-mail attributes the action to "*{assistant}*'s chat
   channel" or "*{assistant}*'s daily digest" on behalf of the principal.

Response: redirect (303) to `/assistants/booking-action/done?result=…`, a static result page.

Rules: `GET` on this route returns 405 and changes nothing. The token is never logged. The route applies the
shared per-origin rate limit in addition to its own checks. Responses for 2 and 3 are identical so the link
cannot be used to probe bookings.

**Token**: `base64url(payload) + "." + base64url(HMAC-SHA256(key, payload))`, payload
`{ v: 1, d: delegationId, b: bookingUid, r: "CHAT" | "DIGEST", iat }`. The key is derived from
`CALENDSO_ENCRYPTION_KEY` with a fixed purpose label so it cannot be confused with other uses of that secret.
One token serves both actions; the action is chosen on the confirmation page.

### `GET /api/cron/assistant-access`

Scheduled every 15 minutes (added to `apps/web/vercel.json`; self-hosters schedule it like the existing
calendar crons). Authentication: `CRON_API_KEY` (header or `apiKey` query) or `Authorization: Bearer
CRON_SECRET`, as `calendar-subscriptions` does. Does nothing when the feature is off.

Work per run: send due daily digests (assistant local time in `[07:00, 07:15)`, not yet sent today); expire
invitations older than 14 days; clear expired join codes; purge Assistant activity older than 90 days and
throttle events older than 24 hours. Response: counts only.

## Changes to existing routes

| Route | Change |
|---|---|
| `POST`, `DELETE /api/cancel` | When the acting-as selector is present, or the body carries `assistantDelegationId`: resolve the delegation for `bookings.cancel`, require the booking to be owned by its principal, cancel as the principal's host (`userId` = principal, `cancelledBy` = principal's address) and attach assistant attribution. A selector or id that does not resolve → 403; the request is **not** processed as an anonymous cancellation. Without either, behaviour is unchanged. |
| `POST /api/book/event` (with `rescheduleUid`) | Same pattern for `bookings.reschedule`: `userId` = principal (so the reschedule is treated as the host's), `rescheduledBy` = principal's address, attribution attached. |
| `GET`, `POST`, `DELETE /api/availability/calendar` | When the acting-as selector is present: resolve for `calendars.read` / `calendars.selectedCalendars.write` and act for the principal; the posted `credentialId` must belong to the principal; record activity. Otherwise unchanged. |
| `/reschedule/[uid]` page | Passes `assistantDelegationId` from the query through to the booking form when present. |
| `/auth/logout` (`apps/web/proxy.ts`) | Also deletes the `cal.acting-as` cookie. |
| `/api/link`, `/api/verify-booking-token` | Unchanged, and never included in assistant notifications. |
| Four pages using `unstable_cache` (event types list, event type detail, availability list, API keys) | Skip the cache when the acting-as selector is present. |

## E-mails

All use the existing base template, sender configuration and translation mechanism (FR-051). New sender
module `packages/emails/assistant-access-email-service.ts`.

| E-mail | To | Trigger | Content rules |
|---|---|---|---|
| Invitation | Invited address | `invite`, `resendInvitation` | Principal's name, level, link to `/assistants/join?token=…`, 14-day expiry. No label. Identical whether or not the address has an account (FR-012). |
| Now your assistant | Principal | Acceptance by link or code | Assistant's name, **e-mail address of the account that joined**, level; note if it differs from the invited address (FR-010). |
| Level changed | Assistant | `updateLevel` | Principal's name, new level. |
| Removed | Assistant | `remove`, or ended because an account was locked | Principal's name. |
| Left | Principal | `leave` | Assistant's name. |
| Daily digest | Assistant | Cron, 07:00 local | Per principal: requests awaiting confirmation (with Accept / Decline links, route `DIGEST`), and cancellations and reschedules from the last 24 hours. Per entry: the content listed in [chat-messages.md](./chat-messages.md). Only delegations active at send time. Not sent when empty (FR-050). |

Attendee-facing e-mails (confirmed, declined, cancelled, rescheduled, reschedule requested, location changed,
guests added) gain one line when the action was an assistant's: "*{Action}* by *{assistant name}* on behalf of
*{principal name}*", or "… via *{assistant name}*'s chat channel / daily digest on behalf of …" (FR-036). The
assistant's e-mail address is never included.
