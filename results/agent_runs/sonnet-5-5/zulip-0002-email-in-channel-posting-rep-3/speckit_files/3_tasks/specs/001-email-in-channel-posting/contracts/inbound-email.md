# Contract: Inbound Email Behavior

Applies to all ingestion paths (built-in SMTP `email_server`, IMAP
`email_mirror` command, `send_to_email_mirror`), which all converge on
`process_message`.

## Recipient classification

| Recipient local part | Handling |
|---|---|
| `mm` + 32 hex | Reply address |
| `<slug>.<32 hex>` matching `Stream.email_in_token` | Channel address |
| Legacy `ChannelEmailAddress` token | Legacy behavior (unchanged) |
| `postmaster` | Forwarded to `ZULIP_ADMINISTRATOR` (unchanged) |
| anything else | Rejected `550 5.1.1`, audited |

## Decision table (channel address)

| Server on | Channel on / not archived | Authenticated | User matched & can post | External opt-in | Result | Bounce |
|---|---|---|---|---|---|---|
| no / no | – | – | – | – | reject (generic 550), audit | none |
| yes | yes | yes | yes | – | post as user | – |
| yes | yes | yes | no (no permission) | – | no post | to sender, reason + truncated own text |
| yes | yes | yes | no matching user | on | post as gateway bot, labeled unverified external | none |
| yes | yes | yes | no matching user | off | no post, audit | none |
| yes | yes | no | – | on | post as gateway bot, labeled unverified external | none |
| yes | yes | no | – | off | no post, audit | none (at most a generic notice with no content or channel) |
| yes | yes | – | auto-submitted/bulk/list | – | dropped silently | none |

## Decision table (reply address)

Post only if: token valid and unexpired; sender authenticated and
equals the address owner; user active; user can still access the
target (channel permission check; DM recipients still active); not
automated mail. Otherwise no post; error email only to the authenticated
owner and without message content.

## Posted message format

- Topic: subject with `Re:`/`Fwd:` prefixes stripped; empty → "Email with no subject"; honors `topics_policy` (existing logic).
- External sender: body starts with `**From (unverified external sender):** <address>`; author is the email gateway bot.
- Attachments: appended as Markdown links; inline images as Markdown images.
- Remote images: initially a link; replaced by an uploaded image if the background fetch succeeds.

## Error email (bounce)

From `NOREPLY_EMAIL_ADDRESS`, header `Auto-Submitted: auto-replied`,
sent only to an authenticated, matched, active sender; max 1000
characters of the sender's own text; channel named only if visible to
that sender; rate limited per recipient.

## Audit log line

`email_mirror: outcome=<..> sender=<addr> user_id=<..|-> channel_id=<..|-> reason=<code>`
(no body, token truncated to 6 characters).
