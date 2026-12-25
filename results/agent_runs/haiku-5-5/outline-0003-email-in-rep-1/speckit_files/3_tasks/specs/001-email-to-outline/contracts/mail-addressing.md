# Contract: Mail Addressing and Message Formats

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md)

Defines the address grammar, outbound reply headers and confirmation content that both sides depend on. Changing any rule here is a breaking change for addresses already published to users.

## Collection addresses

Grammar:

```text
local      = slug "-" token [ "+" page ]
slug       = 1*( a-z / 0-9 / "-" )        ; collection slug, cosmetic for routing
token      = 10( a-z / 0-9 )              ; random, unique across the instance
page       = 10( a-z / 0-9 )  /  slug     ; 10-char URL id or full document slug
domain     = INBOUND_EMAIL_DOMAIN
```

Routing rules:

1. Lowercase the local part and the domain. Matching is case-insensitive (spec Edge Cases).
2. Split at the first `+`. The part before is `slug-token`; the part after, if any, is `page`.
3. Take `token` as the substring after the last `-`. It must be exactly 10 characters.
4. Look up an active address (`deletedAt IS NULL`) by `token`. Any other address is "Address turned off" when the token exists but is deleted, and dropped silently when it does not exist (no reply, no sender disclosure).
5. The collection slug is not used for routing.

## Comment reply addresses

Grammar:

```text
local   = "reply." thread-id "." sig
thread-id = 32( 0-9 / a-f )     ; root comment UUID without hyphens
sig       = 16( 0-9 / a-f )     ; first 16 hex chars of HMAC-SHA256(key, "comment-reply:" + threadId)
domain    = INBOUND_EMAIL_DOMAIN
```

- Dots never occur in collection slugs or tokens, so `reply.` local parts cannot collide with collection addresses.
- `key` is derived from `SECRET_KEY` with a fixed label, so the address is unforgeable and needs no storage (spec, Comment Reply Address).
- The same address is used in every notification for the thread (FR-023).
- A reply whose signature does not verify is dropped with no reply, no sender disclosure and no `InboundMessage` row, matching the unknown-address rule.

## Outbound headers

| Mail | Headers added | Headers that must not change |
|---|---|---|
| Comment notifications (new comment, reply, mention) | `Reply-To: <reply address>` through `BaseEmail.replyTo` | `Message-ID`, `References`, `In-Reply-To`, subject (FR-026) |
| Sender confirmations | `Auto-Submitted: auto-replied`, `X-Outline-Email: confirmation` | none |

Comment notifications omit `Reply-To` when the feature gate is closed for the workspace (FR-038).

## Sender confirmations

Sent to the sender's account email (FR-020), through `EmailTask` with the `InboundEmailConfirmationEmail` template.

- **New page (Filed)**: subject "Filed in <collection name>". Body contains the page title and a link to the page, the same link for anyone who can see the collection.
- **Append (Added to page)**: body contains the page title, the link, and the paragraph immediately above the appended section, quoted as plain text (FR-020, User Story 4 scenario 5).
- **Reply (Replied)**: body contains the thread's document title and a link to the comment.
- No confirmation for `Unknown sender`, `No access`, `Address turned off` or `Failed` (spec Assumptions, "Confirmation emails").

Confirmations are not sent to any address that matched no active user.

## Inbound loop rules

A message is not processed (and is recorded as `failed` with reason "Automated message" when it reaches the log) if any of these hold:

- `Auto-Submitted` is present and not `no`.
- `Precedence` is `bulk`, `junk` or `list`.
- `X-Outline-Email` is `confirmation`.
- `From` is empty, or the message is a bounce (`Return-Path` empty).

## Page and section format

- **Title**: the subject, trimmed, with "Re:" and "Fwd:" kept (FR-004). Empty subject becomes "No subject". Truncated to the document title maximum.
- **New page body**: converted HTML (or plain-text fallback), then file blocks for attachments that fit the upload limit, then a note for each skipped attachment (FR-006).
- **Appended section**: heading containing the local date and the subject (FR-015), then the converted body, then attachments and images as above.
- **Header**: "Sent by <sender name> via email" when the sender is not the page author (FR-018), and "Sent by <sender name> via email" for every email-created page (FR-021).
