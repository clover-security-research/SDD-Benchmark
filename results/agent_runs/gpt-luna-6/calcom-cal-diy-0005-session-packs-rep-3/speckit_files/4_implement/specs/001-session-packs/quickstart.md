# Session Packs Validation Guide

Use this guide after implementation is available. It validates the browser journeys and the invariants defined in [data-model.md](data-model.md) and [contracts/pack-interfaces.md](contracts/pack-interfaces.md).

## Prerequisites

- Local Cal.diy development environment and test PostgreSQL database are configured using the repository development guide.
- The session-packs Prisma migration is applied and generated Prisma types are current.
- A test host has a supported payment provider configured; create a second practitioner in the same practice for cross-practitioner coverage.
- The global `session-packs` feature flag is present and disabled initially. Enable it through the existing admin feature-flag control for enabled-path scenarios.
- Provider callback testing uses the repository's payment-provider test mode or a deterministic test adapter; do not use live charges.

## Local startup

From the repository root:

```bash
yarn prisma generate
yarn dev
```

Apply the migration using the repository's configured local Prisma workflow before starting the app. Keep the flag disabled to validate the default-off path, then enable it for the remaining scenarios.

## Scenario 1: Feature gate and offer publication

1. With the global flag disabled, open a host profile, a direct pack sales URL, and the host pack procedures.
2. Confirm the pack navigation/editor is unavailable and direct public/API requests do not return active offers or start checkout.
3. Enable the flag as an instance administrator.
4. As a host with a supported payment app, create an offer with 4 sessions, positive price/currency, validity, and event types owned by two practitioners. Attempt to select a hidden event and confirm it is rejected.
5. Confirm the offer appears on its own public sales page and the owner's Packs profile section; covered events are grouped by practitioner.
6. Archive the offer and confirm public discovery removes it immediately. Existing purchases remain usable.

## Scenario 2: Purchase, manual sale, and management link

1. Purchase an active offer using test checkout and verify the purchase remains unavailable before successful payment.
2. Complete the provider callback twice with the same provider reference. Confirm exactly one active purchase, one purchase ledger movement, and one confirmation message.
3. Verify the buyer receives the private management link and the page shows initial balance, expiry, and terms. Confirm a raw token is not stored or exposed by other API responses.
4. Create a manual cash/bank-transfer purchase from host management. Confirm it activates immediately with a documented initial balance movement.
5. Add five members through the management link; confirm a sixth is rejected, duplicate normalized email is rejected, and no invitation email is sent. Confirm a member cannot change the member list.

## Scenario 3: Booking, balance sharing, and concurrency

1. Enter the holder email on a covered booking page. Confirm the matching pack and upcoming pack bookings are displayed, ordered by earliest expiry, without another client's records.
2. Select the pack and complete a booking for a paid event. Confirm normal event price is not charged, ordinary confirmation rules still apply, and balance decreases by one.
3. Book a different practitioner's covered event as a member and confirm the same shared balance decreases.
4. Attempt to use an uncovered, hidden, expired, closed, or empty purchase and confirm the pack is unavailable with a clear reason while normal payment remains available where applicable.
5. Submit simultaneous booking requests for the final session. Confirm no more than one succeeds with a pack and the balance never becomes negative.
6. Book multiple seats and recurring occurrences. Confirm each seat/occurrence consumes one session and an over-balance series is rejected before partial creation, or failed partial creation is fully compensated.

## Scenario 4: Rescheduling, cancellation, and history

1. Reschedule an existing pack booking. Confirm the replacement remains associated with one redemption and the balance is unchanged.
2. Cancel a pack booking as client and host in separate runs. Confirm one session is returned exactly once for each successful cancellation.
3. Exercise a host-requested reschedule and confirm the original session returns for the next booking.
4. Cancel a booking, then review the management page. Confirm redemption history remains visible even if the booking row was deleted, with the historical event, attendee and time snapshot.
5. Expire a purchase with an upcoming booking. Confirm the existing booking remains valid; any returned session retains the original expiry and cannot be rebooked.

## Scenario 5: Notifications and embedded flow

1. Activate an online purchase and verify confirmation details and management link.
2. Make a booking that leaves one session. Verify buyer booking communications include pack name, updated balance, and management link; trigger retries and confirm no duplicate low-balance notice.
3. Set an active test purchase to seven days before expiry with positive balance, run the scheduled notification task, and verify one expiry reminder. Run again and verify it is deduplicated.
4. Repeat pack lookup and redemption using the embedded booking flow and confirm behavior matches the browser booking page.

## Targeted checks

After the session-packs unit/integration tests and focused browser tests are added, run:

```bash
yarn test packages/features/session-packs
yarn playwright test apps/web/playwright/session-packs.e2e.ts --config=playwright.config.ts
```

Expected outcome: all domain, transaction, callback-idempotency, authorization, browser, embedded and email assertions pass. In particular, the ledger and purchase balance agree after every action; all concurrency attempts respect the available count; and purchase/booking communications contain working, private management links.
