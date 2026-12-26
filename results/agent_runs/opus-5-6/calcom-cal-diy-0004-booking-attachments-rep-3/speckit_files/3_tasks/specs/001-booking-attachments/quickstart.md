# Quickstart: Validating Booking Attachments

Shows the feature working end to end once built. Details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

Docker, Node and Yarn as in the repository README, and `.env` with `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`, `DATABASE_URL`, `DATABASE_DIRECT_URL` and `CRON_API_KEY`.

```bash
yarn
yarn workspace @calcom/prisma db-setup                    # database, migrations, seed users
docker compose -f packages/emails/docker-compose.yml up -d  # mail at http://localhost:8025
yarn dev                                                  # http://localhost:3000
```

Turn on `booking-attachments` in Settings → Admin → Features. Sign in as `pro` (password `pro`) to host. Use a private window as the attendee.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run packages/features/bookings packages/emails packages/features/webhooks
yarn e2e booking-attachments.e2e.ts
yarn e2e booking-seats.e2e.ts reschedule.e2e.ts booking-duplicate-api-calls.e2e.ts
```

Expected: all pass. The last line guards existing behaviour the feature touches.

## 1. Attach while booking (US1)

1. Add an Attachments question to an event type: required, 3 files.
2. As the attendee, submit with no file. **Expected**: an error on the question and no booking.
3. Try an `.exe`, a file over 25 MB and a fourth file. **Expected**: each refused with a reason; other answers kept.
4. Attach a PDF and an SVG and confirm. **Expected**: the host's list shows a paperclip and 2; details show number, name, size and sender.
5. As the host, download both and compare:

```bash
sha256sum original.pdf downloaded.pdf
```

**Expected**: identical.

6. Open an SVG containing `<script>` and an external image. **Expected**: a picture; no script, no outside request.
7. Request the file with no session, then as another user, then with a number that does not exist:

```bash
curl -i http://localhost:3000/api/booking-files/1
curl -i http://localhost:3000/api/booking-files/99999999
```

**Expected**: identical 404 responses.

## 2. Change files after booking (US2)

1. Through the booking link, add, replace and remove a file. **Expected**: the replacement keeps its number, and the old contents are gone at once.
2. Use another booking's UID as the key. **Expected**: 404.
3. Repeat on a started and on a cancelled booking. **Expected**: changes refused; opening still works.
4. As the host, remove a file. **Expected**: it goes from both views and appears in the booking's history.

## 3. Seats (US3)

1. On an event with seats that **shows attendees**, book seats A and B with one file each.
2. Open A's link and inspect the page data and network responses. **Expected**: nothing from B's file, and B's seat reference appears nowhere.
3. Request B's file with A's key, and with the plain booking UID. **Expected**: 404 for both.
4. As the host. **Expected**: both files, with who sent each.
5. Cancel seat B. **Expected**: B's link opens nothing; the host still can.
6. Move A to an empty session, then to an occupied one. **Expected**: same numbers, and links in A's first email still open.

## 4. Resources (US4)

1. Add a workbook in the Resources tab and view the public page's source and data. **Expected**: no trace of it.
2. Book a free event. **Expected**: on the card and in the email at once.
3. Book an event that requires confirmation. **Expected**: nothing until accepted; nothing if rejected.
4. Book a paid event using a payment app that completes in this edition (not Stripe). **Expected**: nothing until paid, even if the host confirms first.
5. On a paid seated event, pay for the first seat only. **Expected**: the second seat receives nothing.

## 5. Emails, calendar, webhooks (US5)

1. Subscribe a local receiver to created, rescheduled and attachments-changed, then book, add a file and reschedule. **Expected**: payloads as in [notifications.md](./contracts/notifications.md).
2. `curl` a payload's `url` without a session. **Expected**: the file.
3. Check both emails in Mailhog. **Expected**: the attendee's link has their key; the host's has none.
4. Check the calendar event. **Expected**: numbers and names, no links; on a seated event, resources only.

## 6. Links (US6)

1. Book with a public Drive link. **Expected**: the booking confirms at once, the file follows, and it still opens after the original is deleted.
2. Use a restricted link. **Expected**: "Couldn't fetch" with our explanation and "Try again"; the sign-in page is not stored.
3. Use `http://127.0.0.1:3000`, `http://169.254.169.254/`, a private address, and a public address that redirects to one. **Expected**: one generic message, and no connection at the target.
4. List an internal host in `BOOKING_FILES_ALLOWED_INTERNAL_HOSTS`, restart and retry. **Expected**: imported.
5. Use a server that never finishes. **Expected**: failure at 60 seconds; emails within 90 seconds, or up to about a minute later if the fallback task has to send them.

## 7. Reuse (US7)

1. On a second host's booking under the same email, request a code and enter the number. **Expected**: a copy under a new number.
2. Reuse the code; then try an unknown number, a resource and another person's file. **Expected**: the code is refused, and the other three answers are identical.
3. Replace the original. **Expected**: the copy is unchanged.

## 8. Administration (US8)

1. As an administrator, open the user's edit page. **Expected**: totals and files with Delete only.
2. Request a file directly, then impersonate the host and try again, with and without the booking's key. **Expected**: 404 every time.
3. Delete a file. **Expected**: gone from the booking and recorded in its history.

## 9. Retention, flag and storage

```bash
curl -X POST "http://localhost:3000/api/cron/booking-files-cleanup?apiKey=$CRON_API_KEY"
```

1. Set a test booking's end time to 91 days ago and run it. **Expected**: the entry, blob and chunks are gone, and the history shows the system.
2. Cancel a booking, run it, set `terminalAt` to 31 days ago and run it again. **Expected**: deleted.
3. Turn the flag off. **Expected**: question, card and tab gone; a required question does not block; files give 404. Turn it on. **Expected**: access returns.
4. Set `BOOKING_FILES_STORAGE=s3` with a local MinIO bucket and repeat sections 1–3. **Expected**: same results; the bucket is not publicly readable.
