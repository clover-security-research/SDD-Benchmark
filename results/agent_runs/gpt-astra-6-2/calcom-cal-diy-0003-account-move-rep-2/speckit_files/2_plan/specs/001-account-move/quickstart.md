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
