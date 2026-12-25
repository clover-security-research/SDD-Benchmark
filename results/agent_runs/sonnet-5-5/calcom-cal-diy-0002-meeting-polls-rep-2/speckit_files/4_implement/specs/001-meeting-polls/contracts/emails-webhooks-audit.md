# Contract: Emails, webhooks, audit, logs

## Emails (FR-033)
Templates in `packages/emails/templates/` and `packages/emails/src/templates/`, sent via `email-manager`. All text uses `t()` with new keys in `en/common.json`; participant text is escaped.

| Email | Recipient | Content |
|---|---|---|
| Poll invitation | invited person | Poll title, optional organizer message, personal link |
| Your personal link | new participant (on first save) | Personal link to edit answers |
| You're now a co-organizer | promoted participant | Names the person who asked, personal link |
| Poll finalized | attendees | Booked time, `.ics` attachment |
| Deadline reminder | owner | Poll title, deadline, answers so far, manage link |
| Auto-finalize without Yes answers (reuses the reminder layout) | owner | Poll closed, nothing booked |

Sheet claims use the existing booking confirmation emails and need no new template.

## Webhooks (FR-034)
No new trigger types. Booking creation and cancellation fire the owner's existing `BOOKING_CREATED` and `BOOKING_CANCELLED` webhooks. The payload's `metadata` includes `pollId` (poll uid) and, for claims, `pollClaim: true`.

## Audit (FR-035)
Through `booking-audit`: finalize and claim → actor = owner (`user`), source `WEBAPP`, metadata includes the poll uid. Unclaim → guest actor built from the participant's email.

## Poll activity (FR-036)
`PollActivity` rows (see data-model.md), visible to organizers.

## Logging (FR-037)
`logger.getSubLogger({ prefix: ["polls"] })`.
- `poll.create`, `poll.finalize`, `poll.claim`: ids and counts only.
- `poll.calendarCheck`: `host`, `status`, `latencyMs`, `bytes`. Never the URL, path or query.
