# Contract: Comment Notification Reply Address

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: R8, R9

This contract describes the headers that comment notification emails carry when the feature is on for the workspace. It is the interface that mail clients and the inbound pipeline rely on.

## Scope

Applies to these templates, which already send comment notifications:

- `CommentCreatedEmail` (new comment and reply notifications)
- `CommentMentionedEmail` (mention notifications)

Other notification emails are unchanged.

## Reply address

| Property | Value |
|----------|-------|
| Format | `reply.<token>@<inbound domain>` |
| Token | First 20 lowercase hex characters of `HMAC-SHA256(SECRET_KEY, "inbound-reply:" + threadRootCommentId)` |
| Thread root | The top-level comment of the thread (the comment itself, or its `parentCommentId` for replies) |
| Same for all recipients | Yes. Every recipient of the same thread receives the same address (FR-027). |
| Carries user identity | No (spec key entity) |
| Validity | While the root comment exists and the workspace has the feature on (FR-027, FR-007) |

## Headers

When the feature is on for the notification's workspace:

| Header | Value |
|--------|-------|
| `Reply-To` | The thread reply address. Replaces the commenter-address rule in `CommentCreatedEmail.replyTo` (R9). |
| `Message-ID` | Unchanged from the existing `Notification.emailMessageId(notification.id)` (FR-031). |
| `References` | Unchanged from the existing `Notification.emailReferences(notification)` (FR-031). |
| `Subject` | Unchanged. |

When the feature is off for the workspace or the instance:

- `Reply-To` is unchanged from current behavior (the commenter address when the recipient can read it, otherwise the mailer default).
- The reply address is not added to the email body or headers.

## Body

The notification text includes no reply instructions beyond the existing copy. The reply address is not printed in the body, so forwarded notifications keep the same address (spec edge case) and clients reply to it directly.

## Reply processing (summary for the inbound side)

A message to the reply address is accepted only when:

1. The provider authentication passes (`inbound-provider-webhooks.md`).
2. The recipient resolves through HMAC to a comment thread whose document still exists.
3. The `From` address matches an active user in that thread's workspace (FR-020).
4. The sender passes the workspace commenting rule and can access the document (FR-029).

Outcomes: `Replied` on success; `Dropped` when the feature is off for the workspace; `Unknown sender` when no active user matches; `Failed` with reason when the thread or comment was deleted, or when the posting fails. A sender without comment permission is recorded as `Dropped` with reason "Commenting is not allowed" and no comment is posted (FR-029).

## Stability

- The token changes only if `SECRET_KEY` changes. Operators rotating that secret will invalidate existing reply addresses. This must be called out in the self-hosted setup guide.
- The `reply.` prefix is reserved. Collection addresses cannot produce a `.` in their local part, so the two formats do not collide.
