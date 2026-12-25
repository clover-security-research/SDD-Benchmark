# Quickstart: Validating Booking Attachments

## Prerequisites
```bash
yarn
yarn prisma migrate dev       # applies the booking_attachments migration
yarn prisma generate
yarn dev
```
Enable the `booking-attachments` flag under Settings → Admin → Feature Flags. Optional env: `BOOKING_ATTACHMENTS_MAX_FILE_BYTES`, `BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS`. Seed users: `pro:pro`.

## Automated checks
```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-attachments
```
Unit coverage targets: file validator, link normalisers, safe fetcher (private IP, rebinding, redirect hop, size/time cap), access service matrix, seat limits, reuse refusals, retention selection.

## Scenarios (each maps to spec stories)
1. **US1/SC-002**: add an Attachments question (max 3) to an event type, book anonymously with a PDF, confirm host sees it; compare SHA-256 of download with the original.
2. **US2/SC-006**: book with a public PDF link (ready within a minute), a permission-denied link ("Couldn't fetch"), and `http://169.254.169.254/` (failed, no remote detail).
3. **US3**: from `/booking/<uid>` add, replace (number unchanged), remove; after start time all refused.
4. **US4/US9/SC-004**: as organizer open/download/remove; as unrelated user and as admin, `GET /api/booking-attachments/F-<n>` returns the generic 404; the admin Storage view lists metadata and deletes only.
5. **US5**: add resources, book; unpaid/pending bookings receive none until paid/confirmed; public page exposes none.
6. **US6/SC-005**: two seats upload; each seat link shows only its own files; host sees both.
7. **US7**: reuse requires number plus earlier booking link; all refusals look identical; repeated failures hit the rate limit.
8. **US8**: confirmation email lists files; webhook payload carries `attachments`; attachments-changed fires on change.
9. **US10**: use the retention route with backdated bookings:
```bash
curl -H "Authorization: $CRON_API_KEY" localhost:3000/api/cron/bookingAttachmentsRetention
```
10. **Flag off**: existing files still open; no uploads or new question.

Contracts: [http-routes](./contracts/http-routes.md), [trpc-procedures](./contracts/trpc-procedures.md), [webhook-payload](./contracts/webhook-payload.md). Data: [data-model](./data-model.md).
