# Contract: Booking form, public routes and host/buyer pages

**Scope**: Web UI (`apps/web`) and embed (`packages/embeds`, FR-046). Describes what the user-visible surface must do, the URLs, and the one new request field on booking creation.

## Public URLs

| URL | Purpose | Access | Permission check |
|-----|---------|--------|------------------|
| `/{username}?tab=packs` (Packs tab on public profile) | Lists active, non-archived packs | Public | Respects profile visibility. Hidden when flag off or no payment app (FR-045) |
| `/{username}/packs/{slug}` | Sales page (FR-007, FR-008) | Public | Permission and visibility in `page.tsx`, never `layout.tsx` (CLAUDE.md) |
| `/packs/manage/{manageCode}` | Buyer manage page: balance, members, sessions, "Book with this pack" (FR-013, FR-014) | Bearer (manage code) | Code lookup in `page.tsx`; unknown code returns 404 without revealing existence |
| `/packs` (host "Packs" area, FR-001) | Host list, create, edit, holders | Owner or team admin | Checked in `page.tsx` |
| `/packs/checkout/return?purchase={uuid}` | Post-payment return page; polls `getCheckoutStatus` | Public | Shows status only |

Sales page content (FR-007, US3 AS4):
- Covered event types grouped by practitioner, each group showing the practitioner's name and avatar.
- The buyer form asks for name and email only, then starts checkout (FR-008).
- An archived pack shows "This pack is no longer available" and no purchase button (spec Assumption). Existing purchases keep working.

## Booking form: "Your sessions" panel (FR-016 to FR-020)

Shown on the booking form for an event type **only when**:
- the flag is on,
- the event type is covered by at least one pack the visitor could use (checked through `sessionPacks.panel.forBooking` after the email field is filled and valid),
- and the panel returns at least one purchase.

Otherwise the form is unchanged, and no panel or hint is shown (US2 AS4, FR-047).

**Panel layout**:
- Heading "Your sessions".
- One row per purchase: pack title, "{sessionsLeft} of {sessionsTotal} left", "Expires {date}" (or "No expiry").
- Upcoming sessions list under each purchase, if any: date, time, event type, host. No links (FR-017, FR-018).
- Radio group: each purchase, plus "Don't use a pack" (FR-019). The soonest-expiring covering purchase is pre-selected (FR-016).

**When a pack is selected** (FR-020):
- The price and payment step are hidden.
- The submit button reads "Book with pack".
- The booking request carries `sessionPackPurchaseUuid`.

**When "Don't use a pack" is selected**: the normal payment flow is shown (FR-019).

**Refusal handling** (spec edge cases):
- If submission returns the pack-unavailable refusal, show "This pack can't be used for this booking.", re-run `panel.forBooking`, and clear the selection. The client does not retry automatically.

**Recurring events** (FR-027, US7):
- If a recurring event type is covered and a pack is selected, the occurrence count input is capped at `sessionsLeft`.
- The cap explains itself: "You have {n} sessions left, so this series is limited to {n} occurrences."
- If `sessionsLeft = 0`: the series cannot be created, with the message "No sessions are left on this pack."

**Seated events** (FR-025): The booking shows "This will use {seats} sessions." when a pack is selected. If the balance is less than the seat count, the selection is disabled with "Not enough sessions for {seats} seats".

**Email verification** (spec Assumption): If the event type requires booker email verification, the panel appears only after verification, and the pack booking follows the same verification.

**Confirmation** (FR-023, US2 AS2): The confirmation screen and the confirmation email show "Paid with {packTitle} · {sessionsLeft} left", and the payment block is replaced by this line.

## Booking creation request (additive only)

The existing booking creation request body gains one optional field:

```ts
sessionPackPurchaseUuid?: string | null; // absent or null = normal flow (FR-047)
```

Rules:
- When absent or null, the request is handled exactly as today. No code path changes.
- When present, the server re-validates everything (FR-021): purchase active, unexpired, covers the event type, sessions left >= seat count, booking email is buyer or member. The client's panel data is never trusted.
- Refusal returns the constant `PACK_UNAVAILABLE_MESSAGE` for every eligibility failure, so a forged uuid cannot be distinguished from an ineligible one (spec edge case "forged submission").
- The field is added to `bookingCreateBodySchema.ts` as optional, so existing clients (including embeds on older builds) are unaffected.

## Embed

The panel and the "Book with pack" submit label are rendered in the embed's booking form through the same components. The embed uses the same `sessionPacks.panel.forBooking` procedure, so no separate embed API is added (FR-046).
