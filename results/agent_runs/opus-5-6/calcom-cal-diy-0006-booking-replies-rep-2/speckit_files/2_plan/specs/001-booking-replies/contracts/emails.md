# Contract: Outgoing email

Background: [research.md](../research.md) R1, R2, R6, R14 and R15.

## Existing booking emails, while active

| Header | Value |
|---|---|
| From | Unchanged |
| Reply-To | The recipient's own address only: `r<token>@<domain>` |
| Subject | Today's subject + ` [#<booking id>]` |
| Message-ID | `<br.<booking id>.<one or series>.<random>@<domain>>` |

While inactive, all headers are identical to today's.

## Relayed message

| Part | Value |
|---|---|
| From | `<name> via <app name> <EMAIL_FROM>` |
| To | One recipient |
| Reply-To | The recipient's own address |
| Subject | Booking title + ` [#<booking id>]` |
| Headers | `Auto-Submitted: auto-generated`, `X-Auto-Response-Suppress: All`, `X-Cal-Booking-Reply: 1` |

Body, in the recipient's language: message as plain text; notes on cut text and dropped attachments; booking card; "In this conversation" line.

**Name shown to the recipient**

| Sender | Host sees | Others see |
|---|---|---|
| Host | — | Host's name |
| Attendee, guest, or seat attendee when attendees are shown | Name | Name |
| Seat attendee in a hidden-attendee session | Name | "An attendee" |
| Outside address | "from `<address>`" | Not sent |
| Unverified reply | "from `<address>`, unverified" | Not sent |

An address never appears as a display name on its own, so it cannot be mistaken for a verified sender.

**Card**

- Built separately for each recipient with the existing email components. In hidden-attendee sessions its attendee list contains only the recipient, and its links use the recipient's own seat.
- Confirm and Decline appear only for the host, at their address on file, while the booking is pending.
- The host's email address is left out when the event type hides it.

**"In this conversation" line**: names of host and participants. In a hidden-attendee session a seat attendee sees the host, themselves and "other attendees of this session also receive messages", with no count.

When the host receives a message from an outside address, the email says that replying writes to the people on the booking and not to that address.

## Notices

| Case | Sent to | Contents |
|---|---|---|
| Verified host's command failed | Host's address on file | Reason, card, Confirm and Decline if pending |
| Verified participant's command failed or is not allowed | Their address on file | Reason, own card, never Confirm or Decline |
| Unverified reply claiming to be a participant | That participant's address on file | As above for their role |
| Command from an outside address | That address | Generic text: no booking details, no links |
| Unknown address, or feature off | The sender | "This address no longer accepts replies" |

Notices use the automatic-mail headers above and have no booking reply address when sent to outsiders. The generic text is identical whether or not a booking exists.
