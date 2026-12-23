# Meeting Polls Quickstart Validation

This guide describes validation scenarios for the implementation phase. The feature is not implemented by the planning step. Use the repository's normal local development environment and configured PostgreSQL database.

## Prerequisites

- Node.js version supported by the Cal.diy web app and Yarn 4.12.0.
- Local `.env` configured using the repository's development setup documentation.
- PostgreSQL running and migrations applied.
- A seeded signed-in organizer account and two browser sessions for unauthenticated participants.
- For calendar comparison, a test iCalendar URL with known busy/free intervals. Use a self-hosted instance for a private-network URL; SaaS validation should confirm private IP targets are rejected.

## Start the application

```bash
yarn db-seed
yarn dev
```

Sign in at the local web app, open **Meeting Polls**, and use separate private browser windows for participant journeys. Keep test email addresses unique per run. Verify that personal links use separate participant sessions and that a new poll's title/details do not appear in public listings or search.

## Validate a group poll

1. Create a group poll with a title, description, duration, location, and three proposed times. Confirm the share link appears and the poll is open.
2. Confirm the organizer sees availability/conflict indicators while choosing times and that participant views never expose organizer calendar details. Switch the participant view between local time zones.
3. Open the share link in a signed-out browser. Submit a name, email, and Yes / If need be / No answers for every time.
4. Reopen the page using the same email with different capitalization and change an answer. Confirm one participant row remains and the answer changes.
5. Submit a comment, use the emailed personal link, and confirm it identifies the participant. Confirm the participant cannot edit another row.
6. As owner, select a proposed time, review the suggested Yes/If need be attendee list, change it, and finalize. Confirm exactly one accepted unpaid booking appears on the owner's calendar and booking list; verify the poll links to it and no further answers are accepted.
7. Repeat with a custom time not among the proposals. Confirm the poll meeting details and attendee confirmation flow are retained.

## Validate a sign-up sheet

1. Create a sign-up sheet with at least three times, capacity 1, and a participant limit of 1.
2. Claim one place from each of two browser sessions. Confirm each successful claim creates one booking and that the second claim for the full time is refused.
3. Have one participant reach their claim limit and attempt another time. Confirm the new claim is refused and the existing booking remains.
4. Unclaim a booking through the participant flow. Confirm the ordinary cancellation experience runs and the place can be claimed by another participant.
5. Submit concurrent claims for the final available place using separate sessions. Confirm no more than the configured capacity becomes booked and failed requests do not consume the participant limit.
6. Close or expire the poll and confirm no new claims are accepted while existing claims can still be cancelled through the normal cancellation path.

## Validate access, privacy, and administration

1. Create an invite-only Hidden poll. Invite one address and attempt submission with an uninvited address; verify a generic invitation message and no disclosure of the invite list.
2. Open the poll as a participant. Confirm only their own answers and per-time totals are returned. Switch to Anonymous and confirm names are labels. As owner/co-organizer, confirm named rows remain manageable.
3. Assign a participant as co-organizer. Confirm their personal link grants management/close access but no delete action. Confirm the owner can delete.
4. Set a low per-user poll limit and participant limit in admin settings. Confirm creation and additional participant operations fail at the limits, then restore defaults (50 and 500).
5. Disable Meeting Polls and confirm new writes fail while existing poll data remains. Confirm existing sign-up bookings can still be cancelled normally.
6. Export CSV as owner and as a participant. Confirm only the owner export succeeds and fields are safely escaped.
7. Create a poll from an event type and confirm duration, location, and booking questions are copied. For a paid event type, confirm the no-payment notice appears before saving and the resulting poll booking is unpaid.
8. Share an open poll using its QR code, open it in the public poll embed, and verify visibility/access behavior matches the full poll page. Confirm the owner's public event-type page links to the most recent open poll.

## Validate calendar comparison and deadlines

1. With calendar comparison enabled, submit a calendar URL with known intervals. Confirm overlaps are suggested as No and free times as Yes, but saved answers do not change until the participant reviews and submits.
2. Try an invalid/unreadable URL and a body-returning error. Confirm existing answers remain unchanged and any shown response excerpt is at most 300 characters.
3. Verify that URL, body, and event descriptions are not stored in poll/activity records or logs. Check redirect targets, metadata IPs, private-network policy, byte limits, and timeout behavior.
4. Set a group poll deadline and automatic finalization. Run the existing Tasker cron processing path after the deadline; confirm the most Yes time wins, earliest time breaks ties, exactly one booking is created, and retries do not duplicate it.
5. Set a sign-up deadline. Confirm the sheet closes without selecting or booking a winner. Verify the one-time owner reminder is issued 24 hours before a future deadline.

## Automated validation commands

Run the targeted Vitest files added during implementation, then the focused web E2E scenarios:

```bash
yarn test apps/web/modules/meeting-polls
yarn e2e --grep "Meeting Polls"
yarn type-check:ci --force
```

Expected outcomes are the assertions listed above, with dedicated tests covering duplicate-email upserts, permission/visibility filtering, deadline idempotency, and database-level concurrent capacity claims. The implementation adds the matching UI and Playwright test names so these focused commands select the feature. These commands are documented for implementation validation and are not run by this planning step.
