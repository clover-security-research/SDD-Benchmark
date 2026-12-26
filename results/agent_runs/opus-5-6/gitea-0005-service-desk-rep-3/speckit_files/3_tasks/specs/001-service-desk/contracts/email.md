# Contract: Email

Example instance address: `incoming+%{token}@example.com`.

## Addresses

| Purpose | Token | Example |
|---|---|---|
| Desk | `desk-<owner>-<repo>[-<hash>]` | `incoming+desk-halvard-support@example.com` |
| Request | `req-<26 characters>` | `incoming+req-k3v…@example.com` |
| Personal reply, unsubscribe | existing | unchanged |

## Incoming

| Step | Rule |
|---|---|
| 1. Find recipient | `Delivered-To`, `X-Original-To`, `Envelope-To`, then `To`, `Cc` |
| 2. Choose | Personal token, then request address, then desk address. No desk or request address: existing behavior |
| 3. Drop silently | Automatic, bulk and own messages ([R11](../research.md)); unknown or disabled desk; replaced address; duplicate |
| 4. Limit | [R18](../research.md). Over the limit, the message stays in the mailbox |
| 5. Verify sender | [R10](../research.md) |
| 6. Save | One transaction. Images are downloaded later |
| 7. Notify | Participants and agents |

**Message to a request address**

| Sender | Request | Result |
|---|---|---|
| Active or opted-out participant | open | Public comment |
| Participant | closed | Public comment, request reopens |
| Unknown | open or closed | Public comment, joins as CC. At the limit: public comment, status over limit |
| Removed | any | Held for an agent. No reopening, no reply to the sender |
| Anyone except agents by personal token | locked | Not added. Sender is told once per hour that replies are not accepted |

New `To` and `Cc` addresses join as CC participants, except desk, request and personal token addresses, the sending address, the desk's support addresses and removed participants.

**Message through an agent's personal token**: checks agent permission now. Answer to an internal note is an internal note; otherwise a public reply. Quick actions run. If the account is no longer an agent, the message is dropped.

## Outgoing to participants

One message per person.

| Header | Value |
|---|---|
| `From` | `"<desk name>" <sending address>` |
| `Reply-To` | Request address, omitted if incoming email is off |
| `Message-ID` | `<req-TOKEN.N@APP_DOMAIN>`, N is the message row; status emails add a suffix |
| `References`, `In-Reply-To` | `<req-TOKEN@APP_DOMAIN>` |
| `List-Unsubscribe` | `<ROOT_URL/-/desk/unsubscribe/UNSUBSCRIBE_TOKEN>` |
| `List-Unsubscribe-Post` | `List-Unsubscribe=One-Click` |
| `Auto-Submitted` | `auto-replied` for confirmation and "locked", `auto-generated` for status and sign-in, absent for replies |
| `X-Gitea-Service-Desk` | `1` |

| Email | Subject | Content |
|---|---|---|
| Confirmation | `[<desk>] Request #N received` | Auto-reply text, number, portal entry link. Nothing the sender submitted |
| Public reply | `Re: <title> [#N]` | Reply, previous public message as quote, portal entry link |
| Closed, reopened | `Re: <title> [#N]` | State, portal entry link |
| Sign-in | `Sign in to view your requests` | Link, validity |

- Never included: internal notes, other participants' addresses, labels, assignees, escalations, a sign-in link in any other email.
- Images in a reply are embedded; other attachments are listed by name with the portal link.
- Header values pass through the mail library after control characters are removed.
- Reply addresses, links and content are never logged. Per-message details are logged at debug level as FR-060 lists.

## Outgoing to agents

Existing templates and personal reply address, limited to agents. A line states "Your reply will be an internal note" or "Your reply will be sent to the customer".
