# Contract: Email Address Grammar, Outbound Headers and Confirmation Email

This contract covers the interfaces that people and mail systems see.

## Inbound address grammar

All addresses use the domain `INBOUND_EMAIL_DOMAIN`, compared case-insensitively. Local parts are lowercased before parsing.

```abnf
collection-address = slug "-" token [ "+" page ] "@" domain
slug               = 1*40( %x61-7A / DIGIT / "-" )   ; decorative, ignored by lookup
token              = 10( %x61-7A / DIGIT )             ; CSPRNG, unique forever
page               = url-id / document-slug           ; parsed with shared parseDocumentSlug
url-id             = 10( ALPHA / DIGIT )
reply-address      = "reply+" thread-token "@" domain
thread-token       = 52( %x61-7A / "2"-"7" )           ; base32(uuid) ‖ base32(mac128)
```

**Parsing rules**

- **Address type**: A local part that starts with `reply+` is always a reply address. Collection slugs cannot produce it because the `+` follows the token.
- **Collection token**: For collection addresses, the token is the 10 characters immediately before the first `+`, or before the end of the local part, and it must be preceded by `-`.
- **Retired tokens**: A token that matches a retired row gives `address_inactive`. An unknown token produces no row, only a log line.
- **Page**: `page` is used as the page id only after a valid token is found. An unknown or forbidden `page` falls back to a new page (FR-016).

## Outbound comment notifications (FR-018)

These templates are affected:

- `CommentCreatedEmail` (new comment and reply)
- `CommentMentionedEmail` (mention in a comment)
- `GroupCommentMentionedEmail` (group mention in a comment)

| Header | When email-in is enabled for the team | Otherwise |
|---|---|---|
| `Reply-To` | `reply+<thread-token>@<INBOUND_EMAIL_DOMAIN>`, where the thread is `comment.parentCommentId ?? comment.id` | Unchanged (the actor's email when `readEmail` allows it, else default) |
| `Message-ID` | Unchanged (`Notification.emailMessageId(notification.id)`) | Unchanged |
| `References` | Unchanged (`<threadId-comments@base>` or `<documentId-mentions@base>`) | Unchanged |

`replyTo` in `BaseEmail` is synchronous. The team needed for `isEnabledForTeam` is therefore loaded in each template's `beforeSend` and passed as `inboundReplyTo?: string` in the before-send props.

## Confirmation email: `InboundEmailConfirmationEmail` (FR-015)

- **Location**: `plugins/inbound-email/server/email/templates/InboundEmailConfirmationEmail.tsx`, registered with `Hook.EmailTemplate`.
- **Recipient**: The matched user's `User.email`, reloaded in `beforeSend`. It is never an address taken from the message. `beforeSend` returns `false` if the user is suspended or deleted, or can no longer `read` the document.
- **Category**: Transactional, with no unsubscribe (spec open question 4).
- **Extra header**: `Auto-Submitted: auto-replied`. This needs an optional `headers` field on `mailer.sendMail` and on the `BaseEmail` render data (research R13).

| Variant | Subject | Body |
|---|---|---|
| Filed | `Filed “{{title}}” in {{collection}}` | Page title, link button, "Sent by you via email". If unverified: "This message couldn’t be verified, so it was filed on behalf of {{owner}}." If files were skipped: "These files were left out because they are larger than {{limit}}: …" |
| Appended | `Added to “{{title}}”` | Page title, link button, quoted paragraph directly above the new section (plain text, at most 300 characters, only when the user can `read` the page), and the same unverified and skipped-file notes |

**Props** (task input, must stay backward compatible):

```ts
{ to: string, userId: string, documentId: string, inboundMessageId: string, variant: "filed" | "appended" }
```

**Quoted paragraph**: The quote is computed in `beforeSend` from the persisted document and the `DocumentEmailSource` boundary. It is not stored in the task input.

## Appended section layout (FR-017)

```text
## 2027-01-04 — Fwd: Price change for nitrile gloves     ← heading level 2, or the date only when the subject is empty
Sent by Dana Ruiz via email · View original message      ← paragraph; the link is /api/documentEmailSources.original?id=<id>
                                                           "(unverified)" is appended after the name when FR-021 failed
<converted body…>
<attachment blocks…>
Left out (too large): big.zip (48 MB)                     ← only when files were skipped
```

For new pages, the attribution is not inserted into the body. `DocumentMeta` renders it from `sourceMetadata`.
