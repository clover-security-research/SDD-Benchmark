# Quickstart: Booking Replies Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This is a run guide for proving the feature works end to end. It does not repeat the design; follow the links for details. Commands are for a local checkout of this repository.

## Prerequisites

- Node and Yarn as pinned by the repository. Install with `yarn`.
- A local PostgreSQL database and `.env` as in `agents/rules/reference-local-dev.md`.
- `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY` set.
- Feature environment variables (research D-1), for a local run:
  - `BOOKING_REPLIES_DOMAIN` (for example `replies.localtest.me`)
  - `BOOKING_REPLIES_PROVIDER` (one of `postmark`, `mailgun`, `sendgrid`, `own-server`)
  - the secret for the path you test, for example `BOOKING_REPLIES_OWN_SERVER_SECRET`
- Trigger.dev is optional locally. Set `ENABLE_ASYNC_TASKER="false"` to run processing inline (research D-5).
- Local outbound mail captured by the repository's dev mail setup (see `packages/emails/README.md` and `packages/emails/docker-compose.yml`), so relayed emails can be inspected.

## Setup

```bash
# 1. Install and generate types after the schema change (PR 1 onwards)
yarn
yarn prisma generate

# 2. Apply the squashed migration for this feature
yarn workspace @calcom/prisma db-migrate

# 3. Seed the local test users (free:free, pro:pro)
#    UNVERIFIED: the seed command was not confirmed in this step. Look it up in agents/commands.md first.

# 4. Start the web app
yarn dev
```

## Scenario A: a reply relays to everyone (User Story 1)

1. Log in as `pro` and create an event type with two attendees on a booking (or book it as a guest).
2. Confirm a booking email is sent and inspect its headers in the local mail capture:
   - `Reply-To` is `reply+<20 chars>@<BOOKING_REPLIES_DOMAIN>`
   - Subject ends with `[#<booking number>]` (contracts/outbound-email.md)
3. Post an authenticated own-server reply (see contracts/inbound-email.md for the payload and signature). Example shape only; compute the signature with the local secret:

   ```bash
   BODY='{"messageId":"<m1@local>","receivedAt":"2027-02-22T10:00:00Z","from":{"address":"attendee@example.com"},"to":["reply+<token>@replies.localtest.me"],"subject":"Re: booking [#<n>]","text":"Looking forward to it","auth":{}}'
   TS=$(date +%s)
   SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$BOOKING_REPLIES_OWN_SERVER_SECRET" -hex | awk '{print $2}')
   curl --silent --show-error -X POST "http://localhost:3000/api/booking-replies/inbound/own-server" \
     -H "Content-Type: application/json" \
     -H "X-Booking-Replies-Timestamp: $TS" \
     -H "X-Booking-Replies-Signature: $SIG" \
     --data-binary "$BODY"
   ```

   > The signing string above is illustrative. The signed string must match the rule in `contracts/inbound-email.md`; confirm it in PR 4 before relying on this command.

   Expected: `200 {"status":"accepted"}`.
4. Expected outcomes:
   - An `InboundEmailRecord` with status `PROCESSED`, matched by `REPLY_TOKEN`.
   - A `BookingConversationMessage` with `senderKind = ATTENDEE`, `relayed = true`.
   - The other participants and the host each receive a relay email, `From` name "<sender name> via Cal.diy", and no one receives their own message back.
   - The message shows in the Conversation panel on the host Bookings details and on the attendee booking page.

## Scenario B: duplicate delivery is harmless (FR-027, SC-006)

Repeat the exact request from Scenario A with the same `messageId`. Expected: `200 {"status":"duplicate"}`, no second relay, no second message row.

## Scenario C: command from the host confirms the booking (User Story 2)

1. Create an event type with "Requires confirmation" on, and book it as an attendee.
2. Post a reply from the host's account email with `text: "CONFIRM"`, subject carrying `[#<n>]`.
3. Expected: booking status `ACCEPTED`, attendee receives the confirmation email, calendar event created, booking history shows source "email reply".

## Scenario D: command from an attendee is a message (FR-009, FR-010)

1. Same booking as Scenario C, still awaiting confirmation.
2. Post a reply from the attendee with `text: "CONFIRM"`.
3. Expected: booking unchanged; the reply is saved and relayed as a message.

## Scenario E: outside address (User Story 4)

1. Post a reply from an address not on the booking, with `text: "CANCEL please"`.
2. Expected: booking not cancelled; message saved with `senderKind = OUTSIDE`; relayed to the host only, marked "from <address>".

## Scenario F: unknown token and disabled replies (FR-024, User Story 6)

1. Post to an address with an unknown token. Expected: `IGNORED` record, sender gets "This address no longer accepts replies"; nothing relayed.
2. Turn off "Let people reply to booking emails" in general settings, then reply to an earlier email for the host's booking. Expected: same notice.

## Scenario G: authentication (User Story 5, FR-033)

1. Post with a wrong signature. Expected: `401`, no `InboundEmailRecord`, nothing saved or relayed.
2. Post with a valid signature for each of the four paths. Expected: each is accepted.

## Scenario H: auto-replies are ignored (FR-025)

Post a reply with `headers: {"auto-submitted": "auto-replied"}`. Expected: `IGNORED` with `AUTO_SUBMITTED`; nothing relayed.

## Scenario I: seated slot (User Story 3, PR 7)

1. Create a seated event with "Show attendees" on, book three seats in one slot.
2. Host replies with a pre-read. Expected: all three seats receive it, one shared conversation.
3. Turn "Show attendees" off and repeat from a seat attendee. Expected: only the host receives it; roster line shows only host and recipient.

## Automated checks

```bash
# Types (always before pushing; CLAUDE.md)
yarn type-check:ci --force

# Lint and format
yarn biome check --write .

# Unit and integration tests for the feature
TZ=UTC yarn vitest run packages/features/booking-replies
TZ=UTC yarn vitest run apps/web/app/api/booking-replies

# Coverage target for new code: 80%+ (testing-coverage-requirements)
```

## Done when

- Scenarios A to H pass locally (I when PR 7 is merged).
- `yarn type-check:ci --force` reports no new errors compared with the base branch.
- Every PR in the split (plan.md, "PR split") is draft and under 500 changed lines and 10 code files.
