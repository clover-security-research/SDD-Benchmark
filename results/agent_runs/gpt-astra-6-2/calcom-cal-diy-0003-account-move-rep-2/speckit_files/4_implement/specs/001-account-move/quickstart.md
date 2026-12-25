# Account Move validation guide

Run these scenarios after implementing the contracts in [contracts/](contracts/) and the persistence rules in [data-model.md](data-model.md).

## Start two disposable instances

Use Node 22 as in the repository Dockerfile, the repository's Yarn version, two PostgreSQL databases and separate private storage and encryption settings. Give each checkout its own environment, port and test origin. Configure SMTP to a local mail catcher. Use provider sandboxes or recording doubles for calendar, video, payments, SMS and webhooks. For same-domain checks, route one test hostname to the source first and switch it to the destination after export. Keep a separate address for the running source.

In each checkout, from its root, initialize the environment as described in the [development setup](../../README.md), then run:

```sh
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

Mount each instance’s private volume in both its web process and its worker. Pretrust the test source issuer on the destination for the verified-email scenario. Keep the export owner’s separate connection transfer code available for the app restoration check. For the database-backed Tasker, set CRON_SECRET and poll the following route on each instance while testing (set INSTANCE_URL to that instance’s origin).

```sh
curl --fail --silent --show-error -H "Authorization: Bearer ${CRON_SECRET}" "${INSTANCE_URL}/api/tasks/cron"
```
 On a fresh beta database, check all four move entry points while the flag is off. Attempt a direct operation as well. Then enable Account Move under `/settings/admin/flags` as an instance admin. Repeat the default check on a fresh v6.5 database, where moves should already be available.

## Exercise the move

1. **Export ownership and link lifetime.** On the source, create two users who attend each other's meetings. Include recognizable answers, a recurring meeting, cancelled and unconfirmed meetings, records on both sides of the 24-month cutoff, a translated event type, a disabled or active webhook and a test app connection. Save original attendee emails. Export from Settings → My account → Move account, leave the page and wait for the readiness email. Download twice while signed out. Run `unzip -Z1 mover.calmove` and compare its seven entries to FR-002. Check that only the exporter's hosted bookings and answers appear, that the original account still works and that no local authentication secret or readable grant appears. Test replacement, deletion and seven-day expiry separately with a controlled clock. Each superseded link must stop working, and deletion and expiry must remove the stored file.
2. **Preview and apply.** Give the destination user a different email, an occupied username, matching and colliding event slugs, and an unrelated booking. Preview a file, cancel it and compare domain rows with their initial values. Preview the same input by link. Compare proposed usernames, slug suffixes, dependency warnings and per-section counts. Supply the separate transfer code to restore connections. Change the server-hosted input after preview and verify confirmation still applies the staged snapshot the user reviewed. Confirm and leave the page. Open the report when complete and check all seven ordered steps, profile preferences, mapped records, disabled subscriptions and destination-local images. Shut down the source image host and reload the booking page. Repeat with an unavailable image and verify the fallback and warning.
3. **Continuity and retries.** Route the saved email hostname to the destination. Open its original details, reschedule and cancel links as an attendee and verify the meeting, status and available actions. Check the captured external call and attendee message counts *before exercising an action*. Import must have generated zero sends or external events. Interrupt a worker between record commits, restart it, then trigger two concurrent retries. Compare record identities, child counts and external call counts with those from a clean run. Change one booking and add another at the source, export again and check for one update and one addition. Remove a dependency and a booking from a copy and confirm the warning and preservation of omitted destination data. Test a UID owned by the second host and check that their record stays intact and their attendee data never enters the report.
4. **Sign-up and admin batch.** Use Bring your account with open registration, a fresh email, trusted verification evidence and a chosen password. Verify the landing page is Bookings and the mover owns the report. Repeat with untrusted evidence, an existing address and closed registration. Expect local verification, a sign-in prompt and refusal respectively. From Settings → Admin → Users → Import accounts, confirm 31 test inputs in one submission including a locked account, a former admin and an existing address. Compare each result to the approved role and lock state. Newly created users each receive one set-password email. Password setup preserves the lock. A regular user must be denied the batch and instance report list. Remove admin rights after preview and verify confirmation and admin retry reassess them.
5. **Cal.com and remote input.** From Cal.com, preview a paginated source with schedules, event types, bookings and a conferencing location. Confirm through the shared importer and inspect the reconnection list. Repeat with an explicitly allowed private HTTP source, an expired key, an unavailable host, a forbidden redirect, six redirects, a timeout and an over-limit body. Check that another origin never sees the key and that failures produce the safe bounded diagnostic specified by FR-013. An unreadable ZIP, extra file or unsupported version must fail before any domain write.
6. **Retention and operations.** As initiator and then as admin, retry against the original target. Inspect the report display and captured logs for token-free source identification. Advance the clock past seven days while retaining the import record and retry a revoked or expired URL. Expect a request for a fresh source. Advance past day 30, run cleanup and check that retained upload or protected URL is gone and retry requires fresh input. A Cal.com reread always requires a fresh key. Disable Account Move between preview and confirmation and verify requests, download links and queued application work respect the change.

## Focused automated checks

Use the following from the repository root once the Account Move test files exist. Name the test paths with `account-move` so the filters select the feature. Verify each command discovers its intended tests.

```sh
TZ=UTC yarn test account-move
TZ=UTC VITEST_MODE=integration yarn test account-move
yarn e2e account-move.e2e.ts
yarn type-check:ci --force
```

## Beta acceptance evidence

For each participating practice, time a representative self-service move from export request to completed import report. Each must finish in under ten minutes without admin assistance. More than half of exports must be ready within one minute. Compare export starts/downloads, imports by entry point, per-step timings, median import duration and the share rerun with the trial's known counts. Use synthetic data and inspect telemetry for accidental source URLs, tokens or bundle content.

Exercise a normal new booking with a restored calendar (Google, Outlook or CalDAV), Zoom and Stripe test connection. Track the fraction of Cal.diy movers reconnecting any app within 14 days (target below 10%). Follow same-domain attendee links for imported bookings over 30 days (target zero missing pages). Record observed counts and cohort sizes separately from the one-session functional results.

## Local validation record · 2026-12-24

A synthetic run used two PostgreSQL databases and separate storage directories. One source host exported one booking. The destination accepted the archive, completed all seven steps and retained the booking UID. The source request through immediate worker dispatch took 83 ms, the worker and download took 1,418 ms, and destination intake through the completed report took 921 ms. The queue measurement used immediate dispatch. A deployment's polling interval adds to that time.

A separate admin fixture submitted 31 inputs with four concurrent confirmations. The run accepted 30, skipped one address conflict, and completed confirmation in 1,340 ms. Repeating the submission produced the same reports and password-email dispatch count. These times measure confirmation through durable enqueue. The individual imports run separately.

Four synthetic grant fixtures exercised Google Calendar, Office 365 Calendar, Zoom and Stripe. Each transferred its supported fields through the source and destination credential readers. The Google fixture also linked the selected and destination calendars to the new credential in PostgreSQL. Personal records without an encrypted mirror, delegated or team grants, and providers outside the supported set cannot contribute transferable secrets. Personal connections that require setup appear in the reconnection list.

The web and worker need the same private volume at `ACCOUNT_MOVE_STORAGE_DIR`, the same base64url-encoded 32-byte `ACCOUNT_MOVE_STORAGE_KEY`, and the configured CREDENTIALS keyring. Set `ACCOUNT_MOVE_SIGNING_KEY` to the source's Ed25519 private PEM. On the destination, `ACCOUNT_MOVE_TRUSTED_ISSUERS` maps the normalized source URL to its public PEM in JSON. The browser fixtures use an explicitly permitted local server at `http://127.0.0.1:3081`. Include this and the source web origin in `ACCOUNT_MOVE_PRIVATE_ORIGINS` for those tests. The production setting should list only approved private sources.

Participating practice cohort size was zero. Live provider bookings, 14-day reconnections and 30-day attendee lookup rates have no observed sample. T047 remains pending and the release default stays off.

For the beta deployment, poll Tasker every 10 seconds. Each poll claims up to four move jobs in parallel, and admin confirmation runs up to four member transactions at once. A short poll interval leaves most of the one-minute export target available to the snapshot worker. Measure the actual request-to-claim interval again under the deployment's load.

For a legacy credential inventory, group personal records by provider and count the presence of the encrypted mirror. This query reads only provider names and counts.

```sql
SELECT type, "appId", count(*) AS personal_connections,
       count("encryptedKey") AS encrypted_mirrors
FROM "Credential"
WHERE "userId" IS NOT NULL AND "teamId" IS NULL AND "delegationCredentialId" IS NULL
GROUP BY type, "appId"
ORDER BY type, "appId";
```

The mirror count is an upper bound. The worker also checks provider compatibility, validity, source signing and the destination's ability to open the transfer.

The final functional run passed 14 unit tests, eight PostgreSQL integration tests and six Chromium tests. The browser suite covered file review/cancel/confirm, link import and the three original attendee URLs, admin lock preservation through password reset, signup landing in Bookings, Cal.com preview with reconnection hints, and fresh-key recovery. The booking integration checked for outbound HTTP, HTTPS and fetch calls during initial and repeated application. The image test checked that an unavailable event image preserves the last successful destination copy.

The migration applied on PostgreSQL 16 and Prisma reported an empty schema diff. The changed App Router pages, upload, download, signup and image handlers, and the tRPC endpoint compiled in a scoped Next.js production build. Next.js reported a security advisory for the installed framework version.

The forced repository type check passed all nine tasks. Biome checked 89 changed source and configuration files with zero errors.
