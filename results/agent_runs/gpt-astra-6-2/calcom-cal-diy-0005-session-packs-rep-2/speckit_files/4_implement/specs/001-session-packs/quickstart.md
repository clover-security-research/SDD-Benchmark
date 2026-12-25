# Validate Session Packs

Use a disposable Cal.diy development instance after the feature and its migration land. Follow the root README's local setup for the project's Node/Yarn version, PostgreSQL, local environment and app credentials. Configure a local email inbox, task cron and payment provider sandbox with reachable callback URL. Use the registered mock payment app for deterministic callback races. Keep test accounts and money in the sandbox.

From the repository root with the local environment configured:

```sh
yarn install --immutable
yarn workspace @calcom/prisma db-deploy
yarn prisma generate
yarn dev
```

Open the web app and enable session-packs in Settings → Admin → Features. Prepare an owner with a payment app and no public events, six other instructors with public classes, one hidden class, a buyer, a member and an unrelated guest. Use separate browser profiles and a page embedding a class. Read [the interfaces](contracts/session-packs.md) for expected fields and [the balance model](data-model.md) for the reconciliation formula.

| Exercise | Expected observation |
|---|---|
| Time the coordinator searching by host, username and class, selecting six classes and publishing ten sessions. Inspect profile and sales page. Rename one class. | Under five minutes. Hidden class absent. Correct instructor groups, avatars, price and renamed event. Duplicate has a new slug and empty Holders. |
| Buy at advertised price. Pause confirmation, then deliver successful confirmation twice. Repeat once per production adapter in its supported currency. Fail or abandon another checkout. Race two checkout requests and an offline grant for the same case-varied address with limit one. | Seller receives the successful charge. Pending grants zero; failure clears limit slot after reconciliation. At most one slot allocated in the race, one activation/receipt per sale, expiry measured from activation. |
| Open a forwarded management URL as a stranger, then verify as buyer. Add a member, attempt case-only duplicates, buyer-as-member and sixth member. Try membership edits as member. Remove member after booking. | No pre-verification data or spending. Buyer-only changes, no membership emails. Member loses lookup and link access immediately; existing booking remains. Guests have no private pack rights. |
| Give buyer two eligible packs and one without expiry. Enter email on web and embed, switch selection, switch to ordinary payment, then change email during lookup. Open a different purchase's management link and choose a class. | Earliest dated expiry wins, ties choose oldest purchase, explicit eligible preselection wins. Prior identity data clears. Verify account-free in embed with third-party cookies disabled. No charge on pack submission; normal payment still works. |
| Spend a ten-pack across the six instructors. Race two submissions for the final unit in separate database connections. Pause the redemption worker and repeat a successful request before resuming it. | Exactly ten funded seats. One final-unit winner, immediate accurate balance, one eventual audit per operation, no separate booking payment. Confirmations and emails carry post-booking balances; only authorized recipients get management links. |
| With three units try a four-week single-seat series, then two occurrences of two seats. Submit an allowed series with one unavailable occurrence. Cancel one member's seat in a mixed-funded class. | Both oversized requests refused server-side. Only successful seats consume units. Recovery releases unused reservations. Other attendees retain their bookings and funding. |
| Move a funded booking twice, cancel the final booking before start and retry cancellation. Repeat with host request to reschedule, host rejection and host cancellation. Simulate a failed move. | Moves keep net spend, failed move preserves original. Final cancellation/rejection returns once; host reschedule request returns once and rebooking spends anew. Event verification, capacity, notice and confirmation rules still apply. |
| Archive the pack mid-checkout, edit coverage after sale and try stale forms after removal, expiry, exhaustion and closure. Cancel an existing future booking after pack expiry. | Archive blocks new checkout while existing purchases retain entitlement. Stale forms receive the specified refusal with normal checkout available. Expiry preserves appointments; returns update history without reactivation. |
| Add an offline holder, make a noted adjustment and attempt an underflow. Close and retry. Inspect as owner and as instructor. Advance test clock across low-balance and seven-day reminders. Compare aggregate reports with the fixtures. | Correct owner-only history, before/after values and booking links. Instructor sees their funded booking. Reminder retries do not duplicate mail. Metric totals match distinct bookings, activation times and unused sessions at expiry. |
| Disable the flag, then re-enable it. Inspect an ordinary paid booking and subscription-free profile before and after. | New pack sales and spending follow the flag, existing settlement/returns complete, ordinary payment is unaffected. |

Run targeted suites once their cases are implemented (use session-packs in the new test filenames):

```sh
TZ=UTC yarn test session-packs
VITEST_MODE=integration TZ=UTC yarn vitest run session-packs --no-file-parallelism
yarn workspace @calcom/embed-core build
SESSION_PACK_TEST_INBOX=http://localhost:8025 yarn playwright test apps/web/playwright/session-packs-booker.e2e.ts --project=@calcom/web --workers=1
yarn type-check:ci --force
```

Include real PostgreSQL integration cases for races, rollback and worker restart. In the design-partner walkthrough, record unaided first eligible booking completions divided by attempts across web and embed, with a 90% acceptance threshold. Record publication time and reconcile each purchase against its outstanding claims after retries.

### Working-tree verification

- SC-001: Catalogue integration tests publish a pack and verify its public offer. A timed automated walkthrough selected six instructors, published ten sessions, and verified the public sales page in 3.00 seconds from first input through publication.
- SC-002: Web and cross-origin embed tests completed a paid class using a real mailbox challenge. The embed accepted two paid seats. The mock checkout settled, delivered one receipt across two worker runs, and opened the verified buyer’s management page. Ordinary checkout created a provider payment. These automated runs do not measure unaided participant completion.
- SC-003: The PostgreSQL ten-session fixture passed across six instructors. Two submissions raced for the final unit and exactly ten claims committed.
- SC-004: PostgreSQL fixtures passed rollback, two consecutive moves, duplicate cancellation, mixed-seat cancellation, rejection and flag disable/re-enable. Ordinary booking regression suites passed 77 cases, with one existing TODO.
- SC-005: PostgreSQL fixtures denied unrelated management access, cross-purpose proof use, member mutations and access after revocation.
- Beta ships disabled. Design-partner enablement and GA approval require an instance rollout outside this working tree.

At approved GA, preserve explicit administrator decisions using the Feature record’s `updatedBy` and timestamps. For a beta installation, only update the seeded off row whose description still matches the migration, whose `updatedBy` is null and whose `updatedAt` still equals `createdAt`. An administrator can opt a design-partner instance in earlier through Settings → Admin → Features.

The final local run passed three browser scenarios, three unit tests, and nineteen PostgreSQL integration tests. Production compilation and static generation completed for all 91 pages. The Next.js CLI then returned `SecurityFatalError` for the pinned framework version on both attempts. No provider sandbox credentials or design-partner participants were available for external acceptance.
