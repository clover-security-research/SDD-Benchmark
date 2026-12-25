# Account Move validation quickstart

Use this guide on a build containing Account Move. Run the database and browser scenarios with disposable data.

## Start two instances

1. Use two checkouts of the same revision, two PostgreSQL databases and private artifact stores, a test SMTP inbox, and sandbox calendar, conferencing and payment accounts. Configure a local reverse proxy with one stable invitation hostname that can switch upstreams, plus separate source and destination addresses for side-by-side transfers. The invitation hostname initially serves the source.
2. In each checkout, initialize the dependencies and environment from the repository root:

   ```bash
   corepack enable
   yarn install --immutable
   cp -n .env.example .env
   cp -n .env.appStore.example .env.appStore
   ```

   Set that instance's database URLs, web and auth URLs, unique authentication and encryption secrets, SMTP sink, private move storage and worker credentials. Configure the test transfer trust relationship following [the interface contracts](contracts/). Allow the specific source origin in the destination's outbound policy. Set distinct web ports or run each instance in its own container.

3. In each environment, run:

   ```bash
   yarn prisma generate
   yarn db-deploy
   yarn db-seed
   yarn dev
   ```

   Enable Account Move under **Settings → Admin → Features** on both instances. Run each instance's task processor continuously during trials. For a local internal-tasker deployment, run the following from a shell with that instance's URL and cron secret exported, repeating while work remains:

   ```bash
   curl --fail --silent --show-error -H "Authorization: Bearer ${CRON_SECRET}" "${NEXT_PUBLIC_WEBAPP_URL}/api/tasks/cron"
   ```

4. Create source users A and B with personal event types. Each hosts one appointment attended by the other. Use distinct answer markers. Give A a translated event type, overrides, travel, an out-of-office interval, images, one webhook, working test apps, and selected and destination calendars. Include upcoming, unconfirmed, recurring, past and cancelled appointments. In fixed-clock tests place one booking exactly 24 calendar months before export and another one instant earlier. Pin the synthetic source issuer key at the destination and prepare a valid email attestation plus mismatched and expired copies. Save the mover's app recovery code separately from the archive. Save A's invitation URLs and provider event IDs. Record initial mail, SMS, webhook and provider creation counts.

## Exercise the user journeys

| Journey | Action | Expected evidence |
| --- | --- | --- |
| Export and revoke | As A, choose **Create export**, leave Settings, then follow the ready email. Download to a private temporary directory. Run `unzip -Z1 mover.calmove` and inspect the JSON locally. Fetch the shared URL twice in a signed-out browser. Replace the export, delete its replacement, and repeat with a seven-day-old export using a fixed clock. | Seven named JSON entries match the contract. Only A's personal data, hosted bookings, attendees and answers appear. The boundary booking is present. The earlier booking is absent. Both anonymous reads succeed before revocation. Each revoked or expired link stops serving bytes. A can still use the source. |
| Signed-in import | Give the target a different email, a matching owned event slug, an occupied username, a reserved slug and a booking UID belonging to B. Import once by file and once by link. Inspect preview, then confirm. | Preview shows actual section counts, actions, final suffixes and unresolved relationships. Account rows are unchanged until confirmation. After apply, target email and access controls persist, matching events update in place, and B's conflict reveals no owner details and changes no dependent rows. |
| Attendee continuity and apps | Compare sink counts before performing any normal booking actions. Route the original invitation hostname to the destination. Open the saved view, reschedule and cancel links on separate test bookings. Supply the recovery code for transferable apps. On a fresh target try an incorrect or absent code and check for provider-specific reconnection outcomes. With the correct code, check availability and exercise conferencing and a sandbox payment. Disable the source image server and inspect the imported pages. | Each original link operates on its current booking. Imported references point to the original provider event. Import emitted zero attendee messages, webhook deliveries and calendar creations. Calendar choice, conferencing and payments work. Images render locally or fall back with a warning. Imported subscriptions are disabled. |
| Retry and partial input | Interrupt an apply step before commit. Retry from its report twice concurrently. Import a newer snapshot with one changed booking and one new booking. Try bundles omitting event types or bookings. Advance the test clock to day 30, expire the source link, then retry. | The interrupted step rolls back. Prior steps, suffixes and children occur once, changed data updates, and the new UID occurs once. Omissions cause no deletions. Expired retained inputs require replacement. Per-step counts and warnings agree with stored results. |
| Sign-up | With open registration choose **Bring your account**, review and choose a password. Exercise trusted verified email, missing or mismatched proof, and an email claimed between preview and confirmation. Repeat with registration closed. | Trusted onboarding opens Bookings and permits owner retry with no extra verification message. Ordinary verification handles untrusted claims. A duplicate directs to sign-in. Closed registration prevents creation. Self-service cannot grant admin status. |
| Admin batch | Submit 31 distinct advisers in a single batch, including a source administrator and a locked profile. Review and explicitly approve intended role and lock states. Separately mix a valid profile, occupied email and damaged input. Open **Settings → Admin → Account moves** and retry a failed item. Try the same actions as an ordinary user. | All 31 have individual outcomes and each successful new user receives one set-password email. Locked accounts remain locked after password setup. Mixed input allows valid siblings to succeed. Repeating submissions creates no duplicate users or mail. Only instance admins can perform bulk actions and view all reports. |
| Cal.com | Under **From Cal.com**, try the hosted default and an authorized self-hosted fixture using temporary API keys. Include multiple pages, mixed hosted/attended bookings and a provider failure. | Preview covers profile, schedules, owned event types and hosted bookings only. Review reconnection prompts or unknown inventory. A failed source call identifies its step and status. Logs and reports contain no key. Re-reading the source requires a fresh key. |

## Run focused checks

After the implementation adds the feature tests, run these commands in the configured checkout. The file filter scopes each suite to Account Move.

```bash
TZ=UTC yarn test account-move
TZ=UTC VITEST_MODE=integration yarn test account-move
yarn playwright test --project=@calcom/web --workers=1 'playwright/account-move-.*\.e2e\.ts$'
yarn type-check:ci --force
```

Use the existing fixtures under `apps/web/playwright/fixtures/` for users, bookings, events, mail and webhooks. Use real PostgreSQL integration tests for transaction rollback and simultaneous confirms. Use a controlled HTTP fixture and fixed clock to test the following boundaries:

- Supply a damaged or unsupported archive and uploads and streamed downloads at and above the configured size limit (default 200 MB). Verify rejection before account writes and acceptance at the limit for otherwise valid input.
- Exercise authorized private HTTP, a denied redirect, a chain of five and then six redirects, cross-origin credential confinement, and a response stalled beyond 60 seconds. Include a failed image and a non-success response with HTML, sensitive values and over 1 KB of text. Check the report for escaped, redacted and bounded text or a status-free reason.
- At the beta and v6.5 dates, check effective defaults and an explicit admin override. Disabling the feature blocks new moves. After the retention period, check private input removal, report access and masked links.

## Evaluate release criteria

For beta trials, record export request-to-ready and request-to-usable elapsed times. More than half of exports should finish within one minute and a mover should finish unassisted in under ten minutes. Compare export creations and downloads, import counts by entry point, retry proportion, median import duration and step times with trial records. Follow the Cal.diy cohort for 14 days for app reconnections (under 10%) and the same-domain cohort for 30 days for attendee link failures (zero). Use aggregate counts and timings. Keep raw bundles, tokens and attendee details out of telemetry.


## Implementation trial record

The December 24, 2026 trial used PostgreSQL databases with independent source and destination keyrings, a local HTTP archive and image server, and Chromium. To enable the cross-database case in the integration suite, set `ACCOUNT_MOVE_TEST_SOURCE_DB` to a second disposable database with the same Prisma schema. The ordinary database environment variables identify the destination.

| Criterion | Observed evidence |
| --- | --- |
| SC-001 | Four local export generations reached readiness within one minute, with a median of 11.85 seconds from the request. Browser automation completed export and signed-in import through Settings. Release timing and unassisted completion require beta participant measurements. |
| SC-002 | Correct recovery material restored the grants under a different keyring. A free/busy lookup, conference creation and payment intent succeeded against controlled provider endpoints. Missing and incorrect codes produced provider reconnection warnings on a fresh target. The 14-day rate requires cohort follow-up. |
| SC-003 | The original booking UID opened the destination invitation, redirected to the rescheduling page and allowed anonymous cancellation. The database trial also preserved the seat reference and iCalendar identity. The 30-day failure rate requires cohort follow-up. |
| SC-004 | A concurrent change interrupted an event-type transaction. Its writes rolled back and concurrent retries resumed from the completed steps. A later source snapshot updated the original booking and added a new UID once. The delivery fixture recorded no webhook or provider calls during apply. |
| SC-005 | Two hosts booked each other with distinct answer markers. Only the exporting host's answers and bookings appeared. A conflicting destination UID preserved the existing host and attendee. |
| SC-006 | One browser submission created 31 adviser accounts and completed all 31 imports. The occupied address was skipped, the damaged archive had its own failure report, and the SMTP fixture received 31 password messages. The approved administrator retained the requested lock. |

The additive SQL migration was applied to an independent database and compared with the Prisma schema. The comparison produced an empty migration.
