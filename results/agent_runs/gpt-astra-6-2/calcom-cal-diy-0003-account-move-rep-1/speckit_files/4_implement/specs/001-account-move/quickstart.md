# Account Move validation guide

Run this guide against the implemented feature using disposable accounts and databases. Use the [data model](data-model.md) to compare identities and committed steps and the [interface contracts](contracts/) to check archive and preview contents.

## Start two instances

Use two copies of the implementation checkout, separate PostgreSQL databases, distinct instance secrets, private move storage, a test mail sink, and separate source and destination browser profiles. Configure each copy following the [repository setup](../../README.md). Give each instance a distinct origin. Configure a test hostname whose routing can switch from source to destination. Use a worker and storage configuration equivalent to the deployment being tested. For prior-verification coverage, configure a trusted test source and an untrusted source.

Run in each checkout with its own environment and Yarn 4.12.0:

```sh
yarn install --immutable
yarn workspace @calcom/prisma db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Set `ACCOUNT_MOVE_STORAGE_DIR` to an absolute private directory on a shared filesystem mounted by every web and worker replica of that instance. Keep `CALENDSO_ENCRYPTION_KEY` and the credentials keyring stable across those replicas. For trusted signup, configure the source Ed25519 PKCS#8 PEM via `ACCOUNT_MOVE_SIGNING_KEY` and map its HTTPS origin to the public SPKI PEM in the destination's `ACCOUNT_MOVE_TRUSTED_ISSUERS` JSON object. Without an explicit signing key, the source initializes one in its private directory. Configure SMTP for ready and password messages.

Use `ACCOUNT_MOVE_INTERNAL_ORIGINS` for explicitly authorized private HTTP bundle origins and `ACCOUNT_MOVE_CALCOM_ORIGINS` for alternate authenticated HTTPS APIs. Apply the capability-route logging exclusions in `deploy/nginx/account-move.conf` at the public ingress.

Enable Account Move on both instances as an administrator. In a separate terminal for each local database-backed Tasker deployment, supply its origin in MOVE_ORIGIN and its configured CRON_SECRET through the environment. Run the following while exercising jobs, or use the deployment's scheduler:

```sh
while curl --fail --silent --show-error -H "Authorization: Bearer ${CRON_SECRET}" "${MOVE_ORIGIN}/api/tasks/cron"
do
  sleep 5
done
```

Create two source hosts. Give the mover availability rules, date overrides, travel and out-of-office entries, two event types with translations, local and remote images, webhook subscriptions, and hosted bookings spanning pending, confirmed, recurring and cancelled states. Include rows immediately inside and outside the 24-month historical cutoff. Make the mover an attendee of the second host's booking. Include a seated appointment and save its seat-specific link. Save original attendee email links before export. Capture baseline counts of calendar event creations, outgoing mail/SMS and webhook deliveries using test adapters. Distinguish booking messages from export-ready and invitation messages.

## Exercise the journeys

| Journey | Action | Expected observation |
| --- | --- | --- |
| Native export | Create an export in Settings → My account → Move account. Download twice using its link from a signed-out browser. Inspect the ZIP with `unzip -l mover.calmove`. Compare both users' fixture records against the seven section files. Replace the export, delete its replacement, and advance the worker clock past day seven for a separate export. | One ready email per completed current export, one current link, no unrelated booking or answer, and only eligible bookings. Replaced, deleted and expired links fail. Cleanup removes expired bytes. The source can still receive bookings. |
| Preview and confirm | On a destination with a matching owned slug, import by link, cancel preview, then import by upload. Edit a fixture to omit a booking and event type and make two incoming slugs collide. Introduce another destination conflict after preview. | Preview makes no target changes and shows proposed names. Confirmation rechecks ownership and conflicts, preserves the destination email and access, matches owned slugs, reuses suffixed mappings and leaves omitted records intact. Foreign booking UID conflicts reveal no host details. |
| Replay and interruption | Stop the worker at a test failure point inside bookings, inspect the database, restart, rerun from the report twice including overlapping confirms, then import a newer export with changed times, attendees and answers. | Failed step is atomic, completed steps are recoverable, same-host UID occurs once and latest contents win. Count and reconcile reports for all seven steps. Booking delivery and external event-creation counters have zero delta. Webhooks remain disabled. |
| Attendee continuity | Switch the original hostname to the destination. Use original email links in a signed-out session on separate test bookings to view, reschedule and cancel. Stop the source and render the restored profile and event types. Repeat after restoring a previously unavailable image. | Each link resolves the intended appointment with original permissions. Images load locally, failed fetches have a fallback and warning, and rerun recovers them. |
| Native connections | Use provider test tenants with compatible configuration. After import, book fresh test appointments using Google, Outlook, CalDAV, Zoom and Stripe. Include a revoked grant and a destination without one required app. | Calendar availability and writes use restored selections, conferencing generates a meeting and Stripe handles the configured test payment. Revoked and unavailable connections are reported separately. Existing bookings retain their calendar references. |
| Signup | With registration open, use Bring your account, a new password and a trusted verified source identity. Repeat with editable verification flags alone, a conflicting email and closed registration. | Verified signup opens Bookings and owns its report without a second verification email. Untrusted identity follows destination verification. Existing email requires sign-in. Closed registration cannot create an account even from an earlier preview. |
| Admin batch | Import a mixed file/link batch of 31 eligible advisers plus an email conflict. Include a locked adviser and an administrator. Review and confirm proposed access, rerun, then redeem one locked user's invitation. Try the batch and global reports as a regular user. | Exactly 31 accounts and 31 invitations across attempts. Approved roles and locks persist through password setup. Conflict is isolated. Admin can inspect/rerun each attempt. Other users cannot access the batch or global history. |
| Cal.com | Convert with a test key against the default v2 source and an authorized alternate origin. Retry an expired key, then confirm with a fresh key. Inspect protected input metadata, task payloads, diagnostics and logs using test-only markers. | Failed conversion identifies its step without target changes. Successful preview includes available settings, schedules, event types and hosted bookings. Known integrations prompt reconnection and unidentified integrations are flagged. Converted data can rerun without retaining the API key. |

## Exercise limits and lifecycle

- Use controlled HTTP fixtures for an authorized private bundle source, a disallowed redirect target, an external redirect during authenticated Cal.com conversion, five and six redirects, delayed responses past 60 seconds, and streamed downloads crossing the configured limit. Verify every hop is checked, no key reaches another origin and failure leaves target data intact. For an HTTP error containing harmless text and synthetic private markers, verify status and at most 1 KB of inert redacted diagnostics across UI, logs and telemetry.
- Submit malformed ZIPs, unsupported versions, missing sections, excessive expanded content and an upload just above a reduced configured byte cap. Check that validation fails before account writes. Inspect sanitized reports as initiator, new signup user, unrelated user and administrator.
- Advance the test clock beyond seven days and rerun from the retained input. Advance beyond 30 days, run cleanup, verify removal and request fresh input. Disable the flag and try each entry path through both UI and server, including confirmation of a prior preview.
- Compare export-ready latency, native end-to-end time, entry-path counts, median import duration, rerun share and step timings against the recorded test journeys. Use the spec's 14-day reconnection and 30-day attendee-link windows for the beta cohort. Validate reports with each named beta partner against SC-001 through SC-006.

## Run focused checks

After implementation, use the feature test filename filter `account-move` for its new Vitest and Playwright cases. Run from the repository root with the disposable validation configuration:

```sh
TZ=UTC yarn vitest run packages/features/account-move/
TZ=UTC VITEST_MODE=integration yarn vitest run packages/features/account-move/
yarn test-playwright --project=@calcom/web 'playwright/account-move-.*\.e2e\.ts$' --workers=1
yarn type-check:ci --force
```

Require discovered, passing tests for the selected filter. Record per-step counts, sanitized report IDs, timings and observed side-effect deltas for each run.

## Implementation verification

The disposable PostgreSQL integration suite exercised export replacement, concurrent publication, owner revocation, snapshot cutoff, repeat confirmation, stale preview detection, report isolation and replay. A separately migrated source database signed an export with a different issuer key. The destination verified its identity and restored the original booking UID, seat UID and seat-to-attendee relationship. Set `ACCOUNT_MOVE_SOURCE_TEST_DATABASE_URL` to a second migrated disposable database to run that case.

The focused UTC unit suite passed 11 cases covering archive validation, private storage, source ownership, transfer scope, Cal.com pagination, failed credentials and normalized retention. Live provider functions, beta partner observation and the 14-day and 30-day cohort outcomes require external acceptance.

The production-server browser run confirmed 31 unique delivered password invitations for a mixed batch with one email conflict. A locked user redeemed the invitation and remained locked. A supervising administrator retried one child independently. The PostgreSQL suite also checked expired retention, rollback, lease recovery, foreign public link conflicts, newer edits and preserved omissions. Fixture grants for Google, Outlook, CalDAV, Zoom and Stripe survived transfer between different credential keyrings.

All seven focused browser cases passed against the production server in 54 seconds. They covered upload and pull, stale previews, verified and fallback signup, closed registration, report access, and signed-out view, reschedule and cancellation using the original seat reference. The final UTC unit and PostgreSQL suites passed 11 and 4 cases respectively. The forced CI type check passed all nine tasks. Biome checked 92 changed TypeScript files.

The production Next.js build succeeded. A separate strict TypeScript check that included Playwright files (excluded from the web project's normal type check) reported two diagnostics in existing shared fixtures: an implicitly typed callback in `playwright/fixtures/embeds.ts` and an unresolved `stripe` in `playwright/fixtures/users.ts`.
