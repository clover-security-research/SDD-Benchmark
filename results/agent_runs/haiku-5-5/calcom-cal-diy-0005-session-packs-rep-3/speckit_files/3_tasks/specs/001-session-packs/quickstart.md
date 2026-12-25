# Quickstart: Session Packs (validation guide)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Data**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/)

This guide shows how to run and validate the feature end to end once implemented. It lists commands and expected outcomes. Implementation details live in tasks.md and the code.

## Prerequisites

- Repository set up as in `agents/rules/reference-local-dev.md`: `yarn`, `.env` from `.env.example`, `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY` generated.
- PostgreSQL reachable through `DATABASE_URL`.
- A payment app installed for a test host (Stripe test mode, or the payment method chosen during R-2).
- Schema change approved and migrations applied (research.md D-5).

```bash
yarn install
yarn workspace @calcom/prisma db-migrate        # applies add_session_packs and seed_session_packs_feature
yarn prisma generate
```

Enable the feature for a local instance:

```sql
UPDATE "Feature" SET enabled = true WHERE slug = 'session-packs';
```

Test users from the local seed (`reference-local-dev.md`): `free:free`, `pro:pro`. Use `pro` as the host and create a second public event type for a coordinator scenario.

## 1. Unit and integration tests

```bash
TZ=UTC yarn vitest run packages/features/session-packs
TZ=UTC yarn vitest run packages/features/bookings --run
yarn type-check:ci --force
yarn biome check --write .
```

Expected:
- `normalizeEmail` treats `Anna@Example.com` and `anna@example.com` as equal (FR-033).
- `manageCode` produces at least 16 characters and stores only a hash (FR-012, D-4).
- Concurrency integration test (R-1): 50 parallel claims on a purchase with one session left yields exactly one success and `sessionsUsed` equals `sessionsSold` (SC-003).
- Cancel twice returns one session (FR-024, SC-004).
- Reschedule leaves the counter unchanged (FR-025, SC-004).

## 2. Host creates and publishes a pack (User Story 1, SC-001)

1. Sign in as `pro`, open **Packs** (the nav entry appears only when the flag is on).
2. Create a pack: title, 10 sessions, a price, currency, 90-day validity, one public event type, the installed payment app.
3. Open the public sales page at `/<username>/packs/<slug>`.

Expected: pack saved in under 5 minutes of host time (SC-001). The sales page lists the event type under its practitioner with name and picture (FR-005).

## 3. Client buys and activates (User Story 1, scenarios 2 to 3)

1. On the sales page, enter a name and email, and start checkout.
2. Before paying, check there are no sessions: the purchase is `PENDING_PAYMENT` and not offered in any lookup (scenario 3).
3. Complete payment with the test method. The payment webhook activates the purchase.

Expected: purchase `ACTIVE` with `expiresAt` 90 days out; "pack purchased" email received with sessions, expiry and manage link (FR-034).

## 4. Client books by email only (User Story 2, SC-002)

1. Open a covered event type's booking page and enter the buyer's email.
2. The "Your sessions" panel shows the pack, "10 of 10 left", selected by default (FR-014).
3. Confirm the booking. The payment step is hidden, the button reads "Book with pack" (FR-016).

Expected: booking created as paid, no `Payment` row, one session used. Confirmation reads "Paid with [pack title] · 9 left" (scenario 2). The lookup response contains only the allowed fields (contracts/public-session-packs.md).

## 5. Cancel and reschedule (User Story 3, SC-004)

1. Cancel the pack booking as the client. Expected: pack shows 10 left again.
2. Book again with the pack, then reschedule. Expected: balance unchanged, original booking no longer active.
3. As host, use **Request reschedule** on a pack booking. Expected: session returned once.

## 6. Last-session race (Edge case, SC-003)

Run the concurrency script from the tests on a purchase with one session. Expected: one booking succeeds, the other gets "This pack can't be used for this booking." Sessions used never exceed sessions sold.

## 7. Members and manage page (User Story 5)

1. Open the manage link from the buyer's email.
2. Add a member by name and email. Expected: listed, no email sent to the member.
3. As the member, look up the pack with their own email. Expected: pack appears (FR-030).
4. Add a sixth member. Expected: refused with the clear message.

## 8. Host holders view (User Story 7)

1. Open **Packs** > pack > **Holders**. Expected: buyer, members, used and left, expiry, status, bookings (FR-031).
2. Add a manual purchase of 6 sessions with a payment note. Expected: active immediately, no payment step (FR-011).
3. Adjust by +2 with a note. Expected: before and after values and the note recorded (FR-032).
4. Close a purchase. Expected: further bookings refused, existing bookings remain.

## 9. Recurring (User Story 6)

With 5 sessions left, open a weekly recurring covered event type. Expected: occurrence count capped at 5. After booking 5 occurrences, balance is 0 (FR-021).

## 10. Feature switch off

Set `enabled = false`. Expected: no Packs nav entry, sales pages return not found, booking form shows no "Your sessions" panel, and existing bookings are unaffected (FR-037, FR-039).

## Known gaps before GA

- Payment confirmation flow depends on R-2. Until resolved, validate purchases with manual adds only.
- Emails for running-low and expiring depend on the Tasker jobs (D-6); test with `ENABLE_ASYNC_TASKER=false` for synchronous runs.
