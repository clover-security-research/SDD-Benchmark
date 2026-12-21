# Contract: Emails Sent by the Feature

All templates extend `BaseEmail` in `server/emails/templates/` and are sent through the existing mailer and `EmailTask`.

Rules common to the four new templates:

- **Recipient** is always the matched user's Outline email address, reloaded in `beforeSend`. `beforeSend` returns `false` when the user no longer exists, is suspended, or the feature is no longer available for the workspace.
- **Headers**: `Auto-Submitted: auto-generated`, `X-Auto-Response-Suppress: All`, and an Outline marker header used for loop detection.
- **Never sent** in response to automated mail, to unknown senders, or to senders who cannot read the destination collection.
- Text uses US English, full sentences, and the recipient's language through the existing translation helper.
- Category: notification. There is no unsubscribe link in this release (spec assumption: confirmations are not optional).

## `InboundEmailFiledEmail`

Sent after a message is filed or appended (FR-028).

| Content | Rule |
|---|---|
| Page title and link | Always. |
| Mode | "was filed as a new page" or "was added to the page". |
| Paragraph above the new section | Append only (FR-018). The page is one the recipient has just been verified able to read. Truncated to 300 characters. |
| Skipped files | Names of attachments over the size limit (FR-008). |
| Fallback | When a `+<page>` target was not used for any reason, the email is byte-for-byte the "new page" variant and does not mention the target (FR-017). |

## `InboundEmailConfirmRequestEmail`

Sent when a message from a matched but unverified sender is held (FR-021).

| Content | Rule |
|---|---|
| Subject line | "Did you send this? Confirm to file it." |
| Message details | Subject, date received, and destination: the collection name, or for a reply the document title. Destination names are included only if the recipient can currently read them; otherwise "a collection" / "a comment thread". |
| Link | To `/email/confirm` with the confirmation id and the secret in the URL fragment. Valid 7 days, single use. Opening it does nothing until the button is pressed. |
| Guidance | "If you did not send this message, ignore this email. Nothing will be filed." |
| Limit | At most 5 per user per 24 hours. |

## `InboundEmailHeldDigestEmail`

At most one per user per day, listing held messages that did not get an individual request (FR-023). Each entry has the same details and its own link. Sent by the daily cron task.

## `InboundEmailFailedEmail`

Sent to a matched and verified (or confirmed) sender when the message could not be filed or a reply could not be posted (FR-034, edge cases).

| Reason | Text states |
|---|---|
| Reply: thread or document unavailable, or commenting not allowed | "Your reply could not be delivered." No document or thread detail. |
| Reply too long | The limit. |
| Message too large / too many attachments / page too large | The limit that was exceeded. |
| Processing failed after retries | That the message was not filed and can be sent again. |

Not sent for: unknown sender, not permitted, address turned off, feature off, automated, rate limited, empty reply.

## Changed templates

`CommentCreatedEmail`, `CommentMentionedEmail`, `GroupCommentMentionedEmail`:

| Header | Feature available for the workspace | Otherwise |
|---|---|---|
| `Reply-To` | `reply+<thread-token>@<INBOUND_EMAIL_DOMAIN>` | Unchanged from today. |
| `Message-ID`, `References`, `In-Reply-To` | Unchanged. | Unchanged. |

The thread token is the same for every recipient of notifications about the thread and grants nothing by itself (FR-030, FR-031).
