# Session Pack Interfaces

These are the v1 application contracts for the browser and embedded booking experience. They describe behavior and payload shape for implementation; exact tRPC procedure names and route slugs may follow adjacent repository conventions.

## Shared response types

```ts
type PackOfferSummary = {
  id: string;
  owner: { name: string; publicPath: string };
  slug: string;
  title: string;
  description: string | null;
  sessionCount: number;
  price: number; // integer minor units
  currency: string;
  validityDays: number | null;
  coveredEvents: Array<{ eventTypeId: number; title: string; practitionerName: string; publicPath: string }>;
};

type PackAvailability = {
  purchaseId: string;
  title: string;
  remainingSessions: number;
  expiresAt: string | null;
  eligible: boolean;
  unavailableReason?: "NOT_COVERED" | "CLOSED" | "EXPIRED" | "EMPTY";
  upcomingBookings: Array<{ bookingUid: string; eventTitle: string; startTime: string; attendeeName: string }>;
};
```

Public responses never contain the raw management bearer token, token hash, payment credentials, provider secrets, or another buyer/member's private details. Pack availability lookup returns only matching holder/member entitlements for the submitted email and queried event.

## Public sales and purchase

| Operation | Input | Result and behavior |
|---|---|---|
| Read public offer | Owner public path and offer slug | Return an active offer only when the global flag is enabled. Archived, unknown, or hidden offers resolve as not found. Include grouped covered events. |
| Start purchase | Offer ID, buyer name/email, return URL | Validate active offer, flag, payment provider, normalized email purchase limit, and current price. Create/reuse an idempotent pending purchase and start provider checkout. Return provider redirect/checkout data, never a management link. |
| Complete purchase | Provider-signed callback and provider purchase reference | Verify provider callback through the pack payment adapter. Atomically transition pending to active once, set expiry/balance, and enqueue confirmation. Duplicate callbacks return the existing result. Failed payments never activate the balance. |
| Record manual purchase | Authenticated host input: offer, buyer name/email, optional recorded amount/reference | Create active purchase and initial ledger entry immediately. This operation is host-authorized and does not call a payment provider. |

## Host offer and purchase management

Host operations require an authenticated user and ownership/team permission for the offer. Enforce feature availability in the server procedure/service even if UI controls are hidden.

- Create/edit offer: title, description, slug, 1–100 sessions, positive price/currency, optional 30–730 day validity, selected supported payment app, optional per-email limit, and one or more public eligible event type IDs.
- Duplicate offer: copy editable fields and eligible events into a new owner-scoped slug; do not copy purchases.
- Archive offer: remove it from all public discovery/sales reads immediately; preserve existing purchases and booking eligibility.
- Delete offer: allowed only when it has no purchases.
- List purchases: return buyer/member information, status, balance, expiry, ledger-adjusted balance history, and linked redemptions for offers the host can manage.
- Close purchase: transition an active purchase to closed, preventing new use while preserving bookings and history.
- Adjust balance: `{ purchaseId, delta, note }`; require non-zero integer delta, a non-empty note, and a resulting balance at or above zero. Record actor and ledger entry atomically.

## Booking lookup and redemption

| Operation | Input | Result and behavior |
|---|---|---|
| Find packs for booking | Event type ID, normalized booking email, requested occurrence/seat count | Return matching active/unexpired holder/member purchases, eligible status, current balance, expiry and upcoming pack bookings. Order eligible choices by expiry ascending with no-expiry last. Minimize other purchase/member information. |
| Create pack booking | Normal booking input plus selected purchase ID | Revalidate feature, current event coverage/public status, booking email authorization, purchase state/expiry, and sufficient total balance inside booking transaction. On success, create normal booking and one pack redemption per occurrence/seat, set booking paid for ordinary confirmation behavior, and skip event charge creation. If any check fails, return a clear typed error and permit ordinary payment where the event supports it. |
| Reschedule pack booking | Existing booking credentials and normal replacement booking input | Carry the existing redemption to the replacement without an additional session debit. The operation is idempotent and preserves existing event rescheduling rules. |
| Cancel pack booking | Existing booking cancellation input | On successful cancellation, append exactly one return movement per redemption. Failed or repeated cancellation does not change balance again. |

Recurring booking requests must be rejected before mutation when the requested occurrence count exceeds available balance. Seat bookings consume one session for each attendee/seat that is booked with a pack. Pack use bypasses event payment only; existing confirmation, verification, booking-limit, seat, cancellation and notice rules continue to apply.

## Bearer-link purchase management

The management route accepts a purchase-specific random bearer token. The server hashes the supplied token and authorizes access only to that purchase. The view exposes offer terms, current balance, expiry, member list, and past/upcoming redemption snapshots with available booking links. Add/remove member operations require the same bearer token, enforce five current members and normalized unique emails, and do not send invitations. Members cannot mutate the member list. Never place the token in logs, analytics, or API response fields beyond the URL sent to the holder at activation.

## Notifications

- Successful online and manual purchase activation sends one buyer confirmation with offer details, purchased quantity, expiry, and private management link.
- Pack-funded booking communications identify the pack and current balance and include the management link for the buyer.
- A low-balance notice is emitted once when balance reaches one. An expiry notice is emitted once seven days before expiry if balance remains positive.
- Notification dispatch is idempotent; persist a sent marker/unique notification event before or with enqueueing to avoid duplicate messages on retries.

## Error behavior

Use existing tRPC validation/authorization error patterns for procedures and normal not-found behavior for unknown public offers/tokens. Pack booking failures return typed, user-displayable reasons for unavailable, ineligible, expired, closed, empty, or insufficient balance states. Provider errors keep purchases pending and can be retried safely. Never return raw database/provider exceptions or sensitive token/credential fields.
