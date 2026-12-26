# Contract: HTTP Routes and Pages

## Pages

| Path | Access | Purpose |
|---|---|---|
| `/settings/my-account/assistants` | Signed in | Assistants, invitations, people I assist, activity, preferences |
| `/assistant/join/[token]` | Sign-in required; returns here through `callbackUrl` | Shows principal and level, with an Accept button |
| `/assistant/join` | Signed in | Join with a code |
| `/assistant/inbox` | At least one usable delegation | Inbox and Calendar tabs |
| `/assistant/decide/[token]` | Public | Shows the request, with a Confirm or Decline button |
| `/settings/admin/assistant-access` | Instance admin | Limits, allowed chat servers, figures |

All return 404 when the flag is off, except the admin page. Pages with a token in the path send `Referrer-Policy: no-referrer`,
`Cache-Control: no-store` and `X-Robots-Tag: noindex`, and load no third-party scripts. Error reporting must remove these paths.

## `POST /api/assistant-access/acting-as`

Body: `{ delegationId: string | null, csrfToken: string }`. Uses the real session. Sets the cookie if the delegation is usable; `null`
clears it. Refused during admin impersonation. Returns `{ redirectTo }`: `/bookings/upcoming`, or `/assistant/inbox` after switching back.
The browser then does a full page load. Each switch is logged.

## `GET /api/assistant-access/ended`

Clears the cookie only if the delegation is no longer usable, then redirects to `/bookings/upcoming` with a notice. Otherwise it changes
nothing. This makes a state change on GET harmless.

## `POST /api/assistant-access/decide`

Form body: `{ token, reason? }`. No session is used.

**Token**: `base64url(payload).base64url(hmac)`

| Payload field | Meaning |
|---|---|
| `v` | Version, 1 |
| `b` | Booking uid |
| `s` | Start time, in epoch seconds |
| `d` | `accept` or `decline` |
| `g` | Delegation id |
| `r` | `CHAT` or `DIGEST` |

The signature is compared in constant time before the payload is parsed. Then, on both GET page and POST:

| Check | Page shown on failure |
|---|---|
| Signature valid, flag on, delegation usable | "This link no longer works", with no booking details |
| Organizer is still the delegation's principal, start time unchanged | "This link no longer works" |
| Status is `PENDING` | "Already confirmed", "Already declined" or "Cancelled" |
| Start time is in the future | "This request has expired" |

`HEAD` and `GET` never change a booking. The decision always comes from the signed token, never from the form.

## Changes to existing routes

**`/api/cancel` and `/api/book/event`** (the manage pages that notification links lead to):

1. Find the booking's current organizer. For `/api/book/event`, continue only if there is a `rescheduleUid`.
2. If the signed-in user has a usable delegation from that organizer and is not an attendee of the booking, run as the organizer,
   record the assistant, and set `cancelledBy` or `rescheduledBy` to the principal's email, replacing any value sent.
3. Otherwise behave exactly as today.

Route is `ACTING_AS` with an active state, otherwise `MANAGE_PAGE`. Attribution is passed as a server-side argument and is never read from
the request body.

## `POST /api/cron/assistantDigest`

Every 15 minutes, authorised like the existing cron routes (`CRON_API_KEY`, or `CRON_SECRET` from Vercel). Added to `vercel.json`,
`.github/workflows/` and `cron-tester.ts`. Retries use the existing `/api/tasks/cron`. Self-hosted instances must call both on a schedule.
