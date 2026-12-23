# Session Packs Quickstart Validation

This guide describes focused validation for the implementation. It does not run or add tests as part of the planning step.

## Prerequisites

- Local Cal.diy PostgreSQL database configured using the repository's normal development setup.
- A test host and a team/practice coordinator with a public profile.
- At least two public, non-hidden event types owned by different practitioners on the instance.
- A supported installed payment provider and its test-mode credentials. Providers without pack checkout support must not be selectable.
- Session Packs global feature flag enabled for the local test instance. Verify all pack pages and mutations remain unavailable with the flag disabled.

## Prepare the Database

After implementation adds the migration and Prisma models, apply migrations and regenerate the Prisma client:

```bash
yarn prisma migrate deploy
yarn prisma generate
```

Start the web app using the repository's local development instructions. Do not use production payment credentials.

## Focused Automated Validation

Run the feature service and booking lifecycle tests, then type-check and format/lint changed code:

```bash
TZ=UTC yarn test packages/features/session-packs packages/features/bookings/lib/service packages/features/bookings/lib/handleSeats packages/features/bookings/lib/handleCancelBooking
yarn type-check:ci --force
yarn biome check packages/features/session-packs packages/trpc/server/routers apps/web packages/emails packages/prisma
```

Expected result: focused tests pass for owner authorization and validation, payment activation/idempotency, eligibility matching, no overspend under concurrent requests, recurring and seated use, cancellation/decline return-once, reschedule carry-over, audit history, and reminder deduplication. Type check and Biome report no changed-code issues. Use the focused affected-file test command where the implementation's final test locations differ.

## End-to-End Scenarios

1. **Publish and sell**: Create a pack with 3 sessions, a supported currency/price, a 30-day validity, and event types owned by two practitioners. Publish it. Confirm it appears on the owner's profile and its sale page groups event types by practitioner. Buy through provider test mode. Confirm pending checkout cannot book, provider success activates one purchase, its expiry is 30 days after success, and the buyer receives exactly one confirmation with a working Manage pack link.
2. **Payment failure/replay**: Abandon or fail checkout and verify the purchase remains unavailable. Replay a verified success callback and confirm activation, balance initialization, and purchase email happen once.
3. **Holder and member access**: Open Manage pack, add five members, verify the sixth and a duplicate normalized email are rejected, remove a member, then confirm only the buyer and current members match at booking. Confirm a member cannot change membership. Confirm the Manage link only reveals its own purchase.
4. **Booking and payment bypass**: Use an eligible pack at a paid event and verify the event's regular payment step is skipped, host confirmation and email verification settings still apply, and confirmations show balance and pack details. Remove pack selection and verify the normal event payment path remains available.
5. **Recurring and seats**: Book multiple recurring occurrences and confirm each consumes one session and requested count is capped by balance. Add attendees to a seated event and confirm each attendee seat consumes one. Submit two concurrent attempts for a one-session balance and verify no more than one succeeds.
6. **Cancel/reschedule/expiry**: Cancel before start and verify exactly one session return. Replay cancellation and confirm no second return. Reschedule and verify no extra session is used; test host-requested reschedule and verify release. Expire a purchase and confirm new bookings are blocked while bookings created before expiry remain valid.
7. **Owner lifecycle and audit**: Manually add a purchase, edit/duplicate/archive the pack, and verify the purchased total is unchanged and archive removes sale/discovery immediately. Verify purchased packs cannot be deleted. Close a purchase and apply a noted adjustment; inspect activity for actor, booking where applicable, and before/after balance.
8. **Reminders and feature flag**: Trigger the one-session and seven-days-before-expiry conditions and verify one email per trigger after retrying the scheduler. Disable the flag and confirm UI, public discovery, checkout, management mutations, and redemption are all gated.

Use [the data model](data-model.md) for persisted invariants and [the contracts](contracts/session-packs.md) for server and UI expectations.
