# Contract: Emails and User Interface

UI strings use the existing `t()` extraction; do not edit translation files by hand.

## Emails

All extend `BaseEmail`, take only ids and `to` as props, load the rest in `beforeSend`, and return false when no longer relevant. `to` is always the account address. New templates send automatic-mail headers.

| Template | When | Content and rules |
| --- | --- | --- |
| `InboundEmailConfirmEmail` | Message held | Subject, time received, link, 7-day expiry. Sent only if still `held`. Accepts several messages for the combined form |
| `InboundEmailFiledEmail` | Page created or section added | Page title and link; omitted files; for additions, the paragraph above. If `+<page>` could not be used: "We couldn't add this to the page you named, so it was filed as a new page.", identical in every case |
| `InboundEmailFailedEmail` | Verified or confirmed message not filed or posted | General reason. Never names a page, collection or thread |

- The quoted paragraph requires the `PreviewsInEmails` preference and that the sender can read the page when the email is sent.
- Nothing is sent for: unknown senders, no access, automatic mail, duplicates, posted comments, or mail Outline sent.
- `CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` use the thread address as `replyTo` when the feature is on, and are unchanged when it is off. `Message-ID` and `References` stay as they are.

## Screens

| Place | Behaviour |
| --- | --- |
| Collection menu → **Email to collection** | Managers always see it; others only when an address exists. Loaded on pointer enter and on open, like subscriptions |
| Dialog | Address with copy button and "Anyone who can see this collection can send email here". Managers also get the switch, regenerate and turn off (each with a confirmation), take over, and **Recent messages** |
| Collection Overview footer | "Send email to this collection" with copy button. Not rendered in shared views |
| Collection notice, managers | Shown when `needsTakeOver`: explains that mail from view-only senders is not being filed, with **Take over** |
| Page header | "Sent by {{ name }} via email" and **View original message** |
| Added section, in page content | Level 2 heading with date and subject; then "Sent by {{ name }} via email" and a **View original message** link; body; files |
| Page history | Sender with "via email", plus "on behalf of {{ name }}" where relevant |
| Page share popover | "People who can view this page can add to it by email", for those who can manage sharing |
| **Settings → Security** | "Email to Outline" switch beside commenting and sharing |
| `/email/confirm/:id` | Outside the signed-in routes. Subject, time, two buttons, and states for done, expired and invalid |

Accessibility: controls have labels, copying is announced through the existing toast, log status is text and not colour alone, and dialogs use the existing focus handling.
