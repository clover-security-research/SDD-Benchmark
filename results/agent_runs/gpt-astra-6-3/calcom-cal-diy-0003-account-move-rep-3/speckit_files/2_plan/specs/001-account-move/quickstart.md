# Account Move validation guide

Run after implementation on disposable source and destination instances. Use Node 22, Corepack, PostgreSQL, separate databases and local keyrings, private worker-accessible storage, matching transfer configuration, test mail capture and sandbox providers. Configure each checkout from .env.example with separate web origins, database URLs, auth and cron secrets. Keep secrets outside version control. Use isolated browser profiles and a test reverse proxy for same-domain cutover.

In each checkout run:

```sh
corepack enable
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

Set WEBAPP_URL and CRON_SECRET in a separate shell for each instance. Run the queue repeatedly during trials and after advancing the test clock.

```sh
curl -fsS -H "Authorization: Bearer $CRON_SECRET" "$WEBAPP_URL/api/tasks/cron"
TZ=UTC yarn test account-move
yarn biome check packages/features/account-move
yarn type-check:ci --force
```

The test filter and feature directory refer to planned code. Compare persisted results with the [model](data-model.md), [archive](contracts/bundle.md) and [web operations](contracts/web.md).

1. Verify beta and v6.5 defaults with and without explicit overrides. Disable the flag and check direct starts and retries fail. Enable on both instances.
2. Seed two hosts sharing a team, private answers, translated events and every booking status including recurring appointments and dates just before and exactly at cutoff. Export one, leave settings and check ready mail. Download twice signed out. Inspect seven entries with `unzip -l sample.calmove`. Verify zero foreign rows or sign-in secrets. Exercise replacement during build, deletion and seven-day expiry separately. Check revoked URLs and storage cleanup.
3. Preview a file with empty event types and a subset of bookings, then cancel. Verify unchanged account. Repeat by link with a matching personal slug, username collision, missing event and foreign UID. Change a conflict after review. Require fresh review, then check suffixes, warnings, detached booking and preserved destination identity.
4. Inject a failure mid-event stage after schedules. Check complete rollback of that stage. Retry concurrently, repeat identical input and import a newer snapshot with changed, added and omitted bookings. Compare row IDs, counts and references. Expect no duplicates, unrelated changes, attendee messages, webhook deliveries or external calendar creates.
5. Shut down source after copying. Verify local images, disabled subscriptions and old booking, reschedule and cancel URLs through the switched domain for each status. Confirm all transferred appointments resolve. Make new bookings using Google, Outlook, CalDAV, Zoom and Stripe sandboxes. Verify calendar choices, conferencing and payment. Repeat with incompatible credentials and missing images for actionable warnings.
6. Exercise open signup with trusted proof, edited verification flags alone, registered email and closed registration. Check password, verification, Bookings redirect and report ownership. Submit 31 valid mixed-role and locked users plus one invalid entry as admin. Retry after creation. Check 31 accounts, one setup email each and unchanged locks after password setup. Deny ordinary users batch and global report access.
7. Collect paginated Cal.com fixtures on default and approved custom origins. Compare actual totals and reconnect guidance. Reject bad keys, unsafe redirects, unapproved private destinations, sixth redirects, timeout, oversize uploads and downloads, malformed ZIPs and HTML. Check redaction, no persisted key and no account writes. Test expired source replacement before and after day 30, confirming purge and unchanged target.
8. Review aggregate timings and retry counts against SC-001–007. Require fewer than 10% eligible reconnects by day 14, zero transferred booking misses by day 30 and at least four of five pilot movers able to describe results and recovery. Inspect logs and reports for sensitive values.
