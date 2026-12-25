# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Every open choice was decided by the planner because no one was available to answer; each decision and its rationale is recorded in [research.md](./research.md).

## Summary

Add two inbound email paths to Outline, both built on the existing queue, storage, import and mail infrastructure:

1. **Collection addresses.** A manager turns email on for a collection and receives `<collection-slug>-<token>@<inbound domain>`. Mail to it becomes a top-level published page (or, with `+<page>`, a dated section appended to an existing page the sender can view). Viewers and view-only guests can send mail too; it is filed on behalf of the address owner and the page header shows "Sent by … via email".
2. **Reply by email.** Comment notifications carry a per-thread `Reply-To` address derived with an HMAC from the thread id, so it needs no storage and is the same for every recipient. A reply is posted as a comment (reopening a resolved thread), with quoted text and signatures removed.

Technical approach: a provider-neutral ingress endpoint (`POST /api/inboundEmail.receive`) authenticates Amazon SES (SNS signature, raw message in S3) or Mailgun (HMAC signature, raw message by URL). It acknowledges quickly and enqueues a `ProcessInboundEmailTask`. The task parses MIME with `mailparser`, converts HTML through the existing `DocumentConverter`, routes by address, applies the sender and permission rules, and writes through `documentCreator` or a row-locked `DocumentHelper.applyToState` append. Every outcome is recorded in an `inbound_messages` delivery log. Originals are stored privately and served only through an authorized route. Feature availability is gated by operator configuration, a cloud-only team flag, and a workspace preference.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js (version pinned by the repository), React 18 with MobX on the client

**Primary Dependencies**: Koa with the repository's RPC route conventions; Sequelize ORM; Bull queues on Redis; `mailparser` (existing) for MIME; `@aws-sdk/client-s3` (existing) for SES raw messages; `nodemailer` and React Email templates (existing) for confirmations; `yjs` and ProseMirror (existing) for document state; `zod` (existing) for request validation; styled-components on the client

**Storage**: PostgreSQL (two new tables, one enum, one attachment preset value, one team flag and one team preference); file storage through `FileStorage` for raw originals; Redis for Mailgun replay protection (`Redis.ephemeralClient`) and queue jobs

**Testing**: Vitest. Server tests colocated as `*.test.ts`; tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. Provider and network calls mocked under the existing mocks folders. Frontend tests colocated under `app/`. Static checks: `yarn tsc`, `yarn lint`, `yarn format`.

**Target Platform**: Linux server (API, worker and collaboration services) and the responsive web client (desktop and mobile browsers)

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`); the feature touches all three

**Performance Goals**: Median time from provider receipt to page or section existing under 30 seconds (SC-001). Webhook acknowledgement under 1 second at p95 so provider retries are not triggered (FR-042). Delivery log query under 300 ms for a collection with up to 10 000 entries in the 30-day window, served by the `(collectionId, createdAt)` index.

**Constraints**:
- Raw messages above 25 MB are not read (streamed with a byte counter, not buffered first).
- Attachments above `FILE_STORAGE_UPLOAD_MAX_SIZE` are skipped with a page note.
- Linked images: 10 MB cap, 10 s timeout, `image/*` only, at most 3 redirects with each hop re-checked, private hosts allowed only on self-hosted instances and only on hosts in `ALLOWED_PRIVATE_IP_ADDRESSES`.
- No signed or public URL for originals (spec Assumptions, "Original message access").
- Email must never edit or delete existing content (FR-035); the only write to an existing page is an append.
- Retries: `attempts: 4` total (one try plus three retries), exponential backoff.

**Scale/Scope**: Typical workspace receives a handful of messages a day per address; design target is thousands of messages per hour per instance through the queue. Scope: 42 functional requirements, 7 user stories, 3 new server route modules, 1 new processing task, 1 cleanup task, 2 new models, 1 migration, 1 new email template, client changes in the collection scene, collection menu, Settings → Features and the document header.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder tokens such as `[PRINCIPLE_1_NAME]`, no ratified principles). There are therefore no constitutional principles to gate against, and no violation can be raised. The gates applied are the repository's `AGENTS.md` rules, listed below.

**Result: PASS (no constitution principles defined; AGENTS.md rules applied).**

Pre-design gate (Phase 0):

| Rule (AGENTS.md) | Status | How the design satisfies it |
|---|---|---|
| Do not create new markdown files | PASS | Only Spec Kit documents under `specs/`, which the user exempted. No repository docs are added. |
| Sequelize models in `server/models/`, migrations via Sequelize CLI | PASS | Two models; migration created with `yarn sequelize migration:create`. |
| Authorization in policies, cancan checks, authenticated routes | PASS | Manage permission added to `server/policies/`; every route checks ability before access (see contracts). |
| Use transactions for multi-table operations | PASS | Address regenerate and turn-off; page plus message record; reply plus thread reopen. |
| Use `Redis.ephemeralClient` for locks and replay caches | PASS | Mailgun replay key. |
| Background work from `afterCommit` with non-fatal scheduling | PASS | Confirmations and notifications scheduled from `afterCommit` with `scheduleOptional`. |
| Row lock for non-key updates to a document | PASS | Append uses `LOCK.NO_KEY_UPDATE` with `lock.of` set to `Document` when joins exist. |
| Replace document content with `withTrailingNode` and `DocumentHelper.applyToState` | PASS | Append path (research.md, Appending). |
| Import attachment URLs must be absolute URLs with hostname or base64 before queueing | PASS | Only `inline` MIME parts and validated `https` image URLs reach `attachmentCreator`. |
| Enforce limits while consuming untrusted bodies | PASS | Raw MIME and linked images read with byte counters; ZIP is not involved. |
| Sanitize URLs written with `toDOM` | PASS | No ProseMirror `toDOM` is added; converted content goes through the existing converter. |
| Presenters format responses; routes stay thin | PASS | Presenters `collectionEmailAddress.ts` and `inboundMessage.ts`; logic in commands and model methods. |
| Subscription-controlled emails check recipient in `beforeSend` | N/A | Confirmations are not subscription-controlled (spec Assumptions); comment mails are unchanged apart from `Reply-To`. |
| Editor plugins that change documents use `RepairPlugin` or `isLocalDocChange` | N/A | No client editor plugin is added. |
| Markdown serializer changes | N/A | No serializer change. |
| Document every exported function with JSDoc | PASS | Required for all new exports, enforced in review. |
| Named exports for new components and classes; exports at top of file | PASS | Stated as a review check. |
| Use `handle*` for event handlers; styled-components; a11y | PASS | Client components follow these rules. |
| `observable.map`, `useComputed`, stable props on lists | PASS | Delivery log rows receive stable props; the store lookup uses a map. |
| Enforce all env values through `server/env.ts` | PASS | New env values added there; no direct `process.env` reads. |
| Feature flag / preference for rollout | PASS | Three-layer gate (research.md). |

Post-design gate (Phase 1 re-check): see the Re-check section at the end of this file.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── spec.md                              # Feature specification (input)
├── plan.md                              # This file (/speckit-plan output)
├── research.md                          # Phase 0 decisions and rationale
├── data-model.md                        # Phase 1 entities, indexes, migration
├── quickstart.md                        # Phase 1 validation guide
├── contracts/
│   ├── collection-email-api.md          # Address management, delivery log, originals
│   ├── inbound-provider-webhook.md      # SES and Mailgun ingress, signatures, responses
│   └── mail-addressing.md               # Address grammar, reply headers, confirmations
├── checklists/
│   └── requirements.md                  # Spec quality checklist (existing)
└── tasks.md                             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The project is the existing Outline monorepo. Paths below are the locations this feature adds to or modifies. "New" means the file does not exist yet.

```text
server/
├── env.ts                                       # MODIFIED: INBOUND_EMAIL_PROVIDER, INBOUND_EMAIL_DOMAIN,
│                                                #   SES_INBOUND_BUCKET, SES_INBOUND_PREFIX, MAILGUN_SIGNING_KEY,
│                                                #   MAILGUN_API_KEY; derived isInboundEmailEnabled
├── errors.ts                                    # (existing errors reused; no new class expected)
├── emails/
│   ├── mailer.tsx                               # MODIFIED: optional `headers` on SendMailOptions
│   └── templates/
│       ├── CommentCreatedEmail.tsx              # MODIFIED: replyTo() when inbound email is enabled
│       ├── InboundEmailConfirmationEmail.tsx    # NEW: filed, appended and replied confirmations
│       └── index.ts                             # MODIFIED: export the new template
├── migrations/
│   └── <timestamp>-add-email-to-outline.js      # NEW: two tables, enum, indexes
├── models/
│   ├── CollectionEmailAddress.ts                # NEW: paranoid model, token generation, active lookup
│   ├── InboundMessage.ts                        # NEW: delivery record, outcome enum, validation
│   ├── Team.ts                                  # MODIFIED: TeamFlag.EmailToOutline added to the existing enum
│   ├── Comment.ts                               # (existing) thread id helper reused
│   └── index.ts                                 # MODIFIED: register models
├── models/helpers/
│   └── AttachmentHelper.ts                      # MODIFIED: private ACL for AttachmentPreset.EmailOriginal
├── policies/
│   ├── cancan.ts                                # MODIFIED: register collectionEmailAddress and inboundMessage
│   ├── collection.ts                            # MODIFIED: manageEmail ability (manage or workspace admin)
│   └── collectionEmailAddress.ts                # NEW: read/manage abilities for address and log
├── presenters/
│   ├── collectionEmailAddress.ts                # NEW
│   ├── inboundMessage.ts                        # NEW
│   └── document.ts                              # MODIFIED: emailAttribution for "Sent by … via email"
├── queues/
│   └── tasks/
│       ├── ProcessInboundEmailTask.ts           # NEW: read raw, parse, route, process, record
│       ├── ProcessInboundEmailTask.test.ts      # NEW
│       ├── CleanupOldInboundMessagesTask.ts     # NEW: 30-day retention (pattern: CleanupOldNotificationsTask)
│       └── CleanupOldInboundMessagesTask.test.ts# NEW
├── routes/api/
│   ├── collectionEmailAddresses/                # NEW: index.ts, collectionEmailAddresses.ts, schema.ts, test
│   ├── inboundMessages/                         # NEW: index.ts, inboundMessages.ts (list, original), schema.ts, test
│   ├── inboundEmail/                            # NEW: index.ts, inboundEmail.ts (receive), schema.ts, test
│   ├── cron/                                    # MODIFIED: schedule CleanupOldInboundMessagesTask daily
│   └── index.ts                                 # MODIFIED: mount the three new route modules
├── commands/
│   ├── inboundEmailProcessor.ts                 # NEW: routing decision, sender rules, outcomes (orchestrates models)
│   ├── inboundEmailProcessor.test.ts            # NEW
│   ├── inboundEmailPageCreator.ts               # NEW: top-level page from message (uses documentCreator)
│   ├── inboundEmailSectionAppender.ts           # NEW: row-locked append via DocumentHelper.applyToState
│   ├── inboundEmailCommentCreator.ts            # NEW: reply to thread, reopen resolved thread
│   ├── inboundEmailCollectionAddress.ts         # NEW: create, regenerate, delete (transactions)
│   └── documentPermanentDeleter.ts              # MODIFIED: delete the stored original at permanent delete
├── utils/
│   ├── inboundEmail/
│   │   ├── types.ts                             # NEW: InboundEnvelope, MailCheck, outcome types
│   │   ├── address.ts                           # NEW: parseCollectionAddress, buildCollectionAddress, token
│   │   ├── address.test.ts                      # NEW
│   │   ├── replyAddress.ts                      # NEW: buildReplyAddress, parseReplyAddress (HMAC)
│   │   ├── replyAddress.test.ts                 # NEW
│   │   ├── parseMessage.ts                      # NEW: mailparser wrapper, size-limited raw read, loop checks
│   │   ├── parseMessage.test.ts                 # NEW
│   │   ├── stripQuotedReply.ts                  # NEW: quote and signature removal
│   │   ├── stripQuotedReply.test.ts             # NEW (fixtures: Gmail, Outlook, Apple Mail, localized "wrote")
│   │   ├── mailChecks.ts                        # NEW: normalize SES verdicts and Authentication-Results
│   │   ├── linkedImages.ts                      # NEW: copy linked images with limits and redirect checks
│   │   ├── linkedImages.test.ts                 # NEW
│   │   ├── providers/
│   │   │   ├── ses.ts                           # NEW: SNS signature, subscription, S3 raw read
│   │   │   ├── ses.test.ts                      # NEW
│   │   │   ├── mailgun.ts                       # NEW: HMAC signature, replay key, message-url read
│   │   │   ├── mailgun.test.ts                  # NEW
│   │   │   └── index.ts                         # NEW: select adapter from INBOUND_EMAIL_PROVIDER
│   │   └── index.ts                             # NEW: public surface for routes and tasks
│   └── fetch.ts                                 # (existing) reused for image copy with allowPrivateIPAddress
├── middlewares/
│   ├── rateLimiter.ts                           # (existing) applied to regenerate and turn-on routes
│   └── multipart.ts                             # (existing) Mailgun form body; raw body kept for signatures
└── test/
    └── fixtures/                                # (existing folder if present; otherwise an existing
                                                 #   test helper folder) .eml fixtures for parsing tests

shared/
├── types/
│   ├── team.ts                                  # MODIFIED: TeamPreference.EmailToOutline
│   └── attachment.ts                            # MODIFIED: AttachmentPreset.EmailOriginal
└── validations.ts                               # MODIFIED: InboundEmailValidation (limits, page locator)

app/
├── scenes/Collection/
│   ├── CollectionEmailFooter.tsx                # NEW: "Send email to this collection" footer (Overview tab)
│   ├── CollectionEmailFooter.test.tsx           # NEW
│   ├── CollectionEmailDeliveryLog.tsx           # NEW: manager-only log table with stable row props
│   └── CollectionEmailDeliveryLog.test.tsx      # NEW
├── menus/
│   └── CollectionMenu.tsx                       # MODIFIED: Copy email address, Regenerate, Turn off, Delivery log
├── models/
│   └── CollectionEmailAddress.ts                # NEW: MobX model for address state
├── stores/
│   └── CollectionEmailAddressesStore.ts         # NEW: CoalescedFetch / KeyedCoalescedFetch for info
├── scenes/Settings/                             # MODIFIED: Features toggle for TeamPreference.EmailToOutline
└── components/                                  # MODIFIED: document header "Sent by … via email"
                                                 #   and "View original message" in the page menu
```

**Structure Decision**: Use the existing web-application split (`server/`, `app/`, `shared/`) with no new top-level directory. Provider adapters and MIME helpers live in `server/utils/inboundEmail/` because `server/utils` already holds integration helpers (`fetch.ts`, `zod.ts`, `RateLimiter.ts`). Multi-model logic goes in `server/commands/`, per `docs/ARCHITECTURE.md`. Queued work is a `BaseTask` in `server/queues/tasks/`. Routes stay thin, and policies stay in `server/policies/`. The one-directory-per-route-module convention (`index.ts`, `*.ts`, `schema.ts`, `*.test.ts`) follows the existing `server/routes/api/*` modules.

## Design Notes

### Request and processing flow

```text
Provider (SES or Mailgun)
  -> POST /api/inboundEmail.receive
       verify signature -> map to InboundEnvelope -> enqueue ProcessInboundEmailTask -> 200
  -> ProcessInboundEmailTask (Bull worker, attempts: 4, exponential backoff)
       read raw MIME (<= 25 MB, streamed)
       parse (mailparser); loop checks; sender match (case-insensitive, active user, same team)
       for each recipient on this instance's domain:
         dedupe (recipient, sha256(raw)) -> duplicate: stop
         route:
           reply.<thread>.<sig>  -> comment reply path
           <slug>-<token>[+page] -> collection path
         permission and outcome decision (see commands/inboundEmailProcessor.ts)
         write: page (documentCreator) | section (row-locked append) | comment
         store original (EmailOriginal, private) and attachments within limits
         record InboundMessage (outcome, mail checks, links)
         afterCommit: confirmation (EmailTask) and events
```

### Outcome decision order

Applied in this order, first match wins:

1. Loop or automated mail (research: Confirmations and loop prevention) -> `failed`, reason "Automated message", no confirmation.
2. Address routing fails or token is deleted -> `address_turned_off` when the token exists but is deleted; otherwise silently dropped with no row (no sender disclosure).
3. Feature gate closed for the workspace or deployment -> `address_turned_off`.
4. No active user matches the sender -> `unknown_sender` (no confirmation).
5. Sender cannot view the collection -> `no_access`.
6. Collection route with `+page`: target page found and readable by sender -> append (`added_to_page`); otherwise new page (`filed`), same outcome shape for the sender (FR-013).
7. Reply route: thread and root comment exist, sender can comment on the document, body non-empty after quote removal -> `replied`; otherwise `failed` with reason ("Thread not found", "Not allowed to comment", "Empty reply").
8. Otherwise create the page -> `filed`.

Permission for a new page: sender can create documents in the collection, else the owner (active manager) is the author and the header shows the sender. Permission for an append: sender can read the target document (no edit needed).

### Write paths

- **New page**: `documentCreator` with the subject as title, converted body, published at the top level, author chosen by the attribution rule, in one transaction with the `InboundMessage` row. Attachments and linked images are created inside the same processing run and failures there are noted on the page, not fatal (spec Edge Cases).
- **Append**: transaction, `Document` loaded with `LOCK.NO_KEY_UPDATE`, persisted state decoded, converted nodes appended at the end (heading with local date and subject, then body), normalized with `withTrailingNode`, saved with `DocumentHelper.applyToState`. The lock is held through the save so a concurrent first-editor initialization cannot drop the append (AGENTS.md).
- **Reply**: `Comment.create` as a child of the root comment, same document, author set to the sender. If the root comment's thread is resolved, clear `resolvedAt` and `resolvedById` in the same transaction (FR-025). Normal commenting rules apply, using the existing commenting preference and document permission checks (FR-024).

### Notifications and events

- Comment notifications (new comment, reply, mention) add `Reply-To` through `BaseEmail.replyTo`; no other header or content changes (FR-026).
- Page and comment creation by email emits the existing events with `data.source = "email"` and the `inboundMessageId`.
- Confirmations are scheduled from `afterCommit` through `EmailTask` using `scheduleOptional`, so a mail queue failure does not undo the committed page or comment.

### Access model

- Address info: any user who can read the collection (the address is not a secret from readers; it is also shown to them as a copy target).
- Address changes and delivery log: `manage` on the collection, or workspace admin (FR-036).
- Originals: `read` on the linked document; the route streams the bytes and returns the same `404` for missing and forbidden (SC-004).
- Message routing is confined to the address's collection and team (FR-037). Nothing a message does grants read or write beyond what the sender already had.

### Security notes

- SES: certificate URL host allowlist, signature verified before any side effect, S3 read limited to the configured bucket and prefix.
- Mailgun: HMAC with `safeEqual`, five-minute timestamp window, replay key in Redis, `message-url` host allowlist.
- Linked images: copied only if `https`, allowlisted sizes and types, redirects re-validated (research: Linked images are part of `linkedImages.ts`), and private hosts allowed only on self-hosted instances and only in `ALLOWED_PRIVATE_IP_ADDRESSES`. Failures keep the original link (FR-008).
- No provider payload or raw message content is logged; logs use message ids and outcomes only (AGENTS.md error handling).
- No signed or public URL for originals (spec Assumptions).

### Migration and rollout

1. Migration adds tables, enum, indexes. Non-breaking; existing features are untouched.
2. Ship behind the deployment gate: without `INBOUND_EMAIL_PROVIDER` and domain, the endpoint returns `404` and the UI hides the feature.
3. Cloud: enable `TeamFlag.EmailToOutline` for design partners from 18 January 2027, then for all cloud workspaces at general availability (spec Assumptions, "Rollout").
4. Self-hosted: operators configure a provider and domain; the feature is off until then.

## Testing strategy

- **Unit** (`server/utils/inboundEmail/*.test.ts`): address grammar, reply HMAC, quote stripping fixtures, MIME parsing with `.eml` fixtures (HTML, plain text, attachments, cid images, oversize), loop checks, mail-check normalization, linked-image limits and redirect checks (mock `fetch`).
- **Provider** (`providers/*.test.ts`): SNS signature verification with fixture certificates (mocked), subscription handling, Mailgun HMAC and replay (Redis mocked), host allowlists, 401 on stale timestamps.
- **Command and task** (`commands/inboundEmailProcessor.test.ts`, `ProcessInboundEmailTask.test.ts`): every outcome in the decision order; viewer attribution; sender without access; append without edit permission; append to a page the sender cannot view becomes a new page with the same visible result (FR-013); duplicate delivery creates nothing new (FR-031); retry count and permanent-outcome non-retry; access tests asserting SC-004 for pages, attachments, images and originals.
- **Concurrency**: append while a first editor is initializing state (two transactions, row lock verified); regenerate racing a delivery (old token is not filed after commit).
- **Routes** (`routes/api/*/*.test.ts`): permission matrix for each route; gate closed returns 400; originals `404` vs authorized streaming.
- **Client** (`app/scenes/Collection/*.test.tsx`): footer visibility per role; delivery log hidden from viewers; copy button.
- **Static**: `yarn tsc`, `yarn lint`, `yarn format`.

Server tests that mock modules start with `// @vitest-isolate true` (AGENTS.md).

## Re-check: Constitution and AGENTS.md after design

Phase 1 artifacts (data-model, contracts, quickstart) were checked against the same rules:

- No new `.md` files outside `specs/` (PASS).
- Admin and manager checks are in policies; no permission check is done in a route body (PASS).
- Originals are streamed through an authorized route, not a signed URL (PASS).
- Append uses a row-locked state write, not `documents.update` as a user (PASS).
- Replay protection uses `Redis.ephemeralClient` (PASS).
- Every exported function gets JSDoc with `@param` and `@return`; new classes use named exports (review check, PASS).

**Result: PASS.** No Complexity Tracking entries are required: no constitutional principle is violated and no pattern is added beyond existing ones (the three route modules, one task, one cleanup task and two models follow existing conventions).

## Complexity Tracking

> No violations to justify. The constitution is unfilled, and the AGENTS.md rules are satisfied by the design above.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | N/A | N/A |

## Open items for implementation (not blockers for planning)

- Verify Mailgun's raw-MIME retrieval `Accept` header and regional hosts against current provider documentation (research.md, Mailgun path).
- Verify the Settings → Features scene path and the collection menu file under `app/` by grep before editing (paths in this plan are inferred from conventions).
- The operator setup guide is product documentation and is not part of this plan's code tasks; it is listed for `/speckit-tasks`.
