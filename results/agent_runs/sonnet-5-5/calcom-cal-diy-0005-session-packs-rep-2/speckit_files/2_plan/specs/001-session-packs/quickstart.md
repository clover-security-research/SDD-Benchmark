# Quickstart: validating Session Packs

Prerequisites: `yarn`, local Postgres, `.env` set up per `agents/rules/reference-local-dev.md`, Stripe test keys for the Stripe app, `yarn prisma generate`.

## Setup
1. `yarn workspace @calcom/prisma db-migrate` to apply the pack migration.
2. Enable the flag `session-packs` in Settings → Admin → Features (or set `Feature.enabled = true`).
3. `yarn dev`, and sign in as the `pro` test user with the Stripe app installed.

## Scenarios (map to spec stories)
1. **Buy (US1)**: Packs → New pack (10 sessions, price, 90 days, Stripe, one event type). Open the sales page, buy with a Stripe test card. Expect: purchase `ACTIVE`, expiry +90 days, Pack purchased email, replaying the webhook (`stripe events resend`) sends no second email.
2. **Book (US2)**: Open the covered event type, enter the buyer's email. Expect: a code prompt on a new device, then the Your sessions panel, no payment step, button reads Book with pack, balance 9 of 10.
3. **Privacy (SC-005)**: Enter an email with no pack and one with a pack but no proof. Responses are identical in shape.
4. **Cancel / reschedule (US3)**: Cancel, expect 10; reschedule, expect no change; repeat cancel, expect no change.
5. **Concurrency (SC-003)**: With 1 session left, submit two bookings in parallel (see the integration test). Exactly one succeeds.
6. **Shared pack (US4/US5)**: Add a second host's event type (after they consent), add a member, book with the member's email.
7. **Recurring and seats (US6)**: With 3 left, the Booker caps a series at 3.

## Automated checks
```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/packs
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test
yarn biome check --write .
```
E2E (needs the `ready-for-e2e` label in CI): `PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/packs.e2e.ts`.
