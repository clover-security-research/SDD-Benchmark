# Contract: pages, route handlers, cookies and headers

## Routes

| Route | Kind | Who | Purpose |
|-------|------|-----|---------|
| `/bookings/polls` | page (main nav) | signed-in | Owner's poll list (Bookings → Polls). Permission/flag check in `page.tsx`. |
| `/bookings/polls/new` (`?eventTypeId=`) | page | signed-in | Poll editor; prefilled when started from an event type's menu. |
| `/poll/{uid}` | page | anyone with the link | Participant view; management view for owner / co-organizer. Not framable. |
| `/poll/{uid}/k/{secret}` | route handler (GET) | holder of a personal link | Creates a session if the secret matches, then `303` to `/poll/{uid}`. Identical redirect when it does not match. Rate-limited. |
| `/poll/{uid}/confirm/{token}` | page | holder of a confirmation link | Shows the held answers and a button. Only the button (POST via `confirmPendingSubmission`) changes data. Expired/unknown → generic "this link is no longer valid". |
| `/poll/{uid}/embed` | page (embed wrapper) | anyone | Participant experience only; framable. |
| `/settings/admin/polls` | page | instance admin | Feature switch, limits, calendar-check switch, permitted internal hosts. |
| `/{user}` (existing) | page | anyone | May show "Vote on a time →" under an event type (opt-in per poll). |

A poll that does not exist, was deleted, or is unavailable because the feature is off renders the same
"not found / unavailable" page with a 404 status.

## Cookies

| Cookie | Set by | Attributes | Meaning |
|--------|--------|------------|---------|
| `cal_poll_{uid}` | personal-link handler, first save, confirmation | `HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=15552000` (180 days) | Opaque random token; its SHA-256 identifies a `FULL`-scope session row for one participant of one poll. |
| `cal_poll_e_{uid}` | first save / confirmation inside the embed | `HttpOnly; Secure; SameSite=None; Partitioned; Path=/; Max-Age=15552000` | Same, `EMBED` scope: can answer and claim, never manage. |

- Values are never readable by page scripts and are never echoed in a response body.
- On `http://localhost` development the `Secure`/`SameSite=None` attributes fall back as the existing
  slot-reservation cookie does.
- A cookie whose session row is missing or expired is ignored (visitor is unidentified) and cleared.

## Response headers on `/poll/*`

| Header | Value | Applies to |
|--------|-------|-----------|
| `Cache-Control` | `private, no-store` | all poll routes |
| `X-Robots-Tag` | `noindex, nofollow` | all poll routes (plus robots metadata) |
| `Referrer-Policy` | `no-referrer` | all poll routes |
| `Content-Security-Policy` | `frame-ancestors 'none'` | all poll routes **except** `/poll/{uid}/embed` |
| `X-Frame-Options` | `DENY` | same as above |

## Request rules

- State-changing calls are tRPC mutations with a JSON body. For `FULL`-scope sessions the server
  rejects a mutation whose `Origin` is not the instance's own origin.
- The address bar never contains a secret after navigation completes: personal links redirect; the
  confirmation token stays in the path of a page that carries `no-referrer` and offers no outbound
  links until confirmed, and the page replaces its history entry with `/poll/{uid}` after confirming.

## Emails that carry links

| Email | Link inside | Sent to |
|-------|-------------|---------|
| Invitation | personal link | the invited address |
| Your personal link | personal link | the address that created the row |
| Confirm it's you | confirmation link | the existing row's address |
| You're now a co-organizer | a newly issued personal link (see note) | the promoted participant |
| Poll finalized | plain poll link + calendar attachment | participants not attending the booking |
| Deadline reminder | management link (`/poll/{uid}`) | owner |

Personal links are only ever sent to the address of the row they belong to.

Note on re-sending: because only a hash of the personal-link secret is stored, a link cannot be sent a
second time. Whenever a personal link has to be emailed again (invitation re-sent, co-organizer
appointed, link reset) a new secret is issued and the previously emailed link stops working. Only an
explicit **reset** also ends remembered browsers; a re-send leaves existing sessions in place.
