# Contract: email

## Inbound decision table

The handler claims an email when a destination is a desk's group or a reply key on a ticket. Verification is defined in [research R6](../research.md#r6-who-sent-it-verification), matching in [R7](../research.md#r7-matching-to-a-ticket). Rows are tested in order.

| # | Situation | Result |
|---|---|---|
| 1 | Sender check failed | Rejected as today |
| 2 | Automatic message, ticket matched | Agent-only entry. Nothing else |
| 3 | Automatic message, no match | New ticket, no acknowledgement |
| 4 | From an agent or lead who is not the requester, unverified | Held (on the match, or on a new ticket). That agent is told by email, without the content |
| 5 | Verified agent, forward of someone's email, no match | New ticket for the stated author, attributed to the agent |
| 6 | Verified agent, matched | Commands, then agent reply or note |
| 7 | Verified agent, no match | New ticket with the agent as requester; no commands |
| 8 | Requester or participant, matched, open or solved up to 14 days ago | Customer reply |
| 9 | Requester or participant, matched, solved more than 14 days ago | New linked ticket |
| 10 | Anyone else, matched | Held |
| 11 | Anyone else, no match | New ticket and acknowledgement |

For row 4 without a match, the new ticket has the system user as opening author and a neutral opening line. The claimed sender is not made requester and gets no acknowledgement.

People in To and CC (never BCC):

| Email | Effect |
|---|---|
| Rows 8, 9 and 11, verified | Added as participants, up to `maximum_staged_users_per_email` |
| Row 6, verified, not a note | Added as participants |
| Rows 8, 9 and 11, unverified; rows 4 and 10 | Proposed to agents. No user is created and nothing is sent |
| Rows 2 and 3, and any email with `#note` | Ignored |

Always excluded: requester, current participants, desk staff, all group and category addresses, reply addresses, `notification_email`.

## Commands

Only for row 6, after quoted text is trimmed. Lines are read from the top until the first line that is not a command; blank lines before the first command are skipped.

```text
#note
#status pending|on-hold|solved
#priority low|normal|high|urgent
#assign @username | #assign me
#macro <name>
```

- Case does not matter. A line starting `#word` with an unknown word counts as an invalid command: it is removed, listed in a note, and reading continues.
- All lines are parsed before anything is published. If `#note` appears anywhere among them, the message is a note.
- Order: publish the text, apply status, priority and assignee, then macros in order. With `#note`, a macro that would send a reply is skipped and noted, so nothing reaches the customer.
- No text left after commands: no post is made, commands still run.
- The email's `Message-ID` is the idempotency key.

## Outbound

One message per person through `SupportDesk::CustomerMailer`. Subject always starts `[SD-1042] `. `Reply-To` is the personal reply address when reply by email is on, otherwise the desk's address. With group SMTP, the group's server and From address are used.

| Kind | To | When | Personal links | Attachment |
|---|---|---|---|---|
| `acknowledgement` | Requester | New ticket by email (rows 9, 11) | – | – |
| `reply` | Requester and participants except the author | Public reply | – | – |
| `added` | New participant | Added | Sign-in | – |
| `solved` | Requester and participants | Each move to Solved | Sign-in, rating | `SD-1042-transcript.pdf` |
| `portal_link` | The address | Sign-in request | Sign-in | – |
| `agent_notice` | One agent | Their address was used unverified; held message awaiting | – | – |

- `reply` skips people already in the To or CC of the email that made the post.
- `added` holds public replies, oldest first, attachments as links.
- Bodies come from public posts only. Mailers accept a `Post`, never a `Note` or `HeldMessage`.
- If the transcript fails, `solved` goes without it and a note is written. The internal transcript is never used.
- Notification mail to agents stays with core, with the reference added to the subject.
- `portal_link` has no ticket, so its subject has no reference. It is always sent through the site mailer.
- Acknowledgements: at most 5 per address per hour.
- Tokens are removed from `EmailLog.raw`.
