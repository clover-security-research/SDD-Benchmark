# Quickstart: Validating Booking Attachments

Run these after implementation to show that the feature works end to end. Expected behaviour is defined in the [contracts](./contracts/) and [data model](./data-model.md).

## Prerequisites

- PostgreSQL, Node and Yarn as described in `agents/rules/reference-local-dev.md`
- A local mail catcher, a webhook receiver you control, and a local file server
- Optional: an S3-compatible service such as MinIO; a non-Stripe payment sandbox (PayPal, HitPay, Alby or BTCPay)

## Setup

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate
yarn dev
```

Enable `booking-attachments` under Settings → Admin → Features. Keep the default `BOOKING_FILES_STORAGE=db` for the first pass.

Prepare fixtures: one file of each accepted type, a file just over 25 MB, `script.svg` containing a script, and `page.png` and `page.pdf` that are really HTML with a script.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run packages/features/bookings packages/emails packages/features/webhooks
PLAYWRIGHT_HEADLESS=1 yarn e2e booking-attachments
```

Database-backed `*.integration-test.ts` files need a running database. Expected: everything passes, with at least 80% coverage of new code.

## Scenarios

### 1. Attach while booking (US1; SC-004, SC-006, SC-008)

1. Add a required Attachments question, maximum 3. Submit without a file → refused on that question.
2. Attach a PDF, confirm, and open `/bookings` as the host → paperclip and count, and the file opens.
3. Download each fixture and compare with `sha256sum` → identical.
4. Open `script.svg`, `page.png` and `page.pdf` in Chrome, Firefox and Safari → no script runs.
5. Select the oversized file and an `.exe` → each refused with a reason, other answers kept.
6. Upload, then book a slot someone else has just taken → refused; choosing another slot works without uploading again.
7. Compare confirm times with and without uploaded files → difference of 1 second or less.

### 2. Change files afterwards (US2)

1. Through the booking link, add, replace and remove → a replaced file keeps its number.
2. Send several adds at once when one place is left → exactly one succeeds.
3. Interrupt a replacement → the earlier file still opens.
4. Move the booking's start into the past → changes return `CHANGES_CLOSED`; Open works.
5. Reschedule → same numbers, and links in the first email still open.

### 3. Resources (US3; SC-007)

1. Free event type: book → resource on the card and in the first email.
2. Requires confirmation: pending → absent and `404`; confirm → delivered; reject another → never available.
3. Paid event type with a supported provider: unpaid → absent and `404`; paid → delivered within 10 seconds. Do this in both orders when confirmation is also required.
4. Inspect the public page source and network responses → no resource names.
5. Remove a delivered resource as host, then trigger delivery again → it does not return.

Stripe cannot complete this scenario in the current codebase. See [plan.md](./plan.md#open-items-for-maintainers).

### 4. Seats (US4; SC-005)

1. Book seats A and B with different files. Open each seat link → only its own files and resources.
2. Search the page source and API responses for the other seat's name, email, file name and seat uid → absent.
3. Use A's link on B's file number, and the shared booking uid alone → `404`.
4. Pay for A only → resources open for A, not B.
5. Cancel A → A's link stops; the host still sees A's files.
6. Reschedule B → only B's files move.

Then run the automated access tests covering every cell of the [access matrix](./contracts/access-matrix.md).

### 5. Links (US5; SC-009)

1. Book with public links from the four providers → actual files attached.
2. Use a protected link → booking succeeds, "Couldn't fetch" with a reason. Retry and replace both work.
3. Run a local redirector to `127.0.0.1` and `169.254.169.254` → refused, and the target's log shows no request.
4. Use a host name whose DNS answer changes between lookups → never connects to the forbidden address.
5. Self-hosted: a file on a private-network address → attached.
6. Remove an entry while it is importing → it does not return.

### 6. Reuse (US6)

1. Request and enter the code, then a number from an earlier booking under the same email → copied under a new number.
2. Repeat without the code, with a wrong code six times, and from another browser → refused.
3. Enter a missing number, a deleted one and someone else's → identical answers.

### 7. Emails, calendars and webhooks (US7)

1. Compare host, attendee and seat emails → each lists only permitted files, and links work.
2. Check the shared seated calendar entry → resources only, no seat identifier.
3. Fetch every webhook `url` without cookies → bytes match. On a seated booking the link opens only that file.
4. Pause the import worker and book with a link → emails arrive at about 90 seconds, with the file marked as still being fetched. (An import itself stops at 60 seconds, so only a queued one lasts this long.) A booking without links is emailed at once.

### 8. Administration and retention (US8; SC-010, SC-011)

1. As an administrator, open the user's Storage panel → total and list, no Open or Download.
2. Request a file directly, and while impersonating the host → `404` both times.
3. Delete the largest file → total drops, audit names the administrator.
4. Set old booking end and cancellation dates in a test database, then call the retention route twice:

```bash
curl -H "Authorization: Bearer $CRON_SECRET" \
  http://localhost:3000/api/cron/booking-attachments-retention
```

Expected: listings and contents gone; second run changes nothing. Delete a booking, event type and user with files → no unreferenced blobs remain after the run.

### 9. Operations

1. Turn the flag off → question, tab, card and links disappear, bookings with a required question succeed, and retention still works.
2. Repeat scenarios 1, 2 and 8 with `BOOKING_FILES_STORAGE=s3` and a private bucket → same results.
3. Search all logs for file names, codes, uids and pasted link paths → none.
4. Complete the attendee and host flows using only a keyboard, then with a screen reader.
