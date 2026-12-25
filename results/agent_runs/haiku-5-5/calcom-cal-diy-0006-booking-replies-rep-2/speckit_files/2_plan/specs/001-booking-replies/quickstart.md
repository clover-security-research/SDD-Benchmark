# Quickstart: Validating Booking Replies

**Feature**: 001-booking-replies | **Date**: 2026-12-24

This guide shows how to check the feature end to end once the slices are built. It is a run guide, not an implementation guide. Implementation detail is in `tasks.md` (after `/speckit-tasks`), and the contracts are in `contracts/`.

## Prerequisites

- Local setup from `agents/rules/reference-local-dev.md` (`yarn`, `.env`, database migrated).
- Feature flag `booking-replies` enabled for your user or globally (Admin → Flags).
- In `.env`:
  - `BOOKING_REPLIES_INBOUND_DOMAIN` set to a domain you control, or a local test value such as `replies.localhost`.
  - One provider's test values, for example `BOOKING_REPLIES_POSTMARK_USER`, `BOOKING_REPLIES_POSTMARK_PASSWORD`.
  - `ENABLE_ASYNC_TASKER="false"` for local runs, so processing happens inline. Use `"true"` only with the Trigger.dev CLI running (see `agents/rules/patterns-trigger-dev.md`).
- Outgoing email working locally (the repo's email dev setup, for example Mailpit as in `packages/emails/docker-compose.yml`), so relay emails can be inspected.

## Setup commands

```bash
yarn install
yarn prisma migrate dev            # applies the booking-replies migration once it exists
yarn prisma generate
TZ=UTC yarn vitest run packages/features/booking-replies   # unit and integration tests
yarn type-check:ci --force
yarn biome check --write .
```

## Scenario 1: Reply address on booking emails (US1 setup, FR-001 to FR-003)

1. Create a booking as an attendee on an event type with Booking Replies on.
2. Open the confirmation email in Mailpit.
3. **Expected**: a `Reply-To` header `reply+<token>@<domain>`, the subject ends with `[#<booking id>]`, and the From address is unchanged.
4. Book a second event for the same booking, or send a reschedule. **Expected**: the same `Reply-To` token.

## Scenario 2: Turn replies off (US6, FR-026 to FR-028)

1. Settings → General: turn off "Let people reply to booking emails". Book again. **Expected**: no `Reply-To` header and no subject suffix.
2. Turn it back on. Turn off Booking Replies in the event type's Advanced tab. Book. **Expected**: no `Reply-To` header.

## Scenario 3: Inbound reply is relayed (US1, FR-009 to FR-011)

1. Send a booking confirmation (Scenario 1) to the attendee address in Mailpit.
2. Post a plain-text reply to the Postmark route, using the reply address from Scenario 1:

```bash
curl --silent --show-error \
  --user "$BOOKING_REPLIES_POSTMARK_USER:$BOOKING_REPLIES_POSTMARK_PASSWORD" \
  --header "Content-Type: application/json" \
  --data @/path/outside/repo/postmark-reply.json \
  "http://localhost:3000/api/booking-replies/inbound/postmark"
```

Keep `postmark-reply.json` in a directory outside the repo, with `From`, `To`, `Subject`, `MessageID`, and `TextBody` fields. Use `--form-string` if you build the request from untrusted values.

3. **Expected**: `200` response. In the admin page (Scenario 5), the inbound row shows `PROCESSED`. The host's email inbox receives "<attendee name> via Cal.diy" with the reply text and the booking card. The message appears in the booking's Conversation in the host's Bookings list.

## Scenario 4: CANCEL by reply (US3, FR-015 to FR-018)

1. Post a reply whose `TextBody` starts with `CANCEL feeling unwell`, from the attendee address.
2. **Expected**: the booking is cancelled, the usual cancellation emails are sent, the Conversation records the reply as an executed command, and the audit history shows source "email reply".
3. Repeat with `CANCELLING the meeting`. **Expected**: booking unchanged, message saved as normal text.

## Scenario 5: Admin page (US2, FR-033)

1. Open Settings → Admin → Booking Replies as an admin.
2. **Expected**: configured provider, inbound domain, provider setup instructions, and the last 50 inbound emails with status and ignored reasons.

## Scenario 6: Failed authentication (FR-031)

1. Post Scenario 3's payload with wrong Basic credentials.
2. **Expected**: `401`, and no new row on the admin page.

## Scenario 7: Seated event privacy (US5, FR-012, FR-014)

1. Create a seated event with "Show attendees" off. Book three seats in one slot with three different attendee addresses.
2. Post a reply from one seat attendee.
3. **Expected**: the other seat attendees receive the message labelled "Another attendee", without addresses. The "In this conversation" line shows the host and a count.
4. Turn "Show attendees" on and repeat. **Expected**: names and addresses shown, as the event type allows.

## Automated checks for the whole feature

- `TZ=UTC yarn vitest run packages/features/booking-replies` covers the grammar table, quote cut points, authorisation matrix, visibility table, flood limit, retry behaviour, and duplicate delivery.
- Log audit test: runs the pipeline with a sample message and asserts the body text does not appear in captured logs (SC-008).
- Command parity test: each command's final state and notification set compared with the button path (SC-003).

## Expected outcomes checklist

- [ ] Reply-To and subject suffix on every booking email type when on; absent when off.
- [ ] Inbound reply saved and relayed within a few seconds locally.
- [ ] CANCEL, CONFIRM, DECLINE match the buttons, and are refused for senders who cannot use them.
- [ ] Outside senders relay to the host only and cannot run commands.
- [ ] Seated privacy holds with "Show attendees" off.
- [ ] Admin page lists the inbound email with the right status.
- [ ] No message bodies in logs.
