# Contract: pages, links, cookie, cron, emails

## Pages (Next.js App Router, `apps/web/app`)

| Route | Audience | Notes |
|-------|----------|-------|
| `/bookings/polls` | signed-in | Polls list (tab under Bookings): edit, close, duplicate, export, delete, share |
| `/bookings/polls/new` (`?eventTypeId=`) | signed-in | Editor with week view; prefill + no-payment notice from an event type |
| `/poll/[publicId]` | anyone with the link | Poll page; loads the management panel when `canManage`. Not frameable. `noindex`, `Referrer-Policy: no-referrer`, `Cache-Control: private, no-store` |
| `/poll/[publicId]/embed` | embedding sites | Existing embed mechanism; view/answer/claim only; "Open poll page to manage" link for organizers (FR-049) |
| `/settings/admin/polls` | instance admin | Feature switch, limits, calendar-check switch, allowed internal hosts, stats. Permission check in `page.tsx` |
| `/[user]` (existing) | public | "Vote on a time →" under an event type when a qualifying poll exists (FR-048) |
| Event-types list (existing) | signed-in | Menu item "Create poll from this event type" → `/bookings/polls/new?eventTypeId=` |

When the feature is off, all poll routes render the standard not-found page and the navigation entries,
menu item and booking-page link are not rendered (FR-050).

## Links

| Link | Shape | Carried by |
|------|-------|------------|
| Poll link (share dialog + QR code) | `{WEBAPP_URL}/poll/{publicId}` | organizer shares it |
| Personal link | `{WEBAPP_URL}/poll/{publicId}#k={secret}` | invitation, personal-link, co-organizer and reset emails |
| Confirmation link (FR-015) | `{WEBAPP_URL}/poll/{publicId}#c={confirmSecret}` | confirmation email |

Behaviour of the poll page on load:
1. If the fragment has `k`: call `polls.redeemLink`, then remove the fragment with `history.replaceState`
   whether or not it was accepted.
2. If the fragment has `c`: call `polls.previewPending`, remove the fragment, show the held answers with a
   **Confirm** button; only the button calls `polls.confirmPending`.
3. Fragments are never copied into analytics, error reports or outbound links.

## Cookie

| Attribute | Poll page | Embed |
|-----------|-----------|-------|
| Name | `cal_poll_{publicId}` (with `__Secure-` prefix on HTTPS) | same |
| Value | random session token (server stores only its hash) | same |
| Flags | `HttpOnly; Secure; SameSite=Lax; Path=/` | `HttpOnly; Secure; SameSite=None; Partitioned; Path=/` |
| Lifetime | 180 days | 180 days |
| Grants | the row it belongs to; organizer abilities only if the row is a co-organizer **and** the session was proven by an emailed link | participant abilities only |

The cookie is cleared when the server no longer finds its session (reset, removal, expiry).

## Cron

`GET/POST /api/cron/polls` — authenticated with `CRON_API_KEY` like the existing cron routes; every minute
(`apps/web/vercel.json`; self-hosted schedulers call it the same way as the existing crons). Idempotent.
Work list: research R10. Responds `{ ok: true, processed: { … counts … } }`.

## Emails (`packages/emails`)

| Email | To | Trigger | Contains |
|-------|----|---------|----------|
| Poll invitation | invitee | `invite` | organizer name, title, optional message (plain text), personal link |
| Your personal link | participant | first save as a new row; `resetLink`; organizer email change | personal link |
| Confirm your answers | address typed by a non-recognised visitor that already has a row | `saveAnswers` / `join` outcome `CONFIRMATION_SENT` | confirmation link; says it can be ignored; expires in 24 h |
| You're now a co-organizer | row | `setRole → CO_ORGANIZER` | who asked, title, new personal link |
| Poll finalized | participants with an email | finalize (manual or automatic) | booked time, `.ics` attachment |
| Deadline reminder / closed without booking | owner | cron | title, deadline, reason |
| Booking confirmation / cancellation | as today | booking pipeline | unchanged existing emails |

All poll emails pass the per-address and per-visitor limits (FR-031). When a limit suppresses a mail, the
triggering request still returns its normal result.

## Webhooks

`BOOKING_CREATED` / `BOOKING_CANCELLED` fire from the existing pipeline; payload `metadata.pollId` carries
the poll's public id (US3-8). Receivers must treat it as informational.
