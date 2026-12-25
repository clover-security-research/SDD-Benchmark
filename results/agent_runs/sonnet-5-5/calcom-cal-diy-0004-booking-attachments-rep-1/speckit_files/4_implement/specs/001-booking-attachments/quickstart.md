# Quickstart: validating Booking Attachments

Validation guide only; implementation lives in `tasks.md`. Contracts: [contracts/](./contracts/),
model: [data-model.md](./data-model.md).

## Prerequisites

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate        # applies the booking-attachments migrations
```

Enable the flag as an administrator (Settings → Admin → Flags → `booking-attachments`), or set
`enabled = true` for the `Feature` row. Optional env: `BOOKING_ATTACHMENTS_MAX_FILE_BYTES` (default 25 MB),
`BOOKING_ATTACHMENTS_STORAGE` (`database` default | `s3`), `BOOKING_ATTACHMENTS_ALLOWED_LINK_HOSTS`.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-attachments packages/lib/ssrfSafeFetch.test.ts
```

Expected: all pass; coverage on new code ≥ 80%.

## Manual scenarios (map to spec stories)

1. **Attach on booking (US1, SC-002)**: Add an Attachments question (max 3) to an event type. Book anonymously with a PDF.
   Host opens the booking: the PDF's checksum equals the original (`sha256sum`).
2. **Limits and types (US1 AC2/6)**: A 4th file is refused; `.exe`, empty and oversize files are refused before booking.
3. **Link import (US2)**: Book with a public file URL; the stored copy appears. Book with a 404 URL; the booking exists and the
   entry shows "Couldn't fetch".
4. **SSRF (SC-008)**: Submit `http://127.0.0.1:…`, `http://169.254.169.254/…`, a hostname resolving to `10.x`, and a redirect to a
   private address. None are fetched; each shows a safe reason. Add the host to `BOOKING_ATTACHMENTS_ALLOWED_LINK_HOSTS`:
   a private host becomes fetchable; the metadata address never does.
5. **Access (SC-007)**: As admin (not a host), as a team host not on the booking, with a bare file number, and as seat B
   against seat A's file: every request returns the same 404. Host and booking-link holder succeed.
6. **Hostile content (SC-009)**: Upload an SVG containing `<script>` and a `.pdf` declared `text/html`. Open each: no script
   runs; headers include `nosniff` and the sandbox CSP.
7. **Edit window (US3)**: Replace keeps the F-number. After the start time Add/Replace/Remove are refused.
8. **Seats (US7)**: Two seats attach files; host sees both; each attendee sees only their own plus resources. Cancel one seat:
   only its files disappear.
9. **Resources (US5)**: Upload a resource, book; the copy has its own F-number; a non-booker cannot reach it.
10. **Notifications (US8)**: Emails, calendar description and `BOOKING_CREATED`/`BOOKING_ATTACHMENTS_CHANGED` webhooks list the
    same files. A file named `<b>x</b>\nBcc: a@b.c` renders as plain text.
11. **Reuse (US6)**: Reuse by number plus earlier booking link works; number alone, or another person's email, gives the same
    generic failure.
12. **Admin (US9)**: Storage section shows totals and list with Delete only; no open/download.
13. **Retention (US10)**: With fake time, files go at 90 days after end / 30 days after cancel and not before; abandoned
    uploads go at 24 h.
14. **Email gate (SC-011)**: Book with a slow link (≥ 120 s response): first emails go at ~90 s without that file.
