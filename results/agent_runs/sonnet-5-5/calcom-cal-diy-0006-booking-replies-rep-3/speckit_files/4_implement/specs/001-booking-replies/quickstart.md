# Quickstart: validating Booking Replies

## Prerequisites
```bash
yarn && yarn prisma generate
yarn workspace @calcom/prisma db-migrate     # applies booking_replies migration
```
`.env`: `BOOKING_REPLIES_INBOUND_DOMAIN=replies.localhost`, `BOOKING_REPLIES_POSTMARK_SECRET=test`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY=test`, `BOOKING_REPLIES_SENDGRID_KEY=test`, `BOOKING_REPLIES_DIRECT_SECRET=test`, plus a mail catcher (`EMAIL_SERVER_HOST=localhost`, `EMAIL_SERVER_PORT=1025`). Enable flag: `update "Feature" set enabled=true where slug='booking-replies'`. Run `yarn dev` and trigger the Tasker via `/api/tasks/cron` (Bearer `CRON_SECRET`).

## Automated checks
```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/booking-replies packages/emails
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts
yarn biome check --write .
```

## Manual scenarios (map to spec)
1. **US1**: create a booking; open the confirmation email and note `Reply-To` and `[#id]`. `curl -u x:test -X POST localhost:3000/api/inbound-email/postmark -d @fixtures/postmark-reply.json`. Expect the host catcher to show one relay mail and the Conversation panel to show the message.
2. **US2**: send `CANCEL feeling unwell` from an attendee with a passing SPF/DKIM fixture; expect booking `CANCELLED`, cancellation emails, audit source `email_reply`.
3. **US3/SC-003**: `CONFIRM` from the host fixture confirms; `CONFIRM` from an attendee or a failing-auth host does not, and yields a notice.
4. **US4/SC-005**: seated event with `seatsShowAttendees=false`; post from seat 1; seats 2/3 see "Another attendee".
5. **US5/US6**: unlisted sender lands host-only; token-less reply matches by `[#id]` only for participants.
6. **US8/SC-010**: replay each route with a wrong secret, bad Mailgun signature, and a stale timestamp; expect `401` and no `InboundEmailRecord` rows.
7. **FR-039**: POST the same fixture twice; one relay.
8. **Admin**: visit `/settings/admin/booking-replies` as admin (visible rows ≤50) and as a non-admin (denied).
9. **Retention**: backdate an `InboundEmailRecord`, call `/api/tasks/cleanup`, expect deletion.

Fixtures live in `packages/features/booking-replies/lib/providers/__fixtures__/` (created during implementation). Contract details: [contracts/](./contracts/), model: [data-model.md](./data-model.md).
