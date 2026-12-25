# Research: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings come from the repository at `a172a1775` and from public provider documentation. No NEEDS CLARIFICATION items remain. Items that need a live provider account to confirm are listed under [To confirm during implementation](#to-confirm-during-implementation); each has a safe default.

## R1. Where the code lives

- **Decision**: Core server code, not a plugin. Receiving routes are a small Koa app in `server/routes/email/`, mounted at `/email` in `server/services/web.ts` beside `/mcp`, before CSRF and CSP middleware.
- **Rationale**: Plugin API routes always mount below `/api`, but the PRD fixes `/email/inbound/ses` and `/email/inbound/mailgun`. The feature also changes core models, policies, file access and email templates.
- **Alternatives considered**: Extending `plugins/email` (a sign-in provider, wrong mount and lifecycle); a new hook type for root routes (one user only).

## R2. Authenticating Amazon SNS

- **Decision**: A small verifier in the repository using `node:crypto`. Steps, in this order:
  1. Parse a body of at most 1 MB. SNS sends JSON as `text/plain`.
  2. Require `TopicArn` to be in `SES_SNS_TOPIC_ARNS`. Unlisted topics are refused before any outbound request.
  3. Require `SigningCertURL` to be `https`, default port, no credentials, host `sns.<region>.amazonaws.com` or `sns.<region>.amazonaws.com.cn` with the region equal to the topic's, and path `/SimpleNotificationService-<hex>.pem`.
  4. Fetch the certificate with `@server/utils/fetch`, `redirect: "error"`, `allowIPAddressList: []`, 5 s timeout, 64 KB limit. Check its validity dates.
  5. Verify `SignatureVersion` 1 (SHA-1) or 2 (SHA-256) over the documented field order. Refuse anything else.
  6. Require `Timestamp` to be at most 24 hours old and at most 5 minutes ahead.
- Subscription confirmation: after the same checks, Outline builds the `ConfirmSubscription` URL itself from the topic's region, `TopicArn` and `Token`. `SubscribeURL` is never called. `UnsubscribeConfirmation` is only logged.
- **Certificate requests and FR-040**: Fetching the certificate is part of authentication, so it is the one request that can precede it. It can only reach a genuine Amazon host for a listed topic, is cached (including failures) and is limited to 10 uncached fetches per minute per instance. FR-042 permits this request; a forged notification causes no other.
- **Testing**: There is no setting to replace the host or certificate. Unit tests mock the fetch and use a generated key, so nothing exists to misuse in production (FR-042).
- **Alternatives considered**: `sns-validator` (fetches certificates itself, outside Outline's proxy and address filter); full AWS SNS SDK (large, for one HTTP call).

## R3. Authenticating Mailgun

- **Decision**: Accept only `store(notify=...)` routes. Verify HMAC-SHA256 of `timestamp + token` with `MAILGUN_WEBHOOK_SIGNING_KEY` using `safeEqual`, and accept a timestamp up to 24 hours old and 5 minutes ahead. The body is limited to 10 MB, with no file parts.
- **Single use**: The token is claimed through a unique row in `inbound_deliveries`, together with a SHA-256 of the other fields (`payloadHash`).
  - Same token, same hash, first attempt finished: answer `200`, do nothing.
  - Same token, same hash, first attempt did not finish: resume it, so a crash does not lose mail.
  - Same token, different hash: answer `406`, which tells Mailgun not to retry, and process nothing.
- **Raw message**: Read from `message-url` with `Accept: message/rfc2822`; use the `body-mime` field of the JSON response. A `forward()` payload has no `message-url` and is refused with an operator log that names the fix.
- **Hosts**: `https` on `api.mailgun.net`, `api.eu.mailgun.net` or `*.api.mailgun.net`, sent with the API key. Hosts in `INBOUND_EMAIL_MESSAGE_HOSTS` (exact `host[:port]`) may be private and may use `http`, but never receive the key. Redirects are errors for both.
- **Alternatives considered**: Redis for single use (eviction or restart would allow reuse); `body-mime` posted directly (needs a URL ending in `mime`, and buffers large bodies before the signature is known).

## R4. Reading large SES messages

- **Decision**: Use `content` from the SNS action when present. For the S3 action, read `bucketName`/`objectKey` only when they match an entry in `SES_INBOUND_BUCKETS` (`bucket` or `bucket/prefix/`). Refuse at startup, and again on read, any entry whose bucket is `AWS_S3_UPLOAD_BUCKET_NAME`.
- The client is a separate `S3Client` for real AWS in the topic's region with `followRegionRedirects`. It does not reuse `AWS_S3_UPLOAD_BUCKET_URL`, which may point at MinIO. Credentials come from the standard AWS chain. Reads stop at the size limit.
- **Rationale**: SNS notifications carry at most 150 KB of message; the S3 action supports SES's 40 MB maximum. `@aws-sdk/client-s3` is already a dependency.

## R5. Deciding whether the sender is verified (FR-007)

- **Decision**: One pure function, `evaluateSender`, takes the provider's reported results, the envelope sender and the raw headers and returns `verified` or `unverified` plus SPF/DKIM/DMARC values for the log. It fails closed.
- Preconditions: exactly one `From` header with exactly one valid address, and agreement with the provider's own parse where it gives one. No `From`, several or malformed means the message is dropped.
- "Matching domain" means the authenticated domain equals the `From` domain or is a subdomain of it. DMARC's wider alignment is left to the provider's DMARC result, so no public suffix list is needed.

| Provider | Verified when |
|---|---|
| SES | `dmarcVerdict` is `PASS`; or `dmarcVerdict` is `GRAY` and either `spfVerdict` is `PASS` with a matching envelope domain, or `dkimVerdict` is `PASS` and every `DKIM-Signature` in the message has a matching `d=` |
| Mailgun, or a relay using its format | Exactly one `X-Mailgun-Dkim-Check-Result` header, value `Pass`, **and** Outline's own check of the raw message finds a valid signature with a matching `d=` and no `l=` tag |

- **Why Mailgun needs a second check**: Mailgun reports results only as headers inside the message, and only when its spam filter is set to add headers. A sender can write the same headers. FR-007 says results stated by the sender must not count, so `X-Mailgun-*` alone can never verify. Checking the signature locally with `mailauth` (MIT, same author as `mailparser`) makes a forged header useless. `X-Mailgun-Spf` is shown in the log but never verifies, because it cannot be checked independently.
- **Effect**: Mail through Mailgun from domains with SPF but no DKIM is held for confirmation. This is allowed by FR-008 and must be in the setup guide.
- **Why every SES signature must match**: `dkimVerdict` does not say which signature passed. Otherwise a sender could add a broken signature for the victim's domain beside a valid one for their own.
- **Alternatives considered**: Reading `Authentication-Results` (written by anyone); a "trust these headers" setting (unsafe if the filter is later turned off).

## R6. Collection address format

- **Decision**: `<slug>-<token>`, lower case. The token is `randomString({ length: 10, capitalization: "lowercase" })`, which uses the cryptographic generator (about 51 bits). The slug is `slugify(name)`, cut to 40 characters, or `collection` when empty. The longest form with a page id is 40 + 1 + 10 + 1 + 10 = 62 of 64 characters.
- The whole local part is stored and unique for ever; replaced rows are kept, so an address cannot be reissued. Renaming a collection does not change its address, because people have saved it.
- With a **full page slug** a long title can exceed 64 characters. Outline accepts what it receives, but the UI and guide recommend the page id.

## R7. Finding the page after `+`

- **Decision**: Take the last 10 characters matched by `UrlHelper.SLUG_URL_REGEX`. Look for an exact `urlId` in the same workspace. If none, look for a case-insensitive match among pages the sender may add to, and use it only if there is exactly one. A new index on `lower("urlId")` supports this.
- Every other result (missing, other workspace, not viewable, not permitted, archived, deleted, draft, template, too large to extend) is the same internal `unavailable` result. It produces the same new page and the same confirmation text, so nothing is revealed (FR-029).

## R8. Thread reply address

- **Decision**: `reply+<52 characters>@domain`. The characters are lower-case base32 of the root comment's UUID (16 bytes) followed by the first 16 bytes of `HMAC-SHA256(SECRET_KEY, "email-reply:v1:" + commentId)`. Total local part: 58 characters.
- **Rationale**: Case does not matter, the thread is recoverable without a table, 128 bits cannot be guessed, and it is the same for every recipient. The token carries no permission. Changing `SECRET_KEY` invalidates old addresses.
- **Alternatives considered**: The pixel token construction (64 characters, not reversible); a random token column on `comments` (a write for every notification).

## R9. Removing quotes and signatures from replies

- **Decision**: Use `email-reply-parser` 3.x (Crisp, MIT, many languages) on the plain-text part. If there is only HTML, first remove known quote containers (`blockquote[type=cite]`, `.gmail_quote`, `#divRplyFwdMsg`, `#appendonsend`, `.yahoo_quoted`) and convert to text. Input is capped at 100 KB.
- The result becomes plain paragraphs in the comment schema. It is not parsed as Markdown, so an email cannot create mentions, images or raw links with hidden targets.
- If parsing throws or finds nothing to remove, the text is posted as received. If nothing is left, or it is over `CommentValidation.maxLength`, it is not posted and the sender is told.
- **Alternatives considered**: `planer`/talon ports (unmaintained); own rules only (weak outside English). No library exists in the repository, contrary to the PRD.

## R10. Converting the message

- **Decision**: A new `InboundEmailConverter` parses once with `mailparser` and uses `DocumentConverter.htmlToProsemirror`, the path used for HTML import. It does not go through `documentImporter`, which would remove a leading H1 and emoji, take a title from the content, and copy images with workspace-wide access.
- Order: parse, choose the HTML or text body, convert, store embedded images, copy linked images, append remaining parts as `attachment` nodes. Skipped items leave a visible line or, for linked images, the original link.
- The schema is the sanitiser: scripts, forms, styles and unknown elements have no node type. Tests must cover `javascript:` links and image sources.
- Images that point at Outline itself are kept only when they are `attachments.redirect` links; other internal URLs are removed so that opening a page cannot call an API.
- Attachment ids are derived from a hash of the inbound message id and part number, so a retry reuses files. They are formatted as UUIDv4, the only version that models accept. `attachmentCreator` already treats a given id as idempotent.

## R11. Copying linked images safely

- **Decision**: Use the existing `fetch`, which resolves and checks every address, including on redirects, against `ALLOWED_PRIVATE_IP_ADDRESSES`. Never use `allowPrivateIPAddress` (the OIDC setting). Turn on `imagesOnly`, so type is detected from the bytes. Skip URLs with embedded credentials and any scheme other than `http`/`https`.
- **Consequence**: The allowlist takes IP addresses and ranges, not names. Operators list the address of their Jira or wiki. This list is shared with webhooks and other features, and the guide says so. On cloud, only Outline staff control it.
- **Limitation**: With an outbound proxy the proxy resolves names again, as already documented in `fetch.ts`.

## R12. Files that are as private as their page (FR-023)

- **Findings**: Today any member with the link can open a private attachment (`attachments.redirect`, MCP `fetch`), by design. `files.get` allows owner or admin. Public shares, exports, unfurls and emails sign **any** attachment id of the team that appears in the content. So a member could paste the id of a file from a private page into their own page, share or export it, and read the file.
- **Decision**:
  - Add `attachments.restricted` (default `false`) and a table `attachment_grants (attachmentId, documentId)`. A restricted file can be opened only by someone who can read a granted page now.
  - One helper, `AttachmentHelper.authorizeRead`, is used by `attachments.redirect`, `files.get` and MCP `fetch`.
  - One helper, `AttachmentHelper.filterForDocument`, is used by everything that signs or embeds files. It leaves out restricted files not granted to the page being rendered and, with no page given, leaves out all restricted files.
  - Restricted redirects use `Cache-Control: private, no-store` and 60-second signed URLs.
- **Moves** need nothing: the grant follows the page. **Duplicates and templates** copy the grants the source page itself has. **Pasting a link** into another page grants nothing: automatic grants on edit would let someone paste an id and wait for an authorised editor to save the page.
- **Public shares** sign only files that are both in the shared content and granted to that page.
- **Alternatives considered**: `attachments.documentId` alone (cannot express duplicates; already set on normal uploads with other meaning); physically copying files on duplicate (slow inside the transaction); page checks for all attachments (changes documented behaviour for existing files).

## R13. Keeping the original message

- **Decision**: Store the raw message with `FileStorage` under `inbound-emails/`, without an `Attachment` row, so no generic file endpoint can find it. `document_email_origins` holds the key. `inboundMessages.original` checks read access to the page on every request and streams the file through Outline.
- Response: `text/plain; charset=utf-8` shown inline, or `message/rfc822` as a download with `download=true`; plus `nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private, no-store`. The bytes are exactly as sent and nothing in them runs.
- **Storage ACL**: `S3Storage.store` ignores its `acl` argument and applies `AWS_S3_ACL` to everything. Change it so an explicit `private` is honoured when `AWS_S3_ACL` is set. Other callers pass the environment value or `public-read` and are unaffected.
- **Deletion**: `documentPermanentDeleter` reads the keys before rows cascade and schedules file deletion. `teamPermanentDeleter` does the same.

## R14. Adding a section to a page

- **Decision**: New command `documentEmailAppender`. In one transaction: lock the page row (`NO_KEY_UPDATE`), load state and content, append nodes, normalise with `withTrailingNode`, update with `DocumentHelper.applyToState`, save with context, then create a `Revision` attributed to the sender.
- **Rationale**: This follows the repository rule for replacing content on the server. `documentCollaborativeUpdater` merges stored state under the same lock, and the `state` change notifies open editors. The existing Markdown `append` mode merges adjacent paragraphs, which would change existing content.
- If the result exceeds `DocumentValidation.maxStateLength`, the page is `unavailable` and a new page is filed.
- **Section attribution (FR-015)**: The section is a level 2 heading, "24 December 2026 – Subject", then a line "Sent by Dana Reyes via email · View original message", then the content. It is ordinary content, so it survives history, export and editing. The name is therefore also visible on a public share of that page; the link is refused there. A new page shows its origin in the header from `document_email_origins`, never on public shares.

## R15. Letting viewers file mail

- **Decision**: A new policy ability `createDocumentByEmail` on `Collection`: `readDocument`, active, not personal, writable. `createDocument` is unchanged. `documentCreator` does not authorise by itself, so the filing command checks the new ability and then calls it.
- **Finding**: Being the author of a published page gives no permission: the policies use `createdById` only for drafts and for pages without a collection. The page must be created and published in one transaction, and `ownerIds` must not be set.

## R16. Processing, retries and duplicates

- **Decision**: Two tables. `inbound_deliveries` is one authenticated notification and guards replay. `inbound_messages` is one message for one destination and guards duplicates and holds state. The endpoint writes the delivery and queues `ReceiveInboundDeliveryTask`, which fetches the raw message and splits it; `ProcessInboundMessageTask` handles each destination.
- **Duplicate key**: SHA-256 of destination, sender address and `Message-ID`, prefixed `v:` for verified. For unverified messages the prefix is `u:` and a hash of the content is included, so a forged message cannot suppress the genuine one. When a confirmed message is processed, its key changes to the `v:` form in the transaction that files it; a conflict means the message is already filed, and it is rejected as a duplicate. Without a `Message-ID`, the content hash is used. The content hash covers `From`, `Date`, `Subject` and the decoded body parts, not transport headers.
- **Exactly once**: The page, section or comment, its grants and origin, and the new message status are committed in one transaction, with the message row locked. Files are written before it with fixed ids.
- **Retries**: 4 attempts in total with exponential delay from 60 s. `onFailed` marks the message Failed. An hourly task re-queues messages stuck for over 15 minutes, which covers a lost queue.
- **Logging**: The worker logs task properties and failed job data, so tasks carry ids only.

## R17. Held messages and confirmation

- **Decision**: The link is `<team url>/inbound-message/<id>#<token>`, a public page in the web client. The token is `HMAC-SHA256(SECRET_KEY, "inbound-confirm:v1:" + id + ":" + heldAt)`, so it is not stored and can be computed when the email is rendered. Being in the fragment, it never reaches server logs. The page needs a button press that sends `POST inboundMessages.confirm` or `.reject`; opening the link changes nothing, even if a scanner runs scripts.
- The token gives no session. It is single-use because the message must still be Held under a row lock.
- **Limit**: `SendHeldMessageRequestsTask` locks the user row, counts distinct request times in the last hour, and either sends one email listing all unasked messages (at most 20) or re-schedules itself for when the limit frees up. The hourly task is the backstop.
- **Requirement**: Without outgoing email nothing could be confirmed, so the feature is also off when SMTP is not configured.

## R18. Automatic mail and loops

- **Decision**: Drop when any is true: empty envelope sender; `Auto-Submitted` present and not `no` or `auto-forwarded`; `Content-Type: multipart/report`; `X-Autoreply`, `X-Autorespond`; `Precedence: auto_reply`, `bulk` or `junk`; `From` equals `SMTP_FROM_EMAIL` or is on the inbound domain; an `X-Outline-Notification` header. `Precedence: list` is allowed, because Google Groups adds it to genuine mail (User Story 3).
- Outline adds `Auto-Submitted: auto-generated`, `X-Auto-Response-Suppress: All` and `X-Outline-Notification` to feature emails. `mailer.sendMail` needs a new option for this.

## R19. Availability

- **Decision**: `InboundEmailHelper.isAvailable(team)` requires complete configuration, `TeamPreference.EmailToOutline` (default on) and, on cloud, the new `TeamFlag.InboundEmail` (`"inboundEmail"`). `Team.flags` already exists and is hidden from members.
- There is no **Settings → Features** page today. Add one with this switch, shown only when the feature is configured and flagged.
- Incomplete settings do not stop the server. The feature stays off, the endpoints refuse mail, and one startup error names each missing setting.

## R20. Limits (FR-048)

| Limit | Value |
|---|---|
| Raw message | 40 MB |
| HTML body / plain text body | 2 MB (larger HTML falls back to text) / 1 MB |
| MIME parts / files per message | 200 / 50 |
| One file | `FILE_STORAGE_UPLOAD_MAX_SIZE` |
| Linked images | 50 per message, 10 MB each, 10 s each, 60 s total |
| Destinations per delivery | 20 |
| Verified messages | 60 per hour per sender, 300 per address, 1,000 per workspace |
| Unverified messages | 30 per hour per claimed sender, counted separately |
| Waiting messages | 100 per account |
| Receiving endpoints | 1,000 requests per minute per IP address |

Verified and unverified counts are separate, so a stranger cannot use up a real sender's allowance. Rate counters use `Redis.ephemeralClient`; if Redis is unavailable, messages are allowed. Going over a limit gives the outcome Rejected; a verified sender is told, at most once per hour.

## R21. Setup guide without a new Markdown file

- **Decision**: Commented settings in `.env.sample`, and an "Inbound email" section in the existing `docs/SERVICES.md`. The public documentation page can be published from that text.
- **Rationale**: `AGENTS.md` forbids new `.md` files, and only Spec Kit documents are exempt.

## To confirm during implementation

| Item | Why | Default if it cannot be confirmed |
|---|---|---|
| Mailgun returns JSON with `body-mime` that preserves 8-bit content | Documentation shows JSON, but not how bytes are encoded | Signature check fails, so the message is held, not lost |
| Real SES and Mailgun payloads match the test fixtures | Fixtures are written from documentation | Unknown shapes are refused and logged |
| `mailauth` works with the server build (it adds `joi`, `undici`, `tldts`) | New dependency | Load on demand, as other converters are; without it Mailgun mail is held |

## Sources

- [SES notification contents](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-notifications-contents.html)
- [Verifying SNS signatures](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html)
- [Mailgun: storing and retrieving messages](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/storing-and-retrieving-messages)
- [Mailgun: spam filter headers](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/spam-filter)
