# Contract: emails

All strings come from `packages/i18n/locales/en/common.json` (FR-037). Locale for pack emails: the buyer's browser locale captured at checkout, otherwise English. Members are never emailed about packs (User Story 8, scenario 4).

| Email | Recipient | Trigger | Dedup |
|---|---|---|---|
| Pack purchased | Buyer | Purchase becomes `ACTIVE` (payment or manual add) | Single atomic activation |
| Pack running low | Buyer | A claim, return or adjustment leaves exactly 1 session | `lowBalanceNotifiedAt`, cleared when the balance rises above 1 |
| Pack expiring | Buyer | Daily cron, 7 days before `expiresAt`, sessions left > 0 | `expiringNotifiedAt` |
| Booking scheduled / rescheduled / requested (attendee and organizer) | Existing recipients | Existing triggers | Existing |

## Content

- **Pack purchased**: pack title, sessions, expiry (or "No expiry"), **Manage pack** link.
- **Pack running low**: pack title, "1 session left", Manage pack link.
- **Pack expiring**: pack title, sessions left, expiry date, Manage pack link.
- **Booking emails**: the payment block is replaced by a "Paid with pack" block (pack title, sessions left after this booking, Manage pack link). The organizer-facing email shows the pack title but not the Manage pack link (it grants member management on the pack).

Sends go through the existing tasker so that slow or failed delivery never delays a booking (FR-018).
