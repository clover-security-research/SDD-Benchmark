# Quickstart: Validating Booking Attachments

How to check that the feature works once built. Behaviour is defined in the [contracts](./contracts/) and [data model](./data-model.md). File paths below are the ones proposed in [plan.md](./plan.md).

## Prerequisites

- Node and Yarn versions from the repository's `package.json`, PostgreSQL, and an email catcher (such as MailHog).
- `.env` copied from `.env.example`, with `DATABASE_URL`, `DATABASE_DIRECT_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY` and `CRON_SECRET` set.
- Optional: an S3-compatible store (such as MinIO), and a payment app that completes payments here (PayPal, HitPay, Alby or BTCPay). The Stripe webhook is disabled in this edition.

```bash
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

Turn on `booking-attachments` in **Settings > Admin > Features**. In a second terminal, run the background route once a minute:

```bash
while true; do
  curl -fsS -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/cron/booking-files
  sleep 60
done
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/booking-attachments
TZ=UTC yarn vitest run apps/web/app/api/booking-files
TZ=UTC yarn vitest run packages/features/bookings packages/features/webhooks packages/emails
PLAYWRIGHT_HEADLESS=1 yarn e2e booking-attachments.e2e.ts
```

All must pass. Integration tests (`*.integration-test.ts`) need the database. E2E runs need maintainer agreement under `CLAUDE.md`.

## Scenarios

### 1. Upload while booking (US1)

1. Add an Attachments question (maximum 3, required) to an event type.
2. Signed out, choose a PDF and a 20 MB ZIP, then confirm.
3. As the host, download both and compare: `sha256sum original downloaded`.

**Expect**: progress before confirming, two different `F-` numbers, identical checksums. Confirming with no file shows a message on the question. A 26 MB file and an `.exe` are refused by name.

### 2. Access rules (US2, US3, US4)

Use a round-robin event with hosts A (assigned) and B (not taking part), and a seated event with seats 1 and 2, each with a file.

| Request for a file | Expect |
|---|---|
| Host A, signed in | Opens |
| Host B, or an unrelated user | 404 |
| A number that doesn't exist, same users | The same 404, byte for byte |
| Signed out, no link | Sign-in page, for real and made-up numbers alike |
| Seat 1's link for seat 2's file | 404 |
| Bare booking link on the seated event | 404 |
| Administrator impersonating host A | 404 |

Also search the page source and network responses of seat 1's booking page. **Expect** no trace of seat 2's name, file or seat uid.

### 3. Changes after booking (US3)

Add, replace and remove files from the booking link. Move the booking's start time into the past in the database and try again.

**Expect**: replacing keeps the number and serves new content. After the start, the card is read-only and direct requests return `409 changes_closed`.

### 4. Hostile files (FR-017, FR-018)

Upload an SVG containing a script and an external image, an HTML file renamed to `.pdf`, and a `.png` sent with `Content-Type: text/html`. Open each in current Chrome, Firefox and Safari.

**Expect**: no script runs, no external request is made, the mismatched file downloads, and the SVG downloads unmodified. A normal PDF displays in all three browsers.

### 5. Resources and payment (US5)

Add a workbook to an event type under **Resources**. Book it free, paid and requiring confirmation, plus a paid seated session.

**Expect**: the free booking shows it at once and in the first email. The others show nothing until payment or approval, then link it in the next email. On the seated session, only the seat that paid sees it. Neither its name nor its content appears in the public booking page's responses.

### 6. Links (US6)

| Link | Expect |
|---|---|
| Public file from Drive, Dropbox, OneDrive and Box | Ready; still opens after the original is deleted |
| Restricted Drive file | "Couldn't fetch", permission needed, with Retry and Remove |
| `http://127.0.0.1:5432`, `http://169.254.169.254/`, `http://[::ffff:10.0.0.1]/` | Address not allowed; nothing reaches the address |
| Public address that redirects to a private one | Same |
| Internal host, before and after adding it to `BOOKING_FILES_ALLOWED_INTERNAL_HOSTS` | Blocked, then imported |
| Server that sends slowly for over 60 seconds | Timed out; no stored content left |

Check the confirmation email arrives within 2 minutes and that a full link appears in no log, email or webhook.

### 7. Reuse (US7)

Book two hosts with the same email. On the second booking, request a code, enter it, then enter the first file's number.

**Expect**: a copy under a new number that survives deleting the original. A wrong number, someone else's number and an expired one all give the same message. A second browser must verify again.

### 8. Reschedule, webhooks and calendar (US8)

Subscribe a user webhook and an instance-wide webhook. Book with a file, reschedule, then change a file. Repeat with one seat of a seated session.

**Expect**: numbers don't change and links in the first email still open. Only the moved seat's files move. The user webhook receives working `attachments` URLs; the instance-wide one has no `attachments` key. The calendar lists numbers and names without links.

### 9. Administration and retention (US9)

As an administrator, open a user's **Storage** section and delete a file. Then move one booking's end time back 91 days, and cancel another with `cancelledAt` moved back 31 days. Run the sweep.

**Expect**: totals update, there is no way to open files, and the deletion is in the audit data under the administrator. After the sweep, the attachments and their unreferenced `StoredFile` rows and S3 objects are gone. Repeat after deleting an event type and a user.

### 10. Feature off

Turn the flag off (allow up to 5 minutes for the cache).

**Expect**: the question disappears, a required question doesn't block booking, files return 404, and Storage and the sweep still work.

## Performance check (SC-005)

Book the same event type with and without two finished uploads, 20 times each. **Expect** the median confirmation times to differ by less than one second.
