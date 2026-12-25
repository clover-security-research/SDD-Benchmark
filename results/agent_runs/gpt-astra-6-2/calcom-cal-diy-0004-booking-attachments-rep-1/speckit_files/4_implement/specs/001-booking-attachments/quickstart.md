# Booking attachments validation guide

Use after implementation in a disposable checkout and PostgreSQL database. Use two organizers, an assigned team host, two unrelated attendees, an admin outside the booking, and separate browser profiles. Prepare a small sample of each FR-002 extension, including an SVG. Keep the original bytes for comparison.

## Local setup

Use the repository Node version and Corepack/Yarn. On a fresh checkout copy `.env.example` to `.env`, set DATABASE_URL and DATABASE_DIRECT_URL for the test DB, set NEXTAUTH_SECRET and CALENDSO_ENCRYPTION_KEY, and configure test SMTP to localhost:1025. From the repository root run:

```sh
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
docker compose -f packages/emails/docker-compose.yml up -d
yarn dev
```

Enable Booking Attachments in Settings → Admin → Flags. Use the database backend first. Run the implemented task consumer and cleanup scheduler using the instance's cron credentials. Open MailHog on localhost:8025. Configure a signed test subscription for all three events in the [contract](contracts/attachments.md). Provide a controlled HTTP fixture for redirects, delays and permission responses and shareable files on the four supported providers.

## Acceptance runs

| Flow | Actions and expected result |
| --- | --- |
| Resume handoff | Set a required one-file question. Confirm with no answer, then select a resume and watch staging finish. Only the latter confirms. Open as organizer and assigned host and download. Run `cmp original.pdf downloaded.pdf`. Repeat for every extension, mixed case, exact byte ceiling, one byte over and a disallowed extension, across device, import and resource entry points. Open SVG in a new tab and verify application privileges are unavailable. |
| Stage ownership | Stage in profile A and attempt confirmation from B with A's stage ID. Expect denial. Retry A's successful confirmation and inspect one copy. Force a booking rollback and check no partial inventory. Advance the clock 24 hours, run cleanup and confirm an abandoned stage is unavailable. |
| Link import | Submit each share provider and a redirecting Nextcloud download. Remove the source after success and compare the saved bytes. Test a policy-denied redirect, operator-permitted internal host, permission page, timeout and oversize stream. Booking survives failure, safe status appears, and correcting the link fills the same slot. Failed replacement leaves the prior bytes readable. |
| Team, seats and instant | Exercise personal, collective, round-robin and instant-event booking entry points. For a 40-seat event submit five files from each seat. Expect 200 distinct numbers, correct uploader attribution and one shared resource set. A sixth entry for a seat fails. A seat link sees the entire inventory. |
| Resource delivery | Owner adds workbook. Check as an assigned non-owner and an unbooked visitor that masters are inaccessible. Make paid and requires-confirmation bookings. Before payment or acceptance inspect first host and attendee mail for workbook links. With slow/queued imports verify delivery releases by the 90-second gate; later ready files appear in the card. Replace/delete master and compare earlier booking bytes. |
| Reuse and edits | Present a source number, matching email and source-attendee proof on another host's form. Expect a fresh number. Negative cases include another seat's credential, typed email alone, unrelated booking link, removed or expired source. Replace a live copy (same number), remove its source and confirm independent readability. At start verify attendee writes close and reads continue. |
| Communications | Observe signed create, change and reschedule deliveries. Verify signatures with the configured secret, fields and URLs against the contract. Check add, replace, reuse, completed import and remove. Reschedule mail shows the current inventory and calendar/conference descriptions contain numbers and names only. Previously issued links to a removed copy fail. |
| Retention and admin | Create a series, reschedule one occurrence, cancel another and reject a separate booking. Advance a test clock across end + 90 days and action + 30 days. Check reads at each boundary, run cleanup twice, and verify other occurrences and masters survive. In the admin user editor verify user scope, metadata, denied contents and totals before/after Delete. Shared bytes are reclaimed only on last release. Inspect activity and redacted import metrics. |
| Storage parity | Repeat byte comparison, failed replacement, removal and reclamation against a private test S3 bucket with configured region, endpoint and credentials. Switch write backend and reopen an older copy. Existing bookings without files still render and book normally. |

## Automated checks

Run `yarn type-check:ci --force` and Biome on changed code. Use the planned attachment test filenames below when the implementation supplies them. The existing seat integration regression can be run separately.

```sh
TZ=UTC yarn test booking-attachments.test.ts
TZ=UTC VITEST_MODE=integration yarn test booking-attachments.integration-test.ts
TZ=UTC VITEST_MODE=integration yarn test createNewSeat.integration-test.ts
yarn e2e booking-attachments.e2e.ts
```

Use the existing Playwright fixtures in `apps/web/playwright/fixtures/` for event types, users and bookings. Control time and transport in integration tests for reproducible deadline and retry assertions. Use the acceptance runs above for provider interoperability and first-message checks.

## Day-60 measurement

Use the 60 UTC days following GA. Divide adopted active event types by all active event types from attachmentMetrics for SC-001. Report the count of bookings with files alongside that percentage. For SC-002, ask Fernwood for interview bookings and interviews with a resume follow-up within 24 hours. Divide the second count by the first and compare with the 31% baseline and <5% target. For SC-003, divide support's attachment-tagged thread count by 60 and compare with 0.30 × 212/90 threads per day. Report authorized resource downloads and terminal import counts and median duration by domain from the same observation period.

## Implementation verification

The focused ingress tests passed for all 17 extensions, including mixed-case names, 25,000,000-byte files, 25,000,001-byte files, and an interrupted stream. The PostgreSQL integration suite passed with both database storage and a local private S3-compatible fixture. The five existing concurrent seat-booking regression tests also passed. Playwright exercised the anonymous staging endpoint against a running Next.js instance and checked the HTTP-only cookie, returned metadata, and extension rejection.

| Criterion | Observed result |
| --- | --- |
| SC-004 | The ingress tests recovered the original bytes for all supported extensions. The private content handler returned the original SVG bytes with sandbox and nosniff headers on both backends. |
| SC-005 | A single seat link paginated 200 distinct references from 40 attendees, with five submissions per attendee. A different browser session could not claim the first upload. |
| SC-006 | The awaiting-payment attendee template and pending-confirmation organizer template both rendered the workbook link. Admin deletion reduced logical usage, immediately revoked the booking copy and retained independently referenced bytes. The admin projection contains only number, name, byte count and booking date. |


The integration tests exercised redirected imports, permission HTML, a denied redirect, timeout, simultaneous workers, unsuccessful replacement, mailbox-independent source proof, cross-host reuse, start-time enforcement, recurring transfer, cancellation and rejection deadlines, expired-stage cleanup, first-mail gate release, signed webhook ordering, duplicate deliveries and rollout overrides. Provider-specific share URLs were verified with fixtures. Live third-party accounts, payment processing and SMTP delivery were outside the test environment.

The default Next.js production build completed and generated 91 static pages. The staging Playwright test passed against the production server. All nine CI type-check tasks passed.
