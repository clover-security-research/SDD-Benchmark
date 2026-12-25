# Session Packs validation guide

Run these scenarios after implementation on a disposable instance. Start with the repository README’s local environment, PostgreSQL, a configured mail catcher, mock payment app or provider sandbox, and the existing task runner. Provide six instructor accounts with one visible class each, one hidden class, a coordinator with a payment app and no events, and separate buyer/member browsers. Use controllable time for expiry and start-boundary tests.

From the repository root with local environment variables configured:

```sh
corepack enable
yarn install --immutable
yarn workspace @calcom/prisma db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Open Settings → Admin → Features and enable Session Packs for this test instance. Exercise the [contracts](contracts/interfaces.md) and compare persisted results with the [data model](data-model.md).

| Scenario | Exercise and expected result |
|---|---|
| Publish and purchase | Time the coordinator publishing ten sessions across six instructors. Search by name, username and event title, exclude the hidden class, confirm grouping and publish in under five minutes. Buy from the profile, return early, deliver settlement twice. Expect zero capacity before confirmation, then ten sessions, one buyer email and one seller settlement. Retry after an abandoned checkout. Race two checkouts and a cash sale under a one-purchase limit. Only one may settle/activate. |
| Discovery and privacy | Give the buyer a second pass expiring earlier. Test both website and cross-site embed with third-party cookies disabled. Enter a mixed-case email. Before verifying, check an unrelated browser cannot learn whether it matches. Verify by mail and check default, upcoming list and explicit pack override. Deselect to restore checkout. A forwarded management URL alone reveals no private details. |
| Funding and retries | Book a paid event, then a confirmation-required event. Confirm normal statuses, no separate payment, host label, title and updated balance in confirmation and both emails. Race buyer and member with one session left, then replay the winner while delaying projections. Expect one funded unit, one localized refusal, zero extra charges and unchanged result on replay. Restore worker and verify one usage record. Repeat after removing coverage while the form is open. |
| Family, series and seats | Add five members, try a duplicate and a sixth, remove one while their form is open. The removed user loses view/spend access. Guests receive no management link. Spend a twelve-session family purchase to exhaustion across six instructors. With three left, submit four occurrences directly (refused), then three (accepted). Test separate seats on a shared event, cancel one and verify only its claim returns. |
| Move, return and expiry | Move an attendee booking twice, including once after purchase expiry. Balance stays fixed. Cancel the final replacement at start and replay the cancellation. Exactly one return appears and expiry remains effective. Repeat just after start and expect zero returns. Request a host reschedule before start and confirm a return followed by fresh eligibility on rebooking. Exercise series cancellation and reconciliation with seat deletion. |
| Administration | Duplicate an offer, verify fresh slug and empty holders, and delete the unused copy. Record a transfer sale, edit terms and rename a covered event. Original terms persist and renamed event remains covered. Remove coverage and check immediate refusal. Adjust balance with note, reject reduction below committed usage, archive, then close. Archival stops sale while existing coverage works. Closure stops new usage. Instructor can manage own booking but cannot administer the holder. |
| Delivery and rollout | Run balance down to one and advance clock to seven days before expiry. Replay jobs and verify one notice per qualifying event. Check webhook purchase identifier, calendar privacy, audit actors/counts, metric denominator and unused-at-expiry count. Disable flag and confirm ordinary bookings/payments still work. Re-enable and reconcile holder/seller history. Verify beta/GA defaults and explicit admin overrides in fixtures. |

Use the focused suites introduced during implementation. The commands assume test names include “session pack” and pack Vitest files use the feature directory name.

```sh
TZ=UTC yarn test session-packs
yarn e2e --grep 'session pack'
yarn e2e:embed --grep 'session pack'
yarn type-check:ci --force
```

Also run changed booking, seat, cancellation and payment suites by file path, including existing ordinary-payment regression cases. Run database concurrency scenarios against PostgreSQL using independent connections. Compare audit entries and claims after each retry and after worker recovery. Confirm provider-specific callback validation and final settlement in each adapter’s sandbox or callback fixture before rollout.
