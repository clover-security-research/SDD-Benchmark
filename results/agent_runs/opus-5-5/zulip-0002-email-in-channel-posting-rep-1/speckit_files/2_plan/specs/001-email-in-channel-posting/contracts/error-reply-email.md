# Contract: Error Reply Email

Templates: `templates/zerver/emails/email_in_error.subject.txt`, `.txt`, `.html`
(standard `send_email` template triple; the HTML extends `email_base_default.html`).

## When it is sent (all must hold) — FR-027

1. The sender is authenticated (see [inbound-email-addresses.md](./inbound-email-addresses.md)).
2. `Auto-Submitted` is absent or `no`. There is no `Precedence: bulk|junk|list` and no `List-Id`. The top-level type isn't `multipart/report`, and there is no `message/delivery-status` part.
3. The envelope sender (`mail_from` in the queue event) is known and not empty.
4. `RateLimitedEmailInErrorReply(<authenticated From address>)` allows it (default 5/hour).
5. The failure reason is one of the codes below (rate-limit and catch-all-overflow drops never cause a reply).

## Headers

| Header | Value |
|--------|-------|
| `To` | the authenticated `From` address (never `Reply-To`) |
| `From` | `FromAddress.NOREPLY` with display name "Zulip" |
| `Auto-Submitted` | `auto-replied` |
| `In-Reply-To`, `References` | original `Message-ID` |
| `Subject` | `Your email to Zulip was not posted` (translated) |

## Reason codes → message (translated)

| Code | Shown text (summary) | Channel name shown? |
|------|----------------------|---------------------|
| `unknown_address` | The address isn't a valid Zulip address. | never |
| `email_in_disabled` | Posting by email is turned off for this channel. | only if the user can see the channel |
| `permission_denied` | You don't have permission to post in this channel. | only if the user can see the channel |
| `too_large` | Some attachments were too large and weren't included (lists the dropped filenames). The message itself *was* posted. | yes (the user posted there) |
| `malformed` | Zulip couldn't read the message body. | only if the user can see the channel |
| `reply_token_expired` | This reply address has expired or reached its limit of uses. Includes a link to the conversation only if the sender is the token's user and can still access it. | only with the link condition |
| `reply_sender_mismatch` | This reply address belongs to another user. | never |

"The user" means the realm user the authenticated address resolves to. If there is no such user, the channel is never named.

## Body content limits — FR-029

- At most `EMAIL_IN_ERROR_REPLY_EXCERPT_LENGTH` (2,000) characters of the sender's **own** extracted plain-text body, in a quoted block.
- No attachments, inline images, remote image URLs, or any channel content.
