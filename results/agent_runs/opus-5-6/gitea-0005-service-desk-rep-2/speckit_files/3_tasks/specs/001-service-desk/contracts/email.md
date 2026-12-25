# Contract: Email

## Incoming

`%{token}` in `[email.incoming] REPLY_TO_ADDRESS` is replaced by:

| Address | Meaning |
|---|---|
| existing personal token | unchanged: reply or unsubscribe |
| `desk-<owner>-<repo>` or the shortened form | new request at that desk |
| `desk-<short name>-<number>-<20 characters a-z2-7>` | message for one request; only the last part is checked |

Matching ignores case. [research.md](../research.md) R13 gives the order when a message has several.

| Message | Result |
|---|---|
| New, to a desk address | request, plus confirmation to the reporter; to CC participants only if the sender is verified |
| To a desk address, referring to customer mail of that desk | comment on that request |
| To a current reply address | comment; an unknown sender becomes CC participant, and people in `To` and `Cc` are added only if the sender already was one |
| To an old reply address or with an old reference | comment if the sender is a current participant, nobody is added; otherwise dropped |
| `desk-` address that matches nothing, desk off, request deleted | dropped, no answer |
| Automatic reply, or already processed | dropped, no answer |
| No text and no usable attachment | dropped, no answer |
| Over a limit | not processed, stays in the mailbox, counted in the desk settings |

A message is dropped only with a debug log entry: desk, request number if any, sender address, attachment and image counts, and result. No content, no unguessable address part.

A verified sender needs a trusted `Authentication-Results` header, see [configuration.md](./configuration.md).

**Limits on content**: title 255 characters, the full subject then starts the body; an empty subject becomes "(no subject)"; 20 CC participants per message; attachments follow the instance's existing rules, and skipped ones are listed in an internal note.

## Outgoing to participants

One message per person, never with other participants in `To` or `Cc`.

| Field | Value |
|---|---|
| `From` | the desk's name, instance sender address |
| `Reply-To` | current reply address of the request; omitted if incoming mail is off |
| `Message-ID` | random, stored for threading |
| `In-Reply-To`, `References` | the participant's thread as far as known |
| `Auto-Submitted` | `auto-replied` for confirmations, `auto-generated` for closed and reopened |

| Event | Content |
|---|---|
| Confirmation | request number, the desk's text, link to the request in the portal. No submitted text, no subject, no sign-in link |
| Public reply | message, attachment links to the customer view, previous public message as quote |
| Closed, reopened by an agent | request number and state; together with a public reply as one email |
| Portal sign-in | link, validity. Sent only if the address is a current participant |

The author of a message does not receive it. A person with several addresses on a request receives one email per event. Quick actions are removed; if nothing remains, no reply email is sent.

## Outgoing to agents

Existing issue notifications, with these differences: recipients must be agents at the time of sending; `Reply-To` is their personal address; the text says whether a reply becomes an internal note or goes to the customer. Agents who are also participants get only the participant email for public events.

## Quick actions

Whole lines in an agent's new text, outside quotes and code blocks:

| Line | Effect |
|---|---|
| `/close`, `/reopen` | change state |
| `/label <name>` | add an existing label |
| `/assign @user` | assign an agent |
| `/escalate <owner>/<repo>` | internal notes only; the rest of the comment is the summary, the request's title is the title; refused for public repositories |

They run after the comment is saved. Failures are shown on the page, or emailed to the agent if the comment came by email.
