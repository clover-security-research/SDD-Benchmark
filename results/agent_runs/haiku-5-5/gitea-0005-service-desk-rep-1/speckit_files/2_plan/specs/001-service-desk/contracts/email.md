# Contract: Email interface

**Feature**: `001-service-desk` | **Owner**: `services/servicedesk`, called from `services/mailer/incoming` | **Traces**: FR-001 to FR-011, FR-024, FR-027

This is the wire contract with customers' mail clients and with the mail server. Email is the only external interface whose format customers depend on, so it changes only with a version bump of the token.

## Addresses

Let `P` be the part of `IncomingEmail.ReplyToAddress` before `%{token}` and `S` the part after it, with `@domain` included in `S`.

| Address | Form | Purpose |
|---|---|---|
| Desk address | `P` + `desk.<owner>.<repo>` + `S` (lowercase) | New requests; FR-001. |
| Reply address | `P` + `<token>` + `S` | Replies to one request; FR-007. Shown in the acknowledgement and set as `Reply-To` on every outbound mail. |

`<token>` is the base32 (no padding, lowercase on the wire) encoding of:

```
| version = 2 (1 byte) | repo_id | issue_index | hmac (10 bytes) |
```

- `hmac` is the first 10 bytes of HMAC-SHA256 keyed with `SECRET_KEY` over `"service-desk-reply" || repo_id || issue_index`.
- The token has no expiry. Rotating `SECRET_KEY` invalidates all reply addresses (research §2).
- Decoding is case-insensitive (the existing `DecodeToken` already normalizes case for lowercased reply-to addresses).

## Outbound headers (every desk message to reporters and CC participants)

| Header | Value |
|---|---|
| `To` | One participant per message (research §9). |
| `Reply-To` | Reply address of the request. |
| `Message-ID` | `<reply-<token>.<unique>@<AppDomain>>`, where `<unique>` is a random suffix so each message is distinct. |
| `In-Reply-To` | Message-ID of the message being answered, or the request's reference when none. |
| `References` | The request's reference `<reply-<token>@AppDomain>` plus earlier Message-IDs of the thread. |
| `Auto-Submitted` | `auto-generated` on acknowledgements and close/reopen notices, so Gitea's own replies are dropped at intake. |

The request reference is `<reply-<token>@AppDomain>` (no unique suffix). Intake reads a token from `reply-` up to the first `.` or `@`; base32 has no `.`, so the unique suffix never becomes part of the token.

## Inbound dispatch

Applied to each unseen message, in this order:

1. If `Auto-Submitted` is set to anything other than `no`, or the message is an out-of-office reply, **drop** it: no request, no comment (FR-002, existing `isAutomaticReply`).
2. Collect desk reply tokens from `To`, `Delivered-To`, `References` and `In-Reply-To`, verifying each with the desk decoder. If one verifies and its request exists, **add a public comment** to that request (FR-008, FR-009). If the sender is not a participant, add the sender as a CC participant (FR-010). Sender attribution follows FR-004 and FR-011.
3. Else, if `To` or `Delivered-To` contains the plain desk address, **create a request** in that desk (FR-002). `To` and `Cc` addresses other than the desk address become CC participants (FR-006). The acknowledgement is sent after creation (FR-027).
4. Else, try the existing user reply token (`services/mailer/token`). This is the unchanged path for user notifications.
5. Otherwise **ignore** the message. The current loop leaves such a message unseen; the desk path must not add a new failure mode here.

A token that verifies but points to a deleted or moved request is treated as a new request sent to the desk address (edge case): the request is created as in step 3, using the desk address recorded for the repository the message was sent to, or dropped when that desk no longer exists.

## Body handling

- Plain text: `extractReply` removes quoted text and signatures. Quick actions are read only from the new part (FR-014).
- HTML only: converted to Markdown (research §12, open item). Inline and remote images follow FR-028 to FR-030.
- Attachments: stored under the instance's attachment rules. A refused attachment produces a notice to the sender (FR-003, edge case).

## Errors

- A message that cannot be parsed is logged at error level and left unseen, as today.
- Intake events are logged at debug level with desk, request number, sender address and the attachment and image counts (FR-038).
