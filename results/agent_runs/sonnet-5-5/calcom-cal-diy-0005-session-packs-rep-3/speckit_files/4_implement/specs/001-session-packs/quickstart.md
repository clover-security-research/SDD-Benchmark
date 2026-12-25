# Quickstart: Validating Session Packs

Run from the repository root. Details of schema and contracts are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

```bash
yarn
cp .env.example .env            # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY
yarn prisma generate
yarn workspace @calcom/prisma db-migrate
```

Enable the instance switch (off by default in beta): set the `session-packs` row in `Feature` to `enabled = true` through the admin flags page or SQL.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/session-packs
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking
```

Integration tests (need a database) cover: 1,000 concurrent spends against a pack with N sessions never exceed N, double cancel returns once, reschedule keeps the count, duplicated payment confirmation activates once.

## Manual scenarios

1. **Sell (US1)**: as a seeded host with a pack-capable test payment app, create a pack covering one event type, open `/packs/<user>/<slug>`, buy as a stranger, confirm the purchase turns ACTIVE only after the payment confirmation endpoint is called (call it twice, expect one email).
2. **Book (US2)**: open the covered event type, enter the buyer email, confirm no pack detail is shown, request and enter the emailed code, see **Your sessions**, book with **Book with pack**, and expect no payment, "Paid with pack · N left", and the count reduced by one.
3. **Privacy (SC-005)**: repeat the lookup with an email that has no pack and one that has an unproven pack, and compare the responses byte for byte.
4. **Lifecycle (US3)**: cancel, reschedule, host-reject and host request-reschedule a pack booking, and check the count after each.
5. **Coordinator (US4)**: add another user's event type, confirm it is unbookable until that user approves.
6. **Holders (US5, US6)**: add a member, add and close a manual purchase, adjust sessions with a note, and check the audit entries.
7. **Recurring and seated (US7)**: with 3 sessions left, request 4 weekly occurrences (refused, nothing created), then 3 (all succeed).
8. **Reminders (US8)**: run the reminder scan with a purchase at one session left and one 7 days from expiry, and expect one email each, and none on a second run.
9. **Switch off**: disable the flag and verify the Packs entry, sales pages and booking integration disappear.

E2E (label `ready-for-e2e` required): `PLAYWRIGHT_HEADLESS=1 yarn e2e --grep session-pack`.
