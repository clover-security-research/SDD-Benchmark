# Validate Meeting Polls

Run after implementation from the repository root. Use the repository Node and Yarn environment, a configured local web environment with disposable PostgreSQL, test SMTP inboxes, a test calendar and conferencing account, webhook capture and CRON_API_KEY. Repeat migration on a populated pre-upgrade copy without reseeding it.

```sh
yarn install --immutable
yarn prisma migrate deploy
yarn prisma generate
yarn db-seed
TZ=UTC yarn test polls
yarn type-check:ci --force
yarn dev
```

Open the local web origin with an owner, instance admin, verified respondent and two clean guest profiles. Run the following against both plain and embedded views. Inspect network payloads, calendar, Bookings, mail, webhook capture and [database invariants](data-model.md) against the [contracts](contracts/polls.md).

1. **Panel interview** — Start from a paid approval-required event with questions. Choose Hidden and three times including a dashed exception. Print and scan QR. Invite three addresses plus a mixed-case duplicate. Submit Yes, If need be and No with private responses. Verify two preselected, adjust and confirm twice. Expect one accepted free meeting, correct destination, conference, selected receipts with ICS, linked result, audit and webhook poll ID. Check ordinary bookings still require payment and approval.
2. **Recovery** — Before closing a second invited poll, use the plain link on another device with changed email case. Verify no disclosure or change before confirmation, then one edited row and accurate totals. Try an outsider, wrong poll link and removed member. Compare raw responses across all visibility settings, including comments, export denial and session expiry.
3. **Conference** — Offer two blocked times at limits one. Race two families for one place and one family for both. Verify one winner each, retry, cancel twice and reclaim. Inject transaction failures on creation and cancellation and delivery timeouts after commit. Verify rollback or reconciliation without duplicates. Repeat with manager edits, attempted limit reductions and ordinary booking cancellation.
4. **Delegation** — Promote an invitee, open mailed link, enter phone answers and book an alternative for the owner. Verify empty initial selection, no conflict details or delete access. Demote and retry management from the same session. Verify dated activity, preview and escaped export.
5. **Comparison** — Check approved Graz and public provider fixtures with busy/free times, recurring exceptions and repeated DST hours. Switch zones and edit suggestions. Exercise connected calendar ownership, login HTML, disallowed redirect, oversized and slow feeds. Inspect logs for redaction and verify manual voting remains possible.
6. **Administration** — Publish two linked polls, close newest then unpublish older. Verify card fallback and disappearance. Exhaust both quotas including invitations and duplication. Disable comparison then polls globally. Verify defaults on fresh and upgraded instances, inaccessible routes and paused automation while existing bookings remain. Check source deletion, owner cascade and poll deletion separately.

For deadline tests set a short deadline, verify immediate single reminder and run overlapping sweeps at expiry while submitting a late vote and manual booking from stale pages.

```sh
curl --fail -X POST -H "Authorization: $CRON_API_KEY" http://localhost:3000/api/cron/polls
```

Verify earliest tied winner, one meeting maximum, closed manual recovery on empty attendance or failure, and continued cancellation on closed sign-ups. Compare weekly report with known fixture counts.

## Acceptance evidence

- SC-001/006 — Time ten organizers creating and sharing 3–10 options and observe ten guests revising across devices and explaining privacy. Require at least nine successes per group, organizers under one minute.
- SC-002/005 — Review sampled beta polls for fewer than 2% with duplicate people. Require zero duplicate same-address rows and zero unauthorized data or actions across the role matrix.
- SC-003/004 — Run the planned PostgreSQL integration load scenario with 400 distinct families over 120 seconds including simultaneous contention. Measure client submission through definitive response including Full, exclude no retries or failures. Require p95 under 300 ms, zero over-allocation and one matching accepted booking and receipt per success. Reconcile cancellations and provider delivery separately.

Reserve the static top-level polls path and the static bookings/polls child before rollout. Check existing usernames for polls and arrange a rename before enabling that route. The booking status list has no polls value. Web already declares qrcode and ical.js, lib declares ical.js and ipaddr.js. No additional packages required. Register the authenticated POST above every minute including when no deadlines are due, to drain mail.

## Implementation decisions and local validation

The unattended implementation instruction covers the additive schema and cross-workspace integration. Changes remain uncommitted. Use the existing Settings admin route group. The two tRPC endpoints are viewer.polls and viewer.myPolls. Public and manager mutations use a shared strict command union with per-action endpoints. The public handler omits the general error reporter and disables response caching. The poll URL contains no secret. Mailbox proofs use a fragment, removed before redemption. The worker suppresses diagnostic bodies entirely.

Booking creation runs inside the poll transaction. A PostgreSQL trigger handles cancellation from every booking entry point and enqueues user webhook deliveries. The regular booking extension preserves internal poll idempotency keys. The independent booking UID identifies calendar, attendee mail and webhook jobs. Calendar references are checked before creation. An expired lease or ambiguous provider acknowledgement puts delivery into RECONCILE. Inspect provider records using the booking UID and recipient before marking DONE with the provider reference or returning a confirmed missing delivery to READY. Never recreate a booking. Turn off meeting-polls before rollback and retain the migration, booking attribution and outbox.

Run with a disposable database only. Integration and load fixtures create users and appointments. The sweep test processes all due polls in that database.

```sh
POLL_TEST_DB=1 TZ=UTC yarn vitest run packages/features/polls
POLL_LOAD=1 TZ=UTC yarn vitest run packages/features/polls/load.integration.test.ts
```

A local PostgreSQL upgrade from the pre-feature Prisma schema retained a populated booking with null poll attribution and preserved an explicit disabled flag. Fresh installation created the enabled flag and limits of 50 and 500. Client, Zod and Kysely generation succeeded. The tests exercise deadline ties, cancellation finality, role revocation, privacy projections, proof expiry, rollback, ambiguous mail acknowledgement, source expiry and cascades. Delivery tests use provider doubles. Live SMTP, conferencing, calendar writes and external webhook delivery require separately provisioned accounts.

### Acceptance observations

- SC-001 and SC-006 remain field measurements. No representative organizer or guest cohort was available. Browser automation does not establish usability percentages.
- SC-002 has no beta sample yet. Report the duplicate fraction as unavailable. Normalization and recovery tests check same-address uniqueness.
- SC-003 uses 100 bursts of four submissions over two minutes. Initial runs during compilation measured 395 ms and 457 ms p95. Both produced 350 bookings and 350 attendee receipt jobs, 50 full responses, zero errors and no slot over 35. The driver measures service calls including retries, excluding network transit.
- SC-004 checks bookings and durable receipt intents in the same transaction. A simulated lost acknowledgement stayed in reconciliation and did not repeat the booking.
- SC-005 covers direct and embedded guest voting, anonymous raw responses, Hidden totals, delegate access, demotion, owner-only deletion and expired or removed proofs. Full production role and provider validation remains a release gate.

### Local verification record

- All nine tasks in `yarn type-check:ci --force` passed. Scoped Biome reported no errors. With `POLL_TEST_DB=1 TZ=UTC`, 19 tests passed against disposable PostgreSQL and local fixtures. Run the 120-second load case separately with `POLL_LOAD=1`.
- Four Chromium cases passed across the desktop page and mobile embed. These exercised group voting, remembered identities, anonymous sign-up and cancellation, and loss of access to hidden rows after demotion. The remaining quickstart checks use service tests and provider doubles. They do not establish end-to-end delivery to real accounts.
- The manual and automatic booking race produced one meeting. Overlapping delivery workers attempted the calendar and webhook once. A simulated lost mail acknowledgement left one quarantined job. A failed transaction retained no booking or participant. Disabling the feature denied writes, and rolling back the test restored the original settings.
- SC-003 passed twice after admission and delivery batching. The verbose repeat measured **211.2 ms p95** across 400 submissions including retries, 350 accepted bookings, 350 attendee receipt jobs, 50 Full responses, peak occupancy 35 of 35 and zero errors. This measures the transaction service on local PostgreSQL. Browser transport and real provider latency remain unmeasured.
- T067 and T068 use the local evidence above. The six scenarios span different test layers. Only the four named browser cases ran in Chromium. The representative trials, beta sample and live provider reconciliation remain outstanding for release.
