# Contract: Outgoing email

## Existing booking emails, when active

| Part | Rule |
|---|---|
| `From` | unchanged |
| `Reply-To` | `reply+<token>@<INBOUND_EMAIL_DOMAIN>` of the recipient only. Unchanged if the event type has a custom reply-to |
| `Subject` | existing subject + ` [#<booking number>]`, added once |
| `Message-ID` | `<<conversationId>.<random>@<INBOUND_EMAIL_DOMAIN>>` |
| `References` | `<<conversationId>@<INBOUND_EMAIL_DOMAIN>>` |
| Body, calendar file | unchanged, except the hidden-attendee note |

When a seated event hides attendees, attendee emails gain one line: "Everyone attending this session will see your reply."

When inactive, the payload is identical to today's. In scope: every template based on `OrganizerScheduledEmail` or `AttendeeScheduledEmail`, and the four recording and transcript templates.

## Relayed message

| Part | Rule |
|---|---|
| `From` | `<label> via <app name> <EMAIL_FROM>` |
| `To` | one recipient |
| `Reply-To`, `Subject`, threading | as above. Subject: `<title> [#n]`, never message text |
| Headers | `Auto-Submitted: auto-generated`, `X-Auto-Response-Suppress: All` |
| Body | marker line, message, notes on attachments and shortening, booking card, "In this conversation" |

**Label**: name from the booking for participants. "An attendee" where the recipient may not see it. For host-only messages, the sender's address and "outside" or "unverified" are shown in the body; the visible sender name is "Someone outside this booking".

**Host-only text**: "Only you received this. If you reply, your answer goes to the people on the booking, not to `<address>`."

**In this conversation**

| Viewer | Sees |
|---|---|
| Host | everyone, with addresses |
| Attendee or guest, not seated | host and attendees, as on the booking page |
| Seat attendee, attendees shown | host and current attendees, as on the booking page |
| Seat attendee, attendees hidden | host and themselves, and "Other attendees of this session also receive messages" |

Host address omitted with `hideOrganizerEmail`, also for listed co-hosts. Secondary addresses and phone-only placeholder addresses never appear.

**Card links**: attendee and seat attendee get their own reschedule and cancel links where allowed. Guests get none, as today. The host gets the booking link.

## Escaping

Text and names are rendered as React text, never through `RawHtml`. Line breaks are kept by styling. Names in headers lose line breaks and control characters and pass through `sanitizeDisplayName`. The plain-text part carries the same content.
