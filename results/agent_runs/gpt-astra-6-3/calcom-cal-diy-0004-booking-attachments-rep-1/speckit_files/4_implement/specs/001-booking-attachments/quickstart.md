# Booking attachments validation

Run after implementation in an isolated checkout with repository-compatible Node, Corepack, disposable PostgreSQL, test mail capture, a signed webhook receiver and Tasker cron or worker. Use local test accounts for owner, assigned host, unrelated admin and two attendees with separate browser profiles. Configure database URLs, auth/encryption secrets, mail and cron from .env.example before deployment.

```bash
corepack enable
yarn install --immutable
test -f .env || cp .env.example .env
# Configure the isolated environment before continuing.
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In a second terminal run the planned focused tests and type checks. Run browser coverage with repository approval and Playwright browsers installed.

```bash
TZ=UTC yarn test --run packages/features/bookings/attachments
yarn type-check:ci --force
yarn e2e booking-attachments
```

Use [contracts](contracts/attachments.md) for expected fields and scopes and [data model](data-model.md) for deadlines. Enable booking-attachments in Admin Flags.

1. Create a required two-file question and an owner workbook. Inspect public HTML and network responses for absence of workbook metadata. Try empty confirmation, disabled links, unsupported extension and exact-cap and cap-plus-one TXT files. Confirm immediate progress and server rejection. Book with a signed PDF, compare original and downloads with `cmp original.pdf downloaded.pdf`. Repeat for every allowed extension and mixed case. Open SVG and verify no script execution or application access.
2. Replay confirmation, submit foreign and expired stages, force rollback and race two additions for the final slot. Expect one claim, no failed-booking access and no overflow. Advance time 24 hours and run cleanup. Check unclaimed bytes disappear.
3. Book resource-only paid and approval events. Verify pending access and first mail before approval/payment. Remove template and compare old and new bookings. Repeat across personal, collective, round-robin, instant and recurring events. Delete one occurrence copy and check siblings.
4. Test each named provider, short shares and ordinary redirected links using controlled fixtures. Delete source after success. Simulate denied destination on redirect, oversized stream, permission HTML, 403 and timeout. All bookings stand, attempts stop within 60 seconds and mail incurs at most 90 seconds import delay. Check safe errors and redacted logs. Correct and retry, then remove during fetch and verify no resurrection.
5. Fill 40 seats with five files each. Host sees 200 submissions plus shared resources. Check two seat profiles, mismatched direct links, guessed numbers, unrelated host and admin for uniform denial outside scope. Compare ordinary shared access. Verify first and reschedule mail, calendar, conferencing and signed payloads against their respective projections.
6. Reuse across hosts with verified mailbox. Reject wrong mailbox, replay and resource reuse. Verify new number, independent bytes, stable replacement number and preservation on failure. Inspect history and signed change lists after each mutation. Reschedule including a seat move, advance past original then current start and check cutoff. Host removal still succeeds.
7. Compare Storage totals across two organized bookings. Delete as admin and check totals, old links and independent copies. Disable flag and verify existing reads but no collection. Advance clock across end +90 days and cancellation/rejection +30 days, run daily sweep twice and verify revocation, idempotence and template survival. Repeat storage checks with external adapter.
8. Record trial results for SC-004–006 including unaided first-email discovery by at least 9/10 newcomers. At GA +60 days compare adoption against 20%, Fernwood one-day requests against <5% and daily support volume against ≤63.6 from baseline 212. Validate metric counts against fixtures before rollout.

## Implementation and rollout record — 2026-12-24

- Enable the partner default with `BOOKING_ATTACHMENTS_PARTNER=1` from **2027-02-09 UTC**. The general default changes on **2027-03-16 UTC**. An administrator's explicit Flags setting wins. Disable collection there to roll back while keeping existing file access, removal, in-flight work and cleanup available.
- Apply the single additive `booking_attachments` migration. It includes the trigger enum, templates, challenge records and lifecycle triggers. No booking backfill is required.
- File questions use a versioned per-event FileConfig record and a dedicated editor beside Booking Questions. This keeps private answers out of generic responses and Routing Forms. Use the editor's Save button before adding resources. The browser sends raw uploads to the App Router. The booking endpoints consume the separate envelope before calling the regular or recurring service.
- Schedule authenticated GET requests to `/api/cron/booking-attachments` every minute with `Authorization: Bearer $CRON_SECRET`. Tasker accepts only the import ID. Polling recovers incomplete imports, dispatches changes, sweeps expired content and moves sealed objects to the configured private S3 bucket. Keep previous backend credentials available for old reads. The default PostgreSQL store needs no external setup.
- For database-backed tests, set `ATTACHMENT_TEST_DATABASE_URL` and `DATABASE_URL` to the **same disposable local PostgreSQL database**. Tests create synthetic users and enable the feature. Run `TZ=UTC yarn vitest run packages/features/bookings/attachments` and the two targeted Playwright files against a web server using that database.

### Local verification

The migration applied to a second PostgreSQL database initialized with the original schema. Prisma reported an empty schema diff afterward. Nineteen focused tests passed, covering the exact decimal limit and overflow, transactional claims, recurring isolation, moves, cancellation, cleanup, role checks, replacement, proof replay, resource snapshots, storage totals, signed removal, HTML escaping, local redirects and a signed S3-compatible HTTP fixture. A synthetic 40-seat session had 200 ready files. Each attendee saw five. The Chromium and API checks cover staging, scoped download, removal, SVG sandboxing, public omission and pending resource access.

### Partner evidence and scheduled review

| Criterion | Evidence and next measurement |
|---|---|
| SC-004 | Automated extension acceptance, PDF byte comparison and full-session isolation passed. Partner round trips for all formats remain unobserved. |
| SC-005 | No first-time participants were available. At the partner trial, record unaided discovery and successful Open out of ten, plus whether participants knew where to look. The threshold is nine. |
| SC-006 | Local delayed work is independent of booking commit. Controlled redirected imports and failed replacement passed. Real mail delivery timing and provider availability still need partner measurement. |
| SC-001–003 | Review on **2027-05-15 UTC**, covering the first 60 days after GA. Compare distinct event adoption with 20%, Fernwood 24-hour requests with 5% and mean daily support threads with 63.6. Record denominators and source reporting windows. No production data was available at implementation time. |

The S3 fixture checks request signing and byte preservation locally. It does not establish production throughput, queue lag or cleanup latency. Measure these with the deployment's object store, cron schedule, provider accounts and mail transport before rollout.
