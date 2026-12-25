# Quickstart: Booking Replies

**Feature**: 001-booking-replies | **Plan**: [plan.md](./plan.md) | **Contracts**: [inbound-email](./contracts/inbound-email.md), [reply-commands](./contracts/reply-commands.md)

This is a validation guide for after the feature is implemented. It lists how to prove each slice works locally. Implementation detail lives in tasks.md.

## Prerequisites

- Repo installed with `yarn` and a local Postgres (see `agents/rules/reference-local-dev.md`).
- `.env` with `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`, `DATABASE_URL`, `DATABASE_DIRECT_URL`.
- Feature-specific variables (placeholders are documented in `.env.example`; real values never committed):

```bash
BOOKING_REPLIES_INBOUND_DOMAIN=replies.localhost.test
BOOKING_REPLIES_PROVIDER=postmark            # postmark | mailgun | sendgrid | raw_mime
BOOKING_REPLIES_POSTMARK_USER=dev
BOOKING_REPLIES_POSTMARK_PASSWORD=dev
BOOKING_REPLIES_MAILGUN_SIGNING_KEY=dev
BOOKING_REPLIES_SENDGRID_USER=dev
BOOKING_REPLIES_SENDGRID_PASSWORD=dev
BOOKING_REPLIES_SENDGRID_PATH_SECRET=dev
BOOKING_REPLIES_RAW_INBOUND_KEY=dev
```

- Enable the flag locally: set `booking-replies` to enabled in the Feature table or the admin feature-flag UI.

## Setup

```bash
yarn install
yarn prisma migrate dev           # applies slice 2 migrations
yarn prisma generate              # regenerates types after schema changes
```

## Scenario 1: Reply address is attached (slice 4)

1. Log in as the seeded host (`pro:pro`) and create a booking with an attendee.
2. Inspect the confirmation email's headers and subject.

**Expected**: `Reply-To` is `<token>@replies.localhost.test`. Subject ends with `[#<bookingId>]`.

## Scenario 2: Replies are saved and relayed (slice 5)

```bash
# Postmark-shaped inbound request, Basic auth
curl -sS -X POST http://localhost:3000/api/booking-replies/inbound/postmark \
  -u dev:dev -H 'Content-Type: application/json' \
  --data-binary @fixtures/postmark-reply.json
```

Build the fixture with the reply address from Scenario 1 in `ToFull`. Use `--form-string` if you adapt the fixture into form fields for Mailgun or SendGrid.

**Expected**:
- Response `200` immediately.
- A `BookingConversationMessage` row with `senderType = ATTENDEE`, `relayed = true`.
- The host receives one relayed email whose `From` is `"<name> via Cal.diy"`, whose `Reply-To` is the reply address, and whose body contains the message, booking card and "In this conversation" list. The attendee receives none.

## Scenario 3: Authentication is enforced (slice 5)

```bash
curl -sS -o /dev/null -w '%{http_code}\n' -X POST \
  http://localhost:3000/api/booking-replies/inbound/postmark \
  -u dev:wrong -H 'Content-Type: application/json' --data-binary '{}'
```

**Expected**: `401`. No `InboundEmailRecord` row is created.

## Scenario 4: Duplicate delivery is saved once (slice 5)

Send Scenario 2's request twice.

**Expected**: One `InboundEmailRecord` and one `BookingConversationMessage`. The second response is `200`.

## Scenario 5: CONFIRM by reply (slice 6)

1. Create a booking request that needs confirmation (event type with requires-confirmation).
2. From the host account's email, send a reply to the request email's reply address with body `CONFIRM`.

**Expected**: Booking becomes ACCEPTED; attendee confirmation email, calendar event and webhooks as for the Confirm button; booking history shows source `REPLY`.

## Scenario 6: Forged or outside sender cannot command (slice 6)

Send `CONFIRM` from an address not on the booking, and separately `CANCEL` to the subject-only fallback (no token address).

**Expected**: No state change. The message is saved and relayed (outside: host only). The sender gets a notice for the refused command where the rules call for one.

## Scenario 7: Seat visibility (slice 6)

Create a seated event with three seats in one slot, Show attendees off. Host replies to the organizer email.

**Expected**: All three seat attendees receive it. One seat attendee replies; only the host receives it. No seat attendee sees another's address.

## Scenario 8: Opt-out (slice 4 and 6)

Turn off Settings → General → "Let people reply to booking emails". Reply to an email sent before.

**Expected**: Sender receives "This address no longer accepts replies". Nothing saved, nothing relayed.

## Scenario 9: Operator admin page (slice 6)

Open the instance admin Booking Replies page.

**Expected**: Provider, inbound domain, setup steps for the provider, and the last 50 inbound records with status and reason. No message bodies.

## Checks before pushing

```bash
yarn type-check:ci --force        # always before pushing
yarn biome check --write .        # lint and format
TZ=UTC yarn vitest run packages/features/booking-replies packages/lib/getReplyToHeader.test.ts
```

## Known limits to verify by hand

- A reply that loses its reply address (about 6% in the pilot) cannot run a command and gets a notice (spec decision 1).
- Two automated responders replying to each other stop at 50 relayed messages per booking per day (SC-008).
