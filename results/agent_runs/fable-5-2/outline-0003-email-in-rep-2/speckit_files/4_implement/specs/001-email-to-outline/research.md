# Phase 0 Research: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-21

Nobody was available to answer questions, so every item below is a decision made during planning from the specification and from reading the repository. Items marked **Verify** rest on external provider behaviour recalled from memory and must be checked against the provider's current documentation before the corresponding task is closed. None of them changes the design if it turns out differently; each has a safe fallback noted.

## Findings in the existing code that shape the design

| Area | What exists today | Consequence |
|---|---|---|
| MIME parsing | `mailparser` is already a dependency; `server/converters/MimeArchiveConverter.ts` parses `.eml` and inlines `cid:` parts as data URIs with part-count and byte limits. | Reuse; no new parser. |
| HTML conversion | `DocumentConverter.htmlToProsemirror` is the path used by HTML file import, including sanitisation. | FR-007 is met by calling it; no second sanitiser. |
| Remote images | `TextHelper.replaceImagesWithAttachments` → `attachmentCreator` → `FileStorage.storeFromUrl` → `server/utils/fetch.ts`, which uses the request-filtering agent, re-validates on redirects and honours `ALLOWED_PRIVATE_IP_ADDRESSES`. No cap on the number of images; images-only is enforced only for the avatar preset. | FR-009 / FR-010 are met by reuse plus two small options (count cap, images-only). |
| Attachment access | `attachments.redirect` serves a private attachment to **any member of the workspace**; the code comment says this is intentional. `AttachmentPreset.Avatar` maps to a `public-read` ACL. | FR-011 is **not** met by the existing private preset alone. A document-scoped access check is needed (R6). |
| Comment reply-to | `CommentCreatedEmail.replyTo` currently returns the commenting user's own email when the recipient may see it. | Replaced by the thread reply address when the feature is available (R10). |
| Webhook bodies | `server/routes/api/index.ts` keeps `rawBody` only for paths matching `/\.webhooks$/`; `koa-body` text and form limits are the 56 KB defaults. | Inbound routes are named `*.webhooks`; limits are raised for these two paths only (R3). |
| Tasks | `BaseTask` supports stable `jobId`, `onFailed`, `scheduleOptional`; `CronTask` supports hourly/daily partitioned runs. | Used for processing, retry and cleanup. |
| Workspace switches | `TeamPreference` + `TeamPreferenceDefaults` (boolean preferences such as `MCP`), `TeamFlag` (numeric per-team flags). | The admin switch is a preference; the cloud rollout is a flag. |
| Settings UI | There is no **Features** settings page. | A new page is added (R13). |
| Docs | Operator documentation in the repository is `.env.sample` and `docs/SERVICES.md`. Repository rules forbid new Markdown files. | Setup guide goes into those two existing files. |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | No ratified gates; `AGENTS.md` is used as the governing rule set (see plan). |

## R1. Where the feature lives

- **Decision**: Core `server/`, `app/` and `shared/`, not a plugin. Provider adapters are two classes behind one interface in `server/utils/inboundEmail/providers/`.
- **Rationale**: The feature changes core behaviour in many places (collection and document menus, `BaseEmail`, attachment authorisation, team preferences, document metadata). Models and migrations are core even for plugin-backed features (`WebhookSubscription`). A plugin would still need all of those core edits and would add an availability indirection for no isolation gain.
- **Alternatives considered**: `plugins/inbound-email` with `Hook.API` / `Hook.Task` / `Hook.EmailTemplate` (rejected for the reason above); one plugin per provider (rejected: two small adapters do not justify two packages).

## R2. Operator configuration and availability

- **Decision**: Environment variables in `server/env.ts` (full list in [contracts/configuration.md](./contracts/configuration.md)). A computed `INBOUND_EMAIL_ENABLED` is true only when the provider, domain, provider credentials, required trust declarations and outbound email (`EMAIL_ENABLED`) are all present and consistent. When a provider is named but the set is incomplete or inconsistent, the feature stays off and startup logs one warning naming each missing or invalid setting. Nothing falls back to a weaker mode.
- **Per-workspace availability** = `INBOUND_EMAIL_ENABLED` AND rollout (`INBOUND_EMAIL_ROLLOUT=all`, or `flag` and the team has `TeamFlag.InboundEmail`) AND `TeamPreference.InboundEmail` (default true). One helper, `InboundEmailHelper.isAvailable(team)`, is the only place this is computed. Policies, email templates, the webhook routers and the processing task all call it.
- **Rationale**: FR-047 – FR-050. Outbound email is required because hold-and-confirm (FR-021) and confirmations (FR-028) cannot work without it.
- **Alternatives considered**: Failing startup on incomplete configuration via `CannotUseWithout` validators (rejected: FR-048 asks for "off and told", and a typo must not take the instance down); a database-stored provider configuration (rejected: spec says environment variables).

## R3. Inbound endpoints

- **Decision**: `POST /api/inboundEmail.ses.webhooks` and `POST /api/inboundEmail.mailgun.webhooks`. Only the router for the configured provider is mounted; the other path is a 404, as are both when the feature is off. The body-parser selection in `server/routes/api/index.ts` gets a third branch for these two paths with `includeUnparsed: true` and raised `textLimit` (SNS posts JSON as `text/plain`, up to 256 KB) and `formLimit` (Mailgun). The handler parses SNS JSON from `rawBody` itself.
- **Order of work in the handler** (FR-035): parse → verify signature → check declared source → check freshness → claim replay key → only then store anything or enqueue. Any failure returns 401/403 with a fixed body and makes no outbound request other than the certificate fetch described in R4, which is itself restricted before it is made.
- **Rationale**: Matches the existing `github.webhooks` / `gitlab.webhooks` convention and its raw-body handling.
- **Verify**: CSRF middleware does not reject cookie-less POSTs to these paths (existing webhook routes suggest it does not); the exact shape and maximum size of Mailgun's `store(notify=…)` POST.

## R4. Amazon SES / SNS trust (FR-036 – FR-038, FR-040, D5, D6)

- **Decision**:
  - Signature verified in-house with `node:crypto` over the SNS canonical string, supporting `SignatureVersion` 1 and 2.
  - `SigningCertURL` must be `https`, default port, host matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`, path ending `.pem`, no credentials or fragments. It is checked **before** any request. Fetched with redirects disabled through `server/utils/fetch.ts` (private addresses blocked), size-capped, cached in memory by URL.
  - `TopicArn` is parsed as `arn:<partition>:sns:<region>:<account>:<name>` and accepted only if the account is in `INBOUND_EMAIL_SES_ACCOUNT_IDS` or the full ARN is in `INBOUND_EMAIL_SES_TOPIC_ARNS`. Declaring the account keeps region moves working (US7-6).
  - `SubscriptionConfirmation`: after the same signature and source checks, `SubscribeURL` must be `https` on `sns.<region>.amazonaws.com` where `<region>` equals the region in `TopicArn`; it is fetched once with redirects disabled. Anything else is refused without a request. `UnsubscribeConfirmation` is acknowledged and ignored.
  - Content: inline `content` from an SNS action is used directly. For an S3 action, `receipt.action.bucketName` must equal `INBOUND_EMAIL_SES_S3_BUCKET` and `objectKey` must start with `INBOUND_EMAIL_SES_S3_PREFIX`; otherwise the message is not fetched and is logged as Failed. Startup validation rejects a bucket equal to `AWS_S3_UPLOAD_BUCKET_NAME`. The object is read with `@aws-sdk/client-s3` (already a dependency) through a stream that stops at `INBOUND_EMAIL_MAX_SIZE`.
  - No certificate-host override is implemented. FR-036 permits one but does not require it; tests inject the certificate fetcher instead.
- **Rationale**: A signature checked against a self-supplied certificate, or a valid signature from an undeclared account, proves nothing.
- **Alternatives considered**: `sns-validator` package (rejected: small amount of code, and we need to control the fetch path and add the source binding anyway); binding to a single topic only (rejected: breaks region moves); an env override for emulators (rejected: a permanent footgun for a test convenience).
- **Verify**: SNS canonical-string field order for `Notification` vs `SubscriptionConfirmation`; SES notification field names (`receipt.recipients`, `receipt.action`, `receipt.dmarcVerdict.status`, `mail.messageId`, `content`).

## R5. Mailgun trust (FR-039, D6)

- **Decision**:
  - Signature: HMAC-SHA256 of `timestamp + token` with `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, compared with `safeEqual`.
  - **Mailgun's signature does not cover the rest of the POST.** Therefore no other posted field is trusted. Only `message-url` is used, and only as a pointer: it must be `https`, default port, with a hostname that is `mailgun.net`-owned storage (label-boundary suffix match on `.api.mailgun.net` / `.api.eu.mailgun.net`) or listed in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`. Recipient, sender, headers and body are all taken from the message retrieved from that location.
  - Retrieval sends the API key (`INBOUND_EMAIL_MAILGUN_API_KEY`) with `Accept: message/rfc2822`, redirects disabled so the credential cannot be forwarded, and a bounded read.
- **Rationale**: With an unsigned body, a party holding one valid signature triple could otherwise supply arbitrary recipients, senders and "pass" verdicts. Fetching from the operator's own Mailgun account bounds what can be injected to messages Mailgun really stored for that account.
- **Alternatives considered**: Using the posted parsed fields (rejected: unauthenticated); following any `message-url` (rejected by the spec).
- **Verify**: Current Mailgun storage hostnames and whether the retrieved JSON carries the envelope recipient(s) and raw MIME in `body-mime`. Fallback if the recipient is absent: use the `Received` / `X-Envelope-To` headers of the retrieved message, never the POST.

## R6. Privacy of email-derived files (FR-011, D3)

- **Decision**: Add `attachments.documentScoped` (boolean, default false). Every attachment the pipeline creates (original `.eml`, file attachments, embedded and copied images) is created with the private ACL, `documentId` set and `documentScoped = true`. `attachments.redirect` and the unsigned path of the storage plugin's `files.get` additionally require `can(user, "read", document)` for document-scoped attachments, loading the document with the user's memberships. A missing or deleted document means refusal. Existing attachments are unaffected.
- **Signed URLs**: the redirect still ends in a storage URL signed for at most 300 seconds, exactly as for every other private attachment. This is the "brief authorised step" the spec's D3 accepts.
- **Deletion**: `documentPermanentDeleter` already removes attachments by `documentId`.
- **Rationale**: Without this, any workspace member with an attachment id could read mail filed into a collection they cannot see.
- **Alternatives considered**: Reusing the private preset unchanged (rejected: workspace-wide readable); proxying bytes through the API instead of redirecting (rejected: larger change, no better than the existing signed-URL model); inferring scope from `inbound_emails` rows (rejected: rows expire after 30 days).
- **Follow-up for tasks**: check `documentDuplicator` and document move/export paths so a copied page does not reference a scoped attachment its readers cannot open.

## R7. Who a message is from, and verification (FR-019 – FR-024, D1)

- **Matching**: exactly one mailbox in `From`; `User` in the owning workspace with `lower(email) = lower(from)`, not suspended, not deleted. Anything else → Unknown sender, no reply.
- **Verified** when either:
  1. the provider reports a passing DMARC verdict (SES `dmarcVerdict.status = PASS`), which by definition is aligned with the `From` domain; or
  2. Outline's own DKIM verification of the raw message finds a passing signature whose `d=` is aligned (same organisational domain) with the `From` domain.
- **Not sufficient**: SES `spfVerdict` / `dkimVerdict` alone and Mailgun's `X-Mailgun-Spf` / `X-Mailgun-Dkim-Check-Result` headers. They do not say which domain passed, and header-based values can be supplied by the sender. They are recorded and shown in the delivery log (FR-024) but never verify a sender. This follows the spec's rule "unverified unless alignment with the `From` domain can be established".
- **Libraries**: `mailauth` for DKIM verification and `tldts` for organisational-domain alignment (two new dependencies). **Verify** licence and maintenance of `mailauth` at implementation; if unsuitable, drop leg 2, which only increases how often messages are held and never weakens verification.
- **Unverified + matched** → held, confirmation request sent (R8). Never bounced.
- **Rationale**: Leg 2 gives Mailgun a sound verification path and rescues SES mail from domains without a DMARC record, reducing confirmation friction (SC-007) without trusting anything forgeable.
- **Alternatives considered**: Trusting Mailgun's headers when exactly one signature is present (rejected: relies on undocumented stripping behaviour); parsing `Authentication-Results` (rejected: sender-injectable unless the provider's own instance can be isolated reliably).

## R8. Hold and confirm (FR-021 – FR-023)

- **Decision**:
  - The raw message is stored privately in file storage under `inbound-email/<inboundEmailId>/message.eml`; the row moves to `awaiting_confirmation`.
  - A 32-byte random token is generated; only its SHA-256 is stored. The link goes to an app page that performs **no** action on load. The page shows a single button which POSTs `inboundEmails.confirm`. GET requests and link previews therefore never confirm (US4-5).
  - No sign-in is required: possession of the token proves mailbox control, the same property as the sign-in link. If a session exists for a different user, the request is refused.
  - Confirmation is single-use (atomic update under a row lock), expires 7 days after receipt, and re-runs the entire processing path with current permissions (edge case "sender loses access while held").
  - At most 5 individual confirmation requests per user per rolling 24 hours (counted from the table). Further held messages are listed, each with its own link, in at most one daily digest. At most 50 pending held messages per user; beyond that new unverified messages are dropped and logged with reason `held_limit`.
  - Requests and digests are never sent for automated mail (R11) and always go to the user's Outline address.
- **Alternatives considered**: Requiring sign-in to confirm (rejected: friction on mobile, and adds no proof the token does not already give); confirming on GET with a scanner heuristic (rejected: unreliable).

## R9. Permissions, filing and appending (FR-006 – FR-018, FR-025 – FR-028, D2)

- All checks run in the task at processing time (and again after confirmation), using existing policies with the user's memberships loaded.
- **Send permission**: `can(sender, "read", collection)`; otherwise Not permitted, no email.
- **Filed as**: the sender when `can(sender, "createDocument", collection)`; otherwise the address owner when `can(owner, "createDocument", collection)`; otherwise Failed with reason `owner_cannot_file`. The address presenter exposes `needsReactivation` computed from the same check, so managers see it without stored state.
- **New page**: `documentCreator` with a context for the filed-as user, `publish: true`, collection root, title = subject truncated to `DocumentValidation.maxTitleLength` (empty subject → empty title, which Outline displays as "Untitled"), `sourceMetadata.emails` (see data model). Document id is pre-allocated on the inbound row.
- **Append** (`+<page>`): the tag is parsed with the existing document-slug parser; lookup is by exact `urlId` within the workspace; draft, archived, deleted and template pages are "not found". Then: sender must `read` the page; if sender can `update` it → append as sender; else if the page's collection is the address's collection and the owner can `update` it → append as owner; else fall back to a new page. All fallbacks produce the same confirmation text as an ordinary new page with no mention of the target.
- **Append mechanics**: `documentUpdater` with `TextEditMode.Append`, which already serialises on a row lock and updates collaborative state. The section is a level-2 heading (`<localised date> — <subject or "(no subject)">`), an attribution line, the converted body, then file blocks. The "paragraph above" for the confirmation is the last non-empty text block of the page before the append, truncated to 300 characters.
- **Content**: `mailparser` once per message → HTML body with `cid:` parts inlined (reusing `MimeArchiveConverter`) or plain text → `DocumentConverter.htmlToProsemirror` → Markdown → `TextHelper.replaceImagesWithAttachments` with new options for a count cap and images-only → file attachments appended as attachment blocks.
- **Case sensitivity risk**: page URL ids are case-sensitive. A mail system that lower-cases the local part makes an exact match fail; the message is then filed as a new page (nothing lost). Accepted for this release and documented.
- **Personal collections**: not offered an address in this release (they have no Overview page and no other readers).

## R10. Reply by email (FR-029 – FR-034)

- **Address**: `reply+<token>@<domain>`, `token = base32(commentId bytes) + base32(HMAC-SHA256(key, commentId)[0..16])`, lower-case, 52 characters, so the local part is 58 characters (limit 64) and survives case folding. `commentId` is the thread's root comment. The key is derived from `SECRET_KEY` with a fixed context label so it is not shared with other uses. The token is not stored and is identical for every recipient.
- **Templates**: `CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` return the reply address from `replyTo` when the feature is available for the team; otherwise current behaviour. `messageId` / `references` are untouched.
- **Posting**: token verified with `safeEqual` → thread and document loaded → same sender matching, automated-mail check, verification and hold as collection mail → `can(sender, "comment", document)` → text extracted from the plain-text part (or HTML converted to text) with quoted text and signature removed → length checked against `CommentValidation.maxLength` → `Comment.createWithCtx` with the pre-allocated id and `parentCommentId` = root. A resolved root is unresolved first in the same transaction.
- **Library**: `email-reply-parser` (new dependency) for quote and signature stripping, plus removal of `blockquote` / known quote containers for HTML-only replies. **Verify** package choice at implementation; the fallback is a small in-house splitter on the common "On … wrote:" and `>` patterns.
- **Failure notice** (FR-034) only to matched and verified/confirmed senders, with a generic text that names no document or thread the sender cannot access.

## R11. Automated mail and loops (FR-044)

- **Decision**: A message is automated when any of: `Auto-Submitted` present and not `no`; `Precedence` is `auto_reply` or `junk`; `X-Autoreply` / `X-Autorespond` present; empty return path; `From` local part `mailer-daemon` or `postmaster`; or it carries Outline's own marker header. Such mail is dropped with reason `automated` and triggers no email of any kind.
- `Precedence: list` and `List-Id` are **not** treated as automated, because forwarding through Google Groups must work (US4).
- All four new outbound templates set `Auto-Submitted: auto-generated`, `X-Auto-Response-Suppress: All` and the marker header; `mailer.sendMail` gains an optional extra-headers argument for this.

## R12. Idempotency, retries, limits (FR-041 – FR-043)

- **Replay**: after authentication, the handler claims `SET NX EX` on the provider delivery id (SNS `MessageId`; Mailgun `token`) in `Redis.ephemeralClient`, TTL = acceptance window. Notifications older than 8 hours + 5 minutes are refused.
- **Durable idempotency**: unique index on `(provider, providerMessageId, recipient)` in `inbound_emails`. Document and comment ids are pre-allocated on the row; attachment ids are derived deterministically from the row id and part index (`attachmentCreator` is already idempotent by id). The page/section/comment write and the row's status change commit in one transaction under a `NO_KEY_UPDATE` lock on the row.
- **Retries**: the processing task runs 1 + 3 attempts with exponential backoff (30 s base). `onFailed` marks affected rows Failed and tells a matched, verified sender.
- **Limits** (defaults; documented in `.env.sample`):

| Limit | Value |
|---|---|
| Message size (`INBOUND_EMAIL_MAX_SIZE`) | 25 MB |
| File attachments per message | 20; each ≤ `FILE_STORAGE_UPLOAD_MAX_SIZE` (larger are skipped and named) |
| Embedded images per message | 50 (existing MIME inline limits also apply) |
| Linked images copied per message | 20; each ≤ 10 MB; images only; 10 s each |
| Resulting page | `DocumentValidation.maxStateLength` (existing); over → Failed `too_large` |
| Messages per sender | 30 per hour |
| Messages per address | 120 per hour |
| Confirmation requests per user | 5 per 24 hours, then one daily digest |
| Pending held messages per user | 50 |

- Rate limits use `rate-limiter-flexible` on `Redis.ephemeralClient`, keyed per workspace so one workspace cannot affect another.

## R13. Client surface

- **Collection menu**: "Email to collection…" (managers; opens a dialog with the switch, the consent sentence from FR-002, the address with copy, Regenerate, the reactivation notice, and a **Recent messages** tab) and "Copy email address" (all readers, when an address exists). Both are action definitions in `app/actions/definitions/collections.tsx`, gated by new policy abilities so the client needs no separate feature check.
- **Overview footer**: "Send email to this collection" with the address and copy button.
- **Address data** is fetched lazily through a small store rather than added to the collection presenter, so collection list queries are unchanged.
- **Document**: "Sent by <name> via email" in `DocumentMeta`; "View original message" in the document menu (single item, or a submenu when the page has several originals).
- **Settings → Features**: new page `app/scenes/Settings/Features.tsx` registered in `useSettingsConfig`, shown to admins when the feature is available on the instance, with one switch bound to `TeamPreference.InboundEmail`.
- **Confirm page**: a public route rendering one button; see R8.

## R14. Retention and observability (FR-046, FR-052)

- `CleanupInboundEmailsTask` (hourly cron): expire holds older than 7 days (status `not_confirmed`, raw message deleted from storage); delete rows older than 30 days (confirmations cascade); delete any orphaned staged raw messages.
- Metrics through the existing `Metrics` client: `inbound_email.received|filed|appended|replied|held|dropped|failed` tagged by provider (and reason for dropped/failed), and a processing-time timing. Every log line in the pipeline carries `providerRequestId` and `messageId`; bodies, tokens and credentials are never logged.

## R15. Audit trail (FR-005, FR-013)

- Address changes emit `collectionEmailAddresses.create`, `collectionEmailAddresses.regenerate` and `collectionEmailAddresses.delete` events with the acting user and collection.
- Pages, sections and comments created by the pipeline go through the same commands as the app, so notifications, websockets, revisions and events are produced by the existing processors. The context is created with a new `AuthenticationType.EMAIL` value (`shared/types/auth.ts`) so events and `sourceMetadata.authType` record the email origin, and event data carries `senderId` when the content was filed on behalf of the address owner. The new value is never produced by the authentication middleware, so it cannot reach API routes; tasks must still audit every `switch` and comparison on `AuthenticationType` for exhaustiveness.

## Open items carried to the design review (not blockers)

1. The eight PRD deviations (D1 – D8) in the spec are still unconfirmed by stakeholders; this plan implements the spec as written.
2. The **Verify** items in R3, R4, R5, R7 and R10.
3. Leg 2 of R7 (local DKIM verification) is an addition beyond "results reported by the provider". It only ever verifies mail that is cryptographically aligned with the `From` domain.
