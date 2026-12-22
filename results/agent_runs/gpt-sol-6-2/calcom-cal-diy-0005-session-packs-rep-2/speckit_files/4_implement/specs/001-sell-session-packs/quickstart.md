# Session Packs validation guide

Run after implementation against an isolated database and sandbox provider accounts. See the [data model](data-model.md) for state definitions and [interface contracts](contracts/interfaces.md) for the expected responses.

## Setup

1. Install dependencies with `yarn install` and configure local PostgreSQL, app secrets, and test mail delivery following the repository [README](../../README.md).
2. Apply migrations with `yarn workspace @calcom/prisma db-deploy` and run `yarn prisma generate`. Start the web app with `yarn dev`. Run the task cron against the same database using the local cron credentials.
3. Create an admin, a seller with an installed sandbox payment app, six practitioners with profile-visible event types, another hidden event, a buyer and a member with different inboxes. Give target events open availability and make at least one paid and one seated. Configure sandbox callbacks to the implemented pack provider route and route all mail to test inboxes.
4. Confirm Packs is absent with the beta flag at its default, then enable it in Admin → Features.

## Scenarios

| Scenario | Steps and expected result |
|---|---|
| Publish and buy | As the seller, select visible events across hosts. Publish and open the Packs tab and sales page. Check grouped coverage, price and terms. Begin checkout, verify pending state, then complete sandbox payment and replay the callback. Check one activation, expiry from activation, seller receipt of funds and one buyer email with Manage pack access. Alter provider amount, currency or merchant in a signed test fixture and check rejection. |
| Checkout limit and archive | Set a one-purchase limit. Race starts for the same address using whitespace/case variants and verify they resolve to one outstanding place. Test terminal unpaid release and paid retry. Archive after initiating payment. Public listings and new checkout disappear while the admitted checkout can still activate. Confirm pending purchase blocks deletion. |
| Identity and Booker | In web and embed, enter a buyer email before verification and check that details and links are absent. Verify and check earliest-expiry selection and fallback to ordinary payment when cleared. Swap the email, submit the old selection and verify generic rejection. Complete a pack booking and compare paid status, resulting balance, email variants and the booking-created webhook. |
| Practice and shared balance | Create an offline purchase. Add five distinct members, try a sixth, and verify that case variants and the buyer email add none. Add a newly covered event and book across all six practitioners from the same purchase. Verify practitioner controls and lack of holder access. Remove and re-add a member, then test a previously issued link. Only the new membership grants access. Confirm member management sends no mail. |
| Concurrency, seats and recovery | With one unit, launch 100 otherwise valid simultaneous submissions against distinct available slots in a PostgreSQL test. Exactly one succeeds. Replay its request and check the original booking and a single debit. Fail after acceptance but before finalization, verify availability still reflects spending, resume workers and verify one finalization. Fault a later occurrence in a series and confirm only committed occurrences consumed units. Exercise mixed paid and pack-paid seats and reject aggregate quantity above balance before creation. |
| Replacement and return | Directly reschedule a booking or seat and confirm paid status and unchanged balance. Cancel the superseded booking, then cancel and replay cancellation of the replacement before start. Only the replacement returns its unit. Exercise recurring range cancellation, after-start cancellation, and host Request reschedule. Confirm expiry preserves future bookings and returns on a closed or expired purchase do not re-enable spending. |
| Audit and reminders | Apply an adjustment with a note, reject one that makes capacity negative, then close. Check actor, related booking and before/after used counts in audit. With a controlled clock and mail sink, trigger the transition to one session and the seven-day reminder. Retry delivery and reconciliation, including a lost acknowledgement, and verify dedupe. Check adoption, first use and expiry metrics against fixture counts. |

Run `TZ=UTC yarn test session-packs` once the feature tests exist. Run `yarn type-check:ci --force` and Biome on changed source files. Use the repository Playwright configuration to run the targeted feature scenarios with approval for any E2E run required by the development guide. Repeat the buy and callback scenario for each supported installed payment adapter. During beta, time first-time publishing and balance discovery and record unaided first booking completion against SC-001, SC-002 and SC-006.

## Implementation validation

- PostgreSQL 16 accepted the additive migration on a fresh database. The 16-test integration suite covers the 100-attempt race, fenced hold takeover, mixed-payment seat allocations, settlement rejection and replay, live coverage and holder isolation, revoked membership, lifecycle returns, reporting, and SMTP acknowledgement loss.
- The targeted Playwright journey verified public discovery, email proof, selection and opt-out, one spend each in web and embed, and archive visibility. The unit and booking regression run passed 27 tests.
- Stripe Connect checkout uses a dedicated Connect webhook secret, `STRIPE_SESSION_PACK_WEBHOOK_SECRET`, for `/api/session-packs/stripe`. Checkout settlement fixtures exercise reference, account, amount, and currency validation. A Stripe seller sandbox run is still required.
- Alby, BTCPay Server, HitPay, and PayPal appear as unavailable checkout connections. Enabling their pack adapters requires provider-side settlement, retry, and terminal-expiry qualification.
- Beta remains off. No design-partner usability measurements were available during implementation. Before the v6.5 GA switch, record the measured results for SC-001, SC-002, and SC-006. At GA, update the code default and only update seeded `Feature` rows whose `updatedBy` is null so existing admin choices survive.
