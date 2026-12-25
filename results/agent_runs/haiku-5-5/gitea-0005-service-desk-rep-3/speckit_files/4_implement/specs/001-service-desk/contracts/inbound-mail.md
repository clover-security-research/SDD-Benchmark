# Contract: Inbound and outbound mail

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [R-005](../research.md#r-005-reply-secret-carried-in-the-reply-address), [R-006](../research.md#r-006-threading-and-deduplication-use-stored-message-ids)

External interface between Gitea and the mail server. Customers and agents interact only through these headers and addresses.

## Addresses

| Address | Form | Purpose |
|---------|------|---------|
| Desk address | `DESK_ADDRESS` with `%{desk}` = repository ID, e.g. `desk-42@support.example.com` | New requests and threaded replies that arrive at the desk. |
| Request reply address | `REPLY_TO_ADDRESS` with `%{token}` = desk token, e.g. `reply-<token>@mail.example.com` | Replies to one request. Carries the secret. |
| Existing per-user reply and unsubscribe addresses | Unchanged | FR-001: these keep working as before. |

The desk token encodes version byte `2`, the repository ID, the issue index and a 16-byte secret, base32 without padding (research.md R-005). The token is case-insensitive, so mail servers that lowercase the local part still work.

## Intake routing

For each message fetched from the IMAP mailbox, in order:

1. **Skip automatic replies** (existing `isAutomaticReply`) and messages whose sender is the desk's own address or `[mailer] FROM` (FR-006). Skipped messages are marked handled so they are not re-read.
2. **Skip duplicates**: if the `Message-ID` is already in `desk_message`, mark handled and do nothing.
3. **Reply address**: a token in `To`, `Delivered-To` or `References` that decodes as version 2 is a request reply. Its secret must match `desk_request.reply_secret_hash`. Mismatch or unknown request → reject, no change (FR-012, SC-008).
4. **Desk address**: a `To` or `Delivered-To` address matching `DESK_ADDRESS` creates a new request (FR-002), unless step 5 matches.
5. **Thread**: if `In-Reply-To` or `References` contains a Message-ID in `desk_message` with `direction = out`, the message is appended to that request and the sender is added as a participant if new (FR-013, FR-014).
6. **Anything else** is logged at debug level and marked handled (existing behavior for messages without a token).

Version 1 tokens (`reply-<token>` for users) are handled by the existing path unchanged.

Step 5 is the threading rule from FR-013. It accepts a matching Message-ID without the reply secret; see research.md "Security review items".

## Request creation from email

| Message part | Stored as |
|--------------|-----------|
| `Subject` | Issue title. Empty subject becomes "(no subject)". |
| Plain text body (or HTML converted to Markdown) | Issue body, after reply extraction. |
| Attachments | Issue attachments, via the existing limits. Oversized ones are dropped and noted in the body (spec edge case). |
| Inline and remote images | Attachments; the body links to the stored copies (FR-004). |
| `From` | Reporter email and name. Account lookup through `GetUserByEmail` sets `reporter_user_id` (FR-003). |
| `To` and `Cc` (not the desk address, not the sender) | Participants with role `cc` (FR-005). The sender is the reporter, not a participant. |

## Outbound mail for a request

| Header | Value |
|--------|-------|
| `Message-ID` | `<desk.<random>@<AppDomain>>`, random per message, stored with `direction = out` |
| `In-Reply-To` | The Message-ID of the previous message in the thread, when one exists |
| `References` | Earlier Message-IDs of the thread |
| `Reply-To` | Request reply address, which carries the request's secret (FR-011) |
| `From` | Desk display name (the repository name) and the configured `[mailer] FROM` address (spec Assumptions) |
| `Subject` | `[<repo>#<index>] <title>` |

A public reply quotes the previous message below the new text (FR-027). Internal notes are never sent (FR-031). Each recipient gets its own message, so no recipient sees another participant's address in To or Cc.

Auto-reply on intake (FR-002, User Story 1) uses the template from the repository's `ServiceDeskConfig` and goes to the reporter and each Cc address (User Story 1, scenario 2).

## Failure behavior

- An unknown or deleted request, or a request whose desk repository was removed: the message is dropped and no reply is sent (spec edge case).
- A message failing with an error is logged and retried by the existing IMAP loop; idempotency comes from the `desk_message` unique key (R-007).
- A reply address with the wrong secret is logged at info level without the token and marked handled.
