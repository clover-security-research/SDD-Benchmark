# Contract: Email

The interface towards mail servers and customers' mail clients. Examples use `[email.incoming] REPLY_TO_ADDRESS = incoming+%{token}@gitea.example`.

## Addresses

| Kind | Token | Example | Resolved by |
|---|---|---|---|
| Desk address | `desk-<address key>` | `incoming+desk-halvard-support@gitea.example` | `desk_address.address_key` |
| Request reply address | `deskreply-<26 characters a-z2-7>` | `incoming+deskreply-k3v7qm2xw5n4ybtj6hzs8fdcra@gitea.example` | `desk_request.reply_token` |
| Account-bound reply and unsubscribe (existing) | base32 without `-` | unchanged | `services/mailer/token` |

- Matching ignores case.
- A token resolves to exactly one desk or request or to nothing. Nothing is derived by splitting the token at hyphens.
- Both desk kinds keep working after the repository or its owner is renamed or transferred.
- Which recipient counts: `Delivered-To` if it carries a desk or reply token, otherwise the first such address in `To`, then `Cc`. A reply token wins over a desk token in the same header.

## Incoming messages

Checked in this order. A drop writes one debug log line and sends nothing.

| # | Condition | Result |
|---|---|---|
| 1 | `Auto-Submitted` other than `no`, `X-Autoreply: yes`, `X-Autorespond` present, or `Precedence` is `bulk`, `junk` or `list` | drop |
| 2 | `From` is the instance's sender address, or `Message-ID` has the form of a desk or issue mail of this instance | drop |
| 3 | `From` is missing, not one valid address, an alias address of the desk, or matches the instance's incoming pattern | drop |
| 4 | Feature off, token unknown, desk disabled | drop |
| 5 | A message with this `Message-ID` was already stored for the desk | drop |
| 6 | Limit per sender address or per desk exceeded | drop |
| 7 | Reply token | append to that request |
| 8 | Desk token, and `In-Reply-To` or `References` names a desk mail of a request of **this** desk, and the sender is an active participant of it | append to that request |
| 9 | Desk token otherwise | new request |

Creating a request:

- Title: the subject, trimmed and cut to 255 characters; "(no subject)" when empty. Body: the text part with quotes and signature removed, or the converted HTML part when there is no text part.
- Reporter: address and display name of `From`.
- CC participants: addresses of `To` and `Cc` in header order, without the desk's addresses, its alias addresses, the instance's sender and incoming addresses and the reporter, up to 10. The rest is listed for agents in a desk event.
- Attachments: as for reply by email today (allowed types and size); dropped file names are listed for agents. Inline and remote images as described in research R8.
- An acknowledgment goes to the reporter and the CC participants.
- Agents are notified through Gitea's notifications.

Appending to a request:

- Stored as a public message of the sender's participant. Never as an internal note or agent reply.
- Sender not yet a participant (rule 7 only): added as CC participant when the cap allows, shown to agents as a desk event; when the cap is reached the message is stored and the event says the sender was not added.
- Sender is a removed participant: the message is held for agents and nothing else happens.
- A closed request is reopened.
- No acknowledgment is sent.

Customer text is never interpreted: no quick actions, mentions, references or keywords (FR-015).

Agents answering notification mails use the existing account-bound addresses. On a request, a reply to the notification of an internal note becomes an internal note; any other reply becomes a public reply. Quick actions run for these replies.

## Outgoing messages to customers

Common to all:

| Header | Value |
|---|---|
| `From` | `"<owner>/<repo>" <instance sender address>` |
| `To` | one participant per message |
| `Reply-To` | the request's reply address (not on sign-in mails) |
| `Message-ID` | `<desk/{issue id}/{comment id or 0}/{unix ms}@{domain}>` |
| `In-Reply-To`, `References` | the `Message-ID` of the participant's or reporter's latest mail when known, and the ID of the acknowledgment |
| `Auto-Submitted` | `auto-generated` |
| `X-Auto-Response-Suppress` | `All` (existing) |
| `X-Gitea-Reason` | `service_desk` |

No `List-Unsubscribe`, no `X-Gitea-Sender`/`Recipient` headers, no agent address anywhere. The only links are the portal sign-in page and portal pages that ask for sign-in. Subjects:

- Acknowledgment: `[<owner>/<repo>] Request #<number> received`. It does not repeat the subject the sender wrote, because the sender address is unproven and the subject would be delivered as chosen text to the `Cc` addresses.
- Public reply, closed, reopened: `Re: <title> (#<number>)`.
- Sign-in and prove-address mails: fixed text.

| Mail | Sent when | To | Content |
|---|---|---|---|
| Acknowledgment | request created by mail or form | reporter and CC participants | The desk's acknowledgment text with `%{request_number}`, `%{desk_name}`, `%{portal_url}` replaced. No title or body of the request. |
| Public reply | an agent posts a public reply | active participants | The reply (quick-action lines already removed) under the agent's display name; below it the previous public message as a quote; links to the reply's files in the portal. |
| Closed / reopened | an agent or a quick action closes or reopens | active participants | One sentence and the portal link. |
| Sign-in link | portal sign-in requested for a participant address | that address | Link to the confirmation page, validity. No request data. |
| Prove address | a signed-in user asks to confirm an address | that address | Link to the confirmation page, account name, validity. |

Internal notes, desk events, escalations and activity on escalated issues never cause a mail to a participant.

## Outgoing messages to agents

The existing issue and comment mails and UI notifications, sent only to recipients who are agents of the repository. They carry the existing account-bound reply address. Notifications about internal notes say so in the subject line prefix and body.
