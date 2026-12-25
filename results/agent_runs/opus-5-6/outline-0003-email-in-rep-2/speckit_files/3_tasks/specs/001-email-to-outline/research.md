# Research: Email to Outline

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Decisions were made without stakeholder input, as instructed. Items marked **Verify** rest on incomplete provider documentation and must be checked against a live provider before the beta.

## R1. Where the code lives

- **Decision**: The core (models, processing, UI, API) lives in `server/`, `app/` and `shared/`. Each provider is a plugin, `plugins/ses` and `plugins/mailgun`, registered through a new `Hook.InboundEmailProvider` and mounting its webhook with the existing `Hook.API`.
- **Rationale**: Matches `SearchProvider` and `UnfurlProvider`. The core changes notification emails, documents, comments and policies, so it cannot itself be a plugin. A plugin that is not configured registers no route, so its endpoint returns 404 (FR-040, story 6.1).
- **Alternatives considered**: One plugin for everything (cannot cleanly alter core templates and models); extending `plugins/email` (that is a sign-in provider).

## R2. Durable intake

- **Decision**: The webhook verifies the notification, resolves recipients, stores inline content, inserts one `inbound_emails` row per recipient in a transaction, schedules `ProcessInboundEmailTask` with only the row id, then returns 200. If storage or the insert fails it returns 5xx so the provider retries. If scheduling fails after the commit it logs and still returns 200; an hourly task reschedules rows left unfinished for 30 minutes.
- **Rationale**: FR-045. Bull jobs live in Redis and are not the durable record. Worker code logs every task's props (`server/services/worker.ts`), so props must never contain content, addresses or tokens (FR-048).
- **Alternatives considered**: Acknowledge after queueing only (loses mail if Redis is lost); process in the request (slow, and providers time out).

## R3. Retries and exactly-once effects

- **Decision**: Two separate keys.
  1. `deliveryKey`, unique: provider + SES `messageId` + recipient, or Mailgun token hash. It absorbs repeated notifications.
  2. `effectKey`, unique and nullable: SHA-256 of matched user id + full recipient including `+<page>` + `Message-ID` (or a digest of date, subject and body when absent). It is set **only** in the transaction that creates the page, section or comment.
- A collision on `effectKey` rolls back and marks the row `duplicate`, which sends no email and is hidden from the log.
- The task uses `attempts: 4` (one try plus three retries) with exponential backoff from 30 seconds. Permanent errors, such as unparseable or oversized content, fail at once.
- Attachment ids are derived deterministically from the row id and part index. Attachments are created with an `expiresAt`, then linked and un-expired in the filing transaction. Before re-storing a file whose attachment row does not exist, delete any leftover object, because `LocalStorage.store` rejects an existing path.
- Confirmation emails are scheduled `afterCommit`. `confirmationSentAt` is claimed with a conditional update when the email is sent, and the claim is released if sending fails.
- **Rationale**: FR-036. Because held, dropped and forged rows never own an `effectKey`, they cannot block the genuine message. Including the matched user stops one person's message suppressing another's.
- **Residual**: SMTP offers no exactly-once guarantee. If the process dies between SMTP acceptance and job completion, the claim favours no second email.
- **Alternatives considered**: `Message-ID` alone (attacker-controlled); Redis (not durable, not transactional with the page).

## R4. Amazon SNS verification

- **Decision**: Implement verification in `plugins/ses/server/sns.ts` with `node:crypto`, in this order:
  1. Parse `TopicArn`; require a known partition, a strict region pattern `^[a-z]{2,}(-[a-z]+)+-\d+$`, and an account id listed in `SES_INBOUND_ACCOUNT_IDS`.
  2. Require `SigningCertURL` to be HTTPS, without port or credentials, with host exactly `sns.<region>.<partition suffix>` for that ARN and a `.pem` path.
  3. Fetch the certificate with no redirects, a 5 second timeout and a 64 KB limit; check its validity dates; cache it in memory.
  4. Verify the signature, SHA-1 for version 1 and SHA-256 for version 2, over the documented fields.
  5. Reject a `Timestamp` older than 7 days, which is well within the 30 days that `deliveryKey` is kept.
- For `SubscriptionConfirmation`, build the confirmation URL from the verified `TopicArn` and `Token` rather than visiting `SubscribeURL`. `UnsubscribeConfirmation` is logged and ignored.
- Partition suffixes are a constant table: `amazonaws.com` (including GovCloud), `amazonaws.com.cn`, `amazonaws.eu`, and the ISO partitions.
- `SES_INBOUND_SNS_ENDPOINT` allows a local emulator and is ignored with a warning when `env.isProduction`.
- **Rationale**: FR-041, FR-042. The signature covers `TopicArn`, so the account check is sound once verified, and doing it first means nothing is fetched for unlisted accounts. A move to another region needs no change.
- **Alternatives considered**: `sns-validator`. It fetches with its own HTTPS client, bypassing Outline's proxy handling, does not check accounts, and uses a loose host pattern. A loose `sns.[a-z0-9-]{3,}.amazonaws.com` also matches legacy S3 hosts such as `sns.s3-us-west-2.amazonaws.com`, which would be a bucket named `sns`.

## R5. Mailgun verification

- **Decision**: HMAC-SHA256 of `timestamp + token` with `MAILGUN_SIGNING_KEY`, compared with `safeEqual`; timestamp no more than 24 hours old or 5 minutes ahead; the token is consumed by inserting `deliveryKey` in the same transaction as the row. A repeated token gets 200 with no effect. Errors before the insert return 5xx so that Mailgun retries with the token still unused.
- **Rationale**: FR-043. A Redis "seen" flag set before recording would lose mail; one set after is not atomic.
- **Limit**: The signature does not cover the payload. Everything else in the notification is therefore treated as untrusted for the purpose of making requests (R6).

## R6. Fetching the full message

- **SES**: Use inline `content` when present (SNS action, up to 150 KB); otherwise read `bucketName`/`objectKey` (S3 action, up to 40 MB) only when the bucket is in `SES_INBOUND_BUCKETS`. The guide recommends Base64 encoding for the SNS action. `action.encoding` is not in the notification reference, so accept it when present and otherwise detect content that has no header line. **Verify**.
- **Mailgun**: Use the route action `store(notify=…)`. Fetch `message-url` with `Accept: message/rfc2822` and read `body-mime`. An inline `body-mime` is used when present.
  - Provider hosts: `api.mailgun.net`, `api.eu.mailgun.net` and subdomains of `api.mailgun.net` / `api.eu.mailgun.net`, HTTPS on the default port only. The API key is sent only to these. **Verify** the storage host names of each region in use.
  - Relay origins: exact scheme, host and port in `MAILGUN_STORAGE_ORIGINS`. No Mailgun credentials are sent; the relay supplies presigned URLs. Only these may be private, using `allowPrivateIPAddress`.
- All fetches use `@server/utils/fetch` with `redirect: "error"` and a byte limit applied while reading. A disallowed location is a permanent failure and nothing is requested.
- **Rationale**: FR-044.
- **Alternatives considered**: Mailgun `forward()` with parsed fields (does not provide the exact original, FR-021).

## R7. Is the sender verified?

- **Decision**: One pure function returns `verified` only if:
  - the raw message has exactly one `From` header with exactly one mailbox, and it equals the address the provider reported; and
  - the provider reports either a DMARC pass, or an SPF/DKIM pass for a domain **exactly equal** to the `From` domain. An explicit DMARC failure always means unverified.

| Provider | DMARC | SPF | DKIM |
| --- | --- | --- | --- |
| SES | `receipt.dmarcVerdict` = `PASS` | `spfVerdict` = `PASS` and `mail.source` domain equal | `dkimVerdict` = `PASS`, exactly one `DKIM-Signature`, and its `d=` equal |
| Mailgun, `Authentication-Results` | `dmarc=pass` with `header.from` equal | `spf=pass` with `smtp.mailfrom` domain equal | `dkim=pass` with `header.d` equal |
| Mailgun, `X-Mailgun-*` headers | not provided | `X-Mailgun-Spf: Pass` and `sender` domain equal | `X-Mailgun-Dkim-Check-Result: Pass`, one signature, `d=` equal |

- For Mailgun, only headers **above the topmost `Received` line** are considered, since a receiving server adds its headers there and sender-written ones are below. That `Received` line must be by a `*.mailgun.org`/`*.mailgun.net` host, the authserv-id must match a Mailgun receiving host exactly, and repeated or conflicting results count as unverified. Comments in the header are ignored.
- SES `GRAY`, `PROCESSING_FAILED` or missing results never count as a pass.
- **Rationale**: FR-007. A bare SPF or DKIM pass says nothing about `From`. Mailgun documents the `X-Mailgun-*` headers, but [one project's live tests](https://github.com/DreamAppLab/dal-tracker/pull/130) saw none, only a single `Authentication-Results` from `mxa`/`mxb.mailgun.org` above the first `Received`. Supporting both and failing closed keeps this safe; the cost of a miss is one confirmation click. **Verify** with real mail, as the pass rate decides how often Mailgun users see that click.
- Relaxed (organizational-domain) alignment is accepted only through a DMARC pass, which avoids needing a public suffix list.
- **Alternatives considered**: Checking DKIM ourselves (contradicts "the provider's own report", and adds DNS lookups for unauthenticated mail).

## R8. Addresses

- **Collection**: `<slug>-<token>`. The slug uses `slugify`, limited to `[a-z0-9-]` and 40 characters, falling back to `collection`. `40 + 1 + 10 + 1 + 10 = 62` fits the 64-character local part limit with a 10-character page id. A full page slug works only when the total fits in 64; the UI and guide offer the id. The token comes from `crypto.randomInt` per character to avoid the modulo bias of `randomString`.
- **Thread**: `reply-<46 characters>`: base32 of the root comment's UUID (26) and a 100-bit HMAC (20), using a key derived from `SECRET_KEY` for this purpose. It is stateless, unguessable, unalterable and case-insensitive (FR-030). It cannot be confused with a collection address, which has a hyphen before its 10-character token.
- **Matching**: Use the envelope recipient (`receipt.recipients`, Mailgun `recipient`), never `To`. Lower-case the address for lookup but keep the original case of `+<page>`.
- **Page lookup**: By exact `urlId` in the workspace, then case-insensitively if one live page matches. This needs an index on `("teamId", lower("urlId"))`.
- **Alternatives considered**: A table of reply tokens (a write per notification with no security gain).

## R9. Permission rules

- "Can see the collection" is the existing `read` policy on `Collection`; "manage" is `update`; "add pages" is `createDocument`. All are evaluated with the person's own memberships at filing time, inside the transaction.
- For pages: `read`, `update` and `comment` on `Document`. For opt-in: `manageUsers` on `Document`.
- **On-behalf filing (FR-014)**: Everything runs in the **sender's** context. Only `createdById` is set to the responsible person, after checking that they are active and pass `createDocument`. Nothing is ever resolved with their access, and events and revisions name the sender naturally.
- **Take over** requires `update` and `createDocument`; otherwise it would not fix the problem. Enabling requires only `update`, and the dialog warns if view-only senders will be refused.
- **Personal collections** follow the same policies: only the owner can see or manage one.
- The address row is locked `FOR SHARE` during filing and `NO KEY UPDATE` when changed, so regeneration takes effect immediately (FR-003).

## R10. Marking content as email

- **Decision**: Add `AuthenticationType.EMAIL = "email"`. `events.authType` is a `varchar`, so no type migration is needed. Events also carry `data: { source: "email" }`, and `onBehalfOfId` under FR-014.
- **Rationale**: History already renders `via {{ authType }}` for events and revisions. Existing code checks `source` only for `"import"` and `"duplicate"`, so notifications still go out.
- `createContext` defaults the IP to the user's last one, which would be false for email; it must not do so for this type.
- `sourceMetadata.email` on the document holds the sender and original ids for the header. `documentDuplicator` copies `sourceMetadata`, so it must drop this key. The document presenter must not report such pages as "Imported".

## R11. Converting content safely

- **Decision**: Parse with `mailparser` (already a dependency), then `DocumentConverter.htmlToProsemirror`, then a new allow-list pass. Plain text goes through `textAsHtml`, so Markdown characters stay literal. Do not use `DocumentConverter.convert`, which lifts a heading and emoji out of the body.
- The pass keeps text, headings, lists, tables, quotes, code, rules, breaks and images. Mentions, embeds, videos, attachments and unknown nodes become text or links. Link targets keep only `http`, `https`, `mailto` and `tel`, and links or images pointing at this instance's `/api/` files lose their target.
- **Rationale**: Without this, HTML could create a real mention node or refer to an internal attachment id, which is later signed for shares, exported, or deleted with the page. Document creation with `content` does not expand template variables.
- **Limits**: 40 MB per message, 500 MIME nodes, nesting depth 20, 5 MB of HTML. `mailsplit` enforces node count and header size; a small streaming guard enforces size and depth.
- Forwarded `message/rfc822` parts are kept as files.

## R12. Images

- **Decision**: A dedicated copier, not `replaceImagesWithAttachments`: that function has no overall limit, skips internal URLs, leaves failed images loading remotely, and accepts non-images.
- At most 100 images, 10 concurrent, 10 seconds each, 2 minutes overall by one shared abort signal, `http(s)` only, three redirects. Type is detected from bytes with `ImageHelper.detectType` (PNG, JPEG, GIF, WebP); SVG becomes a link.
- Requests use `@server/utils/fetch`, which checks the resolved address on every redirect. Pass `allowIPAddressList: []` on the cloud, otherwise `ALLOWED_PRIVATE_IP_ADDRESSES`.
- Image URLs are not logged. Nothing is fetched before a message is verified or confirmed.

## R13. Storage and privacy

- **Decision**: Raw messages are stored under `emails/<team id>/<random id>/message.eml`, with no `attachments` row. `emails` is **not** added to `Buckets`, so `files.get?key=` rejects the key, and no signed URL is ever created. The server streams the file itself after checking access.
- `S3Storage.store` ignores its `acl` argument and applies `AWS_S3_ACL`, which some operators set to `public-read`. Email content must stay private, so `store` gains an explicit `forcePrivate` option: ACL `private` when ACLs are in use, none when `AWS_S3_ACL` is empty. `attachmentCreator` accepts an `acl` override for email attachments.
- A bucket policy that makes the whole bucket public cannot be overridden by the app; the guide warns about this.
- The original is served as `text/plain` with `nosniff`, `Content-Security-Policy: sandbox; default-src 'none'` and `no-store`, so nothing in it runs or loads (FR-022).
- **Provider copies**: Outline has read access only. The guide requires a lifecycle rule on the SES bucket (7 days suggested); Mailgun keeps stored messages for up to 3 days.

## R14. Adding to a page

- **Decision**: A new command locks the document row, reads content and state under the lock, appends nodes, normalizes with `withTrailingNode`, applies `DocumentHelper.applyToState` and saves in the sender's context. The save hook already notifies the collaboration server.
- `documentUpdater` is not used. It reads before locking, works through Markdown, and merges adjacent paragraphs, which would change existing content.
- **Attribution**: Revisions are otherwise debounced and credited to the last editor. So the command writes a revision of the prior content if it is not yet in one, credited to its last editor, then one for the addition credited to the sender. The later debounced job sees identical content and does nothing.
- The quoted paragraph is derived when sending, from the revision before the addition, after checking access again. It is never put in job props.

## R15. Reply text

- **Decision**: Add `email-reply-parser` 3.x (MIT, no native dependency, linear-time patterns, maintained as of December 2026). Run it on the plain-text part. If there is only HTML, first remove known quote containers (`gmail_quote`, `blockquote[type=cite]`, Outlook reply dividers), then convert to text.
- Notification emails gain a first line, "Reply to this email to add a comment", preceded by a fixed marker; anything from the marker down is cut before parsing. This covers unsupported languages and clients.
- The comment is built as plain paragraphs, not Markdown, so mentions and images cannot be created.
- **Alternatives considered**: `planer` (last released 2023); writing our own (large locale surface).

## R16. Automatic mail and loops

- Automatic means any of: `Auto-Submitted` other than `no`, `X-Autoreply`, `X-Autorespond`, `Precedence` of `bulk`, `junk`, `list` or `auto_reply`, `List-Id`, an empty envelope sender, or `multipart/report`.
- Automatic mail to a thread address is dropped. Automatic mail to a collection is filed if verified, but no email is sent about it. If unverified, it cannot be held, as no request may be sent (FR-039), so it is logged as "Not confirmed" with that reason.
- Mail from `SMTP_FROM_EMAIL` or the `noreply-<24 characters>` form is ignored. Outline's own email-feature messages carry `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`.

## R17. Rate limits

- Requests are limited per IP before verification, and at 1,200 per minute per provider after it. Both return 429, so the provider retries and no mail is lost.
- Limits per address (300/hour) and sender (60/hour) use **separate counters for verified and unverified mail**, so forged mail cannot use up a real person's allowance. Over the limit, the outcome is Failed ("Too many messages"); a verified sender is told at most once per hour.
- Confirmation requests: 10 per hour per email address across all workspaces. The first nine are sent individually; the tenth is a delayed digest of the rest, each with its own link. Rows that miss a digest go in the next.
- Counters use `Redis.ephemeralClient` and are consumed once per message, not per retry.

## R18. Confirmation link

- **Decision**: `<team url>/email/confirm/<id>#<token>`, an unauthenticated app route. The token is an HMAC of the row and user ids with a purpose-derived key. The page removes the fragment from the address bar, loads the subject and time with a POST, and has "Yes, file it" and "I didn't send this" buttons.
- **Rationale**: Fragments never reach servers or their logs. The existing `follow=true` redirect used for share subscriptions is not enough, because a scanner that runs JavaScript would confirm.
- Confirming is a conditional update from `held`, so it works once. It sets `confirmedAt` and schedules normal processing, which checks permissions again.

## R19. Rollout, configuration and metrics

- Feature on = provider plugin configured, `INBOUND_EMAIL_DOMAIN` set, outbound email configured, `TeamPreference.EmailToOutline` on (default true), and on the cloud a `TeamFlag` for the beta. At general availability the flag check is removed.
- Incomplete configuration is logged as an error at startup, naming the missing variables, and leaves the feature off. `class-validator` rules are not used for this, since they exit the process.
- `Metrics` has no timing method; add one. Self-hosted operators without StatsD use structured logs.

## R20. Setup guide

- FR-049 asks for a guide on the documentation site, which is not in this repository. The repository rules forbid new Markdown files, so `.env.sample` carries concise setup comments and the guide is a separate deliverable for the docs site. Its required content is listed in [contracts/configuration.md](./contracts/configuration.md).

## Sources

- [SES notification contents](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-notifications-contents.html), [SES SNS action](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-sns.html), [SES quotas](https://docs.aws.amazon.com/ses/latest/DeveloperGuide/quotas.html), [SNS signatures](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html)
- [Mailgun receiving over HTTP](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http), [Mailgun stored messages](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/storing-and-retrieving-messages), [Mailgun headers](https://mailgun-docs.redoc.ly/docs/mailgun/user-manual/receive-forward-store/)
