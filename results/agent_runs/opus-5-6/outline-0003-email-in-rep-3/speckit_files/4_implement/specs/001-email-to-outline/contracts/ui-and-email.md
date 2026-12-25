# Contract: Interface and Emails

Strings are US English, wrapped in `t()`. Nothing below is shown when the feature is unavailable.

## Interface

| Place | Who | Content |
|-------|-----|---------|
| Collection menu → **Email…** | `readEmailAddress` | opens the dialog; members without an address to copy do not see it |
| Dialog, off | managers | explanation, that messages from people with view-only access are filed on their behalf, **Turn on email** |
| Dialog, on | all with access | address, copy button, "Anyone who can see this collection can send email here" |
| Dialog, on | managers | owner notice, **Regenerate address**, **Turn off email** (both confirm first), **Recent messages** |
| Collection → Overview footer | signed-in, address on | "Send email to this collection", address, copy button; not on shares |
| Recent messages | managers | table: time, sender, subject, outcome with reason, checks, page link |
| Page header | all readers | "Sent by {{name}} via email" |
| Page menu → **View original message** | signed-in readers | direct download for one, a list by sender and time for several |
| History | as today | sender's name and "via email" |
| Settings → **Features** → Email to Outline | admins | workspace switch |
| `/inbound-messages/:id` | signed-in | requested message first, then the user's other held messages; **Confirm and send**, **This wasn't me** |

The confirmation page does nothing on load. If another user is signed in it shows the generic not-found message. After sign-in the user returns to it.

## Emails

All go only to the matched user's Outline address, reload the user in `beforeSend`, are marked as automatic, and take ids as props so that no content or token reaches the queue or logs.

| Template | When | Content |
|----------|------|---------|
| `InboundEmailHeldEmail` | unverified, matched | subject, time, link to the confirmation page, expiry; states that body is not shown; no body |
| `InboundEmailFiledEmail` | page created | title, link; if redirected, the explanation below |
| `InboundEmailAppendedEmail` | section added | title, link, the text just above the section (300 characters), unless `PreviewsInEmails` is off |
| `InboundEmailFailedEmail` | verified sender, not filed or posted | generic reason; no page or thread title unless the user can read it |

**Redirect explanations**

- Page readable but not editable: "You do not have permission to edit the page you addressed, so your message was filed as a new page."
- Missing, in another workspace, or unreadable: "The page you addressed could not be found, so your message was filed as a new page." The full email is identical in all three cases.

**Changes to existing emails**: `CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` use the thread's reply address as `Reply-To` and include the marker line, in HTML and text, while the feature is available. Otherwise they are unchanged. `Message-ID`, `References` and subject never change.
