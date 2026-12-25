# Validate Meeting Polls

Use a disposable PostgreSQL database, the repository's supported Node and Yarn 4.12, local mail capture, an owner with a writable test calendar and conferencing, and an instance administrator. Prepare one priced event type with a required question and confirmation enabled. Use independent browser contexts for the owner, invited delegate and families. For calendar checks use an approved internal HTTPS fixture and sample subscriptions, with synthetic event data only.

## Start the implemented feature

From the repository root configure local database, authentication and encryption variables using the development setup in the [repository README](../../README.md). Point email and calendar delivery at the test services. With the poll migrations and application code in the checkout, run:

```sh
yarn install --immutable
yarn workspace @calcom/prisma db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Open the local web app and sign in. Ensure the configured Tasker backend consumes scheduled and post-commit work. Use a controllable clock or short deadlines in fixtures. Compare visible results and actual response bodies with the [web contracts](contracts/polls.md) and inspect committed relationships against the [data model](data-model.md).

## Acceptance walkthrough

| Scenario | Action and expected result |
|---|---|
| Group creation and booking (US1, SC-001/004) | Time a first-time owner creating 3–10 proposals from the priced type through copying the share link. Target under one minute. Check free notice, QR, availability outline and question. Submit Yes, If need be and No as three participants. Book the column, verify first two preselected, adjust attendees and confirm twice. Expect one accepted, free booking on owner calendar with correct questions, conference, attachment, confirmation, audit and owner webhook reference. Repeat on a new poll with an alternative time. |
| Identity and privacy (US1, SC-002/005) | Import invitations including mixed-case duplicates. Attempt to edit an invited row from a clean browser, then verify the mailbox and repeat with different email casing. Check one row, first-save email and remembered edit. Inspect standalone and iframe HTML, network payloads and comments in all three modes. Check stable anonymous labels, Hidden own row plus totals, and absence of other emails and calendar details. Test expired remembered access and an uninvited mailbox on invitation-only poll. |
| Sheet rush (US2, SC-003/004) | Before opening check visible instant and refused claim. At opening race two verified families for the last place and one family across two slots with a one-per-person limit. Inspect counts, confirmed booking and losing response. Repeat with capacity two at a time overlapping an ordinary appointment. Cancel and reclaim, replay the original requests. Inject booking and cancellation failures separately, then retry. Verify one receipt per live claim and failed cancellation retains capacity. |
| Load (SC-003) | In the PostgreSQL-backed integration fixture release 400 distinct verified families over 120 seconds, including a contended start and repeat submissions. Measure wall time at the client through confirmed/refused response, include lock waits, exclude fixture setup. Record p95 under 300 ms, refusal reasons and maximum concurrent live claims per proposal/person. Cross-check booking counts and eventual calendar/email/webhook delivery. |
| Delegation (US3, SC-006) | Promote a secretary, open personal link in a signed-out browser, record a phoned-in vote, preview participant visibility, export and compare CSV. Demote from another session and retry an action from the open panel. Expect immediate refusal, retained own row, attributed activity and owner-only deletion. |
| Calendar checks (US4, SC-006) | Check a known overlapping calendar on the approved internal service, a legitimate HTTPS redirect and a signed-in connected calendar. Verify overlap No, other times Yes, and unchanged saved votes until Save. Try unreadable, oversized, slow and unapproved destinations. Expect bounded errors, manual voting and no secret addresses or calendar text in storage or logs. |
| Publication (US5, SC-005/006) | Publish two eligible polls from one event type. Newest appears on owner's card. Close it and verify fallback. Change older poll to invite-only and verify removal. Open a Hidden embed, change display zone and verify identical instants, roles and response filtering. |
| Deadline and lifecycle | Race votes and manual booking against deadline job, including tied Yes totals and no willing attendee. Assert one reminder, strict cutoff, earliest winning time and at most one booking. Close a sheet with live claims. Test source removal, duplicate with reviewed dates and optional fresh invites, owner-confirmed poll deletion and surviving appointments. |
| Operations | At configured quotas race invitations, duplicate and join. Existing participant edits still work. Toggle feature off and test direct poll calls, scheduled jobs, admin controls, existing bookings and normal cancellation. Restore flag. Check operator aggregates against fixture counts. Compare sampled beta duplicate-poll rate to the 23% baseline using the same sampling method, with target below 2%. |

## Targeted commands

The poll-specific test paths below are planned coverage to add with implementation. Run them against the configured test database and web instance as applicable.

```sh
TZ=UTC yarn test packages/features/meeting-polls
yarn test-playwright apps/web/playwright/meeting-polls.e2e.ts
yarn type-check:ci --force
```

Record sample size, client p95, booking and claim counts, and timed creation results with the validation run. Complete partner walkthroughs for the secretary, professor and captain before GA.
