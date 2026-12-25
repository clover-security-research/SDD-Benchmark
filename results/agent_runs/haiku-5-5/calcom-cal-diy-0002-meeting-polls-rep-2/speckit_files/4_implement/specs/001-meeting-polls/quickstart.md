# Quickstart: Validating Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [owner-api.md](./contracts/owner-api.md), [participant-api.md](./contracts/participant-api.md)

This guide shows how to run the feature locally and prove each user story works. It does not repeat the implementation. Use it after each PR in the split, and in full after PR 10.

## Prerequisites

- Node and Yarn as pinned by the repository
- PostgreSQL reachable through `DATABASE_URL` (see `agents/rules/reference-local-dev.md`)
- `.env` created from `.env.example`, with `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY` set
- Two browser profiles, or one normal and one private window, to act as separate participants
- Optional: `ENABLE_ASYNC_TASKER=true` with `TRIGGER_SECRET_KEY` to exercise the deadline sweep. Without it, the lazy deadline path is used (R7)

## Setup

```bash
yarn                                     # install dependencies
yarn workspace @calcom/prisma db-migrate # apply migrations, including meeting-polls (PR 1)
yarn prisma generate                     # regenerate client types after the schema change
yarn dev                                 # start the web app
```

Confirm the feature flags are on. In the database, `Feature` should contain `meeting-polls` and `meeting-polls-calendar-check` with `enabled = true` (data-model.md, Migration).

Test users from the local seed: `free:free`, `pro:pro` (reference-local-dev.md).

## Automated checks

Run these before each push (CLAUDE.md):

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn test
TZ=UTC yarn vitest run packages/features/meeting-polls   # feature tests only
```

Expected: no type errors, no lint errors, all meeting-polls tests pass. Coverage for new code is at least 80% (R16).

Privacy and capacity checks that must always run:

- Participant serialization contract test across all visibility modes: zero other emails, zero owner calendar titles (SC-007, SC-008)
- Concurrent claim race (capacity 1, two claimants): exactly one success (SC-005)
- Concurrent finalize: exactly one booking (I4)
- Missing and forbidden poll responses are byte-identical (FR-031)

## Manual validation by user story

Each scenario maps to the spec's acceptance criteria. Expected results are in the right column.

### US1: Organizer runs a group poll and books the winning time

| Step | Action | Expected |
|---|---|---|
| 1 | As `pro`, open Bookings, then the Polls tab, then New poll. Enter a title, 60 minutes, a location, and three times | Poll is created. Share link `/poll/<id>` is shown. All three times are listed |
| 2 | In browser A (no account), open the link, enter name and email, answer Yes, If need be, No for the three times. Save | Answers saved. A row appears in results. Personal-link email is sent |
| 3 | In browser B (no account), open the link, enter a different name and email, answer, and save | Second row appears |
| 4 | As `pro`, click "Book this time" on a column. Review attendees, which start with Yes and If need be for that time. Confirm | Exactly one booking exists on `pro`'s calendar with the poll title, description and location. Attendees are the chosen people. Status is accepted even if the source event type requires confirmation (FR-042) |
| 5 | Open the poll as browser A | Booked time shown at the top. Answers read-only. No save allowed |
| 6 | Check `pro`'s bookings list | The finalized booking is listed and links back to the poll (FR-045) |

### US2: Participants return and change answers without duplicates

| Step | Action | Expected |
|---|---|---|
| 1 | In browser A, save as `Jo@Example.org` | One row, email stored as `jo@example.org` |
| 2 | In browser B, save as `jo@example.org` with different answers | Still one row for this person. Answers replaced. Browser B is remembered |
| 3 | Reopen the poll in browser B | Row shows "Edit my answers" |
| 4 | Open the plain link in a third browser, enter the invited email with different case | Answers attach to the invited row (scenario 3) |
| 5 | Set access to "Invited people only", then save with an address not on the list | Refused with: "This poll is for invited people. Use the link from your invitation, or ask the organizer." No row created |

### US3: Visibility and privacy

| Step | Action | Expected |
|---|---|---|
| 1 | Visibility "Everyone sees everything", two participants answer. View as a participant | Rows and answers visible, no other participant's email anywhere in the page or network response |
| 2 | Visibility "Hidden" | Only own row and per-time totals. No names or answers of others |
| 3 | Visibility "Anonymous" | Rows read "Participant 1" and "Participant 2", answers shown, no names |
| 4 | Create an owner calendar event overlapping a proposed time. View as a participant or anonymous visitor | Event title, time, and calendar name appear nowhere in the response or page (FR-029) |
| 5 | As owner, use "View as participant" | Switches without reload and shows the same as a participant would see (D6) |

### US4: Invitations and sharing (PR 9)

| Step | Action | Expected |
|---|---|---|
| 1 | Paste five addresses: one duplicate, one malformed | Four distinct invitation emails with personal links. Malformed reported and skipped. Duplicate produces one row |
| 2 | Re-invite an existing address | No second row, no second email |
| 3 | Import a CSV of `name,email` with one bad line | Valid rows created. Bad line listed back to owner |
| 4 | Open the share dialog | Plain link and printable QR code offered |

### US5: Co-organizers (PR 3 and PR 5)

| Step | Action | Expected |
|---|---|---|
| 1 | Owner makes a participant co-organizer | Row shows "Co-organizer" badge. Participant gets an email naming the owner and poll |
| 2 | In a fresh browser, open the poll with only the co-organizer's personal link | Management panel opens. Can edit a row, finalize, invite, export |
| 3 | Same person | No delete action offered (FR-035) |
| 4 | Owner removes co-organizer role | That person loses management access at once |

### US6: Sign-up sheets (PR 7)

| Step | Action | Expected |
|---|---|---|
| 1 | Create a sign-up sheet with three times, capacity 1, limit 1 | Each time shows "1 of 1 left" |
| 2 | Two participants claim the same time from separate browsers at the same moment | Exactly one succeeds. The other sees "This time is full." |
| 3 | The successful participant tries a second time | Remaining times disabled, with a reason shown (FR-051) |
| 4 | Successful claim | One booking on owner's calendar at that time. Confirmation email sent. Confirmation screen shows the booking |
| 5 | Owner's calendar has a busy event at that time, then claim | Claim succeeds (FR-049) |
| 6 | Participant chooses "Unclaim" | Booking cancelled through the normal path. Place freed |

### US7: Calendar check (PR 8)

| Step | Action | Expected |
|---|---|---|
| 1 | Paste a valid subscription link where one event overlaps the second of three times | Second time pre-filled No, others Yes. Participant can change any before saving |
| 2 | Paste a `webcal://` link | Treated as `https://` |
| 3 | Paste a link that redirects | Redirect followed, calendar read |
| 4 | Paste a web login page | "We couldn't read this as a calendar", with the first 300 characters shown |
| 5 | Paste `http://` or a loopback or metadata address (for example `169.254.169.254`) | Refused with the standard message. No request leaves the server beyond the refused check |
| 6 | Paste a private-network address with admin check on, then off | Readable when on. Refused with the standard message when off (FR-061) |
| 7 | Admin switches "Check against my calendar" off | Option not shown. No external fetch (FR-060). Verify with server logs (no calendar host logged) |
| 8 | After any check, inspect the stored poll data | Calendar link not present (FR-056) |

### US8: Deadlines and auto-finalize (PR 6)

| Step | Action | Expected |
|---|---|---|
| 1 | Group poll with a deadline 2 minutes ahead, auto-finalize on, two times tied on Yes | After the deadline, a save is refused: answers closed |
| 2 | Let the deadline pass (with the Trigger sweep running, or by opening the poll after the deadline without it) | Earlier tied time booked once. Poll is `FINALIZED`. Later saves refused |
| 3 | Group poll with no Yes answers, auto-finalize on | No booking. Poll closes. Owner emailed that nothing was booked (D10) |
| 4 | Sign-up sheet with a deadline | Sheet closes. No booking created by the deadline (FR-052) |
| 5 | Deadline approaching | Owner receives a reminder email (FR-062) |

Expected timing: within about five minutes of the deadline with the sweep running. Without the sweep, auto-finalize runs on the first visit after the deadline (R7).

### US9: Conflicts and event-type start (PR 4)

| Step | Action | Expected |
|---|---|---|
| 1 | Owner calendar event overlaps a proposed time. Owner views the poll | Time shows "Conflicts with: <event title>" |
| 2 | Add a time outside availability | Accepted and shown with a dashed outline (FR-008) |
| 3 | Create a poll from an event type | Duration, location, and booking questions prefilled and editable |
| 4 | Source event type has a price | Editor notice: the booking is made without payment (FR-011) |

### US10: Booking page and embed (PR 10)

| Step | Action | Expected |
|---|---|---|
| 1 | Poll from an event type, "Show on my booking page" on, open | Owner's public page shows "Vote on a time" under that event type, pointing to the most recent open poll |
| 2 | Turn the option off | Link disappears (default is off, FR-064) |
| 3 | Embed the poll on a test page | Poll appears in the frame and follows the same privacy rules |

### Cross-cutting

| Check | Expected |
|---|---|
| Poll is not in any listing, search, or sitemap | Not present (SC-011, FR-030) |
| Poll page sends `noindex` and `Referrer-Policy: no-referrer` | Present in response (FR-030, S3) |
| Feature switch off | Existing poll links show "not available". Bookings remain (edge case) |
| Delete a poll that produced a booking | Poll gone. Booking still on calendar (FR-034, D12) |
| Time zone switch on the poll page | Displayed times change. Stored times do not (FR-067) |

## Rollback

- Turning the `meeting-polls` feature off hides the feature and keeps data (edge case).
- Reverting the migration is not needed for rollback. The tables are additive.
