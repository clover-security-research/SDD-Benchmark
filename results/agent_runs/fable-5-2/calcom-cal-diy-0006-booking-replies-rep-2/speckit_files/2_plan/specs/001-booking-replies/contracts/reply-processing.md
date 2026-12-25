# Contract: Processing a reply

Behaviour of the Tasker task `processBookingReply` (`InboundEmailProcessorService`). Each table is implemented by one pure function and tested cell by cell.

## 1. Outcome of a delivery

Checked in this order; the first row that applies ends processing.

| # | Condition | Saved | Sent | Log status / reason |
|---|---|---|---|---|
| 1 | Flag off or no inbound domain | nothing | nothing | `IGNORED` / `feature_off` |
| 2 | From is the instance's sending address or at the inbound domain | nothing | nothing | `IGNORED` / `loop` |
| 3 | Automatic reply, out-of-office or bounce (FR-030) | nothing | nothing | `IGNORED` / `automatic` |
| 4 | From line without exactly one mailbox | nothing | nothing | `IGNORED` / `invalid_from` |
| 5 | No booking matched (section 2) | nothing | "no longer accepts replies" to the From address, throttled (FR-033) | `IGNORED` / `unmatched` |
| 6 | Booking matched, Booking Replies off for its host or event type | nothing | the same notice, throttled | `IGNORED` / `replies_off` |
| 7 | No text above the quoted history and no attachment | nothing | nothing | `IGNORED` / `empty` |
| 8 | Otherwise | by section 4 | by sections 4 to 6 | `PROCESSED` |

The notice of rows 5 and 6 is the same fixed text and is never sent for row 8.

## 2. Matching (FR-005, FR-006)

| Step | Looks at | Accepted when |
|---|---|---|
| 1 | Reply token in the envelope recipient, then in To and Cc addresses at the inbound domain | the token belongs to a booking |
| 2 | `[#<n>]` in the subject | booking `n` exists, or a booking it was rescheduled to, **and** the sender is verified and is the host or an attendee of that booking |
| 3 | `In-Reply-To` and `References` ids of the form `<br.<n>.…@<inbound domain>>` | the same condition as step 2 |

A token that does not resolve falls through to steps 2 and 3. A match by step 2 or 3 from anyone else is unmatched (row 5), whether or not booking `n` exists.

## 3. Recognising the sender (FR-007, FR-008, FR-010)

Compared without regard to letter case against the booking's data in the database.

| The From address equals | Recognised as |
|---|---|
| the booking owner's account email, or one of the owner's secondary emails with `emailVerified` set | `HOST` |
| the email of an attendee record that has a seat reference | `SEAT_ATTENDEE` |
| the email of an attendee record listed in the booking's guests | `GUEST` |
| the email of any other attendee record of the booking | `ATTENDEE` |
| nothing above | `OUTSIDE` |

The first matching row wins, so a host who booked with their own address is the host. Team members listed on the booking are attendee records.

| Recognised | Verified | Effective kind | Claimed person kept |
|---|---|---|---|
| `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE` | yes | as recognised | no |
| `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE` | no | `OUTSIDE` | yes |
| `OUTSIDE` | either | `OUTSIDE` | no |

Shown name: the name on record for effective host and attendee kinds; for `OUTSIDE` the address with the label "not on this booking", and "could not be verified" when a claimed person was kept. A display name taken from the mail is never shown.

## 4. What the reply does: `resolveReplyAction` (FR-012, FR-014 to FR-019)

A reply is a command only when the first word of its text is exactly `CANCEL`, `CONFIRM` or `DECLINE` in any letter case.

| Effective kind | Text | CANCEL | CONFIRM / DECLINE |
|---|---|---|---|
| `HOST` | message | execute | execute |
| `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE` | message | execute | message |
| `OUTSIDE`, claimed `HOST` | message to the host only | notice to the host's address on record | notice to the host's address on record |
| `OUTSIDE`, claimed attendee kind | message to the host only | notice to that attendee's address on record | message to the host only |
| `OUTSIDE`, no claimed person | message to the host only | message to the host only | message to the host only |

- "message": the whole text, keyword included, is saved and relayed with the sender's reach (FR-015).
- "notice" (FR-019): nothing is carried out. The text is saved as an outside message for the host. The claimed person gets one email at the address stored for them, with the links their own booking emails carry for that action. When the claimed person is the host, relay and notice are one email.
- No cell lets anyone but the verified host confirm or decline (FR-016).

## 5. Carrying out a command (FR-017, FR-018, FR-020, FR-032)

State checks before the call, on a fresh read of the booking:

| Command | Refused with reason | When |
|---|---|---|
| any | `already_cancelled` | status is `CANCELLED` |
| any | `booking_over` | end time has passed |
| `CONFIRM`, `DECLINE` | `already_confirmed` | status is `ACCEPTED` |
| `CONFIRM`, `DECLINE` | `not_pending` | status is anything else but `PENDING` |

Calls:

| Sender | Command | Service call |
|---|---|---|
| `ATTENDEE`, `GUEST` | CANCEL | `handleCancelBooking` with `uid`, `cancellationReason` (rest of the first line), `cancelledBy` = the attendee's email on record, `userId: -1` |
| `SEAT_ATTENDEE` | CANCEL | the same plus `seatReferenceUid` of that attendee's own seat. No seat reference found → refused (`error`), no call |
| `HOST` | CANCEL | the same with `userId` = owner id, `cancelledBy` = owner email |
| `HOST` | CONFIRM | `confirmBooking` as the owner, `confirmed: true`, `emailsEnabled: true` |
| `HOST` | DECLINE | `confirmBooking` as the owner, `confirmed: false`, `reason` = rest of the first line |

Never passed: `skipCancellationReasonValidation`, `skipCalendarSyncTaskCancellation`, `allRemainingBookings`, `cancelSubsequentBookings`, an integer booking id in place of the uid.

Errors from the services map to `cancelling_disabled`, `reason_required`, `already_cancelled`, `booking_over`, `already_confirmed`; anything else is `error`.

After the call:

| Result | Conversation | Email | History |
|---|---|---|---|
| Succeeded | system line with command, actor and reason, audience as for a message from that sender | the emails the cancel or confirm service sends anyway; no relay of the command text | audit entry with source `EMAIL_REPLY`, the sender as actor, the sender's address in the data |
| Refused or failed | system line with the failure code, visible to the host and the sender | notice to the sender's address on record: the reason, and the booking card as their own emails show it (FR-032) | none |

## 6. Who receives and who sees: `ConversationAudiencePolicy` (FR-022 to FR-027, FR-029, FR-031)

### Audience stored with a message and recipients of its relay

| Booking | Sender | Stored audience | Relay goes to |
|---|---|---|---|
| Not seated | host | `ALL_PARTICIPANTS` | every attendee record |
| Not seated | attendee or guest | `ALL_PARTICIPANTS` | the host and every other attendee record |
| Seated, **Show attendees** off | host | `ALL_PARTICIPANTS` | every seat attendee of the slot |
| Seated, **Show attendees** off | seat attendee | `HOST_AND_SENDER` | the host |
| Seated, **Show attendees** on | host | `ALL_PARTICIPANTS` | every seat attendee of the slot |
| Seated, **Show attendees** on | seat attendee | `ALL_PARTICIPANTS` | the host and every other seat attendee of the slot |
| any | outside address | `HOST_ONLY` | the host |

The host's address is the booking owner's account email. The sender never receives their own message. Each recipient gets a separate email addressed to them alone (FR-023). Recipients come from the database at sending time; an address is used once even if it appears on two records. When 50 messages of the booking have already been relayed in the current UTC day, the message is saved and not relayed (FR-031).

### What a viewer may read

A message is shown only if its stored audience **and** the current rule both allow it.

| Viewer | Current rule |
|---|---|
| Host view: the booking owner; in the Bookings list also anyone with access to the booking there | all messages |
| Attendee or guest of a booking without seats; any holder of that booking's page link | messages with audience `ALL_PARTICIPANTS` |
| Seat attendee identified by `seatReferenceUid`, **Show attendees** off | the host's messages with audience `ALL_PARTICIPANTS`, and the viewer's own messages |
| Seat attendee identified by `seatReferenceUid`, **Show attendees** on | messages with audience `ALL_PARTICIPANTS`, and the viewer's own messages |
| Booking page of a seated event, no seat reference, not the host, **Show attendees** off | no Conversation |
| Booking page of a seated event, no seat reference, not the host, **Show attendees** on | messages with audience `ALL_PARTICIPANTS` |

For seat viewers the restriction is part of the database query.

### How a sender is shown

| Sender | To the host view | To attendee views |
|---|---|---|
| Host | name on record | name on record; the address never when the event type hides the organizer's email |
| Attendee, guest, seat attendee | name on record and address | name on record, where the table above lets the viewer read the message at all |
| Outside | address and label | not shown (message not readable) |

### "In this conversation" line (FR-027)

Built for each recipient from the recipients their own reply would have under the first table.

| Recipient | Line says |
|---|---|
| Host, booking without seats | names of the attendees; their reply goes to all of them |
| Host, seated | their reply goes to everyone in the session (count, and names only in the host's own view) |
| Host, message from an outside address | the sender is not on the booking and will not receive the reply; the reply goes to the people on the booking |
| Attendee or guest, booking without seats | names of the host and the other attendees |
| Seat attendee, **Show attendees** off | the host and "you"; other attendees of the session receive the host's messages; their reply goes to the host only |
| Seat attendee, **Show attendees** on | names of the host and the other seat attendees |

## 7. Reading the text (FR-011, FR-013)

| Input | Result |
|---|---|
| Text part present | text above the quoted history and signature |
| HTML only | converted to plain text, then the same |
| Longer than 10,000 characters | cut at 10,000, `truncated` set; the message says so |
| Attachments | dropped; the message says how many |
| First word a keyword with different spelling, or keyword not first | message |

The stored body is plain text. It is rendered as text everywhere.

## 8. Retries

The task may run more than once for one delivery. It must then: find the message by `inboundEmailLogId` instead of creating a second one; not repeat a command whose result is final; resolve `EXECUTING` from the booking's state; not send a notice whose throttle row exists; skip the relay when `relayedAt` is set.
