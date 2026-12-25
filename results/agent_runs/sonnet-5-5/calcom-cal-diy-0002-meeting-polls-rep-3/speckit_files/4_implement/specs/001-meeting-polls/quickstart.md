# Quickstart: Validating Meeting Polls

Run guide only. Shapes are in [data-model.md](data-model.md), routes in [contracts/](contracts/), and decisions in [research.md](research.md).

## Prerequisites

```bash
yarn
cp .env.example .env            # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, CRON_API_KEY
yarn prisma generate
yarn workspace @calcom/prisma db-migrate   # applies the polls migration; seeds meeting-polls = enabled
yarn dev                         # web app
```

Seeded users `free:free` and `pro:pro` serve as the owner. Use a private window for anonymous participants.

## Automated checks (run first)

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/polls
TZ=UTC yarn vitest run packages/lib/safeFetch
TZ=UTC yarn vitest run packages/app-store/ics-feedcalendar
```

Integration tests (real database) cover the properties that unit tests can't:

| Property | Test | Spec |
|---|---|---|
| One participant row under simultaneous same-email saves, any letter case | `PollParticipantRepository.integration-test.ts` | FR-011, SC-002 |
| 100 parallel claims on a 1-place time: exactly 1 booking and 1 `BOOKED` claim; per-participant limit holds | `PollClaimService.integration-test.ts` | FR-037, SC-005 |
| Two parallel finalize calls: one booking, one `POLL_ALREADY_FINALIZED` | `PollFinalizeService.integration-test.ts` | FR-032 |
| Booking creation failure leaves no claim; record failure cancels the booking | same file | FR-038 |
| Hidden and Anonymous DTOs contain no other-row identifying data; no DTO contains emails or conflicts for non-organizers (serialised JSON scanned) | `PollViewService.test.ts` | FR-018–FR-020, SC-007 |
| Typing a co-organizer's email yields participant rights only | `PollAuthorizationService.test.ts` | FR-016, SC-008 |
| Calendar check refuses loopback, private, link-local, metadata, redirect-to-private and DNS-to-private; allowlist admits a configured host; metadata never allowed | `safeFetch.test.ts` | FR-027, SC-009 |
| CSV cells starting `=`, `+`, `-`, `@` are neutralised | `neutraliseCsvCell.test.ts` | FR-050 |

## Manual scenarios

1. **Group poll (US1)**: as `pro`, open `/polls/new`, create a poll with 3 times, copy the link. In a private window open it, answer with a name and email, and confirm you see your row, "Edit my answers", and an email (check the dev mail catcher) with a personal link.
2. **No duplicates (US2)**: from a second browser answer using the same email in a different case; confirm still one row with the newer answers. On an invited-only poll, use an uninvited email and confirm the exact refusal text.
3. **Finalize (US3)**: as owner click "Book this time", adjust attendees, confirm. Check one accepted booking in `/bookings` linked to the poll and that the poll shows Finalized. Try a second finalize from another tab and confirm the "already finalized" message.
4. **Sign-up sheet (US4)**: create a sheet with 1 place per time. Claim from two browsers at once; one gets a confirmation screen with the booking, the other sees "Full". Unclaim and confirm the booking is cancelled and the place returns.
5. **Invites and QR (US5)**: paste three addresses plus a duplicate and a malformed line; check the skipped report, three pre-created rows, three emails, and a QR that resolves to the plain link.
6. **Calendar check (US6)**: serve an ICS file with one event overlapping time 2, for example `python3 -m http.server` from a scratch directory outside the repo. Because `localhost` is internal it must first be refused. Add `localhost` under admin settings' allowed hosts and retry: time 2 is pre-filled No, the others Yes, and nothing is stored (verify no URL in the DB or logs). Paste a login-page URL and confirm the "couldn't read" message with 300 characters.
7. **Co-organizer (US7)**: make a participant co-organizer, open their personal link in a clean browser, confirm the management panel (no delete), then remove the role and reload to confirm the panel is gone.
8. **Visibility (US8)**: for Hidden, open the poll as a participant, inspect the network response of `GET /api/polls/{publicId}` and confirm no other names, emails, answers or comments; repeat for Anonymous.
9. **Lifecycle (US9)**: enable auto-finalize with a near deadline, trigger `curl -H "authorization: $CRON_API_KEY" localhost:3000/api/cron/polls` after the deadline, and confirm the right time is booked and the owner emailed. Export CSV and open it, checking that a name like `=1+1` shows as text.
10. **Event type link (US10)**: create a poll from an event type, open the owner's public page logged out and see "Vote on a time →"; close the poll and confirm it disappears.
11. **Switch off (US11, SC-011)**: turn `meeting-polls` off in admin flags; poll URLs and `/api/polls/*` return not-found. Turn on again and verify data intact.

## Load profile (FR-040, SC-006)

Script about 400 distinct claimants over 2 minutes across 20 times with a mix of capacities (k6 or a Vitest-driven script kept in `packages/features/polls/tests/load/`). Pass when 95% of claims respond in under 300 ms, no time exceeds its capacity, and no participant exceeds their limit. This is the check for the performance risk in research R5.

## Metrics queries (FR-046, FR-047)

Events are logged under the `polls` logger prefix with ids, counts, host, status, latency and size only. The product metrics are answerable from the database:

```sql
-- Polls created per day, split by source (event type vs scratch) and type
SELECT date_trunc('day', "createdAt") AS day, "type", ("eventTypeId" IS NOT NULL) AS from_event_type, COUNT(*)
FROM "Poll" GROUP BY 1, 2, 3 ORDER BY 1;

-- Median time from creation to finalize
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY "finalizedAt" - "createdAt") FROM "Poll" WHERE "finalizedAt" IS NOT NULL;

-- Participants per poll and share that used the calendar check
SELECT "pollId", COUNT(*) AS participants, AVG(("usedCalendarCheck")::int) AS calendar_check_share
FROM "PollParticipant" GROUP BY "pollId";

-- Claims per sign-up sheet by status
SELECT "pollId", "status", COUNT(*) FROM "PollClaim" GROUP BY 1, 2;

-- Duplicate-merge counter
SELECT date_trunc('day', "createdAt") AS day, COUNT(*) FROM "PollActivity" WHERE "type" = 'ROW_MERGED' GROUP BY 1;
```
