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
