# Session Packs Validation Guide

This is the implementation-stage validation path. It is not evidence that the feature has been implemented or tested yet. See the [data model](data-model.md) for state and persistence invariants and the [interface contract](contracts/session-packs.md) for API behavior.

## Prerequisites

- Local Cal.diy development environment and PostgreSQL configured using the repository's standard setup.
- Session Packs Prisma migration applied and Prisma client regenerated.
- Instance `session-packs` flag enabled for the happy path; verify it is disabled for the rollout-gating scenario.
- A test host with an active supported payment credential and at least one public event type. For cross-practitioner checks, prepare public events owned by two practitioners and one hidden event.
- A payment-provider sandbox account, configured webhook/callback URL, and local email sink/test mailer.
- Standard web and embed booking environments available.

## Automated validation

After implementation, run focused tests for the feature service/repository, payment activation callback, Booker selector, booking allocation, cancellation, reschedule, and email/task idempotency. Then run the repository checks:

```bash
TZ=UTC yarn test <focused-test-paths>
yarn type-check:ci --force
```

`<focused-test-paths>` should be replaced with the specific test files added for this feature. The focused tests should prove:

- Invalid offer values, hidden event types, non-owner payment credentials, duplicate slugs, and member counts above five are rejected.
- Payment callbacks activate a purchase once; pending and failed checkouts remain unusable; completed-purchase limits use normalized email.
- Concurrent attempts against the last session cannot both allocate it; recurring occurrences and multiple seats allocate one each and cannot exceed the available balance.
- Cancellation returns a session once, client reschedule transfers the existing allocation, host-requested reschedule returns it, and already-accepted bookings survive expiry/closure/member removal/event coverage changes.
- Pack booking bypasses separate event-price collection and preserves host confirmation/email verification; emails and reminders are idempotent.
- Server authorization and global feature-flag enforcement work with direct API calls, not just hidden UI.

## Manual end-to-end scenarios

1. **Publish and sell**: With the flag enabled, create a pack for a public event. Confirm validation bounds, owner-scoped slug uniqueness, duplicate/edit independence, public sales details, profile tab visibility, and a successful sandbox checkout. Confirm pending/failed checkouts do not appear as redeemable. After payment, verify an active purchase, start time/expiry, confirmation email, and working private Manage link.
2. **Redeem in web and embed**: Enter the buyer email in the standard Booker and embedded Booker. Confirm the eligible pack, balance, expiry, upcoming bookings, earliest-expiry default, and regular-payment option. Book an eligible event and verify it is marked paid with no second event charge, and that one session is allocated.
3. **Eligibility and shared practice**: Add event types from two practitioners to one pack. Confirm they are grouped on the sales/manage pages and each practitioner receives their own booking. Confirm hidden events cannot be selected. Change the pack's event list and verify existing purchases use the current list for future bookings while existing bookings remain valid.
4. **Lifecycle fairness**: Cancel before the start and verify one session returns. Reschedule as the client and verify the same allocation moves without a second debit. Exercise host-requested reschedule and verify the session returns. Expire or close a purchase with an upcoming accepted booking and verify that booking remains valid while new redemption is refused.
5. **Management and audit**: Add five members, reject a sixth, verify each current member can book, remove one member, and verify that address cannot book again. Create an offline sale. Close a purchase and make a balance adjustment with a note; verify the holder/owner views and audit history identify the actor, purchase, adjustment, and related booking where applicable.
6. **Notifications and limits**: Trigger the first transition to one session remaining and verify one low-balance email. Advance a purchase to seven days before expiry with balance remaining and verify one reminder. Repeat callback/task processing and confirm no duplicate activation or email. Verify completed purchases enforce the per-email limit case-insensitively while failed attempts do not consume a slot.
7. **Rollout gate**: Disable the instance flag. Verify creation, publishing, profile sales listing, public sales, and checkout are unavailable. Verify existing purchase management and redemption remain available per the rollout decision in [research.md](research.md). Re-enable it and verify sales return.

## Expected outcome

All automated checks pass; the scenarios above show no over-allocation, duplicate state changes, second event-price charge, or exposure of another buyer's purchase data or a raw payment credential. Purchases remain usable only for authorized current email identities and currently eligible event types, while accepted bookings survive subsequent changes to purchase eligibility.
