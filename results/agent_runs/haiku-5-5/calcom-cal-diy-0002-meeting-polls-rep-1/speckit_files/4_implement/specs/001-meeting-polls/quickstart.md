# Quickstart: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [viewer-trpc.md](./contracts/viewer-trpc.md), [public-poll-trpc.md](./contracts/public-poll-trpc.md)

This guide describes how to run the feature locally and check the main scenarios end to end. It does not repeat implementation detail; see the data model and contracts for that.

## Prerequisites

- Yarn 4.12.0 (repo `packageManager`), Node version per the repo's `.nvmrc` or engines.
- PostgreSQL reachable through `DATABASE_URL` and `DATABASE_DIRECT_URL` (see `reference-local-dev`).
- `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY` set in `.env`.
- Test users from the seed: `free:free` (owner) and `pro:pro`.

## Setup

```bash
yarn
cp .env.example .env            # then set the secrets above
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
```

After the schema work lands, the migrations add the `meeting-polls` and `meeting-polls-calendar-check` flags. Confirm they exist and are enabled:

```sql
SELECT slug, enabled FROM "Feature" WHERE slug LIKE 'meeting-polls%';
```

Expected: two rows, `meeting-polls` enabled, `meeting-polls-calendar-check` enabled.

Optional instance limits (defaults shown):

```bash
MEETING_POLLS_MAX_OPEN_PER_USER=50
MEETING_POLLS_MAX_PARTICIPANTS=500
```

## Run

```bash
yarn dev                         # web app on http://localhost:3000
```

For async tasks (deadline sweep), either set `ENABLE_ASYNC_TASKER=false` to run the sweep synchronously, or follow the Trigger.dev local setup in `agents/rules/patterns-trigger-dev.md`.

## Scenario checks

Each check lists the user story it validates. Run them in a normal and a private browser window.

### 1. Create and share a group poll (US1)

1. Sign in as `free`. Open the poll editor (`/polls/new`).
2. Enter a title, a 30-minute duration, a location and three proposed times. Save.
3. **Expected**: status Open; page shows `/poll/<uid>`.
4. Try to add an 11th time. **Expected**: refused with the 10-time message.
5. From an event type's menu, choose "Create poll from this event type". **Expected**: title, duration, location and questions prefilled.

### 2. Answer without an account and come back (US2)

1. In a private window, open `/poll/<uid>`. Enter name and email, answer every time, save.
2. **Expected**: a row exists; the browser is remembered.
3. Open the link in a second browser, save with the same email in upper case, changing one answer.
4. **Expected**: still one row for that person; answers updated.
5. Check the database: `SELECT count(*) FROM "MeetingPollParticipant" WHERE "pollId" = <id> AND email = 'x@example.com';` returns 1.

### 3. Finalize into one booking (US3)

1. As the owner, click "Book this time" on the time with the most Yes answers.
2. **Expected**: the dialog lists everyone who answered Yes or If need be for that time.
3. Untick one attendee, add an extra name and email, confirm.
4. **Expected**: one booking on the owner's bookings list, with the poll's title, description and location, and the selected attendees. The poll shows Finalized with the booked time at the top. New answers are refused.
5. Try to finalize again. **Expected**: refused.

### 4. Invitations and invited-only access (US4)

1. As the owner, paste two addresses (one per line) into the invite dialog.
2. **Expected**: two rows with no answers, two emails each with a personal link.
3. Switch the poll to Invited people only. From a private window, save with an address not on the list.
4. **Expected**: refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."

### 5. Sign-up capacity (US5)

1. Create a sign-up sheet with one time of capacity 2.
2. Have three visitors claim it.
3. **Expected**: two bookings exist; the third sees the time as Full.
4. Unclaim one. **Expected**: the place is free for the third visitor.

### 6. Calendar pre-fill (US6)

1. Serve a local ICS file over HTTP (for example `python3 -m http.server` from a directory with a test `.ics`; keep the file in its own directory).
2. Paste its URL in the calendar check. **Expected**: busy times prefilled No, others Yes, nothing saved.
3. Paste a page that is not a calendar. **Expected**: "We couldn't read this as a calendar" with at most 300 characters of the response.
4. Set `meeting-polls-calendar-check` to disabled. **Expected**: the option is not offered and the API refuses the call.

### 7. Co-organizer (US7)

1. As the owner, make a participant co-organizer. **Expected**: badge shown; email sent.
2. Open the poll through that person's personal link. **Expected**: management panel opens; delete is not offered.
3. Remove co-organizer status. **Expected**: panel access ends.

### 8. Hidden visibility (US8)

1. Create a Hidden poll with three answering participants.
2. As a participant, open the poll and inspect the network response of `meetingPolls.public.get`.
3. **Expected**: only the participant's own row and per-time totals; no other names, emails or answers.

### 9. Deadline and auto-finalize (US9)

1. Create a group poll with auto-finalize on, a deadline a few minutes away, and two times tied on Yes answers.
2. Let the deadline pass and run the sweep (or wait for the scheduled task).
3. **Expected**: the earlier tied time is booked once; poll Finalized.

### 10. Discoverability (US10)

1. Create an open poll from an event type. Open the owner's public booking page.
2. **Expected**: "Vote on a time" under that event type, pointing to the poll.

## Automated checks

```bash
yarn type-check:ci --force                          # always before pushing
yarn biome check --write .                          # lint and format
TZ=UTC yarn vitest run packages/features/meeting-polls
TZ=UTC yarn vitest run packages/trpc/server/routers/publicViewer/meetingPolls
PLAYWRIGHT_HEADLESS=1 yarn e2e                      # only with the ready-for-e2e label
```

Concurrency checks (SC-003, SC-005) run as integration tests against a real database, not as unit mocks.
