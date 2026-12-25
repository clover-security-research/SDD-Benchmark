# Contract: routes, personal links, remembered browsers, emails

## Pages

| Route | Who | Notes |
|---|---|---|
| `/bookings/polls` | Signed-in user | Own polls: open, edit, close, duplicate, delete, export. New "Polls" tab next to the booking status tabs. Session check in `page.tsx`. |
| `/bookings/polls/new` (optional `?eventTypeId=`) | Signed-in user | Poll editor. Also reached from "Create poll from this event type" in the event type menu (desktop and mobile menus). |
| `/poll/{publicId}` | Anyone with the link | Poll page. Shows the management panel to the owner and co-organizers. |
| `/poll/{publicId}/embed` | Embedding websites | Participant functions only. |
| `/settings/admin/polls` | Instance admin | Feature switch, limits, calendar check, allowed hosts, figures. |
| `/{user}` (existing) | Public | "Vote on a time →" under an eligible event type. |

With the feature off: `/bookings/polls*`, `/poll/*` and the embed respond 404, the
tab and menu entries are hidden, and the booking page link is not rendered.

### Response headers for `/poll/*`

| Header | Page | Embed |
|---|---|---|
| `X-Robots-Tag: noindex, nofollow` (and robots metadata) | yes | yes |
| `Referrer-Policy: no-referrer` | yes | yes |
| `Cache-Control: private, no-store` | yes | yes |
| `Content-Security-Policy: frame-ancestors 'self'`, `X-Frame-Options: SAMEORIGIN` | yes | no |

The server-rendered HTML of the poll page contains no participant data; all poll data
comes from `polls.get`.

## Personal link

```text
{WEBAPP_URL}/poll/{publicId}#k={participantId}.{signature}
```

- `signature = base64url(HMAC-SHA256(linkKey, pollId "|" participantId "|" linkVersion))`.
- `linkKey = HKDF-SHA256(CALENDSO_ENCRYPTION_KEY, info = "cal.polls.link.v1")`.
- Compared in constant time.
- The part after `#` is never sent to the server by the browser.

**Page behaviour on load**, before any other request:

1. Read `k` from the fragment.
2. Remove the fragment from the address bar (`history.replaceState`).
3. `POST polls.redeemLink { publicId, key }`.
4. On success, refetch `polls.get`; if answers for this poll are waiting in
   `localStorage`, offer to save them.

Links are produced only by the email-sending code. They are never returned by any
procedure, never written to logs, activity entries or task payloads.

## Remembered browser (cookie)

| Property | Page | Embed |
|---|---|---|
| Name | `__Host-cal-poll-{publicId}` | `__Host-cal-poll-e-{publicId}` |
| Value | `{participantId}.{sessionVersion}.{issuedAt}.{scope}.{signature}` | same, `scope = embed` |
| Signature key | `HKDF-SHA256(CALENDSO_ENCRYPTION_KEY, info = "cal.polls.session.v1")` | same |
| Attributes | `HttpOnly; Secure; Path=/; SameSite=Lax; Max-Age=15552000` | `HttpOnly; Secure; Path=/; SameSite=None; Partitioned; Max-Age=15552000` |

- On a development instance served over plain HTTP on localhost, the `__Host-` prefix
  and `Secure` are dropped. Production instances are HTTPS.
- A cookie is accepted only if the signature is valid, the participant row exists on
  that poll, `sessionVersion` equals the row's current value, and it is younger than
  180 days.
- At most 20 poll cookies per browser; setting a 21st clears the oldest.
- A cookie is set by: first save or claim that creates a row, `redeemLink`. It is
  cleared by `forget` and whenever it is found invalid.

## Viewer resolution

Applied on every procedure, in this order (research R7):

1. Owner: Cal.diy session user id equals the poll's owner, and not embed scope.
2. Valid poll cookie → the row's current role.
3. Cal.diy session with a verified primary email equal to a row's email → that row,
   participant capabilities only; the row is linked to the account.
4. Anonymous.

## First confirmation of an email (FR-021)

When `redeemLink` succeeds for a row whose `emailVerifiedAt` is empty: set
`emailVerifiedAt`, increment `sessionVersion`, then issue this browser's cookie with
the new value. Every browser remembered earlier for that row stops being recognised.

## Emails

All are new templates in `packages/emails`. User-supplied text is placed as text
only; subjects have line breaks removed.

| Email | To | Contains |
|---|---|---|
| Poll invitation | Each invited address | Poll title, organizer name, optional message, personal link. |
| Your personal link | The row's address | Poll title, personal link. Sent on first save, on duplicate-email attempts and `requestLink` (throttled: once per 10 minutes, 5 per day per row), and after a link reset or email change. |
| You're now a co-organizer | The row's address | Owner's name, poll title, newly issued personal link. |
| Poll finalized | Every row that is **not** an attendee of the booking | Booked time, title, location, calendar attachment. Attendees receive the normal booking confirmation, which already has the time and the attachment. |
| Deadline reminder | Owner | Poll title, deadline, response count, link to the poll. |
| Poll closed without a booking | Owner | Why auto-finalize did not book (no Yes answers, or the winning time has passed). |

Booking confirmation and cancellation emails are the existing ones.
