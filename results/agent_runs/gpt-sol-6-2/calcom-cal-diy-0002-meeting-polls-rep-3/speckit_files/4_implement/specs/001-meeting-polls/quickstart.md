# Meeting Polls validation quickstart

Run after implementing the plan, from the repository root. Use the repository Node and Corepack/Yarn toolchain, a disposable PostgreSQL database, and local SMTP/calendar fixtures. Follow the environment setup in [local development](../../agents/rules/reference-local-dev.md). Configure the task cron for the local instance, enable the default poll and calendar-check switches, and seed an owner with a configured calendar, a priced event type with booking questions, and two guest addresses whose mail you can inspect.

```bash
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

In a separate terminal, run the targeted checks once the test files are present. The paths below are planned locations.

```bash
yarn test packages/features/meeting-polls
yarn e2e apps/web/playwright/meeting-polls.e2e.ts
yarn type-check:ci --force
```

Use the [web contracts](contracts/polls.md) for interaction details and the [data model](data-model.md) for database assertions.

1. **Create and share.** From the priced event type, create a three-time group poll. Include one out-of-hours time. Confirm copied details/questions, the dashed option, and the free-booking notice. Copy the link and scan the printable QR in a signed-out browser. Change the zone and verify the underlying instants. Invite a batch with case-variant duplicates and resend to a voter. Verify separate email delivery and preserved answers.
2. **Verify and return.** Submit a new group response. Verify that before proof the row is absent from totals. Redeem the link and edit from the remembered browser. Use a differently cased address in a fresh browser, checking that it requires proof and edits the same row. Race two verifications. Check one row, current totals and the invited-only error for an ineligible address.
3. **Check privacy and revocation.** Repeat with Everyone, Hidden and Anonymous on shared page and embed as signed-out, signed-in, remembered and managed viewers. Inspect rendered output and network responses. Confirm management shows authorized conflict details and preview matches participant projections. Promote and demote a guest, then retry a stale manager mutation. Verify immediate denial and zero unauthorized data or writes.
4. **Finalize and deliver.** Have a delegate finalize a proposed time, inspect Yes/If need be suggestions and edit recipients. Repeat with a custom time and an empty initial list. Race a manual finalization and a due job. Verify one accepted owner booking, correct provider/calendar and email delivery, history/webhook poll IDs, private attachments and provider guest lists where required, and a link from Bookings. Inject a booking persistence failure, close voting by deadline, and retry successfully. Test a tie and an all-zero tie and confirm the earliest wins. Run the reminder worker twice and verify one owner reminder.
5. **Claim and cancel.** Test before opening, during the claim window and at deadline. Race verified guests for the last seat and confirm exactly one booking, then repeat the winning request and confirm the same booking. Test individual limits, claim write failure, cancellation failure, successful normal cancellation and reclaim. Verify that external booking cancellation updates availability too. Load-test 400 verified claim attempts over two minutes distributed across eligible slots/sheets, including contested slots. Record p95 end-to-end claim response time under 300 ms and compare accepted bookings against both limits. Verify provider visibility separately.
6. **Check calendars.** Use a controlled feed with overlapping and free times, then a signed-in user's selected calendars. Verify review-only suggestions. With controlled fixtures, verify approved private service access plus denied destinations, redirects, timeouts and over-limit payloads. Confirm manual voting still works and feed bytes and URLs are absent from persistence and logs.
7. **Discover and administer.** Publish two eligible polls for one event type, close the newest and confirm the card falls back. Verify ineligible/hidden/sheet/draft polls stay unlisted. Export a CSV, duplicate a poll and inspect the private draft. Exercise concurrent owner and participant admission at configured limits. Disable calendar checking alone, then disable polls and verify deep links, embeds, mutations, discovery and automatic finalization are suspended. Re-enable and check due work reconciles.
8. **Measure acceptance.** Run timed organizer create/share and cross-device guest edit exercises with representative users. Record the 90% targets for both exercises and the organizer's one-minute limit. Review weekly counts, adoption, median turnaround, peak claims and audited duplicate-poll prevalence against the specification. Record provider, browser, database and load environment for reproducibility.

## Implementation validation

Validation used a disposable PostgreSQL 16 instance, Mailpit SMTP, a local Radicale CalDAV collection, and Chromium from the Playwright container. Review the implementation in dependency order: Prisma and write policy, editor and identity, booking and delivery, then calendars and operations.

| Criterion | Observed result |
|---|---|
| SC-001 | The owner-to-signed-out-browser handoff passed. The 90% one-minute target requires representative organizers and remains unmeasured. |
| SC-002 | Concurrent verification saved one row. Hidden visibility, role revocation and verified address transfer passed. Cross-device usability and beta duplicate prevalence require representative participants and a beta sample. |
| SC-003 | The warmed HTTP run served 400 verified requests over 119.7 seconds. End-to-end p95 was 92.8 ms. It committed 240 bookings and rejected 160 full-slot attempts, with zero overbooking. An earlier run during development recompilation measured 3,710 ms p95. |
| SC-004 | PostgreSQL finalization races and rollback passed. Replay produced one accepted booking. Repeated deadline reconciliation delivered one reminder for the current revision. Mailpit received separate iCalendar invitations, and Radicale verified an organizer-only private event and its cancellation. |
| SC-005 | Automated coverage passed for signed-out sharing and embed, Hidden redaction, role revocation, email-transfer session revocation, and admin suspension of direct and embedded access. The full manual identity and provider matrix remains unmeasured. |

The database and provider tests use these optional settings in addition to the standard database and SMTP environment variables.

```bash
MEETING_POLL_DATABASE_TESTS=1 yarn test packages/features/meeting-polls
MEETING_POLL_DATABASE_TESTS=1 MEETING_POLL_LOAD_URL=http://localhost:3000 \
  MEETING_POLL_LOAD_OUTPUT=/tmp/meeting-poll-load.json \
  yarn test packages/features/meeting-polls/claim.integration.test.ts
```

Set `MEETING_POLL_SMTP_TEST` to the test Mailpit HTTP origin to check recipient delivery. Set `MEETING_POLL_CALDAV_TEST` to the origin of the test Radicale server with the `/poll-fixture/calendar/` collection provisioned. Run the HTTP load test with the web server warmed and other development builds stopped.
