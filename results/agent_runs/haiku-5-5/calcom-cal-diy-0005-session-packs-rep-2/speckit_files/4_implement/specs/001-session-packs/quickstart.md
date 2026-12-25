# Quickstart: Session Packs validation

**Purpose**: Runnable scenarios that show the feature works end to end. Each scenario maps to a user story or a success criterion. Implementation details are in [plan.md](./plan.md), [data-model.md](./data-model.md) and the [contracts](./contracts/). This guide does not repeat them.

## Prerequisites

- Local environment set up per `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `CALENDSO_ENCRYPTION_KEY`, `NEXTAUTH_SECRET`).
- Test users `free:free` and `pro:pro` from the seed.
- A payment app: use the **mock payment app** (`packages/app-store/mock-payment-app`) for local runs. Real Stripe needs test keys.
- The `session-packs` flag enabled locally:

```sql
UPDATE "Feature" SET enabled = true WHERE slug = 'session-packs';
```

## Setup

```bash
yarn prisma migrate dev          # after the schema change is approved
yarn prisma generate
TZ=UTC yarn test                 # unit tests
yarn type-check:ci --force       # always before pushing
yarn dev                         # starts apps/web
```

## Scenario 1: Host creates and sells a pack (US1, SC-001)

1. Log in as `pro`. Install the mock payment app.
2. Open the host "Packs" area. Create: title "10 sessions", 10 sessions, price 10000, currency USD, validity 180 days, one public event type.
3. Expect: the pack saves with a sales page at `/pro/packs/10-sessions`.
4. Try sessions = 0 and price = 0 in turn. Expect: a refusal naming the invalid field.
5. Open the sales page, enter a buyer name and email, complete the mock checkout.
6. Expect: the purchase is ACTIVE with 10 sessions left and an expiry 180 days from payment. A "Pack purchased" email is in the outbox with the manage link.
7. Repeat the mock payment confirmation callback. Expect: still one purchase, still 10 sessions (FR-011).
8. Abandon a second checkout. Expect: the purchase stays PENDING and cannot be booked.

## Scenario 2: Client books with a pack by email (US2, SC-002)

1. Using the purchase from Scenario 1, open the covered event type's booking page.
2. Enter the buyer's email (in mixed case, e.g. `Ana@Example.com`, to check FR-036).
3. Expect: the "Your sessions" panel shows the pack, "10 of 10 left" and the expiry, pre-selected.
4. Confirm the booking. Expect: no payment step, button reads "Book with pack", confirmation shows "Paid with {pack} · 9 left".
5. Enter a stranger's email. Expect: no panel and the normal payment flow.
6. With two packs covering the same event type, expect the one expiring first pre-selected and "Don't use a pack" available.

## Scenario 3: Concurrent last session (SC-003, FR-022)

Automated (integration test, must run against a real database):

```bash
TZ=UTC yarn vitest run packages/features/session-packs --reporter=verbose -t "last session"
```

Expect: two concurrent pack bookings for a purchase with one session left produce exactly one successful consumption. The `sessionsUsed` value never exceeds `sessionsTotal`. The other request receives "This pack can't be used for this booking."

## Scenario 4: Reschedule and cancel (US4, SC-004)

1. With a balance of 5, book with a pack. Expect 4 left.
2. Reschedule the booking. Expect the balance still 4, exactly one active redemption, and the new booking marked carried over.
3. Cancel before the start time. Expect 5 left.
4. Book again, let the start time pass, then try to cancel. Expect the usual cancellation rules and no return.
5. Host uses "Request reschedule" on a pack booking. Expect the session returned and bookable again.

## Scenario 5: Members (US5, FR-033 to FR-036)

1. Open the manage page with the manage code from the purchase email.
2. Add a member. Add the buyer's own email (expect refusal), a duplicate in a different case (expect refusal), and a sixth member (expect refusal naming the limit of five).
3. As the member, enter their email on a covered event type. Expect the panel and a successful booking. Expect the member cannot add or remove members.
4. Remove the member. Expect the panel no longer shows the pack for their email.

## Scenario 6: Host operations (US6, FR-037 to FR-039)

1. In Holders, add a holder manually. Expect ACTIVE immediately.
2. Adjust sessions by +1 with a note. Expect the change and an audit entry with before and after values.
3. Adjust without a note. Expect refusal.
4. Close the purchase. Expect a new booking to be refused and existing bookings unchanged.

## Scenario 7: Recurring lesson (US7, FR-027)

1. With a balance of 4, set up a weekly recurring booking for 10 occurrences on a covered recurring event type.
2. Expect the form capped at 4 with an explanation. Create it. Expect 4 bookings and balance 0.
3. With balance 0, expect the series refused with "No sessions are left on this pack."

## Scenario 8: Emails (US8, FR-041 to FR-044)

Run the reminder task locally (Trigger.dev CLI, see `agents/rules/patterns-trigger-dev.md`):

```bash
cd packages/features && npx trigger.dev@latest dev --analyze
```

- Purchase confirmed: one "Pack purchased" email.
- Balance reaching one session: one "Pack running low" email, even if the reminder task runs again.
- Purchase expiring in seven days with sessions left: one "Pack expiring" email on the next daily run.

## Scenario 9: Non-pack flows unchanged (FR-047, SC-009)

Run the existing booking tests and the booking E2E suite on an event type with no packs. Expect no change in steps or emails. Full E2E needs the `ready-for-e2e` label.

```bash
TZ=UTC yarn vitest run packages/features/bookings
```

## Scenario 10: Privacy of the panel (FR-018, SC-005)

With an email that is not a buyer or member, call `sessionPacks.panel.forBooking` directly. Expect an empty list with the same shape as a match, no links, and no pack titles.

## Done when

- Scenarios 1 to 10 pass locally.
- `yarn type-check:ci --force` passes.
- `yarn biome check --write .` is clean.
- Each PR in the plan's split passes its own subset of scenarios before the next PR is opened.
