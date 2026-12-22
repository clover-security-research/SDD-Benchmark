# Session Packs validation guide

Run after implementation on an isolated PostgreSQL database with the repository's normal local environment configured. Use sandbox payment credentials, a test inbox with delivery receipts, Playwright browsers, a seller account, a second practitioner, and separate buyer, member and unrelated addresses. Use the sandbox payment apps being launched. Approval for a full build or E2E run follows repository guidance.

```sh
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In Admin Features, confirm Packs starts off for beta. Enable it and install a seller payment app. After feature tests exist, run the focused suites using the repository scripts below. Replace the filter with the implemented spec filename if it differs.

```sh
yarn test session-packs
yarn e2e session-packs
yarn e2e:embed session-packs
yarn type-check:ci --force
```

| Scenario | Exercise and expected outcome |
| --- | --- |
| Sell across practices | Create a pack with six practitioners' public events from an account without event types. Confirm picker excludes hidden events and sales groups by host. Buy as an accountless client, then book across all six with no extra charges. Edit coverage and confirm it takes effect on the existing purchase. |
| Provider and quota | With limit one, race differently cased buyer emails across two checkouts and a manual add. Exactly one payable place is allocated. Simulate abandonment, ambiguous creation and terminal provider expiry. Release only after definitive expiry. Replay valid paid callback and retry reconciliation. One activation and one purchase email. Confirm redirect without settlement stays pending. Archive while a checkout is payable and confirm only that checkout can settle. |
| Proof, membership and Booker | Verify the buyer and add five members. Reject a sixth without sending invitations. In web and a cross-origin embed with third-party cookies blocked, verify member email and book with the earliest-expiring usable pack. Clear the selection to restore normal payment and change email during lookup to verify stale data disappears. Try management, lookup and booking as a removed member, guest and unrelated visitor with known identifiers. No detail or entitlement is granted. |
| Admission and recovery | Against one available session, submit 100 concurrent booking attempts with distinct valid slots or seats against real PostgreSQL. At most one unit is accepted. Inject a write failure, a timeout immediately after commit and a task retry. Failed units cost zero and the committed unit remains charged once. Exercise recurring cap, partial occurrence failure, mixed seats and a pending organizer confirmation followed by rejection. |
| Booking lifecycle | Reschedule a booking twice within the event, including after expiry. Cancel the superseded booking (no credit) and retry a permitted cancellation of the current booking (one credit). Exercise host request-reschedule, series/system cancellation and attendee seat removal. Confirm ordinary timing and access rules and audit snapshots. |
| Owner operations and notifications | Add offline holder, make a noted adjustment, attempt reduction below committed usage and close after external refund. Verify owner-only access and closed purchase refusal. Advance test time across expiry boundaries and exercise a 2→1 debit and replay. Check one of each qualifying reminder, attendee versus organizer email links, no calendar changes to pack details, and one opaque purchase reference on the existing webhook. Check reporting against seeded history, including remaining sessions at expiry. |
| Rollout and beta targets | Disable the flag during payable checkout and accepted-booking retries. Existing operations reconcile and new purchases/spends are blocked. Validate GA default preserves explicit admin choices. Time eligible verified lookup from valid email entry through visible balance and sessions on web/embed, with 95% within two seconds. Run representative first-use tests for the five-minute host publish and unaided buyer ease targets in the spec. |

Use the [contracts](contracts/session-packs.md) for expected responses and [data model](data-model.md) for accounting invariants.

## Implementation verification

The feature uses the ordinary booking confirmation at `/booking/<uid>`. The `/booking-successful/<uid>` route is reserved for decoy bookings. Pack verification uses a one-time email code, a hosted verification page, and an in-memory initiating-frame verifier. The code can be copied into the initiating frame if the browser blocks the hosted popup.

Configure `SESSION_PACK_STRIPE_WEBHOOK_SECRET` for the connected-account callback endpoint, `SESSION_PACK_RESEND_API_KEY` and `SESSION_PACK_EMAIL_FROM` for purchase and reminder delivery, and the existing Unkey and email settings for abuse controls and verification mail. The worker retries ambiguous mail with the same payload and idempotency key during the provider's retention window. After that window, an unresolved send needs reconciliation before any resend. [Resend idempotency keys](https://resend.com/changelog/idempotency-keys)

Local PostgreSQL 16 checks exercised a one-session, 100-attempt race, rollback before acceptance, retry after commit, two transfers after expiry, repeated cancellation, a lost checkout creation response, settlement with Session Packs disabled, a lost notification send response, and the ordinary added-seat concurrency suite. The additive migration was applied to a database with an existing booking and preserved the booking and disabled beta default.

The remaining launch checks are the live provider sandbox lifecycle matrix, mail-provider acceptance verification, browser and cross-origin embed acceptance, representative first-use and ease testing, and the browser lookup latency target. The beta default stays disabled pending those checks. [Payment adapter matrix](contracts/payment-adapters.md)
