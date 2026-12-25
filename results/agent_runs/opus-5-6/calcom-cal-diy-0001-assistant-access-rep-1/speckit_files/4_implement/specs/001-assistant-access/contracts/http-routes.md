# Contract: HTTP Routes and Public Pages

## Acting as: `/api/assistant/act-as`

Always uses the assistant's own identity from `token.sub`, whether or not they are acting as someone.

| Method | Input | Result |
|---|---|---|
| `GET` | None | `{ current, principals: [{ delegationId, name, avatarUrl, level }] }`. The banner and menu use this list, which is the assistant's own and never the principal's |
| `POST` | `{ delegationId }` | Checks the delegation, sets the cookie with a new `contextId`, returns `{ redirectTo: "/bookings/upcoming" }`. Also switches directly between principals |
| `DELETE` | None | Clears the cookie. Works when the delegation has already ended |

`POST` and `DELETE` require JSON, the `x-cal-identity-context` header and an `Origin` that matches the web app. Signing out clears the cookie.

`GET /api/assistant/ended` clears the cookie only if access has really ended, then redirects to `/settings/my-account/assistants?ended=1`.

## Identity header

`x-cal-identity-context: self` or the page's `contextId`. Sent by `packages/trpc/react/trpc.ts`, `apps/web/app/_trpc/trpc-client.ts`, `CalendarSwitch.tsx`, `CancelBooking.tsx`, `create-booking.ts` and `create-recurring-booking.ts`.

| Page context | Current mode | Result |
|---|---|---|
| Matches | Any | Continue |
| Differs | Any | `IDENTITY_CONTEXT_CHANGED` |
| Missing | Self | Continue, for compatibility. Changes in `assistantAccess.*` are refused, because another site could otherwise send them with the visitor's cookies |
| Missing | Acting as | Reads continue; changes are refused |

## Existing booking routes

`/api/cancel`, `/api/book/event`, `/api/book/recurring-event` and `/reschedule/[uid]` apply these rules in order:

1. If the signed-in person has an active delegation from the booking's organizer, treat it as an assistant action, even if they also attend.
2. In acting-as mode, treat it as an assistant action for the current principal only.
3. If the person is the organizer, set `cancelledBy` or `rescheduledBy` from the verified account.
4. Otherwise behave as today, with one change: an unverified `cancelledBy` or `rescheduledBy` equal to the organizer's email is not stored. Existing reason rules are unchanged.

## Invitation page: `/assistant/join/[token]`

Shows the principal's name and level, with an Accept button. Opening it changes nothing. People who are not signed in go to `/auth/login` with a callback to the same page, and sign-up keeps the callback. In acting-as mode it asks the person to switch back first.

## Response page: `/assistant/respond/[token]?answer=accept|decline`

- `GET` shows the request and one confirmation button. Decline has an optional reason. It makes no change, even if scripts run.
- `POST /api/assistant/respond` accepts `{ token, answer, reason? }` as JSON, with a matching `Origin`.

| Result | HTTP | Shown to the visitor |
|---|---|---|
| Confirmed or declined | 200 | Outcome |
| Unknown link | 404 | This link is not valid |
| Already answered | 409 | This request has already been handled |
| Expired, or access ended | 410 | This link no longer works, with the reason. No booking details |

If the visitor is signed in and has their own active delegation from this principal, the answer is recorded as theirs. Otherwise it is recorded against the assistant the link was issued to.

## Headers and logging for token pages

Both token pages send `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `X-Robots-Tag: noindex` and `Content-Security-Policy: frame-ancestors 'none'`. They load no third-party scripts. Sentry and logger output replace the token with `[redacted]`. Operators must do the same in reverse-proxy logs; the admin guide says so.

## Digest cron: `POST /api/cron/assistant-digest`

Authorized with `CRON_API_KEY` or `Bearer CRON_SECRET`, like existing cron routes, and refused if neither is configured. Runs every 5 minutes. It sends due digests, marks expired invitations and removes old rate-limit rows. Repeating a run is safe.
