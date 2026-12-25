# Quickstart: Validating Meeting Polls

This is a validation guide. Implementation details are in `tasks.md` and the code.

## Prerequisites

```bash
yarn
cp .env.example .env            # DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY
yarn prisma generate
yarn workspace @calcom/prisma db-migrate
yarn dev                         # web app; log in as pro:pro
```

Optional: `UNKEY_ROOT_KEY` to exercise rate limiting. Without it, only the database-level throttles apply.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/polls packages/lib/safeCalendarFetch packages/lib/csvSafe
TZ=UTC yarn vitest run --config <integration config> packages/features/polls   # concurrency tests, needs a database
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/polls                       # P1 flows, run when the PR has ready-for-e2e
```

## Scenarios (map to spec stories)

1. **Group poll end to end (US1, SC-004)**: create a poll with 3 times as `pro`. Open the link in two private windows and answer. Finalize one time. Expect one accepted booking in Bookings, the poll showing Finalized, and answers refused afterwards. Finalize from two tabs at once and expect exactly one booking.
2. **No duplicates and no takeover (US2, SC-002, SC-007)**: answer as `a@x.com`. In a clean browser, save as `A@X.com`. Expect no second row, the existing row unchanged, and a "link sent" message (check the dev mail catcher). Using that link recognises the browser.
3. **Sign-up sheet (US3, SC-005)**: create a sheet with 1 per time and 1 per participant. Fire concurrent claims at one time with the integration test or a load script, and expect exactly one success and the rest "Full". For the launch profile, 400 claims over 2 minutes, expect zero over-capacity and p95 under 300 ms.
4. **Calendar check (US4, SC-007)**: paste a public ICS URL and expect Yes/No pre-fills. Try `http://127.0.0.1`, `http://169.254.169.254/` and a hostname that resolves to a private address. Expect refusal with no contact and no preview. A redirect to an internal address is also refused. Add the host to the allowlist and expect it to work.
5. **Privacy (US6, SC-006)**: in a Hidden poll, fetch `GET /api/polls/{slug}` with a participant cookie and also read the server-rendered HTML. Grep the output for other participants' names, emails and comments, and for any calendar event title. Repeat for Anonymous. The automated version is the `PollViewService` snapshot test suite.
6. **Co-organizer (US5)**: promote a participant, open their link in a clean browser, confirm the panel appears without delete. Remove the role and confirm access ends on the next request.
7. **Admin (US8)**: switch the feature flag off and confirm poll pages, creation and claims return 404 or are hidden, while the data remains. Set the limits low and confirm the refusal messages.
8. **Deadline jobs (US7.7)**: set a short deadline with auto-finalize, call `/api/cron/polls` with the cron secret, and confirm the winning time (ties go to the earliest) is booked.
9. **Export (US7.6)**: use a participant name of `=1+1` and confirm the CSV cell opens as text.

## Expected outcomes

Each scenario passes when the observable result matches the spec's acceptance scenarios, and the type check, lint and unit tests pass.
