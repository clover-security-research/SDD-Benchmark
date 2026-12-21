# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Mail sent to a collection's address becomes a published page in that collection, or a new section at the bottom of an existing page with `+<page>`. A reply to a comment notification email becomes a reply in the comment thread. Both arrive through one inbound pipeline fed by Amazon SES or Mailgun.

Technical approach:

- A new plugin, `plugins/inbound-email`, owns the two provider webhook endpoints, provider verification and message retrieval, and the background task that processes one message.
- Core owns everything that decides who may do what: two new models (`CollectionEmailAddress`, `InboundMessage`), policies, the address and delivery-log API, three commands (file, append, reply), a document-scoped access rule for email attachments, the confirmation and notice emails, the reply address on comment notifications, a team preference, and the UI.
- The pipeline is ordered so that untrusted input reaches as little as possible: verify the provider notification, then validate the retrieval location, then match the sender from notification metadata, then retrieve the message, then verify the sender, then authorise, then write in one transaction.

Nobody was available during planning. All decisions are recorded in [research.md](./research.md), including six that deserve a second opinion and three points of provider behaviour that must be verified against provider documentation before coding.

## Technical Context

**Language/Version**: TypeScript in strict mode, on Node.js 22, 24 or 26 as pinned in `package.json`

**Primary Dependencies**: Koa with `@koa/router` and `koa-body`, Sequelize (`sequelize-typescript`), Bull, React with MobX and styled-components, ProseMirror and Y.js, `mailparser`, `nodemailer`, `@aws-sdk/client-s3`, `node-fetch` behind the repository's request filtering agent, zod. New: `mailauth` (DKIM verification and domain alignment) and `email-reply-parser` (quoted text and signature removal)

**Storage**: PostgreSQL (two new tables), Redis (rate limits and replay fast path through `Redis.ephemeralClient`, Bull queue), Outline file storage (S3 or local) for originals, attachments and images. For SES, a separate operator-configured S3 bucket is read, never written

**Testing**: Vitest, collocated `.test.ts` files, run per file with `yarn test path/to/file.test.ts`. Server tests that use `vi.mock` start with `// @vitest-isolate true`

**Target Platform**: Linux server (cloud service and self-hosted Docker), responsive web client

**Project Type**: Web application in a monorepo: `server/`, `app/`, `shared/`, `plugins/`

**Performance Goals**: Median under 30 s from the provider receiving a message to the page existing (SC-002). Webhook endpoints acknowledge without doing retrieval, parsing or image fetching on the request path

**Constraints**: Fewer than 1% "Failed" outcomes for valid mail (SC-004). Zero results from forged senders, forged or replayed notifications, or unauthorised senders (SC-006). Zero cross-permission reads of originals, attachments or images (SC-007). No outbound request to hosts outside provider locations and operator-listed hosts, apart from copying images from public addresses (SC-008). Exactly-once results (SC-010). Raw message at most 25 MB by default. Self-hosted setup under ten minutes (SC-005)

**Scale/Scope**: Every workspace on the cloud service and all self-hosted installs. Default limits of 60 messages per address per hour and 30 per sender per hour. About 2 new tables, 1 plugin, 5 client API endpoints, 2 webhook endpoints, 4 email templates, 1 new settings toggle, 2 dialogs and 3 menu or footer entry points

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The rules in `AGENTS.md` are used as the governing rule set. The gates below are taken from it.

| Gate (from `AGENTS.md`) | Before research | After design |
|--------------------------|-----------------|--------------|
| No new Markdown files outside Spec Kit's own documents | Pass | Pass. The operator guide goes into the existing `docs/SERVICES.md` and `.env.sample` |
| Dependencies added with yarn; no global `resolutions` | Pass | Pass. Two additions, justified in research R6 and R12 |
| Strict TypeScript, no `any`, interfaces for object shapes, JSDoc on all exports | Pass | Pass. Applies to all new files |
| Models in `server/models/`, migrations by Sequelize CLI, indexes for query paths | Pass | Pass. See data-model.md |
| Transactions for multi-table writes; `NO_KEY_UPDATE` row locks with `lock.of`; optional work from `afterCommit` with `scheduleOptional` | Pass | Pass. Research R10, R13 |
| Server-side content replacement uses `withTrailingNode` and `DocumentHelper.applyToState` under a row lock | Pass | Pass. Research R13 |
| Thin routes, validation schemas, presenters, policies; canonical ids after slug lookup | Pass | Pass. contracts/api.md |
| Policies checked before data access | Pass | Pass. Every entry point lists its ability |
| Account matching by exact case-insensitive email equality within the workspace | Pass | Pass. FR-006, addressing contract rule 2 |
| Recipient reload and checks in the email template's `beforeSend` | Pass | Pass. New templates reload the user and recheck the feature and rate limit there |
| `Redis.ephemeralClient` for rate limits and locks | Pass | Pass. Research R16 |
| Limits enforced while reading untrusted bodies, not after buffering | Pass | Pass. Retrieval is streamed with a byte limit |
| `rateLimiter` on sensitive endpoints; no secrets in logs or errors | Pass | Pass. contracts/provider-webhooks.md, configuration.md |
| Parallel work inside a retryable task settles before failure propagates | Pass | Pass. Image fetches use `Promise.allSettled` |
| Tests collocated, no new test directories, critical paths covered | Pass | Pass. quickstart.md section 1 |
| UI strings in US English, full sentences, no manual translation entries | Pass | Pass |

No violations. Complexity Tracking is empty.

**Recommendation outside this step**: run `/speckit-constitution` so later features have real gates.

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
│   ├── email-addressing.md
│   └── configuration.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`. Existing files that change are marked `~`.

```text
plugins/inbound-email/
├── plugin.json                                  + id "inbound-email"
└── server/
    ├── index.ts                                 + registers Hook.API and Hook.Task when configured
    ├── env.ts                                   + provider settings and startup validation
    ├── api/
    │   ├── webhooks.ts                          + inboundEmail.ses.webhooks, inboundEmail.mailgun.webhooks
    │   ├── schema.ts                            +
    │   └── webhooks.test.ts                     +
    ├── providers/
    │   ├── InboundProvider.ts                   + interface: verify, normalise, retrieve
    │   ├── SesProvider.ts                       + SNS verification, S3 retrieval
    │   ├── SesProvider.test.ts                  +
    │   ├── MailgunProvider.ts                   + HMAC verification, storage retrieval
    │   └── MailgunProvider.test.ts              +
    └── tasks/
        ├── ProcessInboundMessageTask.ts         + attempts 3, jobId = row id, onFailed
        └── ProcessInboundMessageTask.test.ts    +

server/
├── env.ts                                       ~ INBOUND_EMAIL_* core settings, public INBOUND_EMAIL_ENABLED
├── types.ts                                     ~ new event names, source data on existing events
├── migrations/
│   ├── <ts>-create-collection-email-addresses.js   +
│   └── <ts>-create-inbound-messages.js             +
├── models/
│   ├── CollectionEmailAddress.ts (+ .test.ts)   +
│   ├── InboundMessage.ts (+ .test.ts)           +
│   ├── Attachment.ts                            ~ isDocumentScoped
│   ├── Team.ts                                  ~ TeamFlag.EmailToOutline
│   ├── index.ts                                 ~
│   └── helpers/
│       ├── InboundEmailHelper.ts (+ .test.ts)   + enablement, address grammar, thread token, sender match, verification rule, rate limits
│       ├── InboundEmailContentHelper.ts (+ .test.ts) + MIME to ProseMirror, attachments, image copying, reply text
│       └── AttachmentHelper.ts                  ~ Buckets.emails, preset mapping
├── policies/
│   ├── collectionEmailAddress.ts (+ .test.ts)   + readEmailAddress, manageEmailAddress, readEmailLog
│   ├── attachment.ts                            ~ document-scoped read rule
│   └── index.ts                                 ~
├── presenters/
│   ├── collectionEmailAddress.ts                +
│   ├── inboundMessage.ts                        +
│   ├── document.ts, revision.ts                 ~ sourceMetadata.email
│   └── env.ts                                   ~ if public values are listed there
├── commands/
│   ├── inboundEmailFiler.ts (+ .test.ts)        + new page
│   ├── inboundEmailAppender.ts (+ .test.ts)     + append section
│   ├── inboundEmailReplier.ts (+ .test.ts)      + comment reply
│   └── attachmentCreator.ts                     ~ imagesOnly, maxUploadSize, deterministic key
├── routes/api/
│   ├── index.ts                                 ~ mount new routers, webhook body limits
│   ├── collectionEmailAddresses/                + router, schema, index, test
│   ├── inboundMessages/                         + router, schema, index, test
│   ├── documents/documents.ts, schema.ts        ~ documents.email_original
│   └── attachments/attachments.ts               ~ document-scoped redirect rule
├── emails/
│   ├── mailer.tsx                               ~ optional auto-submitted headers
│   └── templates/
│       ├── BaseEmail.tsx                        ~ pass auto-submitted option through
│       ├── CommentCreatedEmail.tsx              ~ replyTo
│       ├── CommentMentionedEmail.tsx            ~ replyTo
│       ├── GroupCommentMentionedEmail.tsx       ~ replyTo
│       ├── InboundEmailFiledEmail.tsx           +
│       ├── InboundEmailAppendedEmail.tsx        +
│       ├── InboundEmailUnverifiedEmail.tsx      +
│       └── InboundEmailReplyRejectedEmail.tsx   +
└── queues/tasks/
    └── CleanupInboundMessagesTask.ts (+ .test.ts)  + 30-day retention

shared/
├── types/attachments.ts                         ~ AttachmentPreset.Email, SourceMetadata.email
├── types/team.ts                                ~ TeamPreference.EmailToOutline
├── constants.ts                                 ~ preference default
└── utils/EventHelper.ts                         ~ audit events

app/
├── models/CollectionEmailAddress.ts             +
├── models/InboundMessage.ts                     +
├── stores/CollectionEmailAddressesStore.ts      +
├── stores/InboundMessagesStore.ts               +
├── stores/RootStore.ts                          ~
├── actions/definitions/collections.tsx          ~ "Email to collection" action
├── actions/definitions/documents.tsx            ~ "View original message" action
├── hooks/useCollectionMenuAction.tsx            ~
├── hooks/useDocumentMenuAction.tsx              ~
├── scenes/Collection/components/
│   ├── Overview.tsx                             ~ footer
│   ├── EmailAddressFooter.tsx                   + "Send email to this collection"
│   ├── CollectionEmailDialog.tsx                + on/off, copy, regenerate
│   └── CollectionEmailLog.tsx                   + recent messages
├── scenes/Settings/Details.tsx                  ~ "Email to Outline" toggle
└── (document meta, history and activity components) ~ "Sent by <sender> via email"

docs/SERVICES.md                                 ~ operator setup guide for SES and Mailgun
.env.sample                                      ~ new settings
package.json, yarn.lock                          ~ mailauth, email-reply-parser
```

**Structure Decision**: The existing monorepo layout is kept. Provider-specific transport is a plugin, following `plugins/github` and `plugins/passkeys`. Domain logic, data and UI go into `server/`, `shared/` and `app/` in the directories the repository already uses for each kind of file. No new top-level directories and no new test directories.

## Processing design

One message, one recipient, end to end. Details are in [research.md](./research.md) and the contracts.

| Stage | Where | Does | Trust established |
|-------|-------|------|-------------------|
| 1. Receive | webhook route | Configured? Rate limit. Size limit. Signature. Freshness. Locator | The notification is from the operator's provider account |
| 2. Route | webhook route | Recipient from provider. Reply token or address lookup. Insert row (unique). Queue task. `200` | The recipient is one of ours. Not a duplicate |
| 3. Gate | task | Feature on. Address and collection active. Match `From` to a user | A workspace user is named. Otherwise stop, with no retrieval |
| 4. Retrieve | task | Stream the raw message with a byte limit from the validated location | |
| 5. Verify | task | Provider results plus aligned DKIM check | The message really is from that user's domain |
| 6. Authorise | task | Policies for sender. Choose actor. Resolve `+<page>` | The sender may do this now |
| 7. Prepare | task, no transaction | Convert body. Upload original, files, images. Copy linked images under FR-017 | |
| 8. Commit | task, one transaction | Lock row. Recheck terminal state, duplicates and authorisation. Create attachments and page, or append, or comment. Set outcome | Exactly once |
| 9. Confirm | `afterCommit` | Schedule the confirmation email, non-fatally | |

Failure before stage 8 leaves nothing visible. After three failed attempts `onFailed` records "Failed" and removes uploaded files.

## Requirement coverage

| Requirements | Covered by |
|--------------|------------|
| FR-001 to FR-005 | `CollectionEmailAddress`, `collectionEmailAddresses.*`, policies, audit events |
| FR-006 to FR-012 | `InboundEmailHelper` (match, verify), task stages 3, 5, 6 and 8, research R6 and R11 |
| FR-013 to FR-016 | `inboundEmailFiler`, `InboundEmailContentHelper`, `DocumentConverter.htmlToProsemirror` |
| FR-017 | Image copying in `InboundEmailContentHelper`, research R7 |
| FR-018 to FR-020 | `AttachmentPreset.Email`, `isDocumentScoped`, `documents.email_original`, `SourceMetadata.email`, research R8 |
| FR-021 to FR-025 | `inboundEmailAppender`, research R13 |
| FR-026, FR-027 | Four email templates, mailer headers, research R17 |
| FR-028 to FR-033 | Thread token, comment template `replyTo`, `inboundEmailReplier`, research R9 and R12 |
| FR-034, FR-035 | `InboundMessage`, `inboundMessages.list`, `CleanupInboundMessagesTask`, research R15 |
| FR-036 to FR-043 | Plugin providers and webhooks, configuration contract, research R2 to R5, R10, R16 |
| FR-044, FR-045 | `TeamPreference.EmailToOutline`, `TeamFlag.EmailToOutline`, research R14 |
| FR-046 | Existing event paths with `source: "email"`, structured logging in the task |
| FR-047 | `docs/SERVICES.md`, `.env.sample` |

## Suggested delivery order

Follows the specification's priorities. Each step is independently testable.

1. **Foundation**: environment, models and migrations, `InboundEmailHelper`, team preference and flag, plugin skeleton with both verifiers and the webhook routes, `ProcessInboundMessageTask` up to the sender gate, retention task.
2. **Story 2 (P1)**: address API, policies, audit events, collection menu dialog and Overview footer.
3. **Story 1 (P1)**: retrieval, verification, `inboundEmailFiler`, content helper, document-scoped attachments, **View original message**, confirmation email, "Sent by" display.
4. **Story 6 (P2)**: settings toggle, startup validation, operator guide, the full security test matrix.
5. **Story 3 (P2)**: thread token, `replyTo` on comment notifications, `inboundEmailReplier`, reply notice.
6. **Story 4 (P3)**: `inboundEmailAppender`, append confirmation.
7. **Story 5 (P3)**: `inboundMessages.list` and the log dialog.

## Risks

| Risk | Mitigation |
|------|------------|
| Provider field names and authentication results differ from what was recalled | Three items are marked **Verify** in research. Provider adapters are isolated behind one interface and tested with recorded fixtures taken from real notifications |
| Sender verification rejects legitimate mail, mostly from domains without DMARC that sign with a different domain | Results are logged verbatim per message, the user gets a notice, and SC-004 is measured separately for "Sender not verified" during the beta |
| Existing `attachments.redirect` rule is deliberately workspace-wide, and other code may assume it | The new rule applies only to keys in `Buckets.emails`. Export, duplication and share paths are tested with email attachments. Duplicated pages are a known gap to close in tasks (research R8) |
| Appending while people are editing | Uses the same state path as existing server-side edits, under a row lock, with a two-browser check in quickstart scenario 10 |
| Large messages use worker memory | Streamed retrieval with a byte limit, per-message attachment and image limits, bounded concurrency |
| `koa-body` text limit rejects SNS notifications | Raised for `.webhooks` routes only, covered by a webhook test with a 200 KB notification |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
