# Validate Meeting Polls after implementation

Use Node 22, Corepack, isolated PostgreSQL, a test mail sink, test destination calendar and conference provider, webhook recorder and two independent browsers. Configure local environment from .env.example with database URLs, app URL, auth and encryption secrets, mail and cron settings. Use only disposable accounts and synthetic calendar fixtures.

From the repository root, run in order against the test database.

```bash
corepack enable
yarn install --immutable
yarn prisma migrate deploy
yarn prisma generate
yarn type-check:ci --force
yarn biome check packages/features/polls apps/web/modules/polls
TZ=UTC yarn test packages/features/polls
yarn dev
```

In another terminal with Playwright browsers installed, run the planned focused scenarios.

```bash
yarn test-playwright meeting-polls.e2e.ts
```

The feature paths and tests above are planned additions. Use [procedure and UI expectations](contracts/polls.md) and [database invariants](data-model.md) for assertions.

1. Create an owner, admin, verified guest and paid personal event with a required question. Propose three slots including a blocked one. Verify free warning, dashed selection, QR, timezone preservation and rejection of gaps, ambiguous offsets and duplicate intervals. Invite three guests including a CSV error. Verify unanswered rows, personal mail and recovery from a second browser with changed email case. Race two saves and inspect one row.
2. Submit Yes, If need be and No. Verify defaults, alternative empty selection and required answers. Race repeated confirmation against the deadline sweep using a controlled clock. Inspect one accepted result, destination conference, ICS, history and webhook. Repeat with tied Yes, zero Yes, manual closure, delayed worker and repeated reminder runs. Verify earliest winner, manual fallback, one reminder and no late edits.
3. Open a scheduled one-place sheet across a calendar block. Test before opening, at opening and at deadline. Race two families for one slot and one family for two slots. Verify one receipt per success. Inject booking and cancellation failures, retry and unclaim. Check no phantom claims, retained capacity on failure, exact cancellation history and fresh reclaim. Reject destructive edits to occupied slots.
4. Compare HTML, network payloads and embed messages for all visibility modes after manager access. Try an unverified existing email and an uninvited save. Promote a guest, correct a row, export, preview, attempt deletion and demote from another browser. Stale management requests must fail immediately. Check activity names and timestamps.
5. Exercise all six subscription providers with fixtures, an approved internal feed and own connected calendars. Verify touching boundaries, recurrence and exceptions. Try redirects, unapproved destinations, login HTML, timeout and oversized feeds. Inspect inert errors, unchanged drafts and sanitized logs. Confirm only Save submits answers.
6. Publish two polls, close newest, detach source, duplicate and inspect cleared fields. Check caps including concurrent invites, existing edits and disabled calendar checks. Test fresh and upgraded defaults, disable globally and verify direct routes and cron stop. Delete poll and separately delete owner. Verify poll cleanup and independent booking behavior.
7. Against a production-like test deployment, drive 400 distinct sessions over 120 seconds through the sheet UI's claim procedure with unique request IDs, including a synchronized last-place burst. Measure client submission through committed response including refusals, excluding no errors from reporting. Require p95 <300 ms, zero excess claims and matching bookings. Compare reports against seeded timestamps and counts.
8. Time ten unaided organizers sharing 3–10 proposals and ten guests responding, explaining visibility and revising across devices. Require at least nine successes per cohort and organizer times under 60 seconds for those successes. Review sampled polls for duplicate people (<2%), require zero case-only duplicates, zero privacy failures and exact booking/cancellation counts.

## Deployment and recovery

Deploy both additive poll migrations before serving requests. The insert for `meeting-polls` preserves an existing off switch. Keep the approved internal calendar list empty until an administrator has verified each exact hostname and network range. In particular, Graz has no exception by default.

Schedule an authenticated GET to `/api/cron/meeting-polls` every minute. The web deployment declares this in `apps/web/vercel.json`. On other hosts use an Authorization bearer token from `CRON_SECRET` or the configured `CRON_API_KEY`. Configure the ordinary mail transport and sender. Failed deliveries back off, with a six-attempt limit. Check delivery state and provider records before manually reconciling an uncertain acknowledgement. Match SMTP Message-ID to the SHA-256 digest of the effect key at polls.cal.diy. Mark confirmed sends DONE with the provider receipt. Only return a job to READY when the provider confirms it was not delivered. Manager retry handles FAILED jobs.

For the 2027-04-05 beta and 2027-05-10 v6.6 rollout, disable Meeting Polls in Admin → Features on regressions. Leave the cron running so committed booking effects continue. Re-enable after repair and verify that overdue OPEN polls are drained in deadline order, one winner at most, with fallback alerts for manual selection. Disabled time does not extend a deadline.

## Local validation record

Node 22.20.0, immutable Yarn install, Prisma migration deployment and generation, forced CI type checking and focused Biome checks were exercised. Use a disposable database only for these tests. The load suite runs its own standalone HTTP adapter with fresh request contexts and the actual poll router. It bypasses the browser and the reverse proxy.

```bash
POLL_TEST_DATABASE=1 TZ=UTC yarn test packages/features/polls
POLL_TEST_DATABASE=1 POLL_LOAD=1 TZ=UTC yarn test packages/features/polls/load.test.ts
```

| Criterion | Evidence |
| --- | --- |
| SC-01 | Organizer cohort timing requires ten unaided people. No cohort was available in this run. |
| SC-02 | Case-normalized invite deduplication and proof checks passed. A synthetic weekly review of 3 duplicate polls out of 200 yielded 0.015. For live review, enter only consented aggregate counts in PollReview using the UTC Monday as week. No real duplicate-person incidence is inferred from a uniqueness constraint. |
| SC-03 | Initial local runs exceeded the target. After narrowing locked claim reads and removing duplicate gate work, two consecutive 400-request, 120-second HTTP runs passed p95 below 300 ms. Each included 20 simultaneous arrivals, 80 accepted bookings, 320 refusals, no errors and exact reconciliation. Repeat under production-like network and provider conditions. |
| SC-04 | PostgreSQL tests exercised concurrent cutoff decisions, replay, stale cancellation, reclaim, removal and booking retention. A transport fixture verified a single ICS result and webhook after poll deletion. Live provider acknowledgement and conferencing need deployment validation. |
| SC-05 | Anonymous, hidden and own projections, proof rotation and scope, revocation, manager preview, embedded sheet isolation and calendar failure handling were exercised with synthetic records. |
| SC-06 | Chromium verified anonymous saving, session persistence, fragment exchange and editing access. Ten-person comprehension and second-device usability trials remain unmeasured. |

The worker uses the existing calendar and webhook adapters. Production delivery verification requires test accounts for the target providers. The local mail and webhook tests use in-process fixtures and do not send external messages.

The forced CI type check passed all nine jobs. Prisma validation passed. The focused service run passed 12 cases with the opt-in load test run separately. Booking and cancellation regressions passed 80 cases with one existing todo. Biome applied formatting and reported warnings and informational diagnostics. Standalone Chromium journeys passed, but the fixture-driven Playwright run stalled. Repeat the checked-in suite across supported browsers before rollout.
