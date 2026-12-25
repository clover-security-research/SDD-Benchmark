# Validation after implementation

Use an isolated development checkout with repository-compatible Node, Corepack, PostgreSQL, a configured local environment from .env.example, test mail capture and an approved signed webhook receiver. Use synthetic documents and test accounts. Start the configured Tasker processor and scheduling service. See packages/features/tasker/README.md. These checks assume the planned surfaces exist.

From the repository root on a disposable database run

```sh
corepack enable
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In another shell run the focused tests and checks after implementation.

```sh
TZ=UTC yarn test packages/features/bookings/attachments
yarn biome check packages/features/bookings/attachments
yarn type-check:ci --force
```

Enable booking-attachments in Admin Flags. Prepare owner, assigned host, two guest mailboxes and unrelated admin sessions in separate browser profiles. Capture email, calendar and webhook output against the [contracts](contracts/attachments.md). Use controlled HTTP fixtures and an injectable clock in integration tests for time boundaries.

1. Create an interview with required two-file question. Select a PDF and submit a share link. Observe immediate transfer, blocked early confirmation and refusal of a third file. Delete the share after import and compare both host downloads with originals using `cmp original downloaded`. Repeat for every FR-003 extension including signed PDF and SVG, mixed case, exact limit and one byte over. Verify unsupported files, missing names and interrupted streams give safe errors.
2. Repeat with each provider, short links, redirects, allowed internal destinations and denied destinations. Simulate 403, excessive body and timeout. Booking survives, safe failure appears and retry succeeds. Remove a pending import and complete the worker late. Expect no resurrection. Race two last-slot additions and expect one success. Fail creation and replay expired or consumed claims. Expect no published partial files.
3. Book a resource-only event pending approval and another pending payment. Verify no public listing exposure, immediate Files and first email access, no additions and independent older copies after owner replacement. Repeat with collective, round-robin and recurring bookings. Confirm assigned host access and distinct occurrence numbers.
4. Join 40 seats with five submissions each using integration fixtures. Host count is 200 before resources. Check two seat views, emails, activity, calendar and links for isolation. Session UID alone reveals none. Forward an ordinary booking link and verify shared access.
5. Verify a mailbox and reuse across hosts. Compare new number and bytes. Reject typed-only, mismatched, missing, resource and expired sources identically. Fail replacement then succeed, preserving number and original source. Reschedule and advance to new start. Reads continue, guest writes stop and host removal invalidates old links. Repeat freeze on rejection and cancellation.
6. Delay import dispatch beyond 90 seconds. Verify one initial email per recipient by the deadline, a signed change on completion, current reschedule list and empty array after final deletion. Check signatures over raw bodies, unsigned exclusion, shared calendar intersection and meeting numbers only.
7. Compare admin totals with [storage accounting](data-model.md). Verify metadata and deletion only, including impersonation. Advance through 24-hour staging and daily 30/90-day boundaries, run cleanup twice and check shared originals survive until last reference. Repeat with object storage. Disable flag during queued work and verify suppression, continued cleanup and no retroactive copies. Inspect audit actors and sanitized metrics.

## Implementation decisions and local evidence

The unattended implementation instruction covers the additive schema, cross-package integration and official AWS SDK dependency. The default backend is PostgreSQL. Private S3 uses the worker and web process credential chains. Use the same bucket, region and encryption key on every replica. Explicit webhook approval is by subscription ID in BOOKING_ATTACHMENT_WEBHOOK_IDS. Design partner installations use BOOKING_ATTACHMENT_PARTNER. An admin override wins over the date default.

Run the import worker and deadline worker independently of the booking request. Run the authenticated cron endpoint every few seconds for recovery and settlement wakeups. The endpoint also runs expiry checks when collection is disabled. Use a staging SMTP sink and synthetic accounts. Do not send trials to actual attendees.

Local checks on 2026-12-24 used a disposable PostgreSQL server bound to loopback. The complete migration chain deployed. The integration trial created 40 seats with five independent claims each, checked 200 distinct numbers, rejected claim replay and session-only access, and verified read-only retention for a deleted seat. Eight concurrent processors competed for one operation and the delivery callback ran once. The format tests use synthetic byte sequences with each supported extension and compare exact output. Real signed documents, partner infrastructure, production object storage, live SMTP delivery and browser walkthroughs still require acceptance testing.

| Partner need | Walkthrough result |
|---|---|
| Recruiting | Pending partner observation |
| Preparation | Pending partner observation |
| Document fidelity | Pending partner observation |
| Confidential cleanup | Pending partner observation |

## Daily tracking from 16 March 2027

For 60 UTC days retain aggregate counts and denominators only. Deduplicate by booking ID before joining file, contact and support data.

- SC-001. Count active event types with at least one booking in the preceding 30 days. Among those IDs count distinct types configured with an attachment question or resource. Report the fraction daily and compare day 60 with 20%.
- SC-002. For Fernwood interview bookings whose first 24 hours have elapsed, count those with a résumé follow-up within that window. Track the daily and cumulative proportions against the 31% baseline and the target below 5%.
- SC-003. Count distinct new support threads tagged attachments each UTC day. Compare the cumulative per-day mean with 212/90. A 70% reduction requires at most 0.707 threads per day.
- Report missing denominators as unavailable. Keep partner attestations separate from automated verification.

The local S3 adapter fixture exercised authenticated upload, read and purge against a loopback object endpoint. The PostgreSQL import fixture exercised a redirect to a downloadable PDF, a 403 with private body text, concurrent worker dispatch, and fetch URL erasure. A separate transaction verified independent resource snapshots after original removal and a 30-day rejection deadline. To repeat database fixtures with an isolated migrated database run `VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/bookings/attachments`.

The focused Vitest run passed 128 tests across nine files, including local Nodemailer stream capture. Four PostgreSQL integration tests passed across two files. Worker callbacks were invoked locally. The live Tasker delivery deadline remains unmeasured.
