# Contract: booking request additions

Applies to the web booking route (`/api/book/event`, `/api/book/recurring-event` and the booker's tRPC/handler equivalents) and to `RegularBookingService`/`RecurringBookingService` inputs. **All additions are optional.** Requests without them behave exactly as today (FR-036, API v2 unaffected).

## Request body

```text
sessionPack?: {
  purchaseId: number            // chosen pack
  verificationCode?: string     // optional alternative to the cal-pack-proof cookie
}
```

Server-side checks, in order, before any booking row is created. Any failure returns HTTP 400 with `message: "This pack can't be used for this booking."` and consumes nothing:

1. Feature `session-packs` is on.
2. The purchase exists and is `ACTIVE`, and `expiresAt` is null or in the future.
3. The purchase's pack covers `eventTypeId` through an `APPROVED` coverage row.
4. The normalised `bookerEmail` equals the buyer's email or a member's email.
5. Proof of control of `bookerEmail`: a valid `cal-pack-proof` entry for it, or a valid `verificationCode`.
6. Atomic claim of `n` sessions succeeds (`n` = occurrences or seats). For recurring requests with more occurrences than sessions left, respond 400 with a distinct message naming the number left (D-10).

Existing validations still run: confirmation rules, `requiresBookerEmailVerification`, booking limits, minimum notice, seat rules.

## Behaviour when accepted

- Booking is created with `paid = true`, no `Payment` row, and the payment step is skipped regardless of event price, duration or host (FR-017, FR-021).
- "Requires confirmation" still produces a pending booking. Its redemption stays reserved until accept, reject or cancel (spec edge case).
- On a reschedule (`rescheduleUid` set) with a `sessionPack` whose redemption belongs to the original booking, a carry-over occurs instead of a claim (D-4).
- Any failure after the claim triggers compensation (D-2). The caller sees the original failure.

## Response additions

Booking response and the success page data include, when pack-paid: `{ sessionPack: { title, sessionsLeft, manageUrl } }`. `manageUrl` is only included for the booker's own response, never in host-facing payloads.

## Webhook payload

Booking payloads (created, rescheduled, cancelled, etc.) gain an optional `packPurchaseId: number | null`. No new trigger events. Hosts that do not own the pack receive only this identifier.
