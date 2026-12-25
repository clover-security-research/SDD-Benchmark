# Meeting Polls validation guide

Run these checks after implementing the feature. Use a disposable PostgreSQL database, Docker Compose, the repository's Yarn 4.12.0, and a browser with separate owner, guest and admin profiles. Route development email to MailHog on port 1025 and inspect deliveries on port 8025. Use a test owner with a connected destination calendar, conferencing, a paid event type with a required question, and a calendar block over a proposed time. Configure a test booking webhook receiver and a controlled HTTPS calendar fixture host.

## Start the app

From the repository root, complete the local environment setup in [the development README](../../README.md), then run:

```sh
yarn install --immutable
docker compose -f packages/emails/docker-compose.yml up -d
yarn prisma generate
NEXT_PUBLIC_IS_E2E=1 yarn dx
```

Open the seeded instance at `http://localhost:3000`. For an existing disposable database, use `yarn db-deploy`, `yarn db-seed` and `NEXT_PUBLIC_IS_E2E=1 yarn dev` in place of `yarn dx`. Enable the local deadline/reminder worker or invoke its handler using the test scheduler and a controlled clock.

## Acceptance walkthroughs

| Journey | Actions | Pass condition |
| --- | --- | --- |
| Group booking (SC-001, SC-004) | Time creation from opening the event-type menu to copying the plain link. Offer 3–10 choices including the block. Scan the printable QR. Invite three guests using both address formats and cast Yes, If need be and No. Try booking another time, then select a column, adjust attendees, supply the required answers and retry confirmation. | Under one minute to share. The QR opens the same poll. Copied details, free-booking notice and conflict outline are visible. The alternative starts empty, the column preselects Yes and If need be. One accepted, payment-free booking appears in Bookings with the owner's calendar/conference details. Selected attendees receive confirmation and a finalized notice with the booked instant and attachment. Voting closes. |
| Recovery (SC-002) | Invite mixed-case variants of one address. Return on a fresh phone via the plain URL, type the address, then open the mailbox link. Revisit the plain page. Repeat with a verified matching signed-in account. | One invitation row, initially unanswered. Typing an address gives no access to its private data. Proof enables “Edit my answers” on the original row, including on the next visit. Check 180-day browser expiry and poll scope. A changed identity address requires verification. |
| Westbrook sheet (SC-003) | Set opening to 19:00, capacity and per-person limit to one. Visit early. At opening, have two families claim the blocked time simultaneously. From two devices have one family claim different times concurrently. Retry the winner's request, unclaim twice, then claim again. | Opening time is shown before 19:00 and no claim succeeds early. Exactly one booking occupies each available place and at most one place per family. Full and limit states match storage. Cancellation occurs once, frees one place and allows a subsequent booking. Closing preserves confirmed bookings. |
| Brightwater and Graz (SC-005) | Use a Hidden, invitation-only poll. Inspect the candidate's page, network responses and embed. Try joining without an invitation. Promote an invited secretary, open their personal link without signing in, correct a row, inspect calendar overlaps, preview as a voter and finalize. Demote them and retry a management action from a second open session. Repeat the participant read in Anonymous and Everyone modes. | Hidden exposes only the viewer's row and aggregate totals. Anonymous labels and comments are stable. Other guests' email and links stay private in every mode. Invitation rejection shows the specified guidance. The secretary receives the promotion mail, can book on the owner's calendar, and cannot delete. Preview matches the guest projection. Demotion takes effect on the next request. |
| Calendar assistance (SC-005) | Serve a recurring busy fixture in a named timezone overlapping choice A and ending exactly when B starts. Try an approved university subscription, a webcal link, a supported provider redirect and a signed-in connected calendar. Try unreadable, oversized, delayed and unapproved-redirect fixtures. | A suggests No and B suggests Yes. Suggestions remain editable and votes are unchanged until saved. Failure preserves existing choices, shows the specified diagnostic, and only displays safe plain text up to 300 characters. Check the 5 MB and 10-second total bounds and redacted logs. |
| Harbourside discovery (SC-006) | Publish two open polls for the same event type alongside unlisted and invitation-only polls. Follow the event card and embed. Close the newest and then the older poll. | One click opens the newest eligible poll. The card falls back to the earlier poll, then disappears. Private polls never appear. Link and embed reflect changed access and closing time on the next read. |
| Deadline and administration | Set a short deadline, tie two columns for Yes, and race deadline processing with a vote and manual finalization. Repeat with auto-booking off and with no eligible voters. Lower limits, duplicate with and without invitees, disable checking, then disable polls across a pending deadline. | One owner reminder. Mutations respect server time. A tied automatic finalization books the earlier instant once. The other cases remain manually finalizable. Limits include pending invitations and permit existing-row edits. Duplicates start independent and unpublished, with fresh credentials for explicitly copied invitees. Disabled checking leaves manual entry usable. Disabled polls preserve records and bookings and suspend automatic booking. |

Also exercise a booking failure followed by a retry, confirmation before removing a claimed row/time, a repeated local clock hour with two offsets, invalid intervals and duplicate instants. Delete the source event type and verify that the poll still uses its snapshot. Delete a poll and verify existing bookings survive. Delete a test owner and verify their polls disappear. Compare manager CSV columns against the poll, audit actor/time against the actual editor, and created/cancelled webhook metadata against the poll UID. Inspect ordinary booking history for owner/web source on claim/finalize and guest attribution on unclaim.

## Focused automated checks

Use the following commands once the planned poll tests are present. The filter `meeting-polls` assumes that string in their filenames or paths. The web and embed runners use separate Playwright projects.

```sh
TZ=UTC yarn test meeting-polls
VITEST_MODE=integration TZ=UTC yarn test meeting-polls
yarn playwright install chromium
yarn e2e meeting-polls
yarn e2e:embed meeting-polls
yarn type-check:ci --force
```

Run claim and finalization races against real PostgreSQL using independent connections. Verify persisted booking references, per-option and per-person counts after all requests settle. Simulate a retriable failure before commit and an interrupted response after commit. Verify that only the latter has an existing booking to return.

## Release measurements

Use a warmed production-like test instance with a fresh sheet and 400 distinct fixture families. Seed credentials and choices before timing. Have the planned k6 fixture submit 400 arrivals over 120 seconds, including contention for the same final place. With k6 installed locally, run:

```sh
umask 077
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f packages/testing/fixtures/meeting-polls/setup.sql
psql "$DATABASE_URL" -Atq -v ON_ERROR_STOP=1 -f packages/testing/fixtures/meeting-polls/load.sql > /tmp/poll-families.json
POLL_FIXTURE=/tmp/poll-families.json BASE_URL=http://localhost:3000 k6 run packages/testing/performance/load/meeting-polls.js
psql "$DATABASE_URL" -v uid="$(node -p "require('/tmp/poll-families.json')[0].uid")" -f packages/testing/fixtures/meeting-polls/load-verify.sql
```

Measure the full submit-to-definitive-booking-or-refusal interval for every family. Require 400 outcomes, zero dropped arrivals, p95 below 300 ms, zero capacity or participant-limit violations and one accepted booking per confirmed claim. Check external calendar delivery and notifications after processing settles. Capture percentiles, achieved arrival count and invariant counts with the run.

For the pilot, group sampled exports by poll and count polls with at least one duplicate person. Divide by sampled polls, record the sample size, and compare with the 23% baseline and the under-2% target. Compare the operator report against a known week's fixtures for creation count, event-type fraction, median finalize latency, calendar-check adoption, duplicate rate and peak claims/minute. Inspect create/finalize/claim/check logs, including diagnostic host, status, elapsed time and bytes. Confirm that fixture subscription URLs, credentials, bodies and personal links are absent.

Use [the specification](spec.md) for the acceptance criteria, [the data model](data-model.md) for persisted invariants and [the contracts](contracts/) for viewer-specific results.

## Local acceptance evidence, 24 December 2026

The migration was applied to an empty PostgreSQL database through the repository migration history and to an existing Cal.diy database. A paid source event with a required discussion topic and an overlapping ordinary appointment produced one accepted, unpaid booking after a repeated confirmation. The owner audit, attendee, validated booking responses, and poll UID were present.

A local Radicale destination accepted the booking through the CalDAV adapter. To simulate a worker stopping between the remote write and the local receipt, the test removed the disposable booking reference and retried delivery. The adapter restored the reference and the server recorded exactly one PUT for that booking UID. MailHog received ordinary confirmations and the selected attendee's calendar attachment. The Google Calendar adapter test also exercises retrieval after an ambiguous insert.

The weekly report was checked against a fixed UTC cohort with two creations, one event-type source, a 45-minute group finalization, one successful check among two responders, one claim in the peak minute, and one duplicate in one synthetic review. No partner exports were supplied for the pilot. The real pilot sample size is **0 polls**, so the duplicate-person fraction is **undefined**. The 23% baseline and under-2% release target still require an authorized pilot sample.

The connected CalDAV calendar and a TLS-validated, explicitly approved private subscription both returned No for the overlapping option and Yes for the free option. The subscription check followed a webcal-to-HTTPS redirect. A focused webhook test checked the poll UID and status in both booking-created and booking-cancelled deliveries.

The four Chromium scenarios passed, covering the owner sharing three options from a paid event type within the one-minute budget, public-card fallback and disappearance, the iframe invitation gate, and management preview and demotion across two independent browser sessions. The focused run passed 38 unit/adapter tests and 15 PostgreSQL/transport integration tests.

The warmed production build processed **400 definitive outcomes in 120 seconds** with **0 dropped arrivals**. It accepted 24 bookings and refused 376 claims. Submit-to-outcome p95 was **37.09 ms** against the 300 ms target. PostgreSQL reported zero slot-capacity violations and zero personal-limit violations. After Tasker settled, all 24 accepted booking UIDs matched an attendee confirmation in MailHog, a persisted calendar reference, and an event in Radicale.

The optimized Next.js build and `yarn type-check:ci --force` passed. Focused Biome completed with warnings and informational diagnostics. The production build reported an advisory for the repository's pinned Next.js version and a missing optional app-store SVG hash manifest.
