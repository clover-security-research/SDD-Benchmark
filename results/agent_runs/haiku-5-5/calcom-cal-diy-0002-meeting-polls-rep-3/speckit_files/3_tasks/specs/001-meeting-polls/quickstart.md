# Quickstart: Validate Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This is a run-and-verify guide. It does not contain implementation code. Each scenario maps to acceptance criteria in the spec.

## Prerequisites

- Node and Yarn per the root `package.json`. Dependencies installed with `yarn`.
- PostgreSQL reachable through `DATABASE_URL` and `DATABASE_DIRECT_URL` (see `agents/rules/reference-local-dev.md`).
- `.env` with `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY` set.
- Seeded test users: `pro:pro` and `free:free`.
- Optional: a second browser profile or private window for the signed-out participant.
- Optional, for the calendar check: a local HTTP server that serves an `.ics` file, and one that serves an HTML page.
- Optional, for auto-finalize: `ENABLE_ASYNC_TASKER=false` so the job runs synchronously in dev.

## Setup

```bash
yarn
cp .env.example .env
yarn prisma generate
yarn workspace @calcom/prisma db-migrate     # applies the meeting-polls migration once implemented
yarn dev                                     # apps/web on http://localhost:3000
```

Feature flag: confirm `meeting-polls` exists and is enabled in the `Feature` table. When it is off, `/poll/<id>` must show "This poll is no longer available" and no data is deleted (FR-067).

## Scenario 1: Organizer creates a poll and books a time (User Story 1)

1. Sign in as `pro`. Create a Group poll with a title, 30-minute duration, a location and three future times. Save.
2. Expect a link `/poll/<id>`, status Open.
3. In a signed-out window, open the link. Enter name and email, pick Yes for two times and No for one, and save.
4. Back as `pro`, open the poll, click "Book this time" for the most popular time. Confirm the attendee list has the two Yes or If need be participants.
5. Expect exactly one booking on the owner's Bookings page, with the poll title. Expect the poll to show Finalized with the booked time at the top and no further answers accepted.

Contracts: `trpc-owner.md` (`create`, `finalize`), `trpc-participant.md` (`saveAnswers`).

## Scenario 2: Same email in another case updates one row (User Story 2)

1. Save answers as `a@example.com` from one browser.
2. From a different browser, save as `A@Example.com`.
3. Expect one row for that person, the latest answers, and an "Edit my answers" action in the second browser.
4. Expect the row's email to receive an "answers changed" notice.

## Scenario 3: Invited-only refusal (User Story 3)

1. As owner, set access to Invited people only. Invite two addresses from pasted text.
2. Save answers from an address not on the list. Expect the exact refusal text from FR-019, and no row stored.
3. Save from an invited address. Expect success.

## Scenario 4: Sign-up capacity under concurrency (User Story 4, SC-005, SC-006)

1. Create a sign-up sheet with three times, one person per time and one time per participant.
2. Two participants claim the same time. Expect the first to succeed and the second to see Full.
3. Unclaim the first. Expect its booking cancelled and the place free again.
4. Load check: run the concurrency integration test against Postgres (see Testing below) with 1,000 parallel claims on one time. Expect exactly `maxPeoplePerTime` successes.

## Scenario 5: Visibility on the server (User Story 7, SC-007, SC-008)

1. Create a Hidden poll with three participants. Fetch `publicViewer.meetingPolls.get` as a participant (for example from the browser network tab).
2. Expect only that participant's row and the per-time totals. Expect no other name or email anywhere in the JSON.
3. Repeat for Anonymous. Expect `Participant 1…3`.
4. As owner, toggle "View as participant". Expect the switch without reload.

## Scenario 6: Calendar check (User Story 5, SC-009, SC-010)

Run only after the SSRF review gate (research R-5) is closed.

1. Serve an `.ics` file from a local server with one event overlapping the second proposed time. Paste its `http://` URL into the check. Expect No on time 2 and Yes on the others.
2. Paste a `webcal://` URL pointing at the same file. Expect it to be read as HTTPS (or, for local HTTP, the scheme rewrite is verified in a unit test).
3. Paste a URL that returns HTML. Expect "We couldn't read this as a calendar" and the first 300 characters.
4. Paste a URL to a link-local address (for example `169.254.169.254`). Expect refusal. Paste a private-range address on the instance network. Expect success (FR-033).
5. Reload. Expect the URL is gone from the page, and not in server logs beyond the host name (FR-073).

## Scenario 7: Auto-finalize (User Story 8)

1. Create a Group poll with auto-finalize on and a deadline five minutes ahead. Give answers with one time having two Yes and another one Yes.
2. Wait for the deadline and trigger the job (Trigger.dev dev run, or the sync fallback). Expect the two-Yes time booked as the owner.
3. Second poll with a tie: expect the earliest tied time booked.
4. Third poll with zero Yes answers: expect no booking, status Closed, and a deadline-reminder email to the owner.

## Scenario 8: Feature off (FR-066, FR-067)

Set the `meeting-polls` flag to disabled. Open an existing poll link. Expect "This poll is no longer available". Confirm rows still exist in the database.

## Testing

```bash
# Type check first (CLAUDE.md, ci-type-check-first.md)
yarn type-check:ci --force

# Lint and format
yarn biome check --write .

# Unit tests for the feature (pure logic: overlap, tally, token hashing, SSRF policy)
TZ=UTC yarn vitest run packages/features/meeting-polls

# Integration tests against Postgres (claims, email uniqueness, finalize, duplicate, delete keeps booking)
TZ=UTC yarn vitest run packages/features/meeting-polls --config <integration config as set up in tasks>

# E2E (only when the PR carries the ready-for-e2e label)
PLAYWRIGHT_HEADLESS=1 yarn e2e
```

Coverage target: at least 80% for new code (`testing-coverage-requirements.md`).

## Expected outcome

All eight scenarios behave as described. Type check and Biome pass. The concurrency test shows no over-claim. The server-side visibility tests show no participant-facing leak of names, emails, or owner-calendar conflicts.
