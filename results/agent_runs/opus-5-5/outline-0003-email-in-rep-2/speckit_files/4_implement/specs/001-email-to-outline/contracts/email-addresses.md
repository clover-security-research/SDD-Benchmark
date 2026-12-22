# Contract: Email Address Grammar and Outgoing Emails

**Feature**: `001-email-to-outline` | Research: R12, R13, R16, R17

## Inbound address grammar

```abnf
inbound-address  = local-part "@" INBOUND_EMAIL_DOMAIN          ; domain compared case-insensitively
local-part       = collection-local / reply-local
collection-local = slug-part "-" token [ "+" page-ref ]          ; total base length ≤ 64
slug-part        = 1*53( %x61-7A / DIGIT / "-" )                 ; no leading/trailing/double "-"; "collection" if empty
token            = 10( %x61-7A / DIGIT )                         ; CSPRNG
page-ref         = url-id / document-slug                        ; resolved with parseDocumentSlug
url-id           = 10( ALPHA / DIGIT )                           ; case as delivered
reply-local      = "reply+" thread-token
thread-token     = 26base32 16base32                             ; lowercase RFC 4648 alphabet, no padding
```

**Resolution rules**

| Input | Result |
|---|---|
| `collection-local` whose token is unknown | Not stored; log only |
| Token known, stored `localPart` ≠ delivered base local part (lowercased) | Treated as unknown |
| Address retired, collection deleted/archived | `dropped` / `address_turned_off` |
| Team preference off or rollout flag missing | `dropped` / `feature_disabled` (shown "Address turned off") |
| `page-ref` unresolvable / not editable by sender / other team / deleted / archived / template / draft | Filed as new page; sender-visible result identical to normal filing |
| `reply-local` MAC invalid | Not stored; log only |
| `reply-local` valid, thread or document deleted | `dropped` / `thread_not_found`, nothing sent |

## Comment notification headers (FR-026)

For `CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail`, when `InboundEmailHelper.isEnabled(team)`:

| Header | Value |
|---|---|
| `Reply-To` | `reply+<thread-token>@<INBOUND_EMAIL_DOMAIN>` where thread = `comment.parentCommentId ?? comment.id` |
| `Message-ID`, `References`, `In-Reply-To` | Unchanged (built by `BaseEmail`) |

When disabled: unchanged current behaviour (actor email when `readEmail` allowed, else default).

## New outgoing emails (`server/emails/templates/`)

All set `Auto-Submitted: auto-generated` and `X-Outline-Notification: inbound-email`, are sent only to the matched user's **account** email, never to the `From` address, and are never sent for `auto_generated`, `unknown_sender`, `no_access`, `address_turned_off`, `thread_not_found` or `duplicate` outcomes. Category: transactional (no unsubscribe).

| Template | Trigger | Content |
|---|---|---|
| `InboundEmailFiledEmail` | `filed` / `appended` / `failed` with `too_large`/`too_many_attachments` (FR-025, edge case) | Page title + link; skipped attachments (name, size); for appends the text of the paragraph above the new section; for failures, what was skipped or why nothing was filed |
| `InboundEmailConfirmSenderEmail` | `awaiting_confirmation` (FR-024) | Subject, received time, target collection name or document title, single confirmation link `/email/confirm/<id>?token=…`, expiry date, "If you did not send this, ignore this email." |

No email is sent for comment replies (the reply itself appears in the thread and normal notifications follow).
