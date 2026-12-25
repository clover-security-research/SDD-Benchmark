# Quickstart: validating Meeting Polls

Runnable checks that prove the feature works end to end. Contracts are in [contracts/](./contracts/) and the schema is in [data-model.md](./data-model.md).

## Prerequisites
```bash
yarn
cp .env.example .env            # DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY
yarn prisma generate
yarn workspace @calcom/prisma db-migrate   # applies add_meeting_polls + seed_meeting_polls_feature
# optional admin settings
# POLLS_MAX_OPEN_PER_USER=50  POLLS_MAX_PARTICIPANTS=500
# POLLS_CALENDAR_CHECK_ENABLED=true  POLLS_CALENDAR_CHECK_ALLOWED_HOSTS=
yarn dev                         # sign in as pro:pro
```

## 1. Static checks
```bash
yarn type-check:ci --force
yarn biome check --write .
```

## 2. Unit and integration tests
```bash
TZ=UTC yarn vitest run packages/features/polls packages/lib/ssrfProtection.test.ts packages/lib/dto
TZ=UTC yarn vitest run --config vitest.integration.config.ts packages/features/polls   # needs Postgres
```
Expected: all green. These include:
- permission matrix (owner / co-organizer / participant / visitor)
- visibility snapshots for HIDDEN and ANONYMOUS (SC-005)
- email upsert is case-insensitive, with one row (SC-002)
- invited-only refusal message is exact
- 50 parallel claims on a capacity-1 time → exactly 1 success (SC-004)
- parallel claims across times never exceed times-per-participant
- double finalize → one booking (SC-003)
- auto-finalize tie-break (earliest) and no-Yes close
- SSRF suite for the calendar check (SC-007)

## 3. Manual scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | `/polls/new`, add 3+ times, save | Shareable link shown |
| 2 | US1/US2 | Open link in two private windows, answer with the same email in different letter case | One row, latest answers, personal-link email received (check dev mail) |
| 3 | US1 | "Book this time" on a column, confirm attendees | One accepted booking, poll Finalized, no further answers |
| 4 | US2 | Invited-only poll, answer with a non-invited email | Exact refusal message |
| 5 | US3 | Create a sheet (1 place, 1 per person), claim from two browsers | Second sees "Full" |
| 6 | US3 | Unclaim | Booking cancelled, place free |
| 7 | US4 | "Make co-organizer", open their personal link in a clean browser | Management panel visible, no Delete |
| 8 | US5 | Paste a calendar link with an overlapping event | Overlap → No, rest → Yes, nothing saved until Save |
| 9 | US5 | Paste `http://169.254.169.254/` | Blocked, no preview. `http://localhost:…` blocked unless allow-listed |
| 10 | US6 | Hidden poll, load `GET /api/polls/<uid>` as participant | Only own row plus totals |
| 11 | US8 | Create from an event type, open the owner's public page | "Vote on a time →" appears, then disappears after finalize |
| 12 | US9 | Duplicate, export CSV, turn off the `meeting-polls` flag | Copy has no answers, CSV cells starting `=` are prefixed with `'`, poll pages return 404 |

## 4. Load check (SC-004)
```bash
# k6 script kept in packages/features/polls/load/claims.k6.js
k6 run -e BASE_URL=http://localhost:3000 -e POLL_UID=<sheet-uid> packages/features/polls/load/claims.k6.js
```
Profile: 400 distinct claimants over 120 s, bursty start. Expected: p95 < 300 ms, no time over capacity (verify with the SQL in the script's teardown), no participant over limit.

## 5. E2E (label `ready-for-e2e`)
```bash
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/polls.e2e.ts
```
Covers US1 and US3 happy paths.
