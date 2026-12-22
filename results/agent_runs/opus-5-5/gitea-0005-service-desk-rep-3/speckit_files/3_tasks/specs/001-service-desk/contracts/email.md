# Contract: Email

Covers FR-007 to FR-020, FR-033 and FR-038 to FR-040. Incoming mail requires `[email.incoming] ENABLED = true` and uses its `REPLY_TO_ADDRESS` with `%{token}` placeholder.

## Addresses

| Kind | Token | Example (`REPLY_TO_ADDRESS = support+%{token}@example.com`) |
|---|---|---|
| Desk address | `desk-<owner>-<repo>` (stored, unique, lower-case) | `support+desk-halvard-support@example.com` |
| Request reply address | `req-<26 base32 chars>` (128-bit random) | `support+req-k3n…7q@example.com` |
| Per-user reply / unsubscribe (existing, unchanged) | base32 signed token, never contains `-` | `support+MFRGG…@example.com` |

Token matching is case-insensitive.

## Inbound processing

**1. Finding the recipient.** Gitea searches the `To` header, then `Delivered-To`, then `Cc` for a desk or request token. A per-user token is searched only in `To`, `Delivered-To` and `References`, as today.

**2. Dropped messages.** A message is dropped with no content and no reply when any of these hold:
- It has `Auto-Submitted` with a value other than `no`, `X-Autoreply: yes`, or `X-Autorespond`.
- The desk is unknown, the desk is disabled, or the instance feature is off.
- The request key is unknown.
- The mail is a duplicate: a `desk_message.message_id` with the same value already exists on the target issue.

**3. At a desk address.**
- **Threading**: If `In-Reply-To` or `References` names a Gitea Message-ID (`<owner/repo/issues/N[...]@domain>`), or an inbound Message-ID stored for a request of *this* desk, **and** the `From` address is already a participant of that request, the message is added to that request as a comment. Otherwise a new request is created.
- **New request**:
  - **Title**: the subject, or "(no subject)" if it is empty.
  - **Body**: a header block (reporter, CC, source) followed by the text. HTML-only mail is converted to Markdown.
  - **Author**: the desk bot. The `From` address becomes the reporter, linked to an account if that address is an activated email of one.
  - **CC participants**: `To` and `Cc` addresses minus the excluded ones, up to 10.
  - **Acknowledgement**: sent to the reporter and the CC participants.

**4. At a request reply address.**
- The message is added as a public comment from the `From` address.
- If the sender is not yet a participant, they are added as CC with `added_via = reply`.
- If the request has an unconfirmed address and the sender is the reporter, the address becomes confirmed.
- If the request is closed, it is reopened.

**5. Attachments and images.**
- **Attachments**: stored under the existing type and size limits. Rejected files are listed to agents.
- **Inline `cid:` images**: stored as attachments.
- **Remote images**: queued for download when the desk has image downloading on, under the limits in [config-and-webhook.md](config-and-webhook.md). When downloading is off they are rewritten to plain links.

**6. Quick actions.** Quick-action lines in mail to desk or request addresses are never executed (FR-033).

**7. Per-user reply address on a desk request.**
- The message reaches the request through the agent's own signed per-user reply address.
- The existing `ReplyHandler` posts it as the agent, always as an **internal note**. Agents get notification mail for internal notes too, so a reply sent by email could otherwise reach customers by accident (G4). Public replies are written in the web UI or through the API.
- Quick actions are applied with the agent's own permissions (FR-033, Story 3 scenario 3). Failures are reported in an internal note.
- Replies from non-agents to their per-user address on a desk request are rejected. Their reply token can't exist, because non-agents never get mail about desk requests.

## Outbound customer mail

Recipients are the reporter and the CC participants. Agents get normal Gitea notifications instead.

| Header | Value |
|---|---|
| `From` | `"<repository name>" <[mailer] FROM>` |
| `Reply-To`, `List-Post` | the request reply address |
| `Message-ID` | `<owner/repo/issues/N[/comment/ID\|/close/ms\|/reopen/ms]@domain>` |
| `In-Reply-To` | `<owner/repo/issues/N@domain>` |
| `References` | `<owner/repo/issues/N@domain>` + the first inbound Message-ID, when one exists |
| `Auto-Submitted` | `auto-replied` on acknowledgements only |
| `Subject` | `[<repo name> #N] <title>` |

| Mail | When | Content |
|---|---|---|
| Acknowledgement | request created | Desk acknowledgement text, the request number, a line explaining that replying adds information, and the portal link. For signed-out web-form submissions it contains only the request number, the desk name and the portal link (FR-036). |
| Public reply | an agent posts a non-internal comment | The comment with quick-action lines removed, then a quote of the previous *public* message |
| Status | the request is closed or reopened | A short status line |

What customer mail never contains:
- internal notes
- internal attachments
- escalation details
- other participants' addresses, beyond what the customer's own mail client already showed
- links to the Gitea issue page (non-agents get a 404 there); the portal link is used instead
