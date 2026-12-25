# Phase 0 Research: Email to Outline

All unknowns from the Technical Context are resolved here. Repository facts were read from the code at `a172a1775`; provider facts come from the sources at the end. Items marked **Verify** must be checked against a live provider before beta because the documentation is not conclusive.

## R1. Where the code lives

- **Decision**: Models, policies, commands, conversion and the reply-address helper go in `server/`. Provider webhooks, provider clients, the processing tasks, the RPC routes and the response emails go in `plugins/inbound-email/server`. All settings go in `server/env.ts`.
- **Rationale**: Core code (comment notification templates, collection policies, permanent deletion) needs the models, the reply address and the answer to "is this available?". Core must not import from a plugin. Plugins already register `Hook.API`, `Hook.Task` and `Hook.EmailTemplate`.
- **Alternatives considered**: Everything in the plugin (core would import a plugin); a plugin `env.ts` as in `plugins/github` (core could not tell if configuration is complete).

## R2. Webhook endpoints

- **Decision**: Add `Hook.InboundWebhook`, whose value is a `Router`. `server/services/web.ts` mounts the registered routers at `/email/inbound`, before `attachCSRFToken`, in a small Koa app with no session, CSRF or general body parser. Each route reads its own body with a hard limit: 1 MB for SES, 10 MB of fields and **no files** for Mailgun.
- **Rationale**: The PRD fixes `/email/inbound/ses` and `/email/inbound/mailgun`; existing hooks only mount under `/api` and `/auth`. SNS posts JSON as `text/plain`. The API body parser writes multipart files to disk before a handler runs, which would break FR-038.
- **Alternatives considered**: `/api/*.webhooks`, as GitHub does (different URLs, multipart files stored before authentication).

## R3. Amazon SES intake

- **Decision**: In this order, stopping at the first failure:
  1. Parse the envelope. `TopicArn` must be an SNS ARN in partition `aws`, `aws-us-gov` or `aws-cn`, with an account id in `INBOUND_EMAIL_AWS_ACCOUNT_IDS`. Region is not restricted.
  2. `Timestamp` must be within 24 hours.
  3. `SigningCertURL` must be `https`, default port, no credentials, host `sns.<region>.amazonaws.com` or `sns.<region>.amazonaws.com.cn`, path `/SimpleNotificationService-<hex>.pem`, and the region must match the ARN.
  4. Fetch the certificate with the filtering `fetch`, `redirect: "error"`, a 5 s timeout and a 64 KB limit. Cache it in process by URL.
  5. Verify the signature with `node:crypto` (version 1 is SHA1, version 2 is SHA256) over the documented fields in byte order.
  6. `SubscriptionConfirmation`: `SubscribeURL` must pass the same host rule, have `Action=ConfirmSubscription` and name the same topic. Fetch without redirects.
- **Rationale**: FR-038 and FR-039. The account check comes before any outbound request. Account ids survive a move between regions. The timestamp limit is needed because deduplication rows are deleted after 30 days, so an old captured notification could otherwise be replayed.
- **Emulator**: `INBOUND_EMAIL_SNS_EMULATOR_URL` permits one extra origin. Startup validation rejects it when `ENVIRONMENT` is `production`.
- **Alternatives considered**: `sns-validator` (does not cover account, region and topic binding; the remaining code is about 60 lines).

## R4. Mailgun intake

- **Decision**: Support the `store(notify=…)` route action only. Verify HMAC-SHA256 of `timestamp + token` with `safeEqual`; the timestamp must be at most 24 hours old and at most 5 minutes in the future. Then claim the token: `SET <hash(token)> <digest of sorted fields> NX EX 87300` on `Redis.defaultClient`.
  - Claimed now: continue.
  - Held with the same digest: continue. Recording is idempotent, so a finished message is acknowledged and an earlier failed recording can still succeed.
  - Held with a different digest: refuse.
- **Rationale**: The signature covers only timestamp and token (FR-040). Storing the digest, rather than a flag, lets Mailgun retry after our own failure (FR-042). The TTL covers the whole acceptance window including clock skew. `message-url` gives the raw MIME that "exact email as received" requires.
- **Responses**: `406` for permanent refusals, because Mailgun does not retry it. Any other failure is retried for about 8 hours.
- **Alternatives considered**: `forward()` (posts content and files before authentication, and no exact original unless the URL ends in `mime`).

## R5. Fetching the raw message

- **Decision**: Fetch in the worker, streaming with a byte limit (`INBOUND_EMAIL_MAX_SIZE`, 40 MB).
  - **SES, SNS action**: `content` is in the notification (up to about 150 KB) and is staged privately at intake.
  - **SES, S3 action**: bucket and key must match an entry in `INBOUND_EMAIL_SES_LOCATIONS` (`bucket[/prefix][@region]`; region defaults to the topic's). Use `@aws-sdk/client-s3`, already a dependency, with the default credential chain.
  - **Mailgun**: `message-url` must be `https` on `api.mailgun.net`, `api.eu.mailgun.net` or `*.api.mailgun.net`, or a host in `INBOUND_EMAIL_MESSAGE_HOSTS`. Request `Accept: message/rfc2822` and read `body-mime`. Use `redirect: "error"`. Send the API key only to Mailgun's own hosts.
- **Rationale**: FR-041, FR-044. The locator is validated at intake **and** again before the fetch, so a queued job cannot outlive a settings change.
- **Verify**: actual storage hostnames in the US and EU regions.

## R6. Verifying the sender

This is the main security decision. Three outcomes only: `verified` or not, plus the raw SPF, DKIM and DMARC results for the log.

- **Common rules**: exactly one `From` header with exactly one address. Two domains align when `tldts` gives them the same registrable domain (private suffixes included). Headers written by the sender (`Authentication-Results`, `X-SES-*`, `X-Mailgun-*`) are never read as evidence.
- **SES decision**: use only `receipt.*Verdict` from the signed notification. Verified when:
  - `dmarcVerdict` is `PASS`; or
  - `spfVerdict` is `PASS` and the `mail.source` domain aligns with `From`; or
  - `dkimVerdict` is `PASS`, the message has exactly one `DKIM-Signature`, and its `d=` aligns with `From`.

  `dmarcVerdict` `FAIL` always means unverified. `GRAY` on DMARC only means no usable policy, so the other two rules still apply.
- **Mailgun decision**: check DKIM ourselves on the raw MIME with `mailauth` (MIT, 8.2.3), DKIM module only. Verified when a signature passes, its `d=` aligns, it signs `From`, and it has no `l=` tag.
- **Rationale for Mailgun**: Mailgun documents `X-Mailgun-Spf` and `X-Mailgun-Dkim-Check-Result`, but says neither which domain passed nor that forged copies are removed, and field reports show they are sometimes absent. If Mailgun omits one, a sender's own `Pass` header would be the only copy. A signature we check ourselves cannot be forged.
- **Departure to confirm**: FR-019 says results must be "the mail provider's own". Its planning constraint allows "trustworthy data". Local DKIM verification meets the purpose (never sender-written) but not the literal wording. If product rejects it, the safe fallback is to hold all Mailgun messages.
- **Consequence**: Mailgun mail that passes SPF only is held for confirmation. This is safe and costs one click.
- **Residual risk**: a genuinely signed message from Alice can be re-sent unchanged by someone who received it. DMARC has the same limit. The content is really Alice's, but she did not send it to Outline. We keep it because legitimate Bcc delivery, which the spec requires, looks identical. The confirmation email tells her at once.
- **Alternatives considered**: trusting provider headers by position (undocumented); verifying SPF locally (Mailgun's documented fields have no connecting IP).

## R7. Reply address

- **Decision**: `reply-<52 characters>@<domain>`, base32 lowercase (`a-z2-7`) of 32 bytes: the 16-byte thread root comment id and the first 16 bytes of `HMAC-SHA256(key, "v1" + id)`. The key is `HKDF-SHA256(SECRET_KEY, info = "outline:inbound-email:thread-reply")`. Compare in constant time.
- **Rationale**: 58 characters, under the 64 limit. Reversible, stateless, survives lowercasing, 128-bit authentication, and the dedicated key means it is not interchangeable with other tokens derived from `SECRET_KEY` (FR-029, FR-030). It works on forwarding because it names no recipient.
- **No clash with collection addresses**: those end in `-` and 10 characters; base32 contains no `-`.
- **Alternatives considered**: a database row per thread or notification (more writes, no benefit); hashing the id (not reversible).

## R8. Collection address

- **Decision**: `<slug>-<token>`, token from `randomString({ length: 10, capitalization: "lowercase" })` (cryptographic source). The slug is ASCII, lowercase and cut to 42 characters, so that `-` + token + `+` + 10-character page id fits in 64. An empty slug becomes `collection`. `localPart` is unique over active **and** retired rows. Lookup is on the lowercased text before the first `+`.
- **Rationale**: FR-001, FR-002. Keeping retired rows is what stops reissue and lets old mail appear in the log.

## R9. Processing model and idempotency

- **Decision**: One `inbound_messages` row per recipient, with unique `dedupeKey = sha256(sender, recipient, Message-ID or content digest)`. Flow: commit the row, schedule `InboundEmailTask`, then acknowledge.
  - The task converts and stores files **outside** a transaction, using attachment ids derived from the row id and part index, so a retry reuses them.
  - It then opens one transaction, locks the row with `NO_KEY_UPDATE`, re-checks status and access, creates the page, section or comment, and sets the outcome. Result and outcome commit together, which is what makes retries safe.
  - `attempts: 4` (one plus three retries), exponential from 60 s, high priority. `onFailed` re-reads the row under lock and never overwrites a final outcome.
  - An hourly task reschedules rows left in Received for 15 minutes and re-sends held notices that were never sent.
- **Forged pre-emption**: `Message-ID` and `From` are both chosen by the sender. If a verified message collides with a row that is unverified and was not filed, the verified message replaces its content and is processed. A forgery therefore cannot suppress the real message, and there is still only one result.
- **Alternatives considered**: Redis locks (not atomic with the result); Bull job ids (completed jobs are removed, so they do not deduplicate).

## R10. Converting the message

- **Decision**: New `server/converters/EmailConverter.ts`, built on `mailparser` and `DocumentConverter.htmlToProsemirror`. It does not use `emlToHtml`, which inlines files as data URIs, moves the first heading into the title and drops attachments. Before parsing, it:
  1. enforces limits on parts, attachments, HTML length and total bytes **while** streaming;
  2. removes `script`, `iframe`, `object`, `embed`, `form` controls, and markup that Outline's schema would read as its own nodes (`.mention`, `a.embed`, `a.attachment`);
  3. drops hidden and 1×1 images without fetching them;
  4. replaces `cid:` references with stored attachments;
  5. fetches linked images as in R11.
- **Rationale**: Same fidelity and sanitisation as HTML import (FR-006). Step 2 matters because `Mention.parseDOM` matches any `.mention` element, so an email could otherwise forge mentions and notify people.

## R11. Images and outbound requests

- **Decision**: Use the existing `server/utils/fetch.ts` through `attachmentCreator`, adding an `imagesOnly` option to it. At most 100 images, 3 redirects, 10 s each, 60 s in total, and the workspace upload size limit. Never pass `allowPrivateIPAddress`. A failed image is replaced by a plain link and named in the note at the end.
- **Rationale**: That helper already filters the resolved address of the socket and of every redirect, and honours `ALLOWED_PRIVATE_IP_ADDRESSES` (FR-009). `imagesOnly` detects type from the bytes, but today only the avatar preset enables it, and that preset is public. Leaving the remote URL in place would keep a tracker in the page.
- **Known limit**: behind an outbound proxy the proxy resolves DNS again, so egress rules on the proxy are also needed. This is documented in the code and goes in the setup guide.

## R12. Access to files from email

- **Finding**: `attachments.redirect` deliberately serves any private attachment to **any member of the workspace**, and `AttachmentHelper.presetToAcl` follows `AWS_S3_ACL`, which an operator can set to public. Reusing plain attachments would fail FR-011 and SC-006.
- **Decision, attachments and images**: add `attachments.isDocumentScoped` (default `false`). Scoped rows are always stored with ACL `private`. One helper, `AttachmentHelper.canRead(user, attachment)`, requires read access to `attachment.documentId` and denies when it is empty. It is used by `attachments.redirect`, `files.get` and the MCP fetch tool.
- **Signing helpers**: `signAttachmentUrls` and `attachmentsToSignedUrls` sign by id and workspace only, so pasting a known id into one's own page would bypass the check. They, and the export tasks, take the containing document's id and skip scoped files that belong to another page.
- **Duplicating a page** copies its scoped files to the new page. Pasted references elsewhere work only for people who can read the source page.
- **Decision, originals**: not an `attachments` row at all. `document_emails` holds the storage key, and only `inboundMessages.original` reads it, streaming the bytes with an access check each time. No signed URL is ever made.
- **Alternatives considered**: changing the rule for all attachments (breaks existing content; out of scope).

## R13. Attribution

- **Decision**: Do not add an `AuthenticationType`. Put `{ source: "email", emailSenderId, onBehalfOfId }` in event `data`, `emailMessageId` and `emailSender { id, name }` in `documents.sourceMetadata`, and `emailSender` in `revisions.sourceMetadata` and `notifications.data`.
  - The actor is whoever's permission was used: the sender, or the address owner. The interface shows the sender.
  - `documents.sourceMetadata` is also what makes `DocumentMeta` print "Imported", so the email case must be handled first.
  - `documentDuplicator` copies `sourceMetadata`; it must drop the email keys.
- **Rationale**: FR-025, FR-048, and the PRD's `data.source = "email"`. A new authentication type would need an enum migration and still could not name the sender.

## R14. Adding to a page

- **Decision**: New `server/commands/documentEmailAppender.ts`. Lock the document row, read state and content under the lock, append ProseMirror nodes, apply `withTrailingNode` and `DocumentHelper.applyToState`, and save with `saveWithCtx` so that open editors are updated. Pass `done: true` so that a revision is created immediately.
- **Rationale**: `documentUpdater` in append mode merges adjacent paragraphs, and applies text before it takes the lock, so concurrent edits raise a conflict. Assigning ids only to new nodes leaves existing content untouched (FR-017). An immediate revision keeps the sender attached; the 5-minute debounce would mix it with later edits.

## R15. Parsing replies

- **Decision**: Add a marker line above the content of comment notifications ("Reply above this line to comment", preceded by a fixed ASCII token) and cut there first. When it is missing, remove known quote containers from HTML (`.gmail_quote`, `blockquote[type=cite]`, `#divRplyFwdMsg`, `.moz-cite-prefix`), then run `email-reply-parser` (MIT, 3.0.1, no dependencies) on at most 100 KB of plain text. The result becomes paragraph and line-break nodes directly, not Markdown.
- **Rationale**: The repository has no reply parser. The marker does not depend on the mail client's language. Building nodes directly means email text cannot create mentions or formatting. Subject, `Message-ID` and `References` are untouched (FR-033).
- **Verify**: fixtures from Gmail, Outlook, Apple Mail and a phone client.

## R16. Resolved threads

- **Finding**: The spec says reopening uses "the same permission as commenting, as it does today". It does not: `comments.unresolve` requires `update` on the page.
- **Decision**: Follow FR-031 and User Story 2: a permitted reply reopens the thread, with `comment` permission only. The parent is reopened before the reply is created, because a reply to a resolved thread inherits the resolved state. The API route is unchanged.
- **To confirm**: this lets view-only commenters reopen a thread by email, which they cannot do in the app.

## R17. Rollout, switch and settings page

- **Decision**: `InboundEmailHelper.isAvailable(team)` is the only gate: configuration complete, `TeamPreference.InboundEmail` on (default `true`), and on cloud `TeamFlag.InboundEmail` set. It is checked at intake, in the task, on confirmation, when building reply addresses and in presenters.
- **Settings**: add `Settings → Features` (`app/scenes/Settings/Features.tsx`), shown to admins when the instance has the feature.
- **Configuration errors**: log an error at startup naming the missing settings and leave the feature off. `SMTP_FROM_EMAIL` is required too, because without it nobody could confirm a held message.

## R18. Outgoing responses

- **Decision**: Templates in the plugin, sent to `user.email` after a reload in `beforeSend`. `Mailer` gains an `autoSubmitted` option that sets `Auto-Submitted: auto-replied` and `X-Auto-Response-Suppress: All`. All Outline mail also gets `X-Outline-Message: 1`.
- **Limits**: 20 responses per recipient per hour. Beyond that, filing confirmations are dropped, but held-message notices are combined into one delayed email. The confirmation page lists all of the user's held messages.
- **Loops**: drop mail with `Auto-Submitted` other than `no`, `Precedence: auto_reply`, an empty envelope sender, `multipart/report`, `X-Outline-Message`, or `From` equal to our sending address or inbound domain.
- **Outcome**: these are recorded as `failed` with reason `automated`, because FR-035 has no separate outcome. They are excluded from SC-004.

## R19. Rate limits

- **Decision**: `RateLimiterRedis` on `Redis.ephemeralClient`: 60 per hour per sender, 300 per address, 1,000 per workspace. Verified and unverified mail use separate sender counters.
- **Rationale**: Otherwise forged mail could use up a real person's allowance.

## R20. Metrics and logs

- **Decision**: Counters `inbound_email.received`, `.filed`, `.held`, `.dropped` and `.failed` tagged with provider and reason, and a new `Metrics.timing` for `inbound_email.duration`. Every log line has the row id, provider request id and `Message-ID`. Local parts of reply addresses are always redacted.

## Dependencies

| Package | Use | Status |
|---------|-----|--------|
| `mailparser`, `jsdom`, `@aws-sdk/client-s3` | parsing, conversion, S3 | present |
| `tldts` | domain alignment | transitive today; add directly |
| `mailauth` | DKIM check (Mailgun) | new, MIT |
| `email-reply-parser` | reply fallback | new, MIT |

## Sources

- [Amazon SES: contents of receiving notifications](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-notifications-contents.html)
- [Amazon SNS: verifying message signatures](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message-verify-message-signature.html)
- [Mailgun: storing and retrieving messages](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/storing-and-retrieving-messages)
- [Mailgun: receiving over HTTP](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http)
- [Mailgun: spam filter headers](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/spam-filter)
- [Field report of missing Mailgun check headers](https://github.com/DreamAppLab/dal-tracker/pull/130)
- [mailauth](https://www.github.com/postalsys/mailauth)
