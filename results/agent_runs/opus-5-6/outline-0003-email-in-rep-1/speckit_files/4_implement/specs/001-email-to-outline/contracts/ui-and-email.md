# Contract: User interface and emails

Text below is US English and goes through `t()`. Translation files are extracted, not edited. Controls appear only when `team.inboundEmailAvailable` and the `emailToOutline` preference are both true.

## Web client

| Place | Behaviour |
|---|---|
| Collection **⋯ → Email to collection** | Dialog. Everyone with `readEmailAddress` sees the address and a copy button. Hidden for non-managers while email is off |
| Same dialog, managers | Switch to turn email on, with "Anyone who can see this collection can send email here", which also names viewers and guests; **Regenerate address** and **Turn off email**, each with a confirmation; tab **Recent messages** |
| Collection Overview footer | "Send email to this collection" with address and copy button. Loaded for signed-in people only, never on shared pages |
| Page header | "Sent by <name> via email", with **View original message**, for a `page` origin. Pages with `section` origins show "Includes sections added by email", with a list of each date, subject, sender and original. A page with only `section` origins never shows "Sent by" |
| Page **⋯** menu | **Allow additions by email** switch for `updateEmailAdditions`, and **Copy email address for this page** for people who can add |
| **Settings → Features** | New page for admins with the **Email to Outline** switch |
| `/inbound-message/:id#token` | Public page showing subject, time and address, with **Yes, I sent this** and **I didn't send this**. Loading it changes nothing. It removes the token from the address bar after reading it |

**View original message** opens `inboundMessages.original` in a new tab. Dialogs, switches and the log table follow existing accessible components.

## Emails

All new templates extend `BaseEmail`, are sent to the Outline account's email and never to `Reply-To`, are marked automatic (research R18), and receive ids only. `beforeSend` reloads the user and message and cancels if they are no longer valid. Names and subjects are rendered as escaped text and stripped of line breaks.

| Template | When | Content |
|---|---|---|
| `InboundEmailFiledEmail` | Filed or added | Title and link. For additions, up to 200 characters of the paragraph above the section. If a requested page was unavailable: "We couldn't add this to the page you asked for, so we created a new page." |
| `InboundEmailConfirmEmail` | Held | For each message: subject, arrival time, address and its own link; 7-day notice |
| `InboundEmailFailedEmail` | Verified message failed, was limited, or reply not posted | Subject and "could not be filed" or "could not be posted". No page title, thread text or names |

The new-page text is identical for every reason. The excerpt is included only if the recipient can still read the page at sending.

## Comment notifications

`CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` set `replyTo` to the thread address when the feature is available, and otherwise keep today's behaviour. `messageId` and `references` do not change. `CommentResolvedEmail` and page notifications do not change.
