# Contract: pages, emails and outgoing webhooks

All user-facing strings are added to `packages/i18n/locales/en/common.json` and rendered with `t()`.

## Pages

| Address | Audience | Shows | Rules |
|---------|----------|-------|-------|
| `/event-types/packs` | signed-in | The caller's packs; create, edit, duplicate, archive, delete | Permission check in `page.tsx`. 404 when the flag is off. Navigation item **Packs** appears when the flag is on and the user has an installed payment app or has coverage requests |
| `/event-types/packs/new`, `/event-types/packs/[packId]` | pack owner | Details, **Valid for** (own event types, search, state per event type), **Holders** | 404 for anyone but the owner |
| `/event-types/packs/requests` | signed-in | Requests to cover event types the caller manages: approve, decline, withdraw | Shows pack title and owner only |
| `/[user]?tab=packs` | public | **Packs** tab listing the user's on-sale packs | Tab is absent when there are none or the flag is off |
| `/payment/packs/[user]/[pack]` | public | Sales page: title, description, sessions, price, validity, covered event types grouped by host with name and avatar, name and email form, checkout | 404 when archived, off sale, unknown or flag off. Title and description rendered as text |
| `/payment/pack-purchased/[purchaseUid]` | public | "Payment received" or "Waiting for payment"; tells the buyer to look for the email | Reads status only. Shows no pack, buyer or balance details |
| `/payment/pack/[token]` | whoever holds the link | **Manage pack**: pack, sessions left, expiry, members (add, remove), past and upcoming sessions linking to booking pages, **Book with this pack** per covered event type and per buyer or member | `noindex, nofollow`; `Referrer-Policy: no-referrer`; unknown token gives the standard not-found page; misses rate limited |

No new top-level route and no route under `/[user]/...` is added (see [research.md](../research.md) R7).

## Booker (existing event type pages and embed)

| State | What the booking form shows |
|-------|-----------------------------|
| Event type has no packs, or flag off | Unchanged |
| Event type has packs, email not confirmed on this browser | The same **Use a session pack** control for every visitor and every typed email. Using it sends a code to the typed address and asks for it. Price and payment step unchanged |
| Email confirmed, no usable covering pack | "No pack for this address can be used here." Price and payment step unchanged |
| Email confirmed, one or more packs | **Your sessions**: each pack as "{title} — {left} of {total} left, valid until {date}" with host name; soonest-expiring pre-selected with **Use a session from this pack** ticked; upcoming sessions; price and payment step hidden; button **Book with pack** |
| Client unticks | Price and payment step return; button back to normal |
| Recurring event type with a pack selected | Occurrence count capped at sessions left |
| Arrived from Manage pack | As "email confirmed", limited to that pack, pre-selected |

Booking page (`/booking/[uid]`): the label **Paid with pack**. "{title} · {n} left" is added only for a viewer whose browser has confirmed the main booker's email, or the signed-in pack owner.

Host Bookings list and details sheet: the label **Paid with pack**.

## Emails

| Email | To | When | Contains | Never contains |
|-------|----|------|----------|----------------|
| Pack purchased | buyer | activation; manual addition; link replaced or buyer email corrected (with the new link) | pack title, host, sessions, expiry, Manage pack link | |
| Booking emails, main booker | main booker | as today | "Paid with pack" block in place of the payment block: pack title, sessions left after this booking. Manage pack link only if the main booker is the buyer | Manage link when the booker is a member |
| Booking emails, host | organiser, team members | as today | "Paid with pack" and the pack title | Manage link, balance, buyer |
| Booking emails, guests and other attendees | guests, other seat holders | as today | the label "Paid with pack" | title, balance, Manage link |
| Pack running low | buyer | a booking leaves exactly one session; at most once per day per purchase | title, sessions left, Manage pack link | |
| Pack expiring | buyer | seven days before expiry, sessions left, once | title, sessions left, expiry, Manage pack link | |
| Pack members changed | buyer | a member is added or removed | who was added or removed, Manage pack link | (members are not emailed) |
| Coverage requested | people who can manage the event type | a pack owner adds their event type | pack title, owner, event type, link to `/event-types/packs/requests` | holders |

Calendar invitations and calendar entries carry nothing about the pack.

## Outgoing webhooks

No new trigger. The payloads of `BOOKING_CREATED`, `BOOKING_REQUESTED` and `BOOKING_RESCHEDULED` for pack bookings gain:

```json
{ "sessionPackPurchaseUid": "0f3c…" }
```

The field is absent for other bookings. No pack title, balance, buyer or link is included.
