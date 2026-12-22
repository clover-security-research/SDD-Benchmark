# Quickstart — Validate Booking Attachments

Run after implementation from the repository root against a disposable PostgreSQL database. Install the Node/Yarn toolchain used by the checkout. Set up local email capture such as MailHog, a test calendar and a signed webhook receiver. Configure an authenticated task runner with a deadline-aware worker and daily cleanup. For S3 validation provide a private test bucket and credentials. Keep test data synthetic.

```bash
cp -n .env.example .env
yarn install --immutable
yarn workspace @calcom/prisma db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Configure the database, mail and scheduler in local environment settings before deploying the migration. Enable the flag for a test owner and set up personal, team, seated, recurring, pending and paid test event types. Use both built-in and private S3-compatible storage on separate runs.

| Scenario | Action and expected result |
|---|---|
| Stage and confirm | Configure a required question with limit 3. Select a file and observe immediate progress. Submit with no accepted input, then with a valid stage. Force a booking rejection before commit and retry. The same stage succeeds once and a repeated submission introduces no duplicates. |
| Byte fidelity | Upload fixtures for every FR-002 format using both backends. Download and compare SHA-256 against originals using `sha256sum`. Repeat for resource snapshots and reuse. SVG opens as a download, and safe supported files open inline. |
| Import and first mail | Use valid provider shares, a test direct link and an explicitly permitted internal service. Exercise invalid extension, oversized response, blocked redirect and stalled response fixtures. Booking succeeds, link states settle, first mail waits at most 90 seconds for attachments and includes ready resources on pending and paid flows. |
| Booking variants | Book all configured event types with an upload. Run a recurring booking and confirm separate file numbers per occurrence. Reschedule ordinary and seated bookings, including a seat split, and verify file numbers and owners follow their booking/seat and retain the new expiry. |
| Isolation and edits | Fill 40 seats with five files each. Verify host count 200 plus any resources, and each seat only sees five plus resources. Check unrelated login/link, file-number-only access and admin-only read denial. Before start replace with stable number, race edits at the limit and verify failed replacement keeps original bytes. After start, cancellation and rejection verify attendee read-only access. |
| Reuse and resources | Reuse a ready attendee file across hosts after completing the code challenge, then remove the original. Verify an independent copy and a new number. Remove an event type resource and verify past bookings and pending/paid first emails retain their copies. |
| Delivery | Capture created, rescheduled and changed signed events and verify signature, scoped links and ready list. Revoke subscriber access and retry its prior link. Compare recipient email contents and shared calendar contents, then check supported calendar refresh after edit. |
| Admin, retention and rollout | Check totals and cleanup-only metadata in Storage as a nonparticipant admin. Delete and confirm updated totals and audit. Seed staged, ended and terminal fixtures just before and after their deadlines, invoke daily cleanup and confirm expected removals and preserves. Disable the flag and check disabled surfaces and continuing cleanup. |

Use the targeted test files introduced during implementation with the repository commands:

```bash
yarn test booking-attachments
VITEST_MODE=integration yarn test booking-attachments
yarn type-check:ci --force
```

Run the targeted attachment Playwright spec using `yarn e2e <spec-path>` when authorized. Acceptance timing is measured from booking commit to first-email dispatch in local mail capture. Review [authorization and delivery](contracts/booking-attachments.md) and [lifecycle rules](data-model.md) for expected results. Production adoption, Fernwood follow-up and support-thread targets are rollout measurements.


## Rollout

On 9 February 2027, keep the global Booking Attachments flag disabled and assign `booking-attachments` to the design-partner teams or owner accounts. On 16 March 2027, set the global flag to enabled in the admin feature settings. A scoped disable takes precedence over the default. Setting `BOOKING_ATTACHMENTS_ENABLED=false` disables all attachment surfaces and leaves cleanup active.

Run `node scripts/booking-attachment-worker.mjs` alongside the web app with `CRON_SECRET` and, if needed, `BOOKING_ATTACHMENT_WORKER_URL`. The email and import routes have independent polling loops. Keep the email route available when import or calendar workers are busy. Schedule `/api/cron/booking-attachments` daily. Select **Booking attachments changed** and set a signing secret on the scoped webhook subscription to opt into signed attachment lists.

`bookingAttachmentAdoption` reports the 60-day active event type count and adoption, bookings with ready files, resource downloads, and link import successes and median duration by domain. For SC-002 use Fernwood's interview follow-up counts at day 60. For SC-003 compare attachment-tagged support threads per day to the stated baseline over the GA measurement window.

## Local implementation verification

- Applied both migrations to a fresh PostgreSQL 16 database and generated the Prisma client. The storage suite used PostgreSQL and a private S3-compatible fixture bucket to compare SHA-256 hashes across all supported extensions and independent copies.
- The integration suite covered failed stage claim rollback, concurrent adds at the configured limit, replacement under the same file number, 40 seats with five files each, verified cross-booking reuse, independent resource snapshots, blocked import redirects, signed custom payloads, revocation, and cleanup with the flag disabled.
- Exercised the running web app with personal, collective, round-robin, seated, recurring, pending, and mock-paid events. The smoke checks included initial and joined seat isolation, ordinary reschedule, a seated split, stable attachment numbering, and a separately issued ordinary-attendee credential.
- MailDev captured ready resources in pending and awaiting-payment messages. With a deliberately held import, the first-email worker began dispatch 89.55 seconds into the original 90-second window. The import was still pending at dispatch. The recorded deadline stayed fixed across worker attempts.
- A local receiver verified the HMAC on a created event and the empty attachment list emitted after removal. A Radicale CalDAV fixture received the shared file description and the calendar refresh removed the description entry after deletion.
- Local tests used synthetic identities and a mock payment provider. Real hosted sharing links, payment settlement with an external provider, and rollout success metrics remain separate acceptance environments.
- The final verification passed all eight targeted unit tests, all nine attachment integration tests, Biome error-level checks, and `yarn type-check:ci --force`. Prisma's schema comparison returned an empty migration after the fresh database deploy.
