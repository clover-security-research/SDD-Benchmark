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
