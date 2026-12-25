# Quickstart: validating Booking Attachments

## Prerequisites
```bash
yarn && yarn prisma generate
yarn workspace @calcom/prisma db-migrate     # applies the additive migration + seeds the flag
```
Set in `.env`: `CRON_API_KEY`, optional `BOOKING_ATTACHMENTS_MAX_FILE_BYTES`, optional
`BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS`. Run `yarn dev`, then enable `booking-attachments` in Settings → Admin → Flags.

## Scenarios
1. **Upload (US1)**: add an Attachments question (max 3) to an event type; book anonymously with a PDF → file
   shows on host booking details and on `/booking/<uid>` Files card with the same `F-<n>`.
2. **Server limits**: POST a 4th staged id / required-empty submission via the booking API → rejected (FR-002).
3. **Links**: book with a public share link → entry becomes READY; use a loopback link → "Couldn't fetch" and the
   booking still succeeds (SC-006).
4. **Authorization (SC-005)**: request `/api/booking-attachments/<n>/file` signed-out without `booking`, as a
   non-host, as an admin non-host, and with another booking's uid → all return the identical 404.
5. **Safe viewing (SC-007)**: upload an SVG containing `<script>`; open it → response has `nosniff`, sandbox CSP and
   attachment/octet-stream handling; script never runs.
6. **Seats (US5)**: two attendees on a seated event; each sees only own files + resources; host sees both.
7. **Resources (US4)**: add resources on the event type; book → copies appear with new numbers; public page shows none.
8. **Retention (US7)**: backdate a booking's `endTime` 91 days and call
   `curl -H "authorization: $CRON_API_KEY" localhost:3000/api/cron/booking-attachments-retention`.
9. **Admin (US6)**: Admin → Users → user → Storage lists metadata, Delete works, no open/download.

## Automated checks
```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-attachments
```
Contracts: [http-routes](./contracts/http-routes.md), [trpc](./contracts/trpc.md),
[webhook-payload](./contracts/webhook-payload.md). Data details: [data-model.md](./data-model.md).
