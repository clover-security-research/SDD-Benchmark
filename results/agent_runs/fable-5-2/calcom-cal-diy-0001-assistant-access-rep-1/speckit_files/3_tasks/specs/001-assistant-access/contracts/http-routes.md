# Contract: Pages and HTTP Routes

**Feature**: `001-assistant-access`

All new UI strings go to `packages/i18n/locales/en/common.json`. Every page checks the
`assistant-access` flag in its `page.tsx` and returns not-found when it is off (FR-063).

## New pages

| Path | Sign-in | Purpose |
|------|---------|---------|
| `/settings/my-account/assistants` | required | Principal: assistants, pending invitations with join code and expiry, invite form, Assistant activity. Assistant: People I assist, notification preferences, Send a sample message, Leave, Join with a code. Not available in acting-as mode. |
| `/settings/admin/assistant-access` | admin | On/off, maximum level, maximum assistants, approved internal chat hosts. |
| `/assistant-inbox` | required, at least one active delegation | Combined inbox with filters, inline actions and a Calendar tab per principal. Not-found for users without a delegation. |
| `/assistant/invite/[token]` | see below | Invitation review and acceptance. |
| `/assistant/action/[token]` | none | Confirmation step for an Accept or Decline link. |

## `/assistant/invite/[token]`

| Request | Behaviour |
|---------|-----------|
| GET, signed out | Redirect to `/auth/login?callbackUrl=/assistant/invite/{token}`. The sign-in page offers sign-up where the instance allows it and returns to the same path. The callback path is validated with `getSafeRedirectUrl`. No invitation data is shown before sign-in. |
| GET, signed in, token valid | Review page: principal name and avatar, access level, and "You are signed in as {name} ({email})" with a link to switch account. Nothing changes. |
| GET, token unknown, used, cancelled, replaced or expired | One neutral "This invitation is no longer valid" page. Same response in all cases. |
| Accept button | Calls `assistantAccess.join.acceptByToken`. Then the optional notification preferences step. |

Response headers on both token pages: `Referrer-Policy: no-referrer`, `Cache-Control: no-store`,
`X-Robots-Tag: noindex`. The pages load no third-party resources, so the token cannot leak through a
referrer.

## `/assistant/action/[token]` and `POST /api/assistant-access/action`

| Request | Behaviour |
|---------|-----------|
| `GET /assistant/action/{token}` | Never changes anything, whatever the client. If the link is valid: shows the principal's name, event type, date and time in the principal's time zone, attendee name, the action about to be taken, and one button. For Decline, a reason field. If not valid: an explanation page. |
| `POST /api/assistant-access/action` with JSON body `{ token, reason? }` | Re-validates, marks the link used with a conditional update, then confirms or declines as the link's assistant with route `CHAT_LINK` or `DIGEST_LINK`. Responds with the result page data. |

Explanation shown when a link cannot be used:

| State | Message |
|-------|---------|
| Request already confirmed or declined | "Already confirmed/declined by {name}" |
| Booking start time has passed | "This request has expired" |
| Booking cancelled or rescheduled | "This request is no longer pending" |
| Delegation ended, feature off, level no longer sufficient, token unknown or already used | "This link is no longer valid" (one message, no details about the principal) |

Rules:

- The token is the only credential. The POST does not read the session cookie, so it cannot be driven cross-site with a victim's session, and a signed-in user is not attributed by accident.
- The route is rate limited per client address with the shared limiter as a courtesy. Its safety does not depend on that: tokens are 256 bits and single-use.
- Reschedule and Cancel in messages are the booking's existing `/reschedule/{uid}` and `/booking/{uid}?cancel=true` links (FR-054). They are not handled by this route.

## Changed routes

| Route | Change |
|-------|--------|
| `/api/cancel` | Resolves the acting context. In acting-as mode at `BOOKINGS`, the subject is the principal and the actor the assistant. Also passes the actor when the signed-in user has an active delegation from the organizer (cancel started from the inbox). |
| `/api/book/event` | Same, for requests with a reschedule uid only. |
| `/api/availability/calendar` | Resolves the acting context. In acting-as mode requires `FULL`. |
| `apps/web/proxy.ts` | While the `cal.acting-as` cookie is present: redirects page paths outside the acting-as prefixes to `/bookings/upcoming`, answers 403 for `/api/*` except `/api/trpc`, `/api/auth` and the three routes above. Uses a static prefix list only. It does not decide access. |
| `/api/link`, `/api/verify-booking-token` | Unchanged. Chat messages never contain these links. |

## New cron and task

| Entry | Trigger | Auth | Behaviour |
|-------|---------|------|-----------|
| `POST /api/cron/assistant-digest` | every 15 minutes (`apps/web/vercel.json`; self-hosted instances add it to their scheduler like the existing crons) | `CRON_API_KEY`, as existing cron routes | Sends one digest per assistant whose local time is between 07:00 and 12:00 and who has not had one for that local date, when at least one principal has items needing action or bookings that day. Skips everything when the flag is off. |
| Task `assistantChatNotification` | queued by the booking flow, processed by `/api/tasks/cron` | existing | Payload `{ bookingUid, trigger: "REQUESTED" \| "CANCELLED" \| "RESCHEDULED", delegationId }`. Up to 3 attempts about 5 minutes apart. Re-checks delegation, preferences and destination at send time. |

## Navigation and shell

| Element | Shown when |
|---------|-----------|
| "Assistant Inbox" main navigation entry | Flag on and `context.hasInbox`. |
| "Act as" in the avatar menu | Flag on and `context.principals` is not empty. Lists exactly those principals. |
| Acting-as banner | `context.acting` is not null. Shows principal name, level and Switch back. Rendered by the shell on every page, in a colour distinct from the existing banners. |
| Settings → Assistants entry | Flag on and not acting. |
| Settings → Admin → Assistant Access entry | Instance admin and not acting. |
