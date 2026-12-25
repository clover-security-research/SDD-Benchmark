# Meeting Polls validation guide

Run after implementation in an isolated checkout with repository-supported Node, Corepack, PostgreSQL, a mail catcher, test calendar and conferencing accounts, a subscribed webhook recorder and the configured cron secret. Use two browser profiles and a phone. Configure local database URLs, authentication secrets and mail from the example. Never seed production.

```bash
corepack enable
test -f .env || cp .env.example .env
# Configure the isolated environment before continuing.
yarn install --immutable
yarn prisma generate
yarn prisma migrate deploy
yarn db-seed
yarn dev
```

In a second terminal run the planned focused tests from the root. The named tests are future implementation outputs.

```bash
TZ=UTC yarn test packages/features/polls
yarn type-check:ci --force
yarn biome check packages/features/polls
(cd apps/web && yarn playwright test meeting-polls.e2e.ts)
```

Use the [contract](contracts/polls.md) for expected payloads and [model](data-model.md) for database assertions.

1. **Create and share.** Sign in as owner. Start from a priced event with required questions. Add three times including a dashed busy slot. Save, scan printed QR and open the embed. Verify free notice, required fields and browser zone. Switch zones across a repeated DST hour. Delete the source and verify copied details survive. With another source publish two polls and close the newest to check fallback.
2. **Return privately.** Invite two addresses including a case duplicate by CSV. Save as one guest, revisit, then enter the same email on another device. Require mailbox proof before editing. Reinvite and check one unchanged row. Repeat with verified account and uninvited guest. Inspect HTML, tRPC responses, preview, embed and finalized result across all visibility modes. Require zero leaks, including after visibility change.
3. **Delegate.** Promote the second guest and check mail, conflict details, phone vote entry, CSV and activity. Verify delete denial. Demote with two tabs open and retry immediately. Both must lose management while retaining own edits. Change address and verify old proofs fail. Duplicate and inspect reset fields.
4. **Finalize.** Exercise both attendee defaults, edits and a blocked interval. Race manual confirmation against deadline cron with tied Yes counts. Verify one accepted owner booking, calendar event, conferencing, invitations, attachment, origin, audit and webhook. Test automatic selection alone for earliest tie, zero Yes for manual review, reminder deduplication, stale saves and failure followed by retry. Delete poll and verify booking survives.
5. **Reserve.** Race two profiles for one place and one profile across two slots at limit one. Repeat via manager. Assert one winner, no excess and one booking per claim. Inject failed cancellation before successful unclaim and reclaim. Reject foreign IDs, occupied removals and limit reductions. Verify cancellation attribution and integration delivery.
6. **Compare.** Use controlled Google, iCloud, Outlook, Nextcloud, Fastmail and Proton feed fixtures plus connected calendars. Check recurrence, endpoint adjacency, approved internal redirects, denied destinations, login HTML, timeout and oversized streams. Verify editable suggestions, no implicit save, preserved answers and sanitized logs.
7. **Admin and load.** Test fresh install and upgrade. Set limits to one, verify existing edits, disable comparison then polls, invoke cron and verify suspension and preserved bookings. Re-enable and check overdue closure once. Compare weekly report with seeded events.

## Release evidence

Run the planned PostgreSQL load scenario with production-like calendar latency and representative contention.

```bash
TZ=UTC yarn test packages/features/polls/meeting-polls-load.integration-test.ts
```

Submit 400 distinct families over 120 seconds with a synchronized last-place burst. Measure through confirmation or refusal including pending waits. Require p95 below 300 ms, zero excess or duplicate bookings and exact capacity recovery. Report provider timings and failures separately. A mock-only result cannot establish readiness.

Time beta organizers from opening to sharing 3–10 times. Require at least 90% under one minute. Sample duplicate people in fewer than 2% of polls and verify every case variant shares one row. Observe at least nine of ten guests successfully edit on another device unaided.
