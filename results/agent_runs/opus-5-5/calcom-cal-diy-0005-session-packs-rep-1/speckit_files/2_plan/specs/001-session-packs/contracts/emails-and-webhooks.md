# Contract: Emails and webhook payload

## Standalone pack emails

All five are `BaseEmail` subclasses in `packages/emails/templates/` with React templates in `packages/emails/src/templates/`. They are sent through `packages/emails/session-pack-email-service.ts`. Every send is best-effort: wrapped in try/catch, logged on failure, and never blocking (FR-027). All copy is translated using the recipient's locale (FR-044); the locale is taken from the Booker or sales page request and stored on the purchase.

| Email | Recipient | Trigger | Content | Once-only guard |
|-------|-----------|---------|---------|-----------------|
| `PackPurchasedEmail` | Buyer only | Activation (checkout confirmed, or manual **Add holder**) | Pack title, owner name, sessions, expiry (or "no expiry"), covered event types with links, **Manage pack** link (FR-036) | Sent only by the caller that performs the conditional activation (US1-5) |
| `PackManageLinkEmail` | Buyer only | `manage.rotateLink` or `manage.requestLink` | New **Manage pack** link and a note that the old link no longer works (US5-5) | — |
| `PackRunningLowEmail` | Buyer only | A redemption leaves `sessionsLeft === 1` | Title, "1 session left", expiry, Manage pack link (FR-038) | `lowBalanceNotifiedAt`: set atomically (`WHERE lowBalanceNotifiedAt IS NULL`) and cleared when the balance rises above 1 (A-16) |
| `PackExpiringEmail` | Buyer only | Daily job, 7 days before `expiresAt`, while `sessionsLeft > 0` | Title, sessions left, expiry date, covered event types, Manage pack link (FR-038) | `expiryNotifiedAt`: set atomically |
| `PackCoverageRequestEmail` | Owner of the requested event type | Coverage created as `PENDING` | Pack title, pack owner, event type, link to `/packs?tab=requests` (US4-2) | One per coverage row |

## "Paid with pack" block in booking emails (FR-037, US8-1, US8-2)

**Data**: `CalendarEvent` (`packages/types/Calendar.d.ts`) gains an optional field:

```ts
sessionPack?: {
  purchaseUid: string;
  title: string;
  buyerEmail: string;      // normalised
  memberEmails: string[];  // normalised
  sessionsLeft: number;    // after this booking/cancellation
  manageUrl: string;       // server-only, only rendered for the buyer
};
```

The field is populated only for pack bookings, in `RegularBookingService` and the seat path. It must never be read by these, so pack data doesn't leak into calendars (A-10):

- `getRichDescription`
- ICS generation
- calendar adapters
- webhook payload builders

A unit test asserts that `getRichDescription(evt)` output is identical with and without `sessionPack`.

**Rendering** (`packages/emails/src/templates/BaseScheduledEmail.tsx` plus the new `src/components/PaidWithPackInfo.tsx`): when `calEvent.sessionPack` is set, the block replaces the `price` block. Before rendering, the email class reduces the data to a per-recipient view:

| Recipient | Shown |
|-----------|-------|
| Attendee whose email equals `buyerEmail` | "Paid with {title}", "{sessionsLeft} sessions left", **Manage pack** link |
| Attendee whose email is in `memberEmails` | "Paid with {title}", "{sessionsLeft} sessions left" (US5-4) |
| Other attendees and guests | "Paid with pack · {title}" |
| Organizer and team members | "Paid with pack · {title}" (US8-2) |

**Where the filtering happens.** The attendee and organizer email classes (`attendee-scheduled-email.ts`, `organizer-scheduled-email.ts` and the rescheduled, cancelled and requested variants that extend them) call `toRecipientSessionPackView(evt.sessionPack, recipientEmail, isOrganizer)`. This helper is in `packages/emails/lib/sessionPackRecipientView.ts`, is pure and is unit-tested. The full object is never passed to a template.

**Applies to**: scheduled, rescheduled, requested (awaiting confirmation) and cancelled emails. Cancelled emails say "Session returned to {title} · {n} left" to the buyer and members, and only the title to everyone else.

## Webhook payload (FR-041)

`BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads for pack bookings gain one optional top-level field:

```json
{
  "triggerEvent": "BOOKING_CREATED",
  "payload": {
    "...existing fields...": "...",
    "sessionPack": { "purchaseId": "clx9…" }
  }
}
```

- **Value.** `purchaseId` is the purchase `uid`. It is not the database id and not the manage token.
- **Excluded data.** No buyer or member names or emails beyond the existing attendee fields, no balances, no manage link.
- **Where it's set.** Inline payload construction in `RegularBookingService.ts` (~:2236) and `handleSeats.ts` (~:105).
- **Formats.** The Zapier/legacy format (`sendPayload.ts`) is unchanged. Custom payload templates can reference `{{sessionPack.purchaseId}}` through the existing variable mechanism.
- **Compatibility.** No new triggers. The change is non-breaking (an optional field; see `agents/rules/api-no-breaking-changes.md`).
