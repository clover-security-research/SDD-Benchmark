# Contract: Pages, Booker and emails

All text uses `t()` with keys in `packages/i18n/locales/en/common.json`.

## Pages

| Path | For | Content |
|---|---|---|
| `/<username>/packs/<slug>` | Public | Sales page: terms, event types grouped by host, checkout form. If not on sale, says why and shows no form |
| `/<username>` | Public | "Packs" tab when the user has packs on sale; the single-event-type redirect is then skipped |
| `/packs/purchase/<token>` | Buyer | Payment status; polls until complete. Shows the invoice for Lightning. No balance and no link |
| `/packs/m/<code>` | Holder, member | Manage pack |
| `/packs`, `/packs/new`, `/packs/<id>` | Pack owner | List, editor, holders |
| `/packs/requests` | Practitioner | Approval requests; reachable without a payment app |

Permission and flag checks go in each `page.tsx`. When the flag is off, every page returns 404.

## Booker

| State | What is shown |
|---|---|
| Event type not covered | Nothing |
| Covered, email not confirmed | "Have a session pack? Confirm your email", identical for every email |
| Code requested | Existing `VerifyCodeDialog` |
| Confirmed, usable pack | "Your sessions" panel, first to expire selected |
| Confirmed, no usable pack | The panel is not shown; normal booking |
| Pack selected | Price and payment hidden; button reads "Book with pack" |
| Pack unticked | Normal price and button |
| Refused at submit | Standard message, list refreshed, nothing selected; the client chooses again |
| Recurring | Occurrences capped at sessions left |

- Changing the email clears the panel and the selection.
- Rescheduling a booking that still holds a session shows no panel. If the session was returned, the panel is available.
- "Book with this pack" opens `/<username>/<event>?pack=<purchaseUid>`. The parameter only pre-selects; access comes from the proof.

## Other screens

- Confirmation page: "Paid with 10-class pass · 6 left" for the person who booked, once proven; "Paid with pack" for anyone else.
- Cancel form: tells a proven client when the pack has expired or been closed and the returned session cannot be used.
- Bookings list and details: "Paid with pack" badge.

## Emails

| Email | To | Contains |
|---|---|---|
| Pack purchased | Buyer | Pack, sessions, expiry, own link |
| Pack running low, Pack expiring | Buyer | Balance, expiry, own link |
| Members changed | Buyer | Who was added or removed |
| Approval requested | Practitioner; for a team, its admins and owners | Pack, owner, price, sessions, notice that covered bookings bring no payment through Cal.diy |
| Booking emails (scheduled, requested, rescheduled, cancelled, declined, seats) | As today | "Paid with pack" replaces the payment block. Only the person who booked also gets the balance and own link |

Balance and links must not appear in calendar descriptions, ICS files, SMS or webhooks.
