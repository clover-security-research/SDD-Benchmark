# Contract: Emails, webhooks, audit, scheduled jobs

## Emails (templates in `packages/emails`)

All user-supplied values are inserted as plain text. Subjects strip CR/LF. Every email is localised to the recipient's locale when known, and otherwise to the poll owner's locale.

| Email | Recipient | Trigger | Content |
|---|---|---|---|
| Personal link | New participant | After the first save, or on invite | Poll title and personal link |
| Invitation | Invited address | Owner invites | Optional owner message and the personal link |
| Identity recovery | Address on file | Save with an existing email by an unrecognised visitor, or `/recover` | Personal link. Subject and body say nothing about the requester |
| Co-organizer request | New co-organizer | Role change | "{Owner} asked you to help organize '{title}'" and the link |
| Poll finalized | Attendees | Finalize | Booked time and an `.ics` file |
| Deadline reminder | Owner | 24 h before the deadline | Poll status summary and link |
| Auto-finalize result | Owner | Auto-finalize ran | Booked time, or "no time had a Yes answer, nothing booked" |
| Claim confirmation | Participant | Claim | The normal booking confirmation email |

Sending limits: FR-040 and research R8.

## Webhooks

Bookings created by finalize and claims use the existing booking webhook triggers (`BOOKING_CREATED`, `BOOKING_CANCELLED` on unclaim). The payload's booking `metadata` contains `pollId`. No new webhook trigger is added.

## Audit (booking-audit)

- Finalize and claim bookings: actor = poll owner, source = web app, audit data includes `pollId`.
- Unclaim cancellation: actor = guest (the participant), data includes `pollId`.

## Scheduled job: `GET /api/cron/polls`

Authenticated with the repo's cron secret header. Runs every 5 minutes through `.github/workflows/cron-polls.yml`. It is idempotent and does these in order:

1. Reminders: polls with `deadline` in 24 h, `reminderSentAt IS NULL`, status OPEN. Send, then set `reminderSentAt`.
2. Auto-finalize: GROUP polls with `autoFinalize`, OPEN, `deadline <= now()`. Choose the time with the most YES (ties go to the earliest). Call `PollFinalizeService`. If no time has a YES, notify only.
3. Close: SIGNUP polls past their deadline are set to CLOSED. GROUP polls without auto-finalize are also set to CLOSED at the deadline.
4. Sweeps: reset `FINALIZING` polls older than 5 minutes to OPEN, and delete claims without a booking older than 2 minutes.

## Metrics (log events, fixed schema)

`poll.created`, `poll.created_from_event_type`, `poll.finalized {durationMs}`, `poll.calendar_check {outcome}`, `poll.duplicate_refused`, `poll.claim {outcome}`. No personal data in the events.
