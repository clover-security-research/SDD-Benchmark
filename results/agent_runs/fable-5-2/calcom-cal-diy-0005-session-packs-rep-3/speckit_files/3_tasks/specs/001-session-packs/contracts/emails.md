# Contract: emails

Templates follow the existing pattern in `packages/emails` (class in `templates/`, React component in `src/templates/`, send function in a `*-email-service.ts`). All text uses translation keys. Sending happens after commit, through the tasker; a failed send never affects a booking or a purchase (FR-029).

## New emails

| Email | To | Trigger | Content | Once-only guard |
|---|---|---|---|---|
| **Pack purchased** | buyer | purchase becomes `ACTIVE` (provider or manual) | pack title, host, sessions, expiry or "no expiry", manage link | activation is a single conditional transition |
| **Pack running low** | buyer | a session is taken and exactly 1 is left, and `sessionsTotal > 1` | pack title, 1 session left, expiry, link to sales page if still sold, manage link | `lowBalanceEmailSentAt` claimed with `UPDATE … WHERE "lowBalanceEmailSentAt" IS NULL` |
| **Pack expiring** | buyer | cron: `ACTIVE`, sessions left > 0, `expiresAt` within 7 days | pack title, sessions left, expiry date, manage link | `expiringEmailSentAt`, same pattern |
| **Your manage link** | buyer | re-send on request; owner replaced the link | manage link; if replaced, a line saying the previous link no longer works | — |
| **Pack coverage request** | owner of the event type | pack owner adds their event type | pack title, pack owner's name, event type title, link to `/packs/requests` | one per `PENDING` transition |
| **Email confirmation code** | address being proven | `requestEmailProof` | 6-digit code, valid 10 minutes. Re-uses the existing verify-by-code template. Says nothing about packs the address may hold | — |

Members never receive an email about being added or removed (FR-039). No email other than the buyer's own ever contains the manage link (FR-041).

## Booking emails for pack bookings

`CalendarEvent.packPayment = { purchaseUid, packTitle }` is the only pack data on the shared event object. When present, `BaseScheduledEmail` and its siblings (scheduled, rescheduled, requested, cancelled, seat variants) render a **Paid with pack** block in place of the payment block. What the block contains is resolved per recipient when that recipient's email is built:

| Recipient of this email | Block shows |
|---|---|
| The booker, and their address is the purchase's buyer email | "Paid with pack", pack title, sessions left after this booking, **Manage pack** link |
| The booker, and their address is a member email | "Paid with pack", pack title, sessions left |
| Organizer, team members, guests, any other attendee | "Paid with pack", pack title |

"The booker" means the attendee who made this booking or holds this seat — not guests added to it. Resolution is done by `PackEmailContextService.forRecipient(purchaseUid, recipientEmail, role)`; when it cannot resolve (purchase deleted, lookup error) the block falls back to the third row.

On cancellation emails the buyer/member variant shows the balance after the session was returned.

Pack information is not written into calendar event descriptions or ICS attachments.
