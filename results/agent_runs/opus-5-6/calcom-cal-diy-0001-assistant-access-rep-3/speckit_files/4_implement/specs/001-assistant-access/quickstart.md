# Quickstart: Validating Assistant Access

How to prove the feature works end to end. Details are in the [data model](./data-model.md) and [contracts](./contracts/).

## Setup

```bash
yarn
cp .env.example .env     # set DATABASE_URL, DATABASE_DIRECT_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY,
                         # CRON_API_KEY and CRON_SECRET; leave UNKEY_ROOT_KEY empty to prove the limits work without it
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

- Turn on `assistant-access` at `/settings/admin/flags`.
- Accounts needed: an admin, two principals (P1, P2) with an event type that requires confirmation, two assistants (A1, A2) and an
  unrelated user (X). Give P1 a connected calendar holding "Oncology appointment".
- `apps/web/cron-tester.ts` runs the cron routes locally.
- Use a local mail catcher and a chat server on another machine or container address. Loopback is always refused.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistantAccess
VITEST_MODE=integration TZ=UTC yarn test packages/features/assistant-access
PLAYWRIGHT_HEADLESS=1 yarn e2e assistant-access.e2e.ts
```

All must pass. The policy tests listed in [acting-as-policy.md](./contracts/acting-as-policy.md) are release blockers.

## Scenarios

### 1. Invite and join (US1)

1. As P1, invite A1 at Bookings. **Expect** a pending row with a code and expiry, and an email.
2. Open the link signed out, then sign in as A2, whose email differs. **Expect** to return to the invitation; nothing changes until Accept.
3. Accept. **Expect** an email to P1 naming A2 and pointing out the different address. The link no longer works.
4. Invite A1 again and join with P1's email and the code. **Expect** success.
5. Enter 5 wrong codes for a third invitation, then the right one. **Expect** the same message every time, and one email to P1.
6. Accept one invitation from two browsers at once. **Expect** exactly one success.

### 2. Inbox (US2)

1. Create requests for P1 and P2. As A1, confirm one and decline the other. **Expect** attendee emails naming A1 on behalf of the
   principal, without A1's address, and history showing "by A1 (assistant)".
2. Call `inbox.confirm` with X's booking uid. **Expect** the same `NOT_FOUND` as for a made-up uid.
3. Confirm the same request as P1 and A1 at once. **Expect** one calendar event, one email and one "already confirmed" message.
4. Cancel a series. **Expect** no change to another organizer's booking with the same series id.
5. Load the inbox with 14 principals and 1,000 bookings. **Expect** under 2 seconds.

### 3. Remove or change access (US3)

1. As A1, open the inbox, an acting-as tab and a chat message. As P1, remove A1. **Expect** the next use of each to be refused, including
   reloads of `/availability` and `/event-types`, and no preferences row in the database.
2. Lower a Full assistant to Bookings. **Expect** the next event-type save to be refused without signing in again.
3. Lock A1, then unlock. **Expect** the delegation to stay ended.

### 4. Act as a principal (US4)

1. At Full, change P1's event type and conflict calendars. **Expect** P1's data to change and activity to be recorded.
2. At Bookings, open `/event-types`, `/settings/security/password` and `/settings/admin`. **Expect** a redirect to upcoming bookings.
3. Act as an admin. **Expect** no admin pages, and direct calls refused.
4. Open your own schedule in one tab, switch in another, then save in the first. **Expect** a refusal and a reload prompt.
5. Search all network responses for "Oncology". **Expect** nothing.

### 5. Chat (US5)

1. Save an internal chat address and send a sample. **Expect** a refusal that mentions the admin. Allow the host, and try again.
   **Expect** the server's status and response.
2. Try `127.0.0.1`, `169.254.169.254`, the instance's own address, and a listed server that redirects to one of them. **Expect** refusals with
   no response text, even when listed.
3. Create a request whose attendee is named `@channel <b>x</b> https://evil.example`. **Expect** plain text, no mention and no link.
4. Fetch Accept with `curl` using GET and HEAD. **Expect** no change. Press the button signed out. **Expect** it to be accepted
   and recorded through that assistant's chat notification. Repeat. **Expect** "already confirmed".
5. Stop the chat server and create a request. **Expect** a normal booking, three attempts, and a failure shown in preferences.
6. Search the logs for the chat address, links and codes. **Expect** nothing.

### 6. Calendar, activity, limits and digest (US6 to US8)

1. Compare P1's troubleshooter with A1's Calendar tab. **Expect** the same times, and only "Busy" for connected calendars.
2. Delete A1's account. **Expect** their past actions to stay in P1's activity with their name.
3. Set the maximum level to Bookings. **Expect** Full assistants to be limited on the next request.
4. Turn the flag off, then on. **Expect** everything to stop at once, then resume for delegations that had not ended.
5. Set A1's time zone so that it is 07:00 and call the digest route twice. **Expect** one email; none if there is nothing to report.

## Before beta

- Record each partner's time-to-confirm estimate before they start (SC-010). The database does not record when a booking was
  confirmed, so this uses `updatedAt`, which later changes also move. It is only an estimate, and it has to be saved **before**
  the partner's beta starts:

  ```sql
  -- Replace the user ids by the partner's principals. Hours from request to answer, over the last 90 days.
  SELECT
    count(*) AS answered_requests,
    round((percentile_cont(0.5) WITHIN GROUP (ORDER BY hours))::numeric, 1) AS median_hours,
    round((percentile_cont(0.9) WITHIN GROUP (ORDER BY hours))::numeric, 1) AS p90_hours
  FROM (
    SELECT extract(epoch FROM b."updatedAt" - b."createdAt") / 3600 AS hours
    FROM "Booking" b
    JOIN "EventType" e ON e.id = b."eventTypeId"
    WHERE b."userId" IN (1, 2, 3)
      AND e."requiresConfirmation"
      AND b.status IN ('accepted', 'rejected')
      -- A booking that was changed after its start, for example by a no-show, says nothing about the answer
      AND b."updatedAt" < b."startTime"
      AND b."createdAt" >= now() - interval '90 days'
  ) AS answered;
  ```
- Halvorsen & Bjerke and Lumen list their internal chat servers.
- Self-hosted partners schedule `/api/tasks/cron` every minute and `/api/cron/assistantDigest` every 15 minutes.

## Measured results (2026-12-26)

Development build, with PostgreSQL on the same machine.

**Inbox**: 14 principals with 1,000 bookings, among 40,000 bookings of other people. 20 calls of the inbox service for each view:

| View | Median | Slowest |
|---|---|---|
| Needs action | 12 ms | 105 ms (first call) |
| Today | 7 ms | 25 ms |
| Upcoming | 11 ms | 15 ms |
| Cancelled | 11 ms | 16 ms |

The goal of 2 seconds is met. The query uses the existing index `Booking_userId_status_startTime_idx`, so no index was added.

**Queries of an acting-as request**, counted in the database log for one tRPC request:

| | Queries |
|---|---|
| Without the cookie | None added |
| Checking access | 3 lookups by key: flag, settings and delegation. The delegation also reads its two accounts, which Prisma sends as 2 more queries. |
| Loading the principal | The same 5 queries that load the signed-in user on every request |

The access check stays within the plan's goal of 3 lookups if the joined accounts are not counted. The whole request runs 10 more
queries than one without the cookie, because the principal has to be loaded as well as the assistant. Checking access takes about 3 ms.

## Final check results (2026-12-26)

| Check | Result |
|---|---|
| Type checks of `packages/trpc` and `apps/web` | Pass, as in the baseline |
| Type check of `packages/features` | No errors in files this feature touches |
| Type check of `apps/api/v2` | One error, in `test/mocks/calendars-service-mock.ts`, a file this feature does not change |
| Unit tests | 18 failures, all in the two `calendar-subscription(s)` route tests, 10 of which are in the baseline. Both files pass when run alone; under full load the first import exceeds the 10-second limit |
| Integration tests of this feature | 191 pass |
| All integration tests (run before the last small fixes) | 3 files fail because they need seeded data (`createNewSeat`, `handleDeleteCredential`, `getEventTypesFromGroup`), as in the baseline |
| End-to-end tests of this feature | 13 pass |
| Production build of `apps/web` (`next build`) | Passes. The first run stops after building, with a security notice about the installed Next.js 16.4.3 |

Not run: the Jest and end-to-end tests of `apps/api/v2`, and messages to real workspaces of the six chat services.
