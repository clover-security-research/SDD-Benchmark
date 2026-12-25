# Contract: Comment Reply by Email

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Research**: R9, R2, R4, R10

Defines what a comment notification email carries and how a reply to it is processed. There is no new public API; the contract is the email header and address format plus the processing rules in `ProcessInboundEmailTask` with `inboundEmailReplier`.

## Outgoing notification (changed)

Applies to `CommentCreatedEmail` (new comment and reply) and `CommentMentionedEmail` (mention in a comment).

| Header or field | Value | Notes |
|---|---|---|
| `Reply-To` | `<reply local part>@<INBOUND_EMAIL_DOMAIN>` | Set through the existing `replyTo()` hook in `BaseEmail`. Only when the workspace preference `InboundEmail` is on and the feature is available. Otherwise the current behaviour (actor email when `readEmail` allowed) is kept. |
| `Message-ID` | unchanged (`Notification.emailMessageId`) | FR-030: existing identifiers are kept. |
| `References` | unchanged (`Notification.emailReferences`) | FR-030. |
| `From` | unchanged | |
| `Subject` | unchanged | Subject changes would break threading (existing note in `BaseEmail`). |

**Reply address derivation** (research R9):

```text
thread root = the root comment of the notified thread
local part  = hex(root.id without dashes) || hex(HMAC-SHA256(key, root.teamId || root.id)[0..16])
key         = HMAC-SHA256(SECRET_KEY, "inbound-email-reply")
```

- The same address is produced for every recipient of the thread (FR-026).
- The address stays valid while the root comment exists and the workspace feature is on (FR-026).
- The address has no hyphen, so it is never mistaken for a collection address.

## Incoming reply (processed by `ProcessInboundEmailTask`)

**Routing**: A recipient whose local part (before any `+`) has no hyphen is a reply. Validate length 64 and hex characters. Otherwise the message is routed as a collection address (see [collection addresses](./collection-email-api.md)).

**Verification**:
1. Split the 64 characters into the comment id (first 32) and the tag (last 32).
2. Load the comment by id, including its document and team. If missing or deleted: outcome `Failed`, reason "Comment no longer exists" (spec edge case).
3. Recompute the tag with `comment.document.teamId` and compare with `safeEqual`. If it does not match: outcome `Dropped`, reason "Reply address not valid for this workspace" (spec edge case, cross-workspace).
4. Find the sender. Match `lower(User.email)` within the thread's workspace, active and not suspended (FR-017). If none: outcome `UnknownSender`, no reply sent (FR-018).
5. Check the sender may comment: `can(sender, "comment", document)` (FR-027). If refused: outcome `NoAccess`, reason includes the workspace commenting setting, no comment created (US3 AC2).
6. Check the sender can read the document: `can(sender, "read", document)`. If refused: outcome `Dropped` (spec edge case).

**Processing**:
1. Parse the body. Remove quoted text and signatures with `email-reply-parser` (R4). If the remainder is empty or whitespace only: outcome `Dropped`, reason "Empty reply" (FR-029).
2. Inside a transaction, call `inboundEmailReplier`:
   - Create the comment through the new `commentCreator` command, extracted from `comments.create`, with `parentCommentId` set to the comment the reply addresses, and the author set to the sender.
   - If the thread is resolved (`resolvedAt` set), clear `resolvedAt` and `resolvedById` on the thread root, so the thread reopens (FR-028, US3 AC3).
   - Set `InboundMessage.commentId`, `outcome = Replied`, and `actingUserId = sender`.
   - Emit the normal comment events with `data.source = "email"` (FR-041).
3. After commit, schedule the usual comment notifications through the existing `CommentCreatedNotificationsTask` path. Other subscribers are notified as usual (US3 Independent Test).

**Idempotency**: The `InboundMessage` row for the message is checked for `commentId` inside the same transaction, so a retry after a successful commit does not create a second comment (FR-038).

**Failures**: Processing errors follow the task retry policy (three attempts with backoff). After the last failure the outcome is `Failed` with a reason, and no confirmation is sent (FR-039). Replies do not receive a confirmation email at all, because the spec only requires a confirmation for collection mail (FR-011).

## Outcome summary for replies

| Case | Comment created | Outcome | Reason |
|---|---|---|---|
| Valid reply | yes | `Replied` | none |
| Sender not a workspace user | no | `UnknownSender` | none |
| Sender cannot comment | no | `NoAccess` | commenting restricted |
| Sender cannot read document | no | `Dropped` | no access |
| Empty after stripping | no | `Dropped` | Empty reply |
| Comment deleted | no | `Failed` | Comment no longer exists |
| Token from another workspace | no | `Dropped` | not valid for this workspace |
| Feature off for workspace | no | `Dropped` | feature turned off (FR-035) |

## Tests

- Unit tests for the reply address encode and verify (`server/inbound/replyAddress.test.ts`): round trip, tampered tag, token from another team, length and charset checks.
- Parsing tests for `email-reply-parser` with fixtures covering Gmail, Outlook and Apple Mail quoting, and a signature-only reply.
- `inboundEmailReplier` tests with a resolved thread, a deleted comment and a retry after commit.
- Email template test: `CommentCreatedEmail` and `CommentMentionedEmail` set `Reply-To` to the reply address for every recipient of the same thread, and keep `Message-ID` and `References` unchanged. Extend `server/emails/templates/NotificationEmails.test.ts`.
