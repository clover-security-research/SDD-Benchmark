# Validation Quickstart — Assistant Access

Run after implementation against local PostgreSQL, with test accounts, a mail catcher, the task worker and an admin-approved test webhook receiver. Follow [repository setup](../../README.md) for environment variables, PostgreSQL and mail. Use Node 22 and the repository Yarn version.

```bash
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

Open the dev URL printed by Next.js. Configure the local task scheduler using the deployment's authenticated cron configuration and direct mail to the catcher. Use a controllable clock for expiry, retries, digest and retention tests. Seed an admin, principals with personal calendars, assistants with separate accounts, and individual bookings with mixed status. Use a 14-principal fixture for usability checks.

1. **Enable and join (FR-001–005).** Verify default disablement, enable as admin and set a small cap. Invite by link and code. Follow the link through sign-in using a different email from the invitation. Confirm mail and grant details. Resend, cancel and advance past expiry. Assert old credentials fail uniformly. Exercise concurrent claims, self-join, duplicate pair, rate limits, last slot, removal, leaving, account lock and deletion.
2. **Inbox and acting-as (FR-006–009).** Confirm requests from three principals without switching and exercise the standard action forms from the capability matrix. Verify filters, default windows and attribution. Compare busy intervals against the principal's Troubleshooter using an event with private metadata. Check authorized schedule, event-type and conflict-selection changes. Verify direct page redirects and server denial after downgrade, revocation or feature disablement, including with a stale tab open.
3. **Communications (FR-010–013).** Send a sample, trigger each enabled event and inspect the approved receiver. Check all provider payload adapters and generic JSON with local fixtures. Test approved and unapproved redirect destinations, sanitized diagnostics, three attempts within ten minutes and suppression of queued delivery after revocation. Advance to 07:00 in two local timezones, including a DST change, and verify deduplication and empty-digest suppression. Confirm and decline from chat without signing in. Verify preview GET leaves state intact and competing chat/inbox submissions produce one transition.
4. **Audit and rollout (FR-014–015).** Compare booking history, attendee mail and principal activity for inbox, acting-as and chat. Verify ended grants remain visible inside the 90-day window and older entries are excluded. Inspect operation metrics and verify no credentials appear in diagnostics or telemetry.
5. **Beta evaluation (SC-001–005).** Time first-attempt invitation and multi-principal inbox exercises against the specification's success thresholds. Check all tested operations for scope and attribution. Compare median request-to-confirm time for the four complete weeks before and after rollout at each beta partner.

Run the feature's focused automated checks and the repository type check after implementation.

```bash
TZ=UTC yarn vitest run packages/features/assistant-access
yarn type-check:ci --force
```

See the [interface contract](contracts/assistant-access.md) and [data model](data-model.md) for expected behavior and concurrency outcomes.
