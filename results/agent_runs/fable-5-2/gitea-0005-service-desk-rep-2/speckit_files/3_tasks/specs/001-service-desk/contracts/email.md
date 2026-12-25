# Contract: Email

`T` is the instance's `[email.incoming] REPLY_TO_ADDRESS`, for example `incoming+%{token}@example.com`.

## Addresses

| Address | Token | Notes |
|---|---|---|
| Desk | `desk-<repoID>-<slug>` | Only `<repoID>` is read. Example: `incoming+desk-412-acme-support@example.com` |
| Request reply | `deskreq-<32 base32 characters>` | Same for every participant of the request |
| Agent reply, agent unsubscribe | existing per-user base32 token | Unchanged |

Tokens are matched case-insensitively. The recipient is looked up in `To`, `Cc`, `Delivered-To` and `X-Original-To`. A desk or request token is recognised before the per-user token; neither can decode as the other.

## Inbound

| Message | Result |
|---|---|
| Automatic reply, bounce, bulk or list mail | Dropped, nothing sent |
| Desk token; Service Desk off, desk off or unknown | Dropped, nothing sent |
| Desk token | New request: subject → title (`(no subject)` when empty), body → content, `From` → reporter, other `To`/`Cc` addresses → CC participants up to the limit, acknowledgement to all participants |
| Desk token, `In-Reply-To`/`References` names a message of a request, sender is an active participant of it | Public message on that request |
| Same, sender is not a participant | New request |
| Request token, sender active or unsubscribed participant | Public message from that participant; an unsubscribed sender becomes active |
| Request token, sender unknown | Public message; sender added as CC participant (added by thread); desk event for agents |
| Request token, sender is a removed participant | Dropped |
| Request token that matches no request | Dropped, nothing sent |
| Per-user token of an agent, about a public message or the request | Public reply by that agent; quick actions applied |
| Per-user token of an agent, about an internal note | Internal note by that agent; quick actions applied |
| Per-user token of a user who is not an agent of the desk | Dropped |
| Over a rate limit | Dropped; logged with desk and sender |
| `Message-ID` already stored for the desk | Dropped |

`From` never selects an account. Messages on desk and request tokens are authored by the desk bot. Quick-action lines in them stay text. A customer message on a closed request reopens it.

Attachments follow the instance's type and size limits; skipped files are named in a desk event. Inline images are stored when they are PNG, JPEG, GIF or WebP. Remote images are handled as in [research.md](../research.md) D8.

## Outbound to reporters and CC participants

One message per recipient, sent to participants in state `active`.

| Mail | Trigger | Content |
|---|---|---|
| Acknowledgement | Request created | Desk's acknowledgement text with `{request_number}`, `{desk_name}`, `{portal_url}`; invitation to reply; link to `/-/desk`. No sign-in link, no copy of the sender's message |
| Public reply | Agent posts a public message | The reply, then the previous public message quoted. Attachments of the reply as links to the portal |
| Closed / reopened | State change by an agent | One line with the request number and title |
| Sign-in link | Portal entry for a known participant | Link `…/-/desk/signin#<token>`, validity |

Customer messages are not relayed to the other participants.

| Header | Value |
|---|---|
| `From` | `"<owner>/<repo>" <[mailer] FROM address>` |
| `Reply-To` | Request reply address, when incoming mail is enabled |
| `Message-ID` | `<desk/<issueID>/<kind>/<id>@<domain>>` — contains no secret |
| `In-Reply-To`, `References` | The request's first message ID and the reporter's original `Message-ID` when known |
| `Auto-Submitted` | `auto-generated` on the acknowledgement, status and sign-in mails |
| `List-Unsubscribe`, `List-Unsubscribe-Post` | `…/-/desk/unsubscribe/<token>`, one-click (not on the sign-in mail) |

Every such mail ends with the unsubscribe link. No `X-Gitea-*` header carries a recipient's or another participant's address, assignee, labels or escalation data.

## Outbound to agents

The existing issue notification mails, sent only to users who are agents when the mail is composed. Internal notes use the same template with an "Internal note" marker in the subject prefix and body.

## Logging

At the most verbose level, intake logs desk, request number, sender address and counts of attachments and images. Never: subject, body, reply tokens, sign-in tokens.
