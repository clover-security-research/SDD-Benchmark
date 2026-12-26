# Contract: Pages, booking form and emails

All text uses `t()` with keys in `packages/i18n/locales/en/common.json`.

## Pages

| Page | Route | Notes |
|---|---|---|
| Packs list, approval requests | `/event-types/packs` | Navigation item shown when `packs.access.showPacks` is true |
| Create, edit | `/event-types/packs/new`, `/event-types/packs/[id]` | Valid for picker shows "Waiting for approval" |
| Holders, one purchase | `/event-types/packs/[id]/holders`, `.../holders/[purchaseUid]` | Owner only |
| Sales page | `/[user]/packs/[slug]` | Event types grouped by host; clear message when it cannot be bought |
| Checkout result | `/booking/packs/checkout/[token]` | "Check your email"; never shows the pack link or the full email address |
| Open private link | `/booking/packs/open#<token>` | Exchanges the token and clears the fragment |
| Manage pack | `/booking/packs/manage/[purchaseUid]` | Requires proof; otherwise shows the same confirmation prompt for any uid |

Permission checks are in `page.tsx`. Pages under `/booking/packs` cannot be framed, send no referrer and are not indexed. The public profile gets a Packs tab when the owner has packs on sale, and does not redirect to a single event type in that case.

## Booking form

`BookEventForm` receives the panel as an optional slot from `BookerWebWrapper`. The Platform atoms do not pass it, so they are unchanged. The panel works in the embed because it uses the same wrapper.

| State | Shown |
|---|---|
| Event type not covered | Nothing |
| Covered, email not confirmed | "Have a pack? Confirm your email to use it", identical for every address |
| Confirmed, usable packs | Your sessions panel, first-expiring pack selected, or the one from Manage pack |
| Confirmed, no usable packs | A short neutral line, normal payment |
| Pack selected | Price and payment hidden, button "Book with pack", occurrences limited to sessions left |
| Reschedule with carry-over | No price and no panel |

- The email field is debounced, and an answer for an earlier address is ignored.
- "Forget this email on this device" is available in the panel.
- `?pack=<purchaseUid>` from Manage pack only preselects. The server checks proof as usual.
- The panel is a labelled group with radio buttons. Status changes are announced to screen readers.

## Emails

| Email | To | Content |
|---|---|---|
| Pack purchased | Holder | Pack, sessions, expiry, own management link |
| Pack running low | Holder | Pack, 1 session left, own link |
| Pack expiring | Holder | Pack, sessions left, date, own link |
| Holder link replaced | Holder | New link |
| Approval request, terms changed | Event type owner | Terms and a link to the signed-in approval page. Opening the email never approves |
| Confirmation code | Address entered | Code only |

Booking emails (request, confirmation, reschedule, seat, cancellation, rejection):

| Recipient | "Paid with pack" block |
|---|---|
| Main attendee whose session it is | Title, sessions left after the change, own link |
| Hosts and team members | Title only |
| Guests and other seat holders | Nothing |

The block comes from a separate argument (`PackEmailContext`), never from `CalendarEvent`.
