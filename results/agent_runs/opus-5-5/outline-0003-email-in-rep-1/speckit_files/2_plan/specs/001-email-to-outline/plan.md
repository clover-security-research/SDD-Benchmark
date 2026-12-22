# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Collections get an inbound email address of the form `<slug>-<10-char token>@<inbound domain>`. Mail sent to it is turned into a new published page, or into a section appended to an existing page when sent to `+<page>`. Comment-notification emails carry an HMAC-derived `reply+<token>` address so replies are posted into the thread. Collection managers get a 30-day delivery log.

A single inbound pipeline accepts **Amazon SES** (via SNS, inline or through an operator-configured S3 bucket) or **Mailgun** (store-and-notify). It authenticates each provider strictly:

- SNS certificate and topic-owner checks, with an account-id allowlist.
- Single-use Mailgun tokens.
- The Mailgun API key is sent only to official hosts.

The endpoint acknowledges quickly. An idempotent background task (Bull, with up to three retries) does the rest:

- Matches the sender by exact case-insensitive email.
- Decides attribution from DMARC or aligned DKIM ("verified").
- Applies the existing cancan policies.
- Converts the HTML body with the existing HTML import path.
- Copies linked images with the existing private-network-filtered fetch.
- Stores the original `.eml` privately behind a document-`read`-checked endpoint.
- Writes through the normal document, revision and comment paths with `authType = "email"`.

The server work is a new plugin `plugins/inbound-email/` plus three new tables in core. The UI is in `app/`: collection menu, Overview footer, settings dialog with the log, `DocumentMeta` attribution, and a workspace preference. See [research.md](./research.md) for all 21 decisions.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22.23+, 24.22+ or 26.13+ (`package.json` engines). React 19 in the web client.

**Primary Dependencies**:

- Server: Koa 3, `@koa/router`, `koa-body` (`rawBody` for `.webhooks`), Sequelize 6 and `sequelize-typescript`, Bull 4 (`BaseTask`/`CronTask`), `mailparser` 3 (already used by `MimeArchiveConverter`), `jsdom` and ProseMirror (via `DocumentConverter.htmlToProsemirror`), Yjs (`DocumentHelper.applyToState`), `@aws-sdk/client-s3` (already installed), `rate-limiter-flexible` (`RateLimiterRedis`), `node:crypto` (SNS X.509/RSA verification, HMAC, HKDF), and zod validation.
- Client: MobX and `styled-components`.
- **No new runtime dependencies**. See R2, R5 and R14.

**Storage**:

- PostgreSQL: three new tables, `collection_email_addresses`, `inbound_messages` and `document_email_sources` (see [data-model.md](./data-model.md)).
- Redis: Bull queue, `Redis.ephemeralClient` for rate limits, Mailgun token replay keys and `MutexLock`.
- File storage (`FileStorage`): attachments and private original `.eml` objects.
- An operator-owned SES inbound S3 bucket, read-only.

**Testing**: Vitest (`yarn test <path>`). Tests are collocated as `*.test.ts`. Server tests that use `vi.mock` start with `// @vitest-isolate true`. External services (SNS certificate host, S3, Mailgun storage, mailer) are mocked in `__mocks__`. Fixture `.eml` files sit next to the tests. UI is verified with the `verify-outline` skill.

**Target Platform**: Linux server (Outline cloud and self-hosted Docker). The web client runs on evergreen desktop and mobile browsers.

**Project Type**: Web application in a monorepo (`server/`, `app/`, `shared/`, `plugins/`).

**Performance Goals**:

- p50 under 30 s and p95 under 2 min from provider receipt to page or reply (SC-002).
- Webhook acknowledgement p95 under 500 ms, which needs only a cached certificate check and an enqueue.

**Constraints**:

- Webhooks never do conversion inline (FR-026).
- Message size is at most 30 MB by default and is enforced while streaming.
- Worker memory is bounded by the size limit, plus at most 25 attachments and 20 linked images per message.
- No secrets or message content in logs (FR-033).
- Zero privilege escalation (SC-007) and zero unapproved internal fetches (SC-008).

**Scale/Scope**: Cloud is multi-tenant with thousands of workspaces. The target is that 25% of them have at least one address (SC-001). The design assumes bursts of tens of messages per minute per address and handles more with rate limiting. The work touches about 6 user stories, 33 functional requirements, 3 tables, about 7 API routes, 2 webhooks, 2 tasks, 1 email template and 5 UI surfaces.

**NEEDS CLARIFICATION**: None remain. The spec deferred the default limits, and R18 fixes them. Some spec assumptions didn't match the code, and research resolves each one:

- There is no reply-text parser to reuse (R14).
- `attachments.redirect` is workspace-scoped, so the original message cannot be an `Attachment` (R11).
- The collection presenter feeds JSON exports, so the address is not added to it (R21).
- koa-body's 56 KB text limit is too small for SNS (R4).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, with no ratified principles. Nobody was available to ratify one, so the gates below come from the repository's binding engineering rules in `AGENTS.md`. They are evaluated as this feature's constitution.

| # | Gate (from AGENTS.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Use the existing stack and structure (`server/`, `app/`, `shared/`, `plugins/`) and Yarn. Avoid unnecessary dependencies | ✅ | ✅ | Plugin plus core models. No new runtime dependency (R1, R2, R5, R14) |
| G2 | Strict TypeScript: no `any`, prefer no assertions, interfaces for shapes, JSDoc on every export | ✅ | ✅ | Applied in tasks; enforced by `yarn tsc` and `yarn lint` |
| G3 | Sequelize models in `server/models`, migrations through the CLI, transactions for multi-table writes, indexes for queries | ✅ | ✅ | data-model.md lists indexes. Address regenerate, page and status writes are each one transaction |
| G4 | Row locks for non-key updates use `LOCK.NO_KEY_UPDATE` with `lock.of` | ✅ | ✅ | Address retire, `InboundMessage` compare-and-set, document append (R10, R12) |
| G5 | Optional background work runs from `afterCommit` and is scheduled non-fatally. Queued task inputs stay compatible | ✅ | ✅ | Confirmation email scheduling. The task input contract is in data-model.md §5 |
| G6 | Thin routes; logic in commands and models. Validation with zod schemas. Presenters for responses | ✅ | ✅ | `commentCreator` extracted, `documentAppender` added, plugin presenters (R10, R15) |
| G7 | Use the loaded model's `id` after slug lookups | ✅ | ✅ | `collectionId`/`urlId` inputs are resolved to UUIDs (contracts/api.md) |
| G8 | Authorization through policies (cancan). Verify permissions before data access | ✅ | ✅ | New `readEmailAddress` and `manageEmail` abilities. Every processing decision uses `can()` at processing time (R8) |
| G9 | Exact case-insensitive email matching within the workspace | ✅ | ✅ | R8 |
| G10 | Credential-type management routes use `AuthenticationType.APP` | ✅ | ✅ | The address create, regenerate and delete routes are APP-only (contracts/api.md) |
| G11 | Real-time: server content changes normalize with `withTrailingNode`, use `DocumentHelper.applyToState`, and lock through the save | ✅ | ✅ | `DocumentHelper.appendNodesToDocument` plus the `documentAppender` lock and `stateGeneration` check (R10) |
| G12 | Security: sanitize input, SSRF protection, enforce limits while streaming, rate-limit sensitive endpoints, never log secrets, `Redis.ephemeralClient` for rate limits and locks | ✅ | ✅ | R2–R5, R9, R13, R18, R20. Webhook IP rate limit. `fetch` private-IP filter with `ALLOWED_PRIVATE_IP_ADDRESSES` |
| G13 | Subscription-controlled emails check in `beforeSend` | ✅ (N/A) | ✅ | The confirmation is transactional. `beforeSend` still reloads the user and document access (contracts/email-interfaces.md) |
| G14 | Tests: Vitest, collocated, no new test directories, `@vitest-isolate` when mocking, mocks in `__mocks__` | ✅ | ✅ | quickstart.md §1 |
| G15 | UI: functional components, `handle*` handlers, a11y, no `useLocation` in persistent layout, `observable.map` for keyed membership, `KeyedCoalescedFetch` for fetch dedupe, no manual translation strings, US English with full grammar | ✅ | ✅ | R21 |
| G16 | Do not create new `.md` files in the codebase | ✅ | ✅ | Only the Spec Kit documents under `specs/` are Markdown, as the user instruction exempts. The self-hosting setup guide (SC-005) goes in the existing documentation site, outside this repository, or as `.env.sample` comments |

**Result**: PASS. There are no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md                 # App RPC endpoints, policies, events
│   ├── provider-webhooks.md   # SES/SNS and Mailgun intake + processing pipeline
│   ├── email-interfaces.md    # Address grammar, Reply-To, confirmation email, section layout
│   └── configuration.md       # Environment variables and workspace/cloud controls
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/inbound-email/
├── plugin.json
└── server/
    ├── index.ts                         # PluginManager.add when provider + domain configured
    ├── env.ts                           # INBOUND_EMAIL_* (contracts/configuration.md)
    ├── api/
    │   ├── schema.ts
    │   ├── inboundEmail.ts              # *.ses.webhooks, *.mailgun.webhooks
    │   ├── collectionEmailAddresses.ts  # info / create / regenerate / delete
    │   └── inboundMessages.ts           # list (delivery log)
    ├── providers/
    │   ├── BaseInboundProvider.ts       # normalized { recipients, raw, authResults, ids }
    │   ├── SesProvider.ts               # SNS verification, topic-account trust, S3 read
    │   └── MailgunProvider.ts           # signature, token replay, storage host rules
    ├── helpers/
    │   ├── InboundEmailHelper.ts        # isEnabledForTeam, address format/parse
    │   ├── ThreadReplyToken.ts          # HKDF/HMAC encode/parse
    │   ├── MailAuth.ts                  # verdict normalization + alignment
    │   └── AutoGenerated.ts             # loop/auto-reply detection
    ├── pipeline/
    │   ├── collectionMessageHandler.ts  # FR-005..FR-017
    │   └── replyMessageHandler.ts       # FR-018..FR-020
    ├── tasks/
    │   ├── ProcessInboundEmailTask.ts
    │   └── CleanupInboundMessagesTask.ts
    ├── presenters/
    │   ├── collectionEmailAddress.ts
    │   └── inboundMessage.ts
    └── email/templates/
        └── InboundEmailConfirmationEmail.tsx

server/
├── models/
│   ├── CollectionEmailAddress.ts (+ .test.ts)
│   ├── InboundMessage.ts
│   ├── DocumentEmailSource.ts
│   └── index.ts                         # exports
├── migrations/
│   ├── <ts>-create-collection-email-addresses.js
│   ├── <ts>-create-inbound-messages.js
│   └── <ts>-create-document-email-sources.js
├── converters/EmailConverter.ts (+ .test.ts)
├── utils/EmailReplyParser.ts (+ .test.ts)
├── commands/
│   ├── commentCreator.ts (+ .test.ts)   # extracted from comments.create
│   ├── documentAppender.ts (+ .test.ts)
│   ├── attachmentCreator.ts             # + documentId
│   ├── documentPermanentDeleter.ts      # + delete email originals
│   └── teamPermanentDeleter.ts          # + delete email originals
├── models/helpers/DocumentHelper.tsx    # + appendNodesToDocument
├── policies/collection.ts               # + readEmailAddress, manageEmail
├── routes/api/
│   ├── index.ts                         # webhook textLimit/formLimit
│   ├── comments/comments.ts             # use commentCreator
│   └── documentEmailSources/            # original (authorized redirect)
├── emails/
│   ├── mailer.tsx                       # + optional headers
│   └── templates/{BaseEmail,CommentCreatedEmail,CommentMentionedEmail,GroupCommentMentionedEmail}.tsx
└── presenters/document.ts               # sourceMetadata email fields

shared/types/{auth,attachments,team}.ts  # AuthenticationType.EMAIL, SourceMetadata, TeamPreference

app/
├── actions/definitions/collections.tsx  # copy address, open email settings
├── components/CollectionEmail/
│   ├── CollectionEmailDialog.tsx        # toggle, address, regenerate, Recent messages tab
│   └── InboundMessageList.tsx
├── models/{CollectionEmailAddress,InboundMessage}.ts
├── stores/{CollectionEmailAddressesStore,InboundMessagesStore}.ts (+ RootStore)
├── menus/CollectionMenu.tsx
├── scenes/Collection/components/Overview.tsx   # footer
├── components/DocumentMeta.tsx          # "Sent by … via email", View original message
└── scenes/Settings/Preferences.tsx      # workspace toggle
```

**Structure Decision**: The project is a web application in the existing monorepo layout. Provider-specific intake and processing are isolated in a new server plugin (`plugins/inbound-email`), which registers only when configured, in the same way as `plugins/slack` and `plugins/webhooks`. Persistent models, migrations, policies, shared commands and notification-template changes stay in core `server/` and `shared/`, where every model in the repository lives. The client UI is in `app/` and is gated by the public `INBOUND_EMAIL_ENABLED` value and the policy abilities.

## Delivery order (maps to spec priorities)

1. **Foundation**: env, plugin skeleton, models and migrations, `AuthenticationType.EMAIL`, policies, webhook body limits.
2. **P1, Story 2**: address management API, events and UI.
3. **P1, Story 1**: provider intake (SES first, then Mailgun), `ProcessInboundEmailTask`, `EmailConverter`, original storage, attribution, confirmation, idempotency and limits.
4. **P2, Story 3**: thread token, Reply-To on notifications, `EmailReplyParser`, `commentCreator`, reply handler.
5. **P2, Story 4**: `documentAppender`, `+<page>` resolution, append confirmation quote.
6. **P3, Story 5**: delivery log API and UI, cleanup cron.
7. **P3, Story 6**: SES subscription auto-confirm, test host, operator documentation via `.env.sample` comments.

## Risks and follow-ups

- **False "unverified" rate**: Strict DKIM alignment may mark some legitimate mailing-list or transport-rule mail as unverified. That mail is still filed, on behalf of the owner (SC-006). Measure `authResults.verified` in the log, and consider full DKIM evaluation (`mailauth`) if needed (R5).
- **Mailgun body integrity**: The webhook signature does not cover the body. Content and checks come from the fetched stored message, and the single-use token closes the replay path (R3).
- **PRD deviations**: The six security deviations recorded in spec.md's Assumptions are implemented as specified. They should be confirmed at the 16 December design review.
- **Attachment privacy (FR-010)**: Email attachments are as private as other attachments on the same page. Product-wide, attachment access is workspace-scoped by design. Original messages are stricter and page-scoped (R11).

## Complexity Tracking

No Constitution Check violations need justification.
