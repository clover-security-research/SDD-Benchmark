# Contract: Email Addresses and Processing Rules

What senders and mail systems can rely on. `<domain>` is `INBOUND_EMAIL_DOMAIN`.

## Address grammar

```text
collection-address = local-part [ "+" page-ref ] "@" domain
local-part         = slug "-" token
slug               = 1*40( a-z / 0-9 / "-" )      ; slugified collection name, or "collection"
token              = 10( a-z / 0-9 )              ; unpredictable
page-ref           = url-id / page-slug
url-id             = 10( A-Z / a-z / 0-9 )        ; the page's URL id
page-slug          = 1*( a-z / 0-9 / "-" ) "-" url-id

reply-address      = "reply+" thread-token "@" domain
thread-token       = thread mac
thread             = 26( a-z / 2-7 )              ; root comment UUID, base32, lowercase, no padding
mac                = 26( a-z / 2-7 )              ; first 128 bits of HMAC-SHA256, base32
```

- Local parts are matched case-insensitively. `page-ref` keeps its case, because URL ids are case-sensitive. If a mail system has lowercased it, the page is not found and the message is filed as a new page.
- A collection has at most one active address. Retired addresses are never reissued.
- `mac = HMAC-SHA256(k, "v1:" + <thread UUID>)`, where `k` is derived from `SECRET_KEY` for this purpose only. Compared in constant time.
- The thread token is the same for everyone notified about a thread. It identifies the thread. It is never evidence of who is sending.

## Sender rules

Applied to every message, in order. The first failing rule decides the outcome.

| # | Rule | Outcome on failure | Email sent |
|---|------|--------------------|------------|
| 1 | The feature is enabled for the workspace and the address is active and its collection is active | `address_off` | none |
| 2 | `From` contains exactly one mailbox, and it equals (case-insensitively, whole address) the email of a user in the address's workspace who is not suspended and has signed in | `unknown_sender` | none |
| 3 | The message is verified for the `From` domain (below) | `unverified` | optional notice to the matched user, at most one per day |
| 4 | Collection address: the sender can `read` the collection. Reply address: the sender can `read` and `comment` on the document | `failed` with a reason (collection). Silent drop (reply) | none |
| 5 | Per-sender rate limit | `failed`, reason `rate_limited` | none |

For reply addresses the workspace is the one the thread's document belongs to.

**Verified** means one of:

1. The provider reports a DMARC pass.
2. The provider reports no DMARC policy for the `From` domain, reports an SPF pass, and the envelope sender's organisational domain equals that of the `From` domain.
3. The provider reports a DKIM pass, and the raw message has a valid DKIM signature whose signing domain's organisational domain equals that of the `From` domain.

A provider result of fail is never overridden.

Amazon SES reports "no DMARC policy" as a DMARC verdict of `GRAY`. Mailgun reports no DMARC verdict at all, so only rule 3 can verify mail received through Mailgun.

All permission checks use the sender's permissions at processing time and are repeated inside the transaction that writes the result (FR-012).

## Collection address without `+<page>`

- Creates a published page at the top level of the collection.
- Title: the subject, unchanged apart from trimming and truncation to the title length limit. No subject: "Email received <date>".
- Content: the HTML body through the HTML import conversion. Plain text when there is no HTML part.
- Actor: the sender if they can `createDocument` in the collection. Otherwise the address owner, if the owner is active and can. Otherwise `failed` with reason `owner_ineligible`.
- File attachments: stored and added as file blocks at the end. Over the size limit or beyond the count limit: skipped and named in a final paragraph and in the confirmation.
- Embedded images (`cid:` and `data:`): stored and shown in place when they are PNG, JPEG, GIF or WebP.
- Linked images: copied subject to FR-017, otherwise left as links.
- The original message is stored with the page.

## Collection address with `+<page>`

The target is accepted only if all of these hold:

- It is found by URL id or slug in the address's workspace.
- It is published, not archived, not deleted and not a template.
- It is in the address's collection and the sender can `read` it, **or** it is elsewhere and the sender can `update` it.

If accepted, a section is appended at the bottom: a heading "<date> – <subject>", then the body, file blocks and images as above. Existing content is not changed.

- Actor: the sender if they can `update` the page. Otherwise (only possible for a page in the address's collection) the address owner, if active and able to `update` it. Otherwise `failed` with reason `owner_ineligible`.

If not accepted, for any reason, the message is handled exactly as if `+<page>` were absent. The outcome is `filed`. The log entry and confirmation do not mention the page reference.

## Reply address

- The thread's root comment and its document must exist and not be deleted. Otherwise the message is dropped.
- Automatically generated messages are dropped.
- Text: the plain-text part with quoted text and signature removed. Posted as plain paragraphs. Attachments are ignored.
- Empty text, or text over the comment length limit: not posted. The verified sender is told why.
- Resolved thread: reopened and posted if the sender can `unresolve` it. Otherwise dropped.
- The reply is created as the sender through the same code path as a reply in Outline, so notifications and live updates are the same.

## Emails Outline sends in response

| Email | To | When | Contents |
|-------|----|------|----------|
| Confirmation (filed) | the sender's Outline email address | after `filed` | page title, link, skipped items |
| Confirmation (added) | the sender's Outline email address | after `appended` | page title, link, the paragraph above the new section, skipped items |
| Sender not verified | the matched user's Outline email address | after `unverified`, at most one per day | a fixed explanation. Nothing from the message |
| Reply not posted | the sender's Outline email address | verified reply that was empty or too long | the reason |

- Never sent to an address taken from the message.
- Never sent for `unknown_sender`, for automatically generated messages, or in response to Outline's own notifications.
- At most 30 confirmations per user per hour.
- Sent with `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`.

## Changed outbound email: comment notifications

`CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` set `Reply-To` to the thread's reply address when the feature is enabled for the workspace. `Message-ID`, `References` and `In-Reply-To` are unchanged. When the feature is off, `Reply-To` is what it is today.
