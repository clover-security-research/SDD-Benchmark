# Contract: Public and buyer-facing session pack endpoints

**Scope**: Unauthenticated or secret-link endpoints: the public sales page, checkout start, the booker lookup, and the manage page. Procedures live in a public tRPC router (`packages/trpc/server/routers/publicViewer/sessionPacks/`). The manage page is a route in `apps/web` that verifies the manage code in `page.tsx`.

**Secrets**: the manage code (FR-038) is accepted only by manage endpoints and is never echoed back in lookups, public profile data, or logs.

## Public sales page

### `publicViewer.sessionPacks.getSalesPage`
- **Type**: query (public)
- **Input**: `{ username: string, slug: string }`
- **Output**: pack title, description, price, currency, `sessionCount`, validity text, host name, and covered event types grouped by practitioner with `name` and `avatarUrl` (FR-005).
- **Hidden**: archived packs return `NOT_FOUND` (FR-007). Event types hidden from the practitioner's profile are not listed.
- **Not included**: purchases, members, manage codes, payment credentials.

### `publicViewer.sessionPacks.startCheckout`
- **Type**: mutation (public)
- **Input**: `{ username: string, slug: string, buyerName: string, buyerEmail: string }`
- **Effect**: creates a `PENDING_PAYMENT` purchase with `publicId`, `manageCodeHash` (plain code generated and sent only in the confirmation email after activation), `source = CHECKOUT`, `sessionsSold` copied from the pack, and returns a payment redirect from the host's payment app (R-2, to be confirmed).
- **Refusals**:
  - Pack archived after the page was opened: `PRECONDITION_FAILED` with "This pack is no longer on sale" (edge case).
  - `purchaseLimitPerEmail` reached for the normalized email: `FORBIDDEN` with a clear message.
- **Output**: `{ purchasePublicId: string, paymentUrl: string }`

Payment confirmation is not an API the browser calls. It comes from the payment provider webhook through the existing success handling. On success the service sets `ACTIVE`, `activatedAt`, `expiresAt`, writes `ACTIVATED` audit, and sends the "pack purchased" email (FR-010, FR-034). Until confirmed, the purchase grants nothing.

## Booker lookup (booking form)

### `publicViewer.sessionPacks.lookupByEmail`
- **Type**: query (public; rate limited like other booker lookups)
- **Input**: `{ eventTypeId: number, email: string }`
- **Output**: `PackChoiceDto[]`, ordered covered-first, then expiry ascending (FR-014)
  ```text
  PackChoiceDto {
    purchasePublicId: string
    packTitle: string
    hostName: string
    sessionsLeft: number
    expiresAt: string | null
    covers: boolean          // true for this event type
    preselected: boolean     // true for exactly one item, the one expiring first among covered ones
  }
  ```
- **Filter**: `status = ACTIVE`, not expired, `sessionsLeft > 0`, the normalized email is the buyer's or a member's, and the pack covers `eventTypeId` (FR-014, FR-017 pre-check).
- **Disclosure (FR-015, SC-005)**: only the fields above. No upcoming sessions, no booking links, no member lists, no manage code.
- **Note**: the lookup is advisory. Booking creation re-checks everything (FR-017, D-7).

## Manage page

### `publicViewer.sessionPacks.getManagePage`
- **Type**: query (public, secret manage code)
- **Input**: `{ manageCode: string }` (hashed server-side, D-4)
- **Output**: full buyer view: pack title, host name, `sessionsLeft`, `expiresAt`, `members`, all past and upcoming sessions each with `bookingUid` link, covered event types with "Book with this pack" targets (FR-012).
- **Errors**: `NOT_FOUND` for unknown code (no detail about existence).

### `publicViewer.sessionPacks.addMember`
- **Type**: mutation (manage code)
- **Input**: `{ manageCode: string, name: string, email: string }`
- **Rules**: max 5 members per purchase, enforced in a transaction with a row lock (FR-029). No email is sent (FR-029). Duplicate or buyer's own email refused.
- **Errors**: `BAD_REQUEST` "You can add up to 5 people to this pack." when the sixth is attempted (User Story 5, scenario 3).

### `publicViewer.sessionPacks.removeMember`
- **Type**: mutation (manage code)
- **Input**: `{ manageCode: string, memberId: number }`
- **Effect**: removes the member. Upcoming bookings they made stay in place (User Story 5, scenario 4).

The manage code is the holder credential in v1. Members do not get their own manage code. They book by entering their email in the lookup (FR-030), so the manage page is not needed for them to book. Restricting add and remove to the holder therefore means restricting it to whoever holds the code, and the spec accepts that the code is a secret (FR-038). Member-scoped codes are out of scope for v1.

## Error envelope

Errors use the standard tRPC error shape. Messages are user-safe; they never include the email, the manage code, or internal ids.

## Compatibility

New router only. No existing public endpoint changes.
