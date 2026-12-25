# Contract: Outbound Email

Decisions: research R9, R12, R13.

## Messages

| Message | To | When | Content |
|---|---|---|---|
| Acknowledgement | requester | ticket opened by email | reference, copy of nothing else, portal address |
| Reply | requester and active participants, except the author | public post | the post, attachments as portal links |
| Added | new participant | becomes active | all public posts, oldest first; portal address |
| Solved | requester and active participants | ticket becomes Solved | customer transcript, rating link, sign-in link |
| Sign-in | requesting address | sign-in requested and tickets exist | sign-in link and code |
| Note | agents and leads watching the ticket | note added | the note, clearly marked internal |
| Agent notification | agents | public post | core notification with the reference added |

## Rules for every message to a customer

1. One message per recipient. No CC or BCC.
2. The subject starts with `[SD-1042]`. The sign-in email covers all desks, so it has no reference.
3. The recipient's access is checked immediately before sending. If it is gone, the delivery is `skipped`.
4. Content comes from `SupportDesk::PublicConversation`: regular posts that are not deleted or hidden, on this ticket. It has no access to notes, events, held messages or SLA data.
5. Attachments are links to the portal, except the transcript.
6. Text in subjects is escaped, limited to one line and cannot add headers.
7. Automatic messages carry `Auto-Submitted` and `X-Auto-Response-Suppress: All`.
8. Messages with sign-in or rating links use the site's transport, never group SMTP, so they are not stored in `EmailLog.raw`.
9. Sent through `Email::Sender`, so `disable_emails`, bounce tracking and email logs work as usual.

If a reply is posted to someone already CC'd on the original email, they still get the portal link in later messages, but not a second copy of that message.

## Solved email

- One per recipient per time the ticket is solved.
- Attaches `SD-1042-transcript.pdf`. Over the size limit, it links to the portal instead.
- Good and Bad links open a confirmation page. Nothing is recorded until the person confirms.

## Transcripts

| | Customer | Full |
|---|---|---|
| Public replies, authors, times (UTC), attachment names | yes | yes |
| Internal notes | never | yes, labelled "Internal note" |
| Label on every page | — | "Contains internal notes" |
| Who | solved email; agents, leads, admins | agents, leads, admins, only when asked for by name |
| File name | `SD-1042-transcript.pdf` | `SD-1042-full-transcript-internal.pdf` |

Every agent export is recorded in the timeline.
