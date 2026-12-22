# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let people send or forward email into Outline: each collection can have one private address (`<slug>-<token>@<inbound domain>`) that files messages as new published pages or, with `+<page>`, appends them to a page the sender can edit; comment notification emails get a `reply+<thread-token>` Reply-To so replies post into the thread; collection managers get a 30-day delivery log. One inbound pipeline serves Amazon SES (via SNS) and Mailgun on cloud and self-hosted installs.

Technical approach (details in [research.md](./research.md)):

- A new plugin `plugins/inbound-email/` exposes two unauthenticated `.webhooks` routes that **verify first** (SNS certificate host + topic allow-list + signature; Mailgun HMAC + time window + single-use token), record one `inbound_messages` row per Outline recipient, and queue `ProcessInboundMessageTask` from `afterCommit`. No content is fetched on the request path.
- Core processing streams the raw message from the provider (allowed SES bucket / Mailgun storage hosts only) with byte and attachment limits enforced while reading, keeps a durable private copy, matches the sender exactly (case-insensitive) to an active workspace user, and either processes immediately (provider-reported DMARC or aligned SPF/DKIM pass) or holds for confirmation by the matched user.
- Content conversion reuses `DocumentConverter.htmlToProsemirror` (HTML import sanitization), `attachmentCreator`, and `TextHelper.replaceImagesWithAttachments` (extended with `documentId` and `imagesOnly`) using the standard filtered `@server/utils/fetch`. Appends use `documentUpdater` `editMode: "append"`. Replies use `Comment.createWithCtx`, so events, notifications and websockets are identical to in-app actions.
- The original `.eml` is a private `message/rfc822` attachment on the page, downloadable only via `documents.email_original` after a `read` check; `attachments.redirect` / `files.get` gain a matching guard.
- Availability is gated by configuration (provider + domain), a cloud rollout `TeamFlag`, and an admin `TeamPreference` (default on); UI visibility is driven by new policy abilities.

## Technical Context

**Language/Version**: TypeScript 7 (strict), Node.js 22/24/26 per `package.json` `engines`; React 19 frontend.

**Primary Dependencies**: Koa 3 + `@koa/router` (RPC API), Sequelize 6 (PostgreSQL), Bull 4 + ioredis 5 (tasks, cron, Redis), `mailparser` (MIME parsing, streaming `MailParser`), `jsdom` + ProseMirror via `DocumentConverter` (HTML import conversion), `@aws-sdk/client-s3` (SES inbound bucket), `node:crypto` (SNS/Mailgun verification, HMAC thread tokens, CSPRNG), `@server/utils/fetch` filtering agent (outbound protection), MobX + styled-components (UI). **New**: `email-reply-parser` (quote/signature stripping, research R16/R23).

**Storage**: PostgreSQL – new tables `collection_email_addresses`, `inbound_messages`, `document_email_sources`; existing `attachments`, `documents`, `comments`, `events`, `teams.preferences`/`flags`. Outline file storage (S3 or local) – private raw message copies and page attachments. Redis – Bull queues, Mailgun token nonce (`defaultClient`, fail closed).

**Testing**: Vitest (`yarn test path/to/file.test.ts`), server route tests via `server/test/support.ts`, factories in `server/test/factories.ts`, outbound HTTP mocked with MSW (`server/test/msw.ts`), `.eml` fixtures in `server/test/fixtures/inbound-email/`.

**Target Platform**: Linux server (Docker, cloud and self-hosted) + modern browsers (responsive web client).

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`, `plugins/`).

**Performance Goals**: Webhook responds in < 500 ms p95 (one DB round trip, no content fetch). Authenticated messages visible in Outline median < 30 s, p95 < 2 min after reaching the provider (SC-002). Confirmed messages appear < 1 min after confirmation (SC-009).

**Constraints**: Max accepted message 25 MB and 50 attachments, enforced while streaming (FR-039); per-file limit = workspace upload limit; linked-image fetch 10 s timeout, upload-size cap, images only, filtered network; 3 retries with backoff (FR-038); log lines exclude bodies/attachments/secrets (FR-046); no new data required for thread tokens (FR-027); delivery log & held messages purged after 30 days (FR-042).

**Scale/Scope**: Cloud: all rollout-enabled workspaces; 1 active address per collection; expected volume ≪ 1 message/s per workspace, bursty for mailing lists. ~3 new tables, ~8 new RPC routes, 2 webhook routes, 3 tasks, 2 email templates, ~6 UI surfaces.

No item remains **NEEDS CLARIFICATION**; all were resolved in [research.md](./research.md) (R1–R23).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). The repository's binding engineering rules are in `AGENTS.md`, so they are used as the gates below.

| Gate (from `AGENTS.md`) | Pre-design | Post-design | Evidence |
|---|---|---|---|
| Thin routes; business logic in models/commands | PASS | PASS | Routes call `collectionEmailAddress*` model methods and `inboundMessageProcessor` command |
| Validation via `validate()` + zod schemas; presenters for responses | PASS | PASS | contracts/api.md; `presentCollectionEmailAddress`, `presentInboundMessage`, `presentDocumentEmailSource` |
| Policies in `server/policies/`, cancan abilities, permissions checked before data access | PASS | PASS | New abilities `readEmailAddress`, `manageEmailAddress`, `readEmailSources`, `manageEmailIn`; per-message rechecks (FR-022) |
| Slug-accepting params use the loaded model `id` afterwards | PASS | PASS | contracts/api.md (`collectionId`, document `id`) |
| Credential-adjacent routes `AuthenticationType.APP` | PASS | PASS | `inboundMessages.confirm` / `confirmation_info` |
| Transactions for multi-table ops; `afterCommit` + non-fatal scheduling | PASS | PASS | Intake, regenerate, filing, confirm |
| `LOCK.NO_KEY_UPDATE` with `lock.of` for non-key row locks | PASS | PASS | Regenerate/turn-off lock active address row; append via `documentUpdater` |
| Replacing document content server-side uses `withTrailingNode` + `DocumentHelper.applyToState` under row lock | PASS | PASS | Append through `documentUpdater` (R13) |
| Enforce limits while consuming untrusted data | PASS | PASS | `InboundMessageReader` (R7), certificate 64 KB cap, image size caps |
| Outbound protection; `sanitizeUrl` etc. | PASS | PASS | Filtered fetch with default `ALLOWED_PRIVATE_IP_ADDRESSES`; HTML import sanitizer |
| `Redis.ephemeralClient` for request-path caches/rate limits/locks | JUSTIFIED | JUSTIFIED | Mailgun nonce uses `defaultClient` to fail closed – see Complexity Tracking |
| Account matching by exact case-insensitive email within workspace | PASS | PASS | R10 |
| Logging with context, no sensitive data | PASS | PASS | R20 |
| Migrations via Sequelize CLI, indexes for queries | PASS | PASS | data-model.md indexes |
| Tests collocated `.test.ts`; no new test directories; `// @vitest-isolate true` with `vi.mock` | PASS | PASS | R22 (fixtures under existing `server/test/fixtures/`) |
| No new non-Spec-Kit Markdown files | PASS | PASS | Self-hosting setup guide (SC-005) goes in env sample comments and existing docs, not new `.md` files |
| Do not read observables in render for effects; `observable.map` for keyed membership; `KeyedCoalescedFetch` for dedup | PASS | PASS | contracts/ui.md stores |
| Strict TS, no `any`, JSDoc on exports, named exports | PASS | PASS | Applies to all new modules |

**Result**: PASS (one justified deviation). No unresolved clarifications.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── provider-webhooks.md
│   ├── email-addresses.md
│   └── ui.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/team.ts                         # TeamPreference.EmailIn (+ TeamPreferences type)
├── constants.ts                          # TeamPreferenceDefaults.emailIn = true
└── types/inboundEmail.ts                 # InboundMessageStatus, reason, outcome enums shared with app

server/
├── env.ts                                # INBOUND_EMAIL_PROVIDER, _DOMAIN, _MAX_MESSAGE_SIZE, _MAX_ATTACHMENTS
├── migrations/
│   ├── <ts>-create-collection-email-addresses.js
│   ├── <ts>-create-inbound-messages.js
│   └── <ts>-create-document-email-sources.js
├── models/
│   ├── CollectionEmailAddress.ts (+ .test.ts)
│   ├── InboundMessage.ts (+ .test.ts)
│   ├── DocumentEmailSource.ts
│   ├── Team.ts                           # TeamFlag.EmailIn
│   └── helpers/
│       ├── InboundEmailHelper.ts (+ .test.ts)   # availability, address/token generation, thread tokens, alignment, auto-generated detection
│       └── TextHelper.ts                 # replaceImagesWithAttachments: documentId, imagesOnly options
├── utils/
│   └── InboundMessageReader.ts (+ .test.ts)     # streaming limits, durable copy, parse
├── commands/
│   ├── attachmentCreator.ts              # optional documentId
│   ├── inboundMessageProcessor.ts (+ .test.ts)  # sender match, auth/confirm, access table, dispatch
│   ├── inboundEmailFiler.ts              # new page (FR-007–FR-014)
│   ├── inboundEmailAppender.ts           # +<page> (FR-015–FR-017)
│   └── inboundEmailReplier.ts            # comment reply (FR-026–FR-031)
├── queues/tasks/
│   ├── ProcessInboundMessageTask.ts (+ .test.ts)  # attempts: 4, backoff, onFailed → failed
│   └── CleanupInboundMessagesTask.ts (+ .test.ts) # CronTask daily: expire 7d holds, purge 30d
├── emails/templates/
│   ├── InboundEmailFiledEmail.tsx
│   ├── InboundEmailConfirmSenderEmail.tsx
│   ├── CommentCreatedEmail.tsx           # replyTo → reply+token when enabled
│   ├── CommentMentionedEmail.tsx         # same
│   └── GroupCommentMentionedEmail.tsx    # same
├── policies/
│   ├── collection.ts                     # readEmailAddress, manageEmailAddress
│   ├── document.ts                       # readEmailSources
│   └── team.ts                           # manageEmailIn
├── presenters/
│   ├── collectionEmailAddress.ts
│   ├── inboundMessage.ts
│   └── documentEmailSource.ts
├── routes/api/
│   ├── collectionEmailAddresses/{collectionEmailAddresses.ts,schema.ts,*.test.ts}
│   ├── inboundMessages/{inboundMessages.ts,schema.ts,*.test.ts}
│   ├── documents/documents.ts            # documents.email_sources, documents.email_original
│   ├── attachments/attachments.ts        # rfc822 read guard
│   └── index.ts                          # mount new routers
├── types.ts                              # collections.email_* event names
└── test/fixtures/inbound-email/*.eml

plugins/
├── storage/server/api/files.ts           # rfc822 read guard
└── inbound-email/
    ├── plugin.json
    └── server/
        ├── index.ts                      # registers API + provider when configured
        ├── env.ts                        # SES / Mailgun settings
        ├── api/{inboundEmail.ts,schema.ts,inboundEmail.test.ts}
        └── providers/
            ├── SNSVerifier.ts (+ .test.ts)
            ├── SESProvider.ts (+ .test.ts)      # S3 inbound bucket reader
            ├── MailgunVerifier.ts (+ .test.ts)
            └── MailgunProvider.ts (+ .test.ts)  # storage host allow-list, key only to Mailgun

app/
├── models/{CollectionEmailAddress.ts,InboundMessage.ts,DocumentEmailSource.ts}
├── stores/{CollectionEmailAddressesStore.ts,InboundMessagesStore.ts} (+ RootStore registration)
├── actions/definitions/{collections.tsx,documents.tsx}
├── menus/{CollectionMenu.tsx,DocumentMenu.tsx}
├── components/{CollectionEmailDialog.tsx,CollectionEmailDialog/RecentMessages.tsx,DocumentMeta.tsx}
├── scenes/Collection/components/Overview.tsx
├── scenes/EmailConfirm.tsx
├── scenes/Settings/Details.tsx
└── routes/authenticated.tsx

.env.sample                               # documented INBOUND_EMAIL_* variables (setup guide, SC-005)
```

**Structure Decision**: Outline's existing monorepo layout is used unchanged. Domain logic, persistence, policies, emails and UI go in core (`server/`, `app/`, `shared/`) because collections, comments, attachments and notification emails are core; provider-specific webhook handling and credentials go in a new self-registering plugin `plugins/inbound-email/` (same pattern as `plugins/slack`, `plugins/github`), connected to core through a small `InboundProvider` interface (contracts/provider-webhooks.md).

## Phase 0 – Research (complete)

See [research.md](./research.md). Key decisions: core/plugin split (R1); configuration and gating (R2); verify-then-record intake (R3); in-house SNS verification with topic allow-list and partition-aware certificate hosts (R4); dedicated SES bucket (R5); Mailgun HMAC + single-use token, storage host allow-list, key only to Mailgun (R6); streaming limits (R7); durable raw copy (R8); HTML import conversion and filtered image copying (R9); authentication/alignment and confirmation (R10–R11); address grammar (R12); `+<page>` resolution with indistinguishable fallback (R13); viewer filing (R14); original access guard (R15); reply-by-email incl. reopen rule (R16); loop protection (R17); idempotency (R18); log/retention (R19); logging (R20); UI placement (R21); tests (R22); new dependency (R23).

## Phase 1 – Design & Contracts (complete)

- [data-model.md](./data-model.md) – entities, indexes, validation, state machine, outcome mapping, events.
- [contracts/api.md](./contracts/api.md) – authenticated RPC routes and policy abilities.
- [contracts/provider-webhooks.md](./contracts/provider-webhooks.md) – SES/SNS and Mailgun webhook verification and intake.
- [contracts/email-addresses.md](./contracts/email-addresses.md) – address grammar, Reply-To, outgoing emails.
- [contracts/ui.md](./contracts/ui.md) – UI surfaces, stores, accessibility.
- [quickstart.md](./quickstart.md) – automated and manual validation scenarios.

### Processing pipeline (reference for tasks)

```text
Webhook ─verify─> resolve recipients ─> INSERT inbound_messages (ON CONFLICT DO NOTHING) ─afterCommit─> ProcessInboundMessageTask
ProcessInboundMessageTask:
  load row (skip if terminal) → feature enabled? → stream raw (limits) + durable copy → auto-generated? → parse From
  → match sender (active, not invited) → authenticated or confirmed? else hold (cap 10/user) + confirm email
  → kind=collection: address active? → access table (sender / owner / no access) → +page editable? append : file
  → kind=reply: thread exists? → can comment? → strip quotes → non-empty? → reply (+ reopen if allowed)
  → set dedupeKey in same txn (unique) → status + processedAt → afterCommit: confirmation email
```

### Spec interpretations to confirm in review

1. **FR-030 reopen**: reply always added; thread reopened only when the sender may unresolve in-app (`update` on document). (R16)
2. **FR-043 location**: "Settings → Features" maps to a new "Features" section on **Settings → General**, since no Features page exists. (R21)
3. **FR-041 outcomes**: extra drop reasons (`not_confirmed`, `confirmation_limit`, `auto_generated`, `duplicate`, `empty_reply`) display as "Dropped" with reason text; target-page fallbacks display as "Filed". (data-model §2)
4. **Confirmation cap**: at most 10 outstanding confirmations per user to prevent spoofing-driven email floods. (R10)

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Mailgun signing-token nonce stored with `Redis.defaultClient` instead of `Redis.ephemeralClient` | FR-036 requires each token be accepted once; replay protection must fail closed | `ephemeralClient` is designed to let callers continue without Redis (fails open), which would accept replays during Redis degradation |
| New plugin `plugins/inbound-email/` in addition to core changes | Keeps provider credentials/SDK usage optional and off the core startup path, mirroring other webhook integrations | Putting everything in core couples core env and startup to provider specifics; everything in a plugin would make core emails/policies depend on a plugin |
| New dependency `email-reply-parser` | FR-029 needs robust multilingual quote/signature stripping; the spec assumed an existing parser that the codebase does not have | Hand-rolled regexes would miss common client formats and are costly to maintain |
