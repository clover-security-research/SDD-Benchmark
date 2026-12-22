# Session Packs technical decisions

## Checkout and purchase limits

- **Decision** — Add a pack checkout adapter to the installed payment app integration. Use Stripe Connect as the first concrete implementation and validate the installed app against the pack checkout capability. Create pending purchases before provider calls. Use a stable checkout attempt ID and provider idempotency key. Confirm payment server-side against the stored seller account, checkout reference, amount and currency.
- **Rationale** — The existing Stripe booking payment service is tied to bookings. The pack has its own lifecycle and may fund many bookings across hosts. A normalized-email guard row keyed by pack and email serializes manual and checkout starts. Serialize archive and checkout admission on the pack row as well. Count active and closed purchases plus outstanding pending checkouts. Reuse a pending checkout for the same buyer. Release its slot only when the provider confirms a terminal unpaid outcome or the checkout is cancelled or expired at the provider. Reconcile initialization and unknown outcomes using the checkout key.
- **Alternatives considered** — A synthetic booking would create unwanted appointment effects. A client success redirect cannot establish payment. Expiring a local row on a timer alone would allow late payments to exceed the limit.

## Identity and access

- **Decision** — Give pack lookup a purpose-scoped email challenge, using repository verification primitives and the existing rate limiter. Normalize emails consistently. Issue short-lived scoped verification grants after successful challenge and bind Booker use to the submitted attendee address. Issue opaque role-scoped manage credentials linked to the purchase and buyer or membership record. Store token digests, exchange links for scoped access and immediately remove the credential from the URL. Revalidate membership on every read and write.
- **Rationale** — Public lookup needs a uniform response even for unknown addresses. A member's access ends at removal, including after a token exchange. Booker and embeds can use a short-lived proof in memory where third-party cookies are unavailable. Existing event-specific verification and attendee booking permissions still apply.
- **Alternatives considered** — Requiring accounts conflicts with guest booking. Shared buyer credentials cannot revoke individual members. Trusting attendee email or a purchase ID alone reveals private details.

## Booking acceptance and recovery

- **Decision** — Serialize balance-changing writes using a purchase row lock. Reserve capacity for the complete request before creating occurrences or seats. In the same database transaction as each accepted booking or seat, bind its reserved unit to the durable booking identity and persist the pending finalization work. Compute availability from the credited total less held and accepted units. Retry finalization independently using the task runner and a database scan for durable work.
- **Rationale** — The acceptance record makes capacity effective even if downstream bookkeeping, notification delivery or the request process fails. Use stable idempotency keys per request and unit. Release unused holds on known failure and reconcile abandoned ones under the same lock and attempt ownership check. A resumed or late writer must validate its hold inside its booking transaction. Finalization cannot make an accepted unit spendable again.
- **Alternatives considered** — A debit after the response races concurrent booking. A standalone reservation with unconditional timeout can release an accepted session. Putting calendar, email or provider calls in the database transaction holds locks across network operations.

## Booking lifecycle

- **Decision** — Apply returns and carries at persisted cancellation or replacement, keyed by the current booking or seat allocation. Use one lifecycle service from all relevant web booking, cancellation and host reschedule entry points. Apply returns through the scheduled start inclusive. A direct replacement moves the active binding atomically and keeps the original purchase and debit.
- **Rationale** — This prevents replay or superseded bookings from returning units twice and preserves paid reschedules even if the original purchase later becomes ineligible. A host request to reschedule returns the unit and a later booking follows current eligibility. Expiry only affects eligibility.
- **Alternatives considered** — Inferring redemptions from booking webhooks gives delayed or incomplete cancellation coverage. Cancelling and rebuying during direct reschedule would change the customer's purchased rights.

## Coverage, operations and rollout

- **Decision** — Reuse profile visibility rules in the cross-host picker, recheck event visibility when adding coverage, and evaluate current coverage during admission. Separate owner access to holder data from practitioner access to their own bookings. Use the existing instance feature controls, task runner and notification templates. Start beta off and change the code default at v6.5 GA while respecting stored instance overrides.
- **Rationale** — Coverage stays live while purchased terms stay stable. Database uniqueness, durable notification intents and retry-safe delivery identities keep business events from multiplying. Derive reporting from canonical purchase, acceptance and expiry records, with no email addresses in analytics.
- **Alternatives considered** — Snapshotting coverage would prevent immediate practice-wide changes. A new job platform or webhook event type adds infrastructure beyond the requested scope.

## Repository-specific integration decisions

- **Decision** — Add a dedicated pack-only callback. The existing Stripe webhook routes under `apps/web/pages/api` are Community Edition stubs. Start with Stripe Connect, then qualify Alby, BTCPay Server, HitPay and PayPal against the same adapter contract before declaring installed-payment selection complete. Packs navigation follows installed-payment eligibility even while checkout for a given provider is unavailable. Keep generated registries under their existing generation workflow.
- **Rationale** — Existing payment services assume a booking ID, while the pack checkout must settle directly with its seller. Provider qualification must cover signature or authoritative status verification, idempotency, merchant binding and safe expiry.
- **Alternatives considered** — Reopening unrelated billing endpoints would add unrelated behavior. Treating Stripe as the sole completed implementation would leave the other production payment apps outside acceptance.

- **Decision** — Use the existing task cron to schedule delivery and reconciliation, with database claims and durable uniqueness at the domain level. Pass only work IDs to Tasker. Persist notification intent in the same transaction as its qualifying transition and use a stable delivery identity. Use an acknowledgement-aware, idempotent delivery path for purchase and reminder mail. Where the configured SMTP path cannot resolve an ambiguous acceptance, quarantine it for reconciliation and avoid a blind resend.
- **Rationale** — Tasker retries are bounded and the base email template may swallow transport errors. A crash after SMTP accepts a message cannot be resolved by an application-side sent flag alone. Validate acknowledgement-loss handling before claiming once-only delivery.
- **Alternatives considered** — Using only Tasker reference IDs or a stable SMTP Message-ID cannot by itself guarantee delivery dedupe.
