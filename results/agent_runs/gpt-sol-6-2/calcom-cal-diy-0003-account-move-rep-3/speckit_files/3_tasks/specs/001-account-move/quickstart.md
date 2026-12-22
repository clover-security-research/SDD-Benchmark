# Account Move validation quickstart

Run after implementation in disposable source and destination environments with separate PostgreSQL databases and private artifact keys. Follow the repository [local setup](../../README.md). Configure mail capture, a development cron secret, open signup on the destination and an isolated provider sandbox. Use the same public booking domain for the link checks by switching its local routing to the destination after exporting. Seed a mover, another host, an instance admin and a regular user. Include an owned calendar connection, selected and destination calendars, personal and shared event types, translated content, enabled webhooks and recent, older, cancelled, recurring and seated bookings.

Run the following for each environment using its own development configuration and port.

```sh
yarn install
yarn db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Enable Account Move in instance feature flags. Use the configured task scheduler or invoke the local Tasker cron after enqueuing work.

```sh
curl --fail --silent --show-error -H "Authorization: Bearer ${CRON_SECRET:?Set the local cron secret}" "${ACCOUNT_MOVE_BASE_URL:-http://localhost:3000}/api/tasks/cron"
```

## Scenarios

| Scenario | Procedure and expected result |
| --- | --- |
| Export and lifecycle | Export from the mover's settings. Run the worker, verify the ready email, inspect the [archive contract](contracts/bundle-v1.md) and open the link twice in a signed-out browser. Verify ownership and the 24-month cutoff. Replace, delete and advance the test clock beyond seven days in separate trials. Old links deny access immediately and cleanup removes expired bytes. |
| Settings and links | Import by upload, then by link. Check preview allocations before confirming, destination identity after completion and counts in each report. On the same booking domain, open saved booking, seat, reschedule and cancellation links, including cancelled bookings and an omitted event type. Check ownership, state and allowed actions. Verify transferable connections and reference re-linking, and assert zero booking email/SMS/webhook deliveries or new provider events. |
| Replay and recovery | Force one section to fail at commit. Verify successful sections remain, retry concurrently, then replay identical input and import a newer snapshot. Compare record counts and updated values. Remove retained input or advance the clock 30 days and expect fresh-input guidance. |
| Signup | Repeat using trusted source authentication, an untrusted or absent assertion, and an existing email. Check Bookings routing and zero redundant verification email for eligible users, normal verification for the fallback, and one account per email. Disable signup and check that entry and requests are gated. |
| Admin | Submit a 31-bundle batch with a duplicate email, malformed archive, role proposal and locked account. Approve selected overrides, confirm and retry one failed bundle. Verify per-bundle outcomes, approved state and single set-password delivery. Repeat report and retry requests as a regular user and expect denial. |
| Cal.com | Use a fixture API for scoped v2 profile, schedule, event and booking data. Test default and approved self-hosted source configuration, an unavailable app and invalid key. Verify normalized preview, imported data and reconnect warnings. Inspect persisted artifacts, reports and logs for absence of the key. |
| Input and policy | Submit invalid versions, malformed and oversized archives, excluded entries, expired links, an unapproved private source and a redirect outside approved scope. Expect safe errors before mutation. Test an approved private source and unavailable image. Verify foreign booking/seat collisions and cross-session handles never change data. |
| Beta measures | Time representative exports/moves and inspect telemetry for operation durations, funnel counts and retry share. Validate 14-day reconnection and 30-day broken-link aggregation with test clocks. Ask beta participants to identify required follow-up from the report and compare with the specification targets. |

## Automated checks

Use these proposed test locations once implementation adds the suites.

```sh
yarn test packages/features/account-move
VITEST_MODE=integration yarn test packages/features/account-move
yarn e2e apps/web/playwright/account-move.e2e.ts
yarn type-check:ci --force
```
