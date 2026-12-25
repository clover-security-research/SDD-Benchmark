# Validate Assistant Access after implementation

Use an isolated PostgreSQL database, repository Node/Yarn toolchain, local SMTP capture, a controllable clock and approved mock chat servers with redirect and transient-failure routes. From the repository root prepare local configuration.

```bash
test -f .env || cp .env.example .env
```

Set database URLs, NextAuth URL and secret, encryption key, cron key, test SMTP and operator destination policy locally. Use localhost:3000 for the web app. Keep secrets out of source control.

```bash
yarn install --immutable
yarn db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

In a second terminal run the planned focused tests and checks.

```bash
TZ=UTC yarn test packages/features/assistants
yarn biome check packages/features/assistants
yarn type-check:ci --force
```

Use separate browser profiles for admin, owners, assistants and unrelated user. Compare [interfaces](contracts/interfaces.md) and persisted [state](data-model.md) after each exercise.

1. **US6**. Verify disabled behavior and non-admin denial. Enable globally, check Full/10 defaults, set Bookings/1. Race two invitations and try Full. Only one permitted seat survives. Restore defaults.
2. **US1**. Invite by alias, open signed out, register under another address and return. Race link and leading-zero code from separate accounts. Expect one activation and one owner email naming the winner. Exercise self, duplicate, throttle, cancel, resend and day 14 expiry. Old secrets fail.
3. **US2**. Give one assistant 14 principals. Seed pending, today, future and recently cancelled bookings plus unrelated rows. Verify pending-only default, two-owner filter, dates and pagination. Compare week to Troubleshooter with a distinctive private title, description, guests and location. Inspect network responses for timing only. Exercise every inline action and invalid fields. Race two assistants and organizer on one request. Expect one change and one set of emails.
4. **US4/US3**. Switch among three levels, change Full duration and buffers, edit holidays at middle level and try direct availability at lowest. Verify banner, redirects, owner isolation and switch back. Downgrade during editing, then remove with open tabs and queued retries. Check denial, self return, removal mail and unaffected other grants. Repeat with leave, lock/unlock, deletion on either side and global disable. Check owner-only activity at 89 and 91 days and attribution on every path.
5. **US5**. Configure distinct grant preferences. Test all seven formats, approved private redirect, denied redirect and secret-bearing sample response. Trigger each event with cancellations muted on one grant. Check field filtering, principal time, management links and retries at 0/2/10 minutes. Click unsigned decisions signed out, repeat and inspect history and attendee mail. Verify resolved state and no duplicate effects. Advance through both daylight-saving transitions and invoke the scheduler twice at local 07:00 with the configured cron key exported.

```bash
curl -i -X POST -H "Authorization: $CRON_API_KEY" http://localhost:3000/api/cron/assistantAccess
```

Expect one digest per eligible nonempty grant window, no repeated entries and zero post-removal deliveries.

## Release measurements

Report weekly created invitations, joins by method, daily inbox actions by assistant and chat confirmations divided by all requests in the same cohort. Use UTC reporting boundaries. Collect all-path confirmation facts before beta. Compare median confirmedAt minus requestedAt for confirmed requests in equal adjacent windows per partner, reporting sample sizes and pending counts. Require at least 50% reduction. Time ten first-time owners and interview ten reviewers. At least nine in each group must respectively invite within one minute with unchanged 2FA and correctly explain attribution. Require all 14 queues processed without switching, zero unrelated rows, leaks or successful withdrawn operations, and complete history/mail agreement.
