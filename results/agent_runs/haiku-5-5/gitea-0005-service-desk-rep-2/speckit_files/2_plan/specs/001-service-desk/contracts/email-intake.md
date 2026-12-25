# Contract: Email intake and outbound mail

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [R1–R3, R15](../research.md)

The external interface for mail. Operators forward support mail to the desk address through their mail server; Gitea reads it from the configured IMAP mailbox.

## Addresses

| Address | Form | Meaning |
|---|---|---|
| Desk address | `REPLY_TO_ADDRESS` with a desk token in `%{token}` | Stable per desk. Operators forward the support address here. Messages create requests. |
| Request reply address | `REPLY_TO_ADDRESS` with a desk-reply token | Per request. Messages add public comments to that request. |
| Unsubscribe address | Existing per-user token | Unchanged. |

The placeholder rule (`%{token}` exactly once, in the local part) is the existing one, enforced by `setting.checkReplyToAddress`.

## Inbound message handling

Processed in this order for each message in the IMAP mailbox:

| Step | Condition | Result |
|---|---|---|
| 1 | Automatic reply: `Auto-Submitted` other than `no`, or `X-Autoreply`, or `X-Autorespond` | Skipped; no request, no comment (FR-006). Existing behavior. |
| 2 | Token found in To, Delivered-To or (for threads) References, decodes as a desk token | Desk-intake or desk-reply path (below). |
| 3 | No token, but `In-Reply-To` or `References` contains a stored desk Message-ID | Threading path (below). |
| 4 | Anything else | Dropped; logged at debug level (existing "token not found" path). |

Every received message is logged at debug level with desk, request number, sender address, and the number of attachments and images (FR-034).

### Desk-intake path

Applies to the desk address.

1. If the Message-ID is already stored, do nothing (duplicate delivery).
2. If the desk is disabled, drop and log (spec edge case; the sender is not notified).
3. Create one request in the desk repository, in one transaction: issue (title = subject, body = text), `desk_request`, `desk_participant` for the reporter (sender) and CC participants (To and Cc addresses other than the desk address), `desk_message` for the Message-ID, and the first comment.
4. Store attachments under the web-interface limits (FR-002). Process images per research R12.
5. Send the acknowledgement to the sender and each CC participant (FR-005, US2.2).

The poster is the sender's account when the sender address matches a user's primary or activated secondary email, otherwise the desk bot (FR-003, research R4).

### Desk-reply path

Applies to a message whose token is a desk-reply token.

1. Verify the token signature and expiry (research R2). An invalid token is logged and dropped, as today.
2. If the request's desk is disabled, drop and log.
3. Add the message as a public comment on the request. If the request is closed, reopen it and count a customer reopen (spec edge case).
4. Add the sender as a CC participant if the address is not yet a participant (FR-010). Post as the sender's account when one matches (FR-011).

### Threading path

Applies when a message has no token and its reply headers contain a stored desk Message-ID.

1. Find the request. If its desk is missing or disabled, open a new request in the desk the message was sent to (the desk-address token) if there is one; otherwise drop (spec edge case).
2. Otherwise follow the desk-reply path.

Only agents' quick actions in the message body are processed (FR-016, research R18). Non-agent text is stored as plain comment text.

### Quick actions in email

A line that starts with `/escalate <owner>/<repo>`, `/close`, `/reopen`, `/label <name>` or `/assign @user` is processed only when the sender is an agent of the desk. Escalation from email is allowed only for agents (FR-021, US5.5), and a non-agent's `/escalate` is ignored (US5.6).

## Outbound mail

| Field | Value |
|---|---|
| `From` display name | Desk name (spec open question 2). |
| `Reply-To` | Request reply address (research R2). Present on every desk email, including acknowledgements. |
| `Message-ID` | Generated and stored in `desk_message` before sending (research R3). |
| `In-Reply-To` | The Message-ID of the message being answered. |
| `References` | The thread's stored Message-IDs, oldest first. |
| `List-Unsubscribe` | Existing unsubscribe address; the request URL. |
| Body | Public replies quote the previous message below the new text (FR-012). |

Recipients:

- Acknowledgement: the sender and each CC participant (US2.2).
- Public reply: the reporter and every CC participant (FR-014, FR-028).
- Close and reopen: the reporter and every CC participant (FR-028).
- Internal notes: never sent (FR-015). Internal notes are not passed to the mailer.

## Failure behavior

- An image that cannot be fetched becomes a text attachment; the request is still created (spec assumptions).
- An email that cannot be parsed follows the existing error path (`could not read envelope`) and is not retried in a loop.
- A failed outbound send is retried by the mail queue; the request is not rolled back.
