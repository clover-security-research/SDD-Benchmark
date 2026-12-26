# Quickstart: validating Meeting Polls

Proves the feature end to end. Interfaces are in [contracts/](./contracts/), fields in [data-model.md](./data-model.md).

## Setup

```bash
yarn
cp .env.example .env    # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, CRON_SECRET
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

- Sign in as `pro` / `pro`. A mail catcher is needed to read links and codes.
- Deadlines run through `/api/tasks/cron`:
  `curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron`
- Use separate browser profiles for owner, participant and co-organizer.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/polls packages/features/bookings packages/app-store/ics-feedcalendar
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/polls   # needs Postgres
PLAYWRIGHT_HEADLESS=1 yarn e2e meeting-polls
```

Existing booking, cancellation and ICS Feed tests must pass **without edits**.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Create a poll with 5 times, one outside availability; answer from two signed-out browsers | Link shown; dashed time; two rows; correct totals; each participant can edit only their own row |
| 2 | Finalize it with two selected attendees | One accepted booking, normal emails, poll shows the time and refuses answers; poll and booking link to each other |
| 3 | Finalize from two browsers at once | One booking; the other is told it is already finalized |
| 4 | Answer again on another device as `ANNA@Example.com ` | Code requested, row unchanged; after the code, one row with the new answers; a sixth attempt fails even with the right code |
| 5 | Enter a co-organizer's email without reading their mail | No access to the row or panel |
| 6 | Hidden poll: submit an invited, an uninvited and a known address | Same response body and similar timing |
| 7 | Hidden and Anonymous: inspect page source and `polls.get`, on the page and embed | No other names (Hidden), no other emails, no calendar information |
| 8 | As a participant, call `setRole`, `finalize`, `export`, `getConflicts`; send `role` in `saveAnswers` | All refused; role unchanged |
| 9 | Make someone co-organizer, then remove them | Old link and browser stop working at each change; next request refused |
| 10 | Send a poll mutation with a foreign `Origin`; frame `/poll/<uid>` on another site | Refused; browser blocks the frame |
| 11 | Sheet, 1 place: 50 simultaneous claims | 1 claim, 1 booking, 49 "full" |
| 12 | Sheet, 3 places: 3 claims at one time | 3 separate accepted bookings |
| 13 | One participant sends 5 simultaneous claims with a limit of 1 | 1 claim |
| 14 | Cancel a claim from its confirmation email | Place is free again |
| 15 | Source event type requires confirmation, has a price and disallows cancelling | Finalize accepted, no payment; unclaim works |
| 16 | Auto-finalize: clear winner, tie, no Yes; run the cron call twice | One booking; earliest; closed and owner mailed |
| 17 | Switch the feature off | Pages, API, embeds and tasks inactive; bookings remain |
| 18 | Unset `UNKEY_ROOT_KEY`, then exceed a limit from R10 | Still limited |

### Calendar check

| Link | Expect |
|---|---|
| Valid public calendar, `https` and `webcal` | Overlaps set to No, others Yes, nothing saved |
| Public web page | Message with at most 300 characters, shown as text |
| `http://127.0.0.1`, `http://169.254.169.254`, `https://[::1]`, `https://[::ffff:10.0.0.1]` | `unreachable`; the target receives no connection |
| Public host redirecting to an internal address | `unreachable`; no connection |
| Hostname that changes from public to internal between lookups | `unreachable`; no connection |
| Approved internal calendar | Works |
| Approved internal host returning a web page | Explanation without content |
| Approved host on another port | `unreachable` |
| Endless, slow or highly compressed response | Stops at 10 s or 5 MB |

Search the server log afterwards: no link, token or code may appear.

## Load check (SC-005)

Against a production build with Postgres, on a sheet with 400 places and slow stub calendar and mail services (2 s each): 400 claims over 2 minutes, plus a burst of 50 for one place. Expect 95% of claims answered in under 300 ms, no overbooking, and exactly one booking per claim. If the target is missed, profile the time before the insert first.
