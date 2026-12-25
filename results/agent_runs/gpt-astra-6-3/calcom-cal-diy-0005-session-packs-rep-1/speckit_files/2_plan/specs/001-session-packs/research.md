# Phase 0 research — Session Packs

## Sale settlement and limits

**Decision** — Reuse PaymentServiceMap discovery and the installed app clients through a separate pack checkout interface. Implement and contract-test stripepayment, paypal, hitpay, alby, btcpayserver and mock-payment-app. Dispatch verified pack references before booking-specific processing in packages/app-store/_utils/payments/handlePaymentSuccess.ts or equivalent provider handlers.

**Rationale** — packages/prisma/schema.prisma requires Payment.bookingId and packages/types/PaymentService.d.ts assumes calendar events. A dedicated attempt binds one provider account and purchase to exact minor units. Serialize checkout reservations and offline issuance on the offer. Reconcile abandoned checkouts against provider status before freeing capacity. Honor already authorized pending sales after archive or disablement.

**Alternatives considered** — Dummy appointments pollute calendars. Browser redirects provide no settlement evidence. Local timeouts alone allow late payments above the cap.

## Identity and discovery

**Decision** — Accept a server-confirmed verified account email or exchange a single-use email link for short-lived proof. For embeds, open verification on the Cal origin and let the initiating frame redeem a secret-bound challenge once. Keep proof in frame memory. Bind it to normalized email and audience. Recheck relationships on every operation.

**Rationale** — BookingFields and useVerifyEmail client state cannot authenticate a request. Separate the 400 ms lookup from booking verification. Existing booking limits and email checks still run.

**Alternatives considered** — Manage URLs can be forwarded. Third-party cookies can be blocked. A booking UID may grant changes, so shared history needs guarded links.

## Booking consistency

**Decision** — Use PostgreSQL transactions with ordered locks, durable series reservations and synchronous per-seat debit records. Defer optional enrichment and delivery through a transactional outbox.

**Rationale** — RegularBookingService branches early for existing seats and creates first seats separately. RecurringBookingService calls regular creation repeatedly. handleNewBooking/createBooking.ts already groups replacement with original cancellation. BookingSeat can be deleted, so retain its reference independently.

**Alternatives considered** — A post-booking counter races. Holding a transaction through calendar calls delays competing clients. A booking-wide paid marker alone misattributes mixed seats.

## Release and operations

**Decision** — Register session-packs in packages/features/flags/config.ts and persist global Feature state. Use the global repository check for reads and fresh database state at mutation time. Seed off, opt partners in on 2027-02-22 and switch untouched defaults on at v6.5 on 2027-04-12. Preserve explicit overrides using admin update provenance.

**Rationale** — Instance administration already exists. Use a protected cron route following apps/web/app/api/cron for reconciliation and reminders. Store UTC instants and calculate validity as elapsed 24-hour days.

**Alternatives considered** — Per-user flags fragment cross-host coverage. Browser timers miss unattended reminders. No additional infrastructure or dependencies are necessary.
