# Quickstart: validating Meeting Polls

Shows that the feature works end to end. Details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Setup

```bash
yarn
cp .env.example .env          # set DATABASE_URL, DATABASE_DIRECT_URL, NEXTAUTH_SECRET,
                              # CALENDSO_ENCRYPTION_KEY, and add CRON_SECRET
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

You also need:

- A local mail catcher configured through the `EMAIL_SERVER_*` variables, to read links and codes.
- The seeded users `pro:pro` and `free:free`.
- Two separate browser profiles.
- A connected Google or Office 365 calendar for scenario 4.

Run queued work by hand when a step says so:

```bash
curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/polls
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/polls   # needs PostgreSQL
PLAYWRIGHT_HEADLESS=1 yarn e2e polls.e2e.ts
```

All must pass. The integration run must use a real database, because it proves the locking.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1. Create and answer | As `pro`, create a poll with five times, one outside availability. Open the link signed out and answer. | The outside time is dashed for `pro` only. One row and one personal-link email. Reloading recognises the browser. |
| 2. Privacy | Run the [visibility matrix](./contracts/poll-view.md#required-test-matrix). | No marker appears where it is not allowed. |
| 3. Returning | Answer as `anna@example.com`, then as `Anna@Example.com` in the second profile. Enter a wrong code, then the right one. | One row. It changes only after the right code, without retyping answers. |
| 4. Conflicts | Put a private and a normal event over two proposed times. Open the panel. | "Busy" for the private event and the title for the other. A participant's page data contains neither. |
| 5. Finalize | Book a time from two manager windows at once. | One booking. The other window says the poll is already finalized. Calendar event, emails and webhook with `metadata.pollUid` arrive. |
| 6. Hidden guests | Finalize a Hidden poll with two attendees. Check emails, ICS files, calendar event, booking page and API v2. | Neither attendee sees the other. |
| 7. Sign-up race | Run the integration test in which 50 people claim one place. | 1 claim, 1 booking and 49 "full" results. |
| 8. Opening time | Set a sheet to open in two minutes. Claim before and after, without running cron. | Refused with the time shown, then accepted. |
| 9. Freeing a place | Cancel a claimed booking from its email. | The place is free on the next load. |
| 10. Interrupted work | Stop the server with `kill -9` right after a claim. Restart it and run cron every minute. | One calendar event and one confirmation email within about 4 minutes. The interrupted run keeps its lease for 2 minutes, and cron tries again after that. An email that was going out at that moment, such as the personal link, can arrive twice. |
| 11. Co-organizer | Promote a participant and use their old browser, then the new link. Demote them with the panel open. | No rights, then full rights except delete, then refused. |
| 12. Calendar check | Try a public link, `http://127.0.0.1`, `http://169.254.169.254`, a public page and an approved internal host serving a page. | Prefilled; two identical refusals; 300-character preview; content kind only. |
| 13. Other websites | From a page on another origin, POST a finalize request as a signed-in owner, and frame `/poll/<uid>`. | Request refused. Page not framed. The embed route still loads. |
| 14. Booking page | Switch on "Show on my booking page" for a user with one event type. Then make the poll invited-only. | "Vote on a time →" appears without a redirect, then disappears. |
| 15. Switch off | Turn off `meeting-polls` with a poll page open. | The next action fails and pages are not found. Bookings are unaffected. |
| 16. Export | Name a participant `=1+1` and export. | The cell opens as text in a spreadsheet. |

## Load test (SC-003, SC-004, FR-070)

Run against a production build with a real database. The script brings its own stub of a CalDAV server that takes 2 seconds to store an event. Build without `NEXT_PUBLIC_IS_E2E`, which removes all calendars:

```bash
yarn workspace @calcom/web ts-node --transpile-only scripts/polls-load-test.ts --families 400 --window 120 --url http://localhost:3000
```

The script loads the page, enters an address and claims, all from one network address. It passes when:

- 95% of claim responses take under 300 ms.
- No time or participant exceeds its limit, and each claim has exactly one booking.
- No request is refused by an abuse limit.
- External work is finished within about one minute of the last claim. If it is not, record the figure, since it depends on the provider's speed and the configured concurrency.

Record the machine size, database size and number of server processes with the result.

For an instance with several server processes, pass all their addresses to `--url`, separated by commas. Requests are then spread at random. The script first warms up every process with 60 families, which are not measured, and removes everything it created.

### Results of 2026-12-25

400 families, 8 sheets, 120 seconds, all from one network address. Twice as many families per second arrive at the opening as on average.

| Server processes | p50 | p95 | p99 | Claims / calendar events | External work done after | Result |
|---|---|---|---|---|---|---|
| 4 | 69 ms | 191 ms | 271 ms | 400 / 400 | 3 s | Passed |
| 4 | 79 ms | 245 ms | 324 ms | 400 / 400 | 3 s | Passed |
| 4 | 74 ms | 178 ms | 270 ms | 400 / 400 | 3 s | Passed |
| 2 | 110 ms | 424 ms | 1,411 ms | 400 / 400 | 3 s | p95 missed |
| 2 | 96 ms | 304 ms | 440 ms | 400 / 400 | 3 s | p95 missed |
| 1 | 114 ms | 458 ms | 642 ms | 400 / 400 | 43 s | p95 missed |
| 1 | 170 ms | 1,052 ms | 1,435 ms | 400 / 400 | 48 s | p95 missed |

- **Limits**: no run exceeded the places of a time or the limit of a participant, every claim had one booking, and no request was refused by an abuse limit.
- **SC-004 holds with 4 server processes and not with 1 or 2.** One family needs about 200 ms of processor time in Node.js for its page, claim, emails and calendar event. At the opening, that is more than one process can do. An instance that expects such a launch needs several processes.
- **Machine**: 192 cores and 743 GB of memory, shared with other work (load average 150 to 310 during these runs). Expect other figures on other hardware.
- **Database**: PostgreSQL 15 in a container on the same machine, 46 MB, default settings except `max_connections` 300.
- **First 4-process result**: made before the warm-up was part of the script, with a separate warm-up run.

What was adjusted, starting from a p95 of 3,162 ms with one process:

- Claims for one time, and new rows of one poll, wait for each other inside the process before they take a database connection. A process has 10, and rivals for one popular time used them all up.
- The claim transaction sends statements together where the order allows it, and does not read the owner and event type again.
- `FULFILMENT_CONCURRENCY` went from 10 to 6 and `EMAIL_CONCURRENCY` from 5 to 3, which leaves processor time for claims.
- The abuse limits and the 15-second wait for a connection stayed as designed.
