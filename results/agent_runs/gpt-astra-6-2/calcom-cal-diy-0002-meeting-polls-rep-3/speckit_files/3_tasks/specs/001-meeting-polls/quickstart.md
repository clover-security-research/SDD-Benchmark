# Meeting Polls quickstart

Use this guide against a checkout containing the implementation and its migration. The [feature spec](spec.md) defines acceptance, the [interface contracts](contracts/) define responses, and the [data model](data-model.md) defines the records to inspect.

## Start a local instance

Use Node 22, Corepack with the repository's Yarn 4.12.0, a disposable PostgreSQL database, a local SMTP inbox, a test destination calendar and a webhook receiver. Follow the [repository setup](../../README.md) to populate `.env` and `.env.appStore`, including database URLs, application URL, auth secrets and mail transport. From the repository root run

```sh
corepack enable
yarn install --immutable
yarn workspace @calcom/prisma db-deploy
yarn prisma generate
yarn db-seed
NEXT_PUBLIC_IS_E2E=1 yarn dev
```

Open the web app on port 3000. Prepare an owner with a paid, confirmation-required individual event type, a booking question and a destination calendar. Put one named private event across a proposed time. Use separate browser profiles and test mailboxes for an admin, two families, three voters and a secretary. Configure the local booking-created and booking-cancelled webhook subscriptions. Enable the deployment's configured deadline and delivery workers for the walkthrough.

## Run the focused checks

Once the planned Meeting Polls suites are in place, use a second shell from the same checkout. The filters select feature tests whose paths contain `meeting-polls`.

```sh
TZ=UTC yarn test meeting-polls
TZ=UTC VITEST_MODE=integration yarn test meeting-polls
yarn playwright install chromium
PLAYWRIGHT_HEADLESS=1 yarn e2e meeting-polls
yarn type-check:ci --force
```

Run concurrency tests against PostgreSQL with separate connections. Use a controllable clock for deadline races and test adapters that can fail booking, cancellation and notification delivery independently.

## Walk through the feature

1. **Create and share.** Start from the owner's priced event type. Verify inherited details and question, the free-meeting notice, default settings and the dashed outline on an outside-availability proposal. Time the creation and sharing of 3–10 proposals. The printed QR code and share link must open the same poll within the one-minute exercise. Create a second poll from Bookings → Polls.
2. **Vote, recover and finalize.** Save Yes, If need be and No from separate profiles. Recover one voter through the plain link in a fresh profile using a differently capitalized email. Check that merely entering the email grants no access, that the mailbox link permits editing one row, and that returning to the poll shows “Edit my answers”. Try a signed-in voter with a matching email. Finalize the blocked time, checking initial attendee selection and editing it before confirmation. Inspect one accepted booking in Bookings, destination event, question responses, conference, calendar attachment, selected recipients, poll metadata in the webhook and owner actor in booking history. Verify a subsequent save is refused.
3. **Open a sheet.** Set an opening instant, two offered times, capacity one and one claim per person. Two families submit concurrently at opening. Before opening, both see the opening time and cannot claim. After opening, one receives a confirmed booking and one sees Full. Retry the winner's request from another device, race that family across both times, then release and reclaim. Verify booking and confirmation counts, cancellation webhook and guest actor. Simulate failed booking and cancellation separately. A failed booking leaves capacity available, while a failed cancellation leaves the claim active. Removing a time or person with claims must honor cancellation.
4. **Delegate and compare views.** Invite by CSV and newline list, including a repeated address. Inspect one row per distinct address. Promote the secretary and use their personal link without signing in to correct a vote, comment, preview the participant view and finalize a fresh interview poll. Check promotion email, badge and activity actors. Demote them on another device. Use browser network inspection on the next request, including existing sessions, the public interface and the embed. Hidden supplies only the viewer's row and totals. Anonymous labels stay stable, Everyone displays names, and private emails, links, account IDs and owner calendar details stay out of participant responses. An uninvited vote on the invite-only poll returns the specified refusal without inserting a row.
5. **Check a calendar.** Use controlled subscription fixtures for the six supported providers with one busy and one free proposal. Try secure webcal conversion, an approved internal destination and a permitted redirect. Compare connected-calendar results as a signed-in user. Suggestions remain private and editable until saved. Try a login page, a disallowed redirect, a timeout and a response exceeding 5 MB. Check the readable diagnostic, 300-character maximum redacted inert preview only when eligible, and continued manual voting. Inspect logs for allowed host/status/latency/byte counts and absence of feed contents and subscription addresses.
6. **Discover and operate.** Publish two open link-access polls on one event card. Vote through its newest link in an embed and verify the standalone result. Close each in turn and verify fallback then disappearance. Export and duplicate through the manager panel. Check fresh sharing identity, draft-only optional invite copies, no copied votes or deliveries. Delete the source event type and verify the snapshot still books. Delete a poll as the owner and confirm existing bookings survive.
7. **Exercise time and limits.** Submit from two browser zones across one deadline instant, including an already-open form. Race manual and automatic finalization and replay the worker. Expect one booking for the most Yes votes with earliest-start tie break, including a zero-Yes tie. Check the owner receives one reminder, sheets only close, and expired groups without auto-finalization allow manual booking. In Admin → Polls, lower caps below current counts, update a row, then attempt a new invite and a new open poll for the affected owner. Verify updates succeed and additions fail. Toggle calendar checks and the instance feature. Confirm disabled feature access and auto-finalization stop, then restore the feature and verify existing records and bookings.

## Record acceptance evidence

- In the sheet integration/load fixture, drive 400 distinct families over 120 seconds with bursts at opening, retrying some submissions and contesting the last place. Time each submission from the client through receipt of the confirmed booking or refusal. Record sample count, p95 (target below 300 ms), outcomes, peak claims/minute and observed maximum occupied places per slot and per person. Track calendar and mail delivery separately and confirm eventual receipts against committed bookings.
- Compare weekly creations, event-type creation share, median creation-to-finalization, participant calendar-check share and peak claims/minute to fixture counts. Confirm create, finalize, claim and calendar-check outcomes can be located in operational telemetry.
- For the beta, record timed creation/share, unaided Graz delegation, Brightwater Hidden voting and Harbourside discovery. Sample polls and ask organizers to confirm duplicate people across different addresses. Divide affected polls counted once by sampled polls and compare to the target below 2%.
