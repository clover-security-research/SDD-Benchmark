# Session Packs Interface Contracts

This feature uses Cal.diy's tRPC APIs and Next.js routes. Names below describe the intended operations; concrete router procedure names may follow neighboring conventions. They are application interfaces, not a commitment to add public API v2 support.

## Public sales page

**Route**: `/packs/[owner]/[packSlug]`

- Reads a published pack only when the global `session-packs` setting permits new sales.
- Shows title, description, price/currency, session count, validity, and eligible public events grouped by practitioner.
- Does not return owner credentials, buyer data, purchase counts, or private management tokens.
- Collects buyer name and email and initiates checkout using the pack's configured payment method.
- Rejects archived/unpublished offers, invalid buyer details, and a normalized email already at its completed-purchase limit.

## Checkout and payment callback

**Public mutation**: `sessionPacks.public.createCheckout`

**Input**: `packId` or owner/slug, buyer name, buyer email, and payment-provider fields required for the configured method.

**Result**: pending purchase reference and provider checkout/redirect data. No usable session or management token is returned before successful payment.

**Callback**: provider-specific payment callback/webhook route under `/api/webhooks/`.

- Verify provider authenticity and match the stored purchase, amount, currency, and provider payment identity.
- Activate the pending purchase and set its purchase time/expiry once, in an idempotent transaction.
- On success, send the buyer a confirmation email with the private Manage pack link. Failed or pending purchases cannot be redeemed.

## Owner operations

**tRPC namespace**: authenticated `sessionPacks.owner.*` procedures.

| Operation | Input and behavior | Authorization |
|---|---|---|
| `list` | Return the caller's offers and statuses. | Pack owner or an authorized manager under existing account/team permissions. |
| `create` | Validated offer fields and eligible event IDs. | Authenticated owner; feature flag on; selected payment credential belongs to the owner. |
| `update` | Editable offer fields and event coverage. Revalidate all public event IDs. | Same owner/manager authorization. |
| `duplicate` | Source pack ID and new slug/title; create an independent draft/copy. | Same owner/manager authorization. |
| `archive` | Stop future purchases while retaining purchases and their eligibility rules. | Same owner/manager authorization. |
| `delete` | Delete only if no purchase exists. | Same owner/manager authorization. |
| `createOfflinePurchase` | Pack ID, buyer name/email. Activate immediately with offer session/validity snapshot. | Same owner/manager authorization. |
| `listPurchases` | Buyer/member summary, balance, expiry/status, and related bookings. | Same owner/manager authorization. |
| `closePurchase` | Close one purchase; accepted bookings remain valid. | Same owner/manager authorization. |
| `adjustBalance` | Signed session delta and required note; append an attributable ledger event. | Same owner/manager authorization. |

All procedures use explicit Prisma projections and omit credential secrets, raw manage tokens, and unnecessary personal data.

## Public pack lookup and holder capability

**Public mutation/query namespace**: `sessionPacks.public.*`

- `lookupForBooking(email, eventTypeId)` returns only purchases matching the normalized email that are active, unexpired, open, and have a positive available balance. It identifies current-event eligibility, balance, expiry, and upcoming bookings. It does not return the Manage pack token or other buyers' information.
- The booking request carries a selected purchase identifier, but server booking orchestration rechecks status, expiry, event coverage, email authorization, and balance in the booking transaction.
- `getManagePack(token)` accepts the bearer token from the private URL and returns pack summary, remaining balance, expiry, current members, covered events, and past/upcoming bookings with permitted booking links.
- `addMember(token, name, email)` and `removeMember(token, memberId)` require a valid holder capability, enforce normalized email uniqueness and a maximum of five members, and do not send member notification email.
- Holder operations must not be callable with a member's email or a public purchase ID alone.

**Manage route**: `/packs/manage/[token]`. The token is a bearer credential; responses, analytics, and application logs must not include it. A holder can revoke access by rotating the token if token revocation is supported by the implementation.

## Booking and allocation behavior

- The standard web Booker and embedded Booker use the same purchase lookup and booking mutation contract.
- The UI defaults to the eligible purchase with the earliest dated expiry; no-expiry purchases sort after dated purchases. The client may select another eligible purchase or continue with regular payment.
- Server booking creation performs authoritative validation and atomically allocates one session per occurrence/seat. Insufficient balance, stale eligibility, removed membership, closed/expired purchase, or an invalid email fails pack redemption and leaves the booking uncharged by the pack.
- A valid pack booking is marked paid and skips event-price payment while preserving event confirmation and verification requirements.
- Cancellation before the event start returns one session once. Client reschedule transfers the existing allocation; a host-requested reschedule returns it for later use.
- Pack booking emails include pack name, post-booking balance, and Manage link instead of event payment details.

## Profile and feature toggle

- The public profile adds a Packs tab only when there is at least one published pack available for sale and the instance setting is enabled.
- When the instance flag is off, owners cannot create or publish packs and public sales/checkout are unavailable. Already-purchased balances remain manageable and redeemable, consistent with the rollout decision in [research.md](../research.md).
- The flag is checked on the server for mutations and public sales; hiding a UI control alone is not enforcement.
