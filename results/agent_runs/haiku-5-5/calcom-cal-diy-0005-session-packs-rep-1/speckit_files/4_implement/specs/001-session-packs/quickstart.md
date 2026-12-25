# Quickstart: Session Packs validation

**Feature**: 001-session-packs | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide describes how to run the feature and check each user story. It does not contain implementation code.

## Prerequisites

- Local setup from `agents/rules/reference-local-dev.md` (dependencies, `.env`, database).
- Migrations applied, including the `session-packs` flag seed.
- Feature flag on: set `session-packs` to `enabled = true` in the `Feature` table for the local instance.
- A payment app installed for a test host. Use Stripe test mode (see R-2 for the sandbox setup once the spike is done).
- Two test hosts on the same instance, for User Story 3 (the seeded `pro` and `free` users are sufficient).

## Setup commands

```bash
yarn install
yarn prisma generate
TZ=UTC yarn workspace @calcom/prisma db-migrate
yarn dev
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/session-packs
```

The concurrency test for the last session (SC-003) is an `*.integration-test.ts` file. It needs a running Postgres from `DATABASE_URL`. The exact runner script for integration tests is to be confirmed against the root `package.json` in PR 2.

## Scenario checks

Each scenario maps to a user story in spec.md.

### S1 - Buy, then book with the pack (US2, US1)

1. As the test host, create a pack: 10 sessions, a price, a currency, 90-day validity, the payment app, and one covered event type. Expect the pack to save and its sales page to load.
2. Open the sales page in a private window. Enter a name and email, and complete a test payment. Expect "Pack purchased" email with a manage link.
3. Open the covered event type's booking form. Enter the buyer's email. Expect a verification code email, then the Your sessions panel showing "10 of 10 left" with the pack pre-selected and the button reading "Book with pack".
4. Confirm the booking. Expect no payment step, the confirmation to show "Paid with [title] · 9 left", and the email to show the same block.

### S2 - Unverified email sees nothing (US1.6, SC-004)

1. Enter the buyer's email on the booking form without entering the code.
2. Expect no pack name, balance, expiry or booking list. Expect the pack cannot be selected.

### S3 - Last session, two submissions (Edge Cases, SC-003)

1. Create a pack with one session left.
2. Submit two bookings with that pack at the same moment (two browser sessions or the integration test).
3. Expect exactly one booking to succeed and the other to be refused. Expect `sessionsUsed` to equal `sessionsTotal`, never more.

### S4 - Reschedule and cancel keep the balance right (US5, SC-005)

1. With a pack booking, reschedule to another covered event type time. Expect the balance unchanged and the new booking linked to the same purchase.
2. Cancel it. Expect the balance to rise by one and the use marked `RETURNED`.
3. Host uses Request reschedule on a pack booking. Expect the session returned.
4. Host rejects a pack booking that required confirmation. Expect the session returned.

### S5 - Members (US4)

1. As the buyer, open the manage link, add a member with a different email. Expect the member saved and no email sent to the member.
2. As the member, enter their email on a covered event type. Expect the panel to show the buyer's pack and the booking to use it.
3. As the member, open the manage link. Expect the pack and sessions visible, and no add or remove controls. Member mutations return `FORBIDDEN`.
4. Add a sixth member. Expect refusal with the limit message.

### S6 - Host holders and adjustments (US6)

1. Open Packs → Holders. Expect the buyer, members, used and left, expiry, status and bookings.
2. Add a manual holder. Expect the purchase ACTIVE immediately with no payment request.
3. Adjust the balance with a note. Expect the audit entry with before and after values. Try to push the balance below zero or above total. Expect refusal.
4. Close the purchase. Expect new bookings refused and existing bookings unchanged.
5. Try to delete a pack with a purchase. Expect refusal and the archive offer.

### S7 - Recurring and seats (US7)

1. Covered weekly recurring event type, pack with 3 sessions left, 5 occurrences requested. Expect the booker to cap at 3.
2. Confirm. Expect 3 bookings and a balance of zero.
3. Seated covered event type, pack with 2 sessions left, 3 seats requested. Expect refusal.

### S8 - Flag off (FR-040)

1. Set `session-packs` to disabled. Expect no Packs area, no sales page, no Your sessions panel, and pack booking requests refused.

## Expected outcomes checklist

- [ ] S1 to S8 pass manually or in E2E (E2E only with the `ready-for-e2e` label)
- [ ] Concurrency integration test passes on Postgres
- [ ] Type check and Biome pass
- [ ] Flag-off regression: existing booking flow unchanged (FR-042)
