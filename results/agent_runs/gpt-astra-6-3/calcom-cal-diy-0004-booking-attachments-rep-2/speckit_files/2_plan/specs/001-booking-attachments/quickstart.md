# Booking attachments validation

Run after implementation in a disposable checkout with repository Node and Yarn versions, configured development environment, PostgreSQL, mail capture, test calendar and signed webhook receiver. Start the planned continuous attachment worker alongside web and enable daily cron. Use two organizers, an assigned host, two attendees and an unrelated admin. Enable booking-attachments in Admin → Flags.

From repository root, after configuring the test database, run

```sh
yarn install --immutable
yarn db-deploy
yarn prisma generate
TZ=UTC yarn test packages/features/bookings/attachments
yarn type-check:ci --force
yarn dev
```

Use the [contracts](contracts/attachments.md) for expected responses and [model](data-model.md) for deadlines. Repeat storage checks with a private S3-compatible test bucket. Use controlled clocks and HTTP fixtures for failures.

1. Configure a required two-slot question. Select a PDF and submit a shared link. Check one immediate byte upload, blocked submission while uploading and one claim. Remove the remote original after success. Compare both downloads using `cmp original downloaded`. Repeat for every allowed suffix including mixed case and exact limit. Reject limit + 1, unknown extensions, empty required fields and disabled links. Open an inert SVG fixture and verify sandbox headers and new tab.
2. Exercise Drive, Dropbox, OneDrive short and full shares, Box, Nextcloud and direct links. Simulate restricted responses, disallowed redirects, permitted internal destinations, oversized chunked transfers and timeouts. Expect safe failure by 60 seconds from start, intact booking, reserved slot and successful corrected retry. Delete during fetch and verify no resurrection. Inspect logs for absent sharing secrets.
3. Book paid and approval events with only a workbook. Verify access starts at creation and first mail includes it before payment or approval. Remove original and compare old and new bookings. Delay imports past 90 seconds from creation and verify first mail releases once, then late success updates calendar and signed change payload. Check empty lists, recipient scopes and provider descriptions.
4. Race two submissions for one remaining slot. Expect one winner. Repeat with 40 seats and five files each. Locate 200 by contributor. Check cross-seat edits, failed and successful replacements, stable numbers, start boundary and host removal. Deny unrelated sessions, wrong links and number-only reads. Repeat basic booking on personal, collective and round-robin events.
5. Reuse across organizers with normalized matching email. Compare wrong email and missing source denials. Remove source, reschedule and verify surviving number, new cutoff, email and webhook. Check separate recurrence copies and seat moves. Replay creation and simulate rollback, expired and foreign stages. Expect no extra copies or leaked files.
6. Compare admin totals before and after deletion. Confirm metadata-only access and immediate revocation. Advance through 24-hour staging, 90-day post-end and 30-day cancellation/rejection deadlines. Confirm edits stop at decision, reads expire before sweep and repeated cleanup preserves independent copies. Disable flag and verify existing reads and cleanup. Check actor history and metrics.
7. For SC-01–03 measure the first 60 GA days. Target ≥20% of distinct event types booked in-window using questions or resources, <5% of Fernwood interviews with resume follow-up within 24 hours using partner records, and ≤30% of 212/90 support threads per day using support tags. For SC-04–06 require all format and workbook checks, the full seat trial and at least nine of ten unaided pairs completing submission and discovery and explaining visibility.
