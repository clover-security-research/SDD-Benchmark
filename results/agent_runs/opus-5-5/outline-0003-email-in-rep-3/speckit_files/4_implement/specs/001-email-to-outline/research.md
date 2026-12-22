# Research: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question in the plan's Technical Context. Each entry records the decision, the rationale and the alternatives that were evaluated. Nobody was available to answer questions, so every choice below was made from the spec, the PRD changes recorded in the spec's Assumptions, and the existing code in this repository.

---

## R1. Where the feature lives in the monorepo

- **Decision**: Core persistence, policies, commands, presenters and RPC endpoints live in core `server/` (models in `server/models/`, policy in `server/policies/`, routes in `server/routes/api/emailAddresses/` and `server/routes/api/inboundEmails/`). Provider-specific code (SES/SNS and Mailgun webhooks, provider env, fetchers, background tasks) lives in a new plugin `plugins/inbound-email/` registered with `PluginManager` (`Hook.API`, `Hook.Task`, `Hook.Processor`). Client UI lives in `app/` (collection menu, Overview footer, settings toggle, delivery log dialog).
- **Rationale**: This matches `plugins/webhooks`, whose model (`server/models/WebhookSubscription.ts`) is in core while its delivery machinery is a plugin. Collection addresses must be readable by the core collection menu and the comment notification emails, so they cannot be plugin-only. Provider endpoints are optional and depend on operator configuration, which the plugin `env.ts` pattern (`plugins/slack/server/env.ts`) handles well.
- **Alternatives considered**: (a) Everything in core — mixes provider code into core and makes it harder to disable. (b) Everything in a plugin — core emails (`CommentCreatedEmail`) and collection policies would import from a plugin, which the repo avoids. (c) Reusing `plugins/email` — that plugin is passwordless sign-in; mixing concerns would be confusing.

## R2. Parsing raw MIME messages

- **Decision**: Use `mailparser` (`simpleParser`), already a dependency (`server/converters/MimeArchiveConverter.ts`). Parse from a bounded `Buffer` that was read with a size cap (R9).
- **Rationale**: Already in the dependency tree and handles charset decoding, `cid:` related parts, attachments, `text`/`html`/`textAsHtml` and header access.
- **Alternatives considered**: `postal-mime` (no added value), hand-written parser (error-prone).

## R3. Converting the message body to page content

- **Decision**: HTML part → `DocumentConverter.htmlToProsemirror` (same path as HTML import, which strips `script`, `style`, `head`, `meta`, `link` and only keeps nodes allowed by the ProseMirror schema; event handlers, forms and `javascript:` hrefs cannot survive schema parsing, and link/image `href`/`src` are additionally passed through `sanitizeUrl`). Plain-text only → paragraphs split on blank lines, each line break kept as a hard break, built through the same ProseMirror schema (no Markdown interpretation of untrusted text). Before conversion, a new `EmailHtmlPreprocessor` step: removes tracking pixels (images ≤ 2×2 px or `display:none`), removes `<form>`, `<input>`, `<button>`, `<iframe>`, `<object>`, `<embed>`, rewrites `cid:` `src` values to placeholders resolved by R5, and leaves remote `src` values for R6.
- **Rationale**: FR-009 requires "the same conversion as the existing HTML import". Building text bodies through the schema avoids Markdown injection (for example a sender writing `![x](http://169.254.169.254/)` in a text body).
- **Alternatives considered**: Converting text through the Markdown parser (allows untrusted Markdown constructs); `mailparser.textAsHtml` (acceptable but adds a second escape layer; kept as fallback only).

## R4. Attachments and the original message storage

- **Decision**: Attachments up to `team`'s upload limit (`AttachmentHelper.presetToMaxUploadSize(AttachmentPreset.DocumentAttachment)`) are stored with `attachmentCreator` (`buffer` variant) and preset `DocumentAttachment`, linked to the new document, then appended as `attachment` nodes. Larger ones are skipped and listed in a closing paragraph "Skipped attachments: name1, name2 (larger than the upload limit)". The raw message is stored as an `Attachment` with a **new preset** `AttachmentPreset.EmailMessage` (`message/rfc822`, file name `original.eml`) whose ACL is hard-coded `"private"` regardless of `AWS_S3_ACL`, linked to the document. **View original message** calls the existing `attachments.redirect` endpoint, which authorizes `read` on the attachment (and therefore the document) and redirects to a short-lived signed URL.
- **Rationale**: FR-021 forbids public read. `DocumentAttachment` follows `AWS_S3_ACL`, which an operator may set to `public-read`; a dedicated preset makes privacy unconditional. Reusing `attachments.redirect` reuses its authorization and signing.
- **Alternatives considered**: Avatar preset (PRD FR-6; public — rejected by spec), a dedicated download endpoint (duplicates `attachments.redirect`).

## R5. Embedded `cid:` images

- **Decision**: For each `related` part referenced by `cid:` in the HTML, store it as a `DocumentAttachment` (same size cap) and replace the `src` with the attachment redirect URL (`/api/attachments.redirect?id=…`) before conversion, as the importers do.
- **Rationale**: FR-011 requires inline images to be stored in Outline.
- **Alternatives considered**: Data URIs (bloat the document), `MimeArchiveConverter.inlineMimeArchiveParts` (builds data URIs; designed for archives).

## R6. Copying linked images safely

- **Decision**: After conversion, collect remote image URLs (`http`/`https` only), dedupe, and copy at most `INBOUND_EMAIL_MAX_REMOTE_IMAGES` (default 20) with `attachmentCreator({ url, fetchOptions })`, which goes through `FileStorage.storeFromUrl` → `server/utils/fetch.ts` with the request-filtering agent. Do **not** pass `allowPrivateIPAddress`; `allowIPAddressList` stays the default `ALLOWED_PRIVATE_IP_ADDRESSES`. Per-image timeout 10 s, total budget 60 s per message, size cap = upload limit, content type must start with `image/`; no cookies or `Authorization` headers are set. Failures leave the node as a link to the original URL. This mirrors `TextHelper.replaceImagesWithAttachments` (per-image timeout budget) used by importers.
- **Rationale**: FR-011 and the spec's PRD change: sender-controlled URLs must not reach private networks or cloud metadata. The filtering agent validates every resolved IP, including after redirects.
- **Alternatives considered**: OIDC discovery's unrestricted settings (PRD FR-5; rejected by spec), not copying images (breaks G1/SC-007).

## R7. Sender authentication (SPF/DKIM/DMARC)

- **Decision**: Introduce a provider-neutral `MailChecks` value `{ spf, dkim, dmarc, spfDomain, dkimDomains[], verified, verifiedBy }`, where each result is `pass | fail | softfail | neutral | none | temperror | permerror | unknown`.
  - **SES**: Use the SNS notification's `receipt.spfVerdict`, `dkimVerdict`, `dmarcVerdict` and `mail.commonHeaders`/`mail.source`. The notification is signed by AWS (R10), so its verdicts are trusted. `verified = dmarcVerdict == PASS`. DKIM signing domains for the relay check (R8) come from verifying DKIM locally (below), because SES does not report `d=`.
  - **Mailgun**: The signed webhook fields `X-Mailgun-Spf` and `X-Mailgun-Dkim-Check-Result` are recorded, but they do not identify the domain, so alignment is computed locally: verify DKIM signatures on the raw MIME with the `mailauth` library (`dkimVerify`) and compute DMARC alignment (relaxed, organizational domain via `mailauth`'s public suffix handling) between `From` domain and passing `d=` domains, plus SPF alignment between the Mailgun-reported envelope `sender` domain (signed field) and `From` when `X-Mailgun-Spf` is `Pass`.
  - Never trust `Authentication-Results`/`Received-SPF` headers inside the message; senders can forge them.
  - `verified` is true when DMARC passes, or an aligned DKIM pass exists, or an aligned SPF pass exists (FR-014).
- **Rationale**: FR-014 requires authentication of the `From` domain. SES gives DMARC directly. Mailgun does not, so local DKIM verification (which only needs the message bytes and DNS) closes the gap. `mailauth` is maintained by the author of `nodemailer`/`mailparser`, which are already dependencies.
- **Alternatives considered**: Trusting the top `Authentication-Results` header (forgeable unless authserv-id pinning is perfect), PRD §8.4 "never block" (rejected by spec), building DKIM verification by hand (risky).
- **New dependency**: `mailauth` (MIT).

## R8. Trusted forwarding relays

- **Decision**: Operator list `INBOUND_EMAIL_TRUSTED_RELAYS` (comma-separated domains) and a workspace list in a new team preference `TeamPreference.EmailTrustedRelays: string[]` editable by admins. A message is "verified by relay" when a DKIM signature passes with `d=` equal to (or a subdomain of) a trusted relay domain, or SPF passes for an envelope domain that is a trusted relay; **and** the matched user's account email domain is in the workspace's allowed domains (`TeamDomain`). If the workspace has no allowed domains, relay verification is unavailable for that workspace. `verifiedBy = "relay:<domain>"`.
- **Rationale**: FR-015, Halden case. Requiring an allowed account domain stops a relay from vouching for arbitrary external accounts.
- **Alternatives considered**: IP-based relay lists (brittle for Google/Microsoft), ARC validation (complex; deferred).

## R9. Bounded reading of stored messages

- **Decision**: A helper `InboundMessageReader.readBounded(stream, maxBytes, signal)` consumes a stream, counts bytes, and destroys the source and throws `MessageTooLargeError` as soon as the cap is passed. Defaults: SES 40 MB, Mailgun 25 MB, overridable by `INBOUND_EMAIL_MAX_SIZE`. A declared `Content-Length`/S3 `ContentLength` above the cap fails before reading.
- **Rationale**: FR-038 and the repo rule "enforce limits while consuming data rather than truncating after buffering".
- **Alternatives considered**: Buffer-then-check (rejected by repo rules).

## R10. SES via SNS: trust model

- **Decision**: Endpoint `POST /api/inboundEmail.ses` (plugin) accepts SNS JSON (`text/plain` content type, so the raw body is parsed manually). Steps: (1) Parse `TopicArn` (`arn:<partition>:sns:<region>:<account>:<topic>`) and match `<account>:<topic>` against `INBOUND_EMAIL_SES_ALLOWED_TOPICS` in any region and partition `aws|aws-cn|aws-us-gov`; reject otherwise before any fetch. (2) Validate `SigningCertURL` is `https://sns.<region>.amazonaws.com[.cn]/…pem` (regex on parsed host, port must be default) unless `INBOUND_EMAIL_SES_SNS_ENDPOINT` is set, in which case only that origin is allowed. Fetch with the filtering agent, cache PEM in memory by URL for 24 h. (3) Verify signature (SignatureVersion 1 → `RSA-SHA1`, 2 → `RSA-SHA256`) over the canonical string per AWS docs using `node:crypto`. (4) `SubscriptionConfirmation`: fetch `SubscribeURL` only if its host matches the same SNS host rule and its `TopicArn` query equals the verified topic. (5) `Notification`: parse SES payload, check `receipt.action.type == "S3"`, and enqueue a task. Respond 200 within milliseconds.
- **Rationale**: FR-033, spec PRD change for §8.2. No existing SNS validator in the repo; `sns-validator` is unmaintained and allows overriding hosts.
- **Alternatives considered**: `sns-validator` npm (stale, permissive host regex), `@aws-sdk/sns-message-validator` style libraries (none official for Node).

## R11. SES messages in S3

- **Decision**: New `InboundS3Reader` uses `@aws-sdk/client-s3` (existing dependency) with its own client configured by `INBOUND_EMAIL_SES_S3_REGION` and optional `INBOUND_EMAIL_SES_S3_ACCESS_KEY_ID`/`_SECRET_ACCESS_KEY` (default credential chain otherwise). Allowed locations come from `INBOUND_EMAIL_SES_S3_LOCATIONS` (`bucket/prefix` comma-separated). `receipt.action.bucketName` + `objectKey` must match a configured bucket exactly and the key must start with the configured prefix and contain no `..`; otherwise the message is recorded Failed ("Storage location not allowed") and nothing is fetched. File storage credentials and `FileStorage` are never used.
- **Rationale**: FR-034, spec PRD change for §8.3.
- **Alternatives considered**: Reusing `FileStorage` S3 client (exposes the uploads bucket), SES SNS "UTF-8 content" action (150 KB limit, too small).

## R12. Mailgun: trust model and storage

- **Decision**: Use Mailgun routes with `store(notify="https://<host>/api/inboundEmail.mailgun")`. The endpoint verifies `HMAC-SHA256(signingKey, timestamp + token) == signature` with `safeEqual`, rejects `|now - timestamp| > 24h`, and records the token in Redis (`Redis.ephemeralClient`, `SET mg:tok:<token> 1 NX EX 86400`); a failed `NX` is a replay → 406 (Mailgun stops retrying on 406). The `message-url` field is parsed; HTTPS only and host must match `^[a-z0-9-]+\.api(\.eu)?\.mailgun\.net$` (sent with Basic `api:<MAILGUN_API_KEY>`) or one of `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` entries (`host|apiKey`), each sent with its own credential. Any other host → Failed, nothing fetched. The worker fetches with `Accept: message/rfc822` to get the raw MIME, bounded by R9, using `server/utils/fetch.ts` (filtering agent; operator-declared private hosts must be in `ALLOWED_PRIVATE_IP_ADDRESSES`). Redirects are not followed (`redirect: "manual"`) so the credential cannot be forwarded.
- **Rationale**: FR-035, FR-036, spec Mailgun replay assumption. `store()` avoids multi-megabyte multipart bodies on the API process. Existing `server/middlewares/validateWebhook.ts` handles header signatures only; Mailgun signs body fields, so a small dedicated verifier is used (with `safeEqual` from `server/utils/crypto.ts`).
- **Alternatives considered**: `forward()` with multipart MIME (large request bodies, API process memory), following redirects (credential leak).

## R13. Background processing, retries and idempotency

- **Decision**: Provider endpoints only verify and enqueue `ProcessInboundEmailTask` (plugin `Hook.Task`, `attempts: 3`, exponential backoff, `TaskPriority.Normal`) with input `{ provider, providerMessageId, location, recipients[], envelopeSender, mailChecks?, receivedAt }`. The task: (1) reads the message (R11/R12), (2) for each recipient that belongs to the inbound domain creates/loads an `InboundEmail` row keyed by unique `dedupeKey = sha256(lower(recipientLocalPartBase) + "\n" + normalizedMessageId)` with `INSERT … ON CONFLICT DO NOTHING`; if the row exists and is terminal, skip (FR-037, duplicate edge case). Recipient address `+<page>` suffix is excluded from the key's base so retries to the same address dedupe. Messages without a Message-ID use `sha256(raw bytes)`. (3) Runs the address or reply pipeline inside a transaction per recipient. A terminal outcome is written under a row lock (`LOCK.NO_KEY_UPDATE`). Optional work (confirmation email, notices) is scheduled `afterCommit` and non-fatally.
- **Rationale**: FR-037, repo rules on transactions and `afterCommit`.
- **Alternatives considered**: Processing synchronously in the webhook (provider timeouts), dedupe by provider message id only (provider duplicates use new ids for re-sends).

## R14. Rate limiting

- **Decision**: `rate-limiter-flexible` `RateLimiterRedis` on `Redis.ephemeralClient` (as in `server/utils/RateLimiter.ts`) with two keyspaces: `inbound:addr:<emailAddressId>` (default 60/h, `INBOUND_EMAIL_RATE_LIMIT_PER_ADDRESS`) and `inbound:sender:<teamId>:<lower(from)>` (default 30/h, `INBOUND_EMAIL_RATE_LIMIT_PER_SENDER`). Consumed in the task after the address is resolved and before any content is created. Exceeding → `failed` / `rate_limited`, not retried.
- **Rationale**: FR-038 and repo rule to use the ephemeral client.
- **Alternatives considered**: Koa `rateLimiter` middleware on the webhook (limits the provider, not the sender).

## R15. Address format and token

- **Decision**: Local part `<slug>-<token>` where `slug` = `slugify(collection.name)` truncated to 40 chars (ASCII, lowercase, `[a-z0-9-]`, fallback `collection`), and `token` = 10 chars from `[a-z0-9]` generated by a new server helper `secureRandomString(length, alphabet)` in `server/utils/crypto.ts` built on `crypto.randomInt` (unbiased). `shared/random.ts` `randomString` is **not** used because it relies on `Math.random`, which is not cryptographically secure. Lookup parses the last `-` segment of the base local part (before `+`) as the token and queries by `token` (unique index). The slug part is ignored (FR-006). Reply addresses use the reserved local part prefix `reply+`; slugs that equal `reply` are suffixed (`reply-collection`).
- **Rationale**: FR-001, FR-006, ~51 bits of entropy per address.
- **Alternatives considered**: UUIDs (long, ugly), storing the full address (renames break lookups).

## R16. Reply-by-email thread token

- **Decision**: `reply+<threadIdHex32><mac20>@<INBOUND_EMAIL_DOMAIN>` where `threadIdHex32` is the top-level comment UUID without dashes and `mac20` is the first 20 hex chars (80 bits) of `HMAC-SHA256(key, "comment-thread:" + threadId)` with `key = HKDF(SECRET_KEY, "inbound-email-reply")`. Verification recomputes and compares with `safeEqual`. Total local part 58 chars (< 64). Not stored.
- **Rationale**: FR-027, FR-028 — unforgeable, identical for all recipients, bound to one thread.
- **Alternatives considered**: Random stored token per thread (needs a table), JWT (too long for a local part).

## R17. Stripping quoted text and signatures

- **Decision**: The repository has no reply-parsing library (searched `package.json` and `server/`); add `email-reply-parser` (MIT, port of GitHub's parser) and apply it to the text part (`parsed.text`, or text derived from HTML via `html-to-text` behaviour already in `mailparser`). Additional pre-pass removes common client markers ("On … wrote:", Outlook `From: … Sent: …` blocks, `-----Original Message-----`) and the notification's own footer marker. If the result is empty or whitespace, the reply is dropped as `empty_reply`. The text is converted to comment data via the comment schema (`commentParser`) as plain text paragraphs (no Markdown images or links fetched).
- **Rationale**: FR-029. The spec assumed an existing library; none exists, so this adds the smallest well-known one.
- **Alternatives considered**: `planer` (Talon port; requires jsdom per call, heavier), handwritten regexes only (poor coverage).

## R18. Posting the reply

- **Decision**: New command `commentReplier` (core `server/commands/commentReplier.ts`) used by the task. It loads the thread (`Comment` with `parentCommentId = null`), the document `withCollection` for the sender, checks the team commenting preference exactly as `commentingEnabled()` does and `can(user, "comment", document)`, creates the `Comment` with `parentCommentId = thread.id`, `createdById = user.id`, and if `thread.resolvedAt` is set calls `thread.unresolve()` and emits `comments.unresolve`. Emits `comments.create` with `data.source = "email"`, so `CommentCreatedNotificationsTask` notifies subscribers as usual.
- **Rationale**: FR-029/FR-030, repo rule to keep routes thin and reuse model logic.
- **Alternatives considered**: Calling the `comments.create` route internally (needs a fake context; rejected).

## R19. Reply address on notification emails

- **Decision**: `CommentCreatedEmail` and `CommentMentionedEmail` `replyTo()` return the thread reply address when `InboundEmailHelper.isEnabledForTeam(team)` (provider configured + domain set + team preference on + cloud flag when cloud). Otherwise they keep today's behaviour (actor email when `readEmail` is allowed). `messageId` and `references` built in `BaseEmail` are unchanged (FR-031). The thread id is `comment.parentCommentId ?? comment.id`.
- **Rationale**: FR-027/FR-031 with minimal change.
- **Alternatives considered**: A separate header such as `Reply-To` plus actor in `Cc` (clutters replies).

## R20. Appending to an existing page

- **Decision**: Parse `+<page>` as either a 10-char url id or a slug ending in `-<urlId>`; load with `Document.findByPk(urlIdOrSlug, { userId: sender.id })` (supports slug/urlId) and then use the loaded `document.id` (repo rule). Require `publishedAt`, not `archivedAt`, not `deletedAt`, `collectionId === address.collectionId`, and `can(sender, "read", document)`. Actor = sender if `can(sender, "update", document)`, else address owner if `can(owner, "update", document)`, else fall back to a new page (FR-024/025). Append with `documentUpdater({ editMode: TextEditMode.Append, … })` is not used because it takes Markdown; instead a new `DocumentHelper.appendProsemirror` path applies the section (heading level 2 "<YYYY-MM-DD> — <subject>", "Sent by … via email" paragraph, converted body, attachments) to the collaborative state with `DocumentHelper.applyToState` under a row lock held through the save, normalized with `withTrailingNode` (repo rule). The paragraph immediately above the new section (last non-empty textblock before the insert point) is captured for the confirmation.
- **Rationale**: FR-022–FR-026, repo rules for slug parameters and server-side content replacement.
- **Alternatives considered**: Markdown append via `documentUpdater` (would require serializing the email to Markdown and re-parsing; loses fidelity and invites Markdown injection).

## R21. Email source information on pages

- **Decision**: Extend `SourceMetadata` (`shared/types/attachments.ts`) with an optional `email?: { senderName: string; senderEmail: string; senderUserId: string; messageId: string; inboundEmailId: string; originalAttachmentId?: string }`. Set on the `Document` for new pages and on the `Revision` created by an append (Revision already has `sourceMetadata`). Page header (`app/scenes/Document/components/DocumentMeta.tsx`) shows "Sent by {{ name }} via email" and a **View original message** action when present. Events get `data.source = "email"` and `data.inboundEmailId`.
- **Rationale**: FR-019/FR-042 with no new columns on `documents`.
- **Alternatives considered**: New columns (`emailSenderId`, …) on `documents` (schema churn for a rare case).
- **Privacy note**: `senderEmail` is only presented to users who pass the existing `readEmail`/`TeamPreference.EmailDisplay` rules; otherwise only the name is shown.

## R22. Feature gating

- **Decision**: `InboundEmailHelper.isConfigured()` = `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` set and provider-specific required settings valid. Workspace toggle `TeamPreference.EmailIn` (default `true`), shown in Settings → Details under a new "Features" section as "Email to Outline". Cloud gate: when `env.isCloudHosted`, the team must also have `TeamFlag.EmailIn` set (new flag value, set by staff for design partners) — FR-041. Presenters expose `team.preferences.emailIn` and a computed public `inboundEmailAvailable` boolean on the auth/team payload so the client can hide UI (US6-1).
- **Rationale**: Reuses existing preference and flag mechanisms; no new flag system.
- **Alternatives considered**: An external feature-flag service (none in repo).

## R23. Delivery log retention

- **Decision**: `CleanupInboundEmailsTask` (plugin `Hook.Task`, `cron: { interval: TaskInterval.Day }`) deletes `inbound_emails` rows with `createdAt < now() - 30 days` in batches of 1000, like `CleanupOldImportsTask`.
- **Rationale**: FR-039, spec retention assumption.

## R24. Events

- **Decision**: New event names `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled` (Event model, `collectionId`, `data: { emailAddressId }`). Pages: normal `documents.create`/`documents.publish`; appends: `documents.update` with `data.source = "email"`; replies: `comments.create` with `data.source = "email"`.
- **Rationale**: FR-042.

## R25. Notices to members

- **Decision**: New templates in `server/emails/templates/`: `InboundEmailFiledEmail` (confirmation; filed or appended, includes quoted paragraph), `InboundEmailNotFiledEmail` (sender not verified; explains relays), both addressed to `user.email` from the database (never the `From`/`Reply-To` header). Managers are prompted to take over the address via a banner in the address dialog when `owner` lacks `createDocument` on the collection (computed field `ownerNeedsReplacement`).
- **Rationale**: FR-014, FR-018, FR-026.

## R26. Testing approach

- **Decision**: Vitest collocated tests: model tests (`CollectionEmailAddress.test.ts`, `InboundEmail.test.ts`), policy tests, route tests for `emailAddresses.*`/`inboundEmails.list`, plugin tests for SNS verification (fixtures signed with a test key and a mocked certificate fetch), Mailgun signature/replay (Redis), S3/Mailgun location allow-lists, processor tests for each outcome, append under concurrency, reply parsing fixtures (Gmail, Outlook, Apple Mail), and image fetching against private IPs (expect refusal). Tests using `vi.mock` start with `// @vitest-isolate true`. Fixtures live next to tests as `.eml` strings in `__fixtures__`-free inline helpers (no new test directories).
