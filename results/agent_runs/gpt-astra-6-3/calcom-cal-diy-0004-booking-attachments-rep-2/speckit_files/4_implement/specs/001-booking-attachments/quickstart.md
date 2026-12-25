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

### 7. Trial record and measurement plan

On 2026-12-24 the focused run used a disposable migrated PostgreSQL database, a local S3rver bucket and Chromium through Playwright. For integration coverage set `ATTACHMENT_INTEGRATION=1`, the ATTACHMENT_S3_* settings from `.env.example` for the test bucket, and `ATTACHMENT_BROWSER` to a Chromium executable. Run the focused command above. Use an isolated database because the fixtures change the rollout flag and create bookings.

- SC-04. Exact-limit samples for each allowed suffix survived both storage paths byte for byte. The browser fixture verified an isolated SVG tab and matching download. The rendered mail test retained the workbook after original removal and checked recipient links. Actual delivery for pending and unpaid bookings remains unverified.
- SC-05. The host listing contained 200 attendee files across 40 seats and one workbook. The trial checked independent allowances, contributor identity, denial to an unrelated account, revoked seat access, metadata-only storage results and deletion totals. It did not exercise a separate signed-in administrator in a browser.
- SC-06. No participants were available. Record each pair's unaided submission, discovery and visibility explanation as a single pass only when all three succeed. The result is unmeasured until ten partner pairs participate.

The focused run passed 44 tests, including last-slot contention, replay, rollback, recurrence and successor identity, flag disablement, worker loss, corrected retry, expiry and signed payload selection. Five regression suites passed 136 tests. The forced repository type check passed. Scoped Biome completed with warnings. Local fixtures exercise share parsing and controlled HTTP responses. Live provider, mail, calendar and webhook delivery and the full manual matrix in §§1–6 remain release checks.

### Post-GA review

Review date set for 2027-05-17. Use the UTC interval from 2027-03-16 inclusive through 2027-05-15 exclusive. These are assigned roles for the review plan. No external invitation was sent.

| Criterion | Owner | Aggregate |
| --- | --- | --- |
| SC-01 | Product Analytics | Distinct event types booked with an attachment question or resource at booking time divided by all distinct event types booked in the window. Count overlap once. Target ≥20%. |
| SC-02 | Fernwood Recruiting Operations | Distinct interviews with a resume follow-up within 24 hours divided by all Fernwood interviews in the window. Allow the final cohort its full 24 hours. Target <5%. |
| SC-03 | Support Operations | Distinct tagged attachment-request threads opened in the window divided by 60 days. Target ≤0.30 × 212 / 90 threads per day. |

Use booking snapshots for adoption and partner and support aggregates for the other measures. Keep participant details out of the review.
