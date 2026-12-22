# Contract: Delivery-failure notice ("bounce") email

Templates: `templates/zerver/emails/email_mirror_bounce.subject.txt`,
`.html` and `.txt`. They are built with the existing email template
pipeline (`tools/inline-email-css` / `send_email`).

## When it is sent (FR-030)

A notice is sent only if **all** of these hold:

- the sender is verified (see [inbound-email.md](inbound-email.md));
- `Auto-Submitted` is absent or `no`;
- the message is not `multipart/report`;
- the envelope `MAIL FROM` is not empty;
- `Precedence` is not one of `bulk`, `junk`, `list`;
- there is no `X-Autoreply` or `X-Autorespond` header;
- `RateLimitedEmailMirrorBounce` (keyed on the `From` address) allows it.

## Headers

| Header | Value |
|--------|-------|
| From | `FromAddress.NOREPLY`, display name "<INSTALLATION_NAME> email gateway" |
| To | the verified `From` addr-spec |
| Subject | `Your email could not be posted` (translated via the realm's default language, if a realm is known) |
| Auto-Submitted | `auto-replied` |
| In-Reply-To / References | the original `Message-ID`, if present |

## Context variables (closed set)

| Variable | Notes |
|----------|-------|
| `reason` | One of `permission_denied`, `too_large`, `malformed`, `address_not_accepting_mail`, `conversation_unavailable` |
| `size_limit_mb` | Only for `too_large` |
| `excerpt` | The sender's **own** extracted body, truncated to 1,000 characters. Omitted for `malformed`. |
| `conversation_url` | Only for `conversation_unavailable` when the token still exists (expired) and the user can still access the message. Contains no message content. |
| `realm_url` | Only when the realm is known and the sender is a member of it |

The context has **no** channel name, channel id, topic, or other
people's content (FR-031, FR-032). The wording for
`address_not_accepting_mail` is the same for unknown, revoked, disabled
and archived addresses.

## Reason texts (English source strings)

- `permission_denied`: "You don't have permission to post this message."
- `too_large`: "Your email was larger than the {size_limit_mb} MB limit."
- `malformed`: "Your email could not be read."
- `address_not_accepting_mail`: "This address is not accepting email."
- `conversation_unavailable`: "This conversation is no longer available for replies by email."
