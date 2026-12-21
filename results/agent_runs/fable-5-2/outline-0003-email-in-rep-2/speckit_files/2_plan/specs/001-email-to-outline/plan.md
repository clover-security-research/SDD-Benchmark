# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Collection managers can give a collection an email address. Mail sent to it by a workspace member becomes a published page, or with `+<page>` a new section at the bottom of an existing page. Comment notification emails can be answered from the mail client. Both run through one inbound pipeline that an operator connects to Amazon SES or Mailgun with environment variables.

Technical approach: two provider endpoints authenticate each notification before anything is stored, then hand off to one background task. The task retrieves the message only from provider or operator-declared locations, parses it with the existing `mailparser` dependency, matches the `From` address to an active user, and decides whether the sender is verified (provider DMARC pass, or an aligned DKIM signature Outline verifies itself). Unverified mail is held and the account holder is asked to confirm from their own mailbox. Verified or confirmed mail goes through the existing commands (`documentCreator`, `documentUpdater` in append mode, `Comment.createWithCtx`) after the same policy checks the app uses, so notifications, history and live updates need no new code. Content conversion and image copying reuse the HTML import path and the filtered outbound fetch. Email-derived files get a new document-scoped access check, because today's private attachments are readable by every workspace member.

Decisions and their reasoning are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22 / 24 / 26, for server, client and shared code

**Primary Dependencies**: Koa 3 with the RPC API router, Sequelize 6 (`sequelize-typescript` models), Bull task queue, React 19 + MobX 6 + styled-components, `mailparser` (present), `nodemailer` (present), `@aws-sdk/client-s3` (present), `rate-limiter-flexible` (present), `zod` (present). New: `mailauth` (DKIM verification), `tldts` (organisational-domain alignment), `email-reply-parser` (quote and signature removal). Each new dependency has a documented fallback in research R7 and R10.

**Storage**: PostgreSQL (three new tables, one new column on `attachments`); Redis via `Redis.ephemeralClient` (replay keys, rate limits); existing file storage, S3 or local (staged original messages, attachments)

**Testing**: Vitest (`yarn test path/to/file.test.ts`), collocated `.test.ts` files, factories in `server/test/factories.ts`, `.eml` fixtures under the existing `server/test/fixtures/`

**Target Platform**: Linux server (web, worker and cron services), cloud-hosted and self-hosted; responsive web client

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`, `plugins/`)

**Performance Goals**: Median under 30 seconds from provider receipt to page for verified mail (SC-002); provider endpoints answer within 1 second by deferring all work after authentication to the queue; fewer than 1% Failed for permitted senders (SC-004)

**Constraints**: Nothing stored, queued or fetched before a notification is authenticated; outbound requests only to provider or operator-declared locations and through the filtered fetch; bounded reads on every untrusted input (25 MB message default); email-derived files readable only by readers of the page; exactly-once effect per message and address; no sender ever bounced because of mail-check results; no new Markdown files outside `specs/`

**Scale/Scope**: All cloud workspaces at general availability (target 25% with an address); default limits of 30 messages per sender and 120 per address per hour; 30-day log retention. Roughly 3 models, 3 migrations, 2 endpoint routers, 2 API routers, 4 tasks, 2 commands, 4 email templates, 3 changed templates, 1 settings page, 1 dialog, 1 public page, and policy, presenter and menu changes

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so there are no ratified gates to evaluate. Filling it in is the job of `/speckit-constitution` and is outside this step. So that planning is still held to something, the project's binding rules in `AGENTS.md` are used as the gates. This substitution was decided without stakeholder input and is recorded here for review.

| Gate (from `AGENTS.md`) | How the design meets it | Pre-design | Post-design |
|---|---|---|---|
| Existing stack and structure; no new test directories; no new Markdown outside `specs/` | Core `server/` / `app/` / `shared/` layout; collocated tests; operator docs go into existing `.env.sample` and `docs/SERVICES.md` | Pass | Pass |
| Thin routes, logic in models or commands, presenters for output, zod validation | `inboundEmailFiler` and `inboundEmailReplier` commands; presenters for address and log entry; schemas per router | Pass | Pass |
| Verify permissions before data access; cancan policies | Three new collection abilities; all processing decisions use existing `read`, `createDocument`, `update`, `comment` policies with memberships loaded | Pass | Pass |
| Email matching by exact case-insensitive equality within the workspace | Research R7 | Pass | Pass |
| Transactions for multi-table work; `NO_KEY_UPDATE` locks for non-key updates; replace JSON arrays, never mutate | Data model rules for address changes, inbound row transitions and `sourceMetadata.emails` | Pass | Pass |
| Optional background work scheduled from `afterCommit` with non-fatal scheduling | Confirmation and failure emails, processing after confirm | Pass | Pass |
| Server-side document replacement goes through the collaborative-state path under a row lock | Append uses `documentUpdater` with `TextEditMode.Append` | Pass | Pass |
| Enforce limits while reading untrusted bodies; do not treat `isExternalUrl` as proof of downloadability | Bounded streams for S3 and Mailgun retrieval; image copy through `storeFromUrl` with count, size and images-only limits | Pass | Pass |
| `Redis.ephemeralClient` for request-path caches, limits and locks | Replay keys and rate limits | Pass | Pass |
| Rate limiting on sensitive endpoints; sanitise input; secrets in environment variables; no sensitive data in errors or logs | Confirm endpoint limiter; HTML through the import sanitiser; fixed error bodies; log rules in research R14 | Pass | Pass |
| Subscription-controlled emails reload the recipient in `beforeSend` | All four new templates reload the user and re-check availability | Pass | Pass |
| Persisted task inputs stay compatible | New tasks only; no existing task input changes | Pass | Pass |
| Type safety: no `any`, avoid assertions, JSDoc on exports, named exports for new classes | Applies to all new code; checked by `yarn tsc` and `yarn lint` | Pass | Pass |
| Tests for critical paths; isolated when mocking | Test files listed in quickstart section 1 | Pass | Pass |

**Result**: No violations. Complexity Tracking is empty.

**Unresolved clarifications**: None. Items that depend on current provider documentation are marked **Verify** in research.md, each with a fallback that keeps the design intact.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # Application API, policies, web UI
│   ├── webhooks.md      # Provider endpoints, address grammar
│   ├── configuration.md # Environment variables, setup, metrics
│   └── emails.md        # Emails sent and changed
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
server/
├── env.ts                                   # + INBOUND_EMAIL_* variables, INBOUND_EMAIL_ENABLED
├── migrations/                              # + collection_email_addresses, inbound_emails,
│                                            #   inbound_email_confirmations, attachments.documentScoped
├── models/
│   ├── CollectionEmailAddress.ts            # new
│   ├── InboundEmail.ts                      # new
│   ├── InboundEmailConfirmation.ts          # new
│   ├── Attachment.ts                        # + documentScoped
│   ├── Team.ts                              # + TeamFlag.InboundEmail
│   ├── index.ts                             # register models
│   └── helpers/
│       └── InboundEmailHelper.ts            # new: availability, address build/parse, reply token
├── policies/
│   ├── collection.ts                        # + readEmailAddress, manageEmailAddress, readEmailLog
│   └── attachment.ts                        # + document-scoped read
├── presenters/
│   ├── collectionEmailAddress.ts            # new
│   └── inboundEmail.ts                      # new
├── routes/api/
│   ├── index.ts                             # mount routers; body-parser branch for inbound endpoints
│   ├── inboundEmail/                        # new: ses.ts, mailgun.ts, schema.ts (provider endpoints)
│   ├── collectionEmailAddresses/            # new: info, create, regenerate, delete
│   ├── inboundEmails/                       # new: list, confirm
│   ├── attachments/attachments.ts           # document-scoped check in redirect
│   └── teams/schema.ts                      # + preferences.inboundEmail
├── utils/inboundEmail/                      # new
│   ├── providers/                           # InboundEmailProvider interface, SesProvider, MailgunProvider
│   ├── SnsMessageVerifier.ts                # signature, certificate URL, source binding
│   ├── MessageParser.ts                     # mailparser wrapper: sender, recipients, bodies, parts, automated check
│   ├── SenderVerifier.ts                    # provider verdicts + aligned DKIM
│   └── ReplyTextExtractor.ts                # quote and signature removal
├── commands/
│   ├── inboundEmailFiler.ts                 # new: permission decision, new page or append
│   ├── inboundEmailReplier.ts               # new: permission decision, comment reply
│   └── attachmentCreator.ts                 # + documentId, documentScoped, imagesOnly options
├── models/helpers/TextHelper.ts             # + image count cap and images-only options
├── converters/MimeArchiveConverter.ts       # expose parsed-message → HTML for reuse
├── queues/tasks/
│   ├── ProcessInboundEmailTask.ts           # new: retrieve, parse, fan out per recipient, process
│   ├── ConfirmInboundEmailTask.ts           # new: process a confirmed held message
│   ├── CleanupInboundEmailsTask.ts          # new: hourly cron, expiry and retention
│   └── InboundEmailDigestTask.ts            # new: daily cron, held-message digest
├── emails/
│   ├── mailer.tsx                           # + optional extra headers
│   └── templates/
│       ├── BaseEmail.tsx                    # + headers hook
│       ├── InboundEmailFiledEmail.tsx       # new
│       ├── InboundEmailConfirmRequestEmail.tsx  # new
│       ├── InboundEmailHeldDigestEmail.tsx  # new
│       ├── InboundEmailFailedEmail.tsx      # new
│       ├── CommentCreatedEmail.tsx          # replyTo → thread reply address
│       ├── CommentMentionedEmail.tsx        # same
│       └── GroupCommentMentionedEmail.tsx   # same
├── scripts/inbound-email-fixture.ts         # new: development-only signed fixture sender
├── utils/startup.ts                         # + configuration warning
└── test/fixtures/inbound/                   # new fixtures inside the existing fixtures directory

plugins/storage/server/api/files.ts          # document-scoped check on the unsigned path

shared/
├── types/attachments.ts                     # + SourceMetadata.emails, EmailSource
├── types/team.ts                            # + TeamPreference.InboundEmail
├── types/auth.ts                            # + AuthenticationType.EMAIL
└── constants.ts                             # + preference default

app/
├── models/CollectionEmailAddress.ts         # new
├── models/InboundEmail.ts                   # new
├── stores/CollectionEmailAddressesStore.ts  # new (+ RootStore registration)
├── actions/definitions/collections.tsx      # + email to collection, copy email address
├── actions/definitions/documents.tsx        # + view original message
├── hooks/useCollectionMenuAction.tsx        # add actions
├── hooks/useDocumentMenuAction.tsx          # add action
├── hooks/useSettingsConfig.ts               # + Features page
├── scenes/Collection/components/
│   ├── EmailDialog.tsx                      # new: switch, address, regenerate, recent messages
│   ├── EmailRecentMessages.tsx              # new: delivery log table
│   ├── EmailFooter.tsx                      # new: Overview footer
│   └── Overview.tsx                         # render footer
├── scenes/Settings/Features.tsx             # new
├── scenes/EmailConfirm.tsx                  # new: public confirm page
├── routes/index.tsx                         # + /email/confirm
└── components/DocumentMeta.tsx              # "Sent by … via email"

.env.sample                                  # document new variables and limits
docs/SERVICES.md                             # setup guide section (existing file)
```

**Structure Decision**: The feature is built into the core monorepo packages (`server/`, `app/`, `shared/`) with one small change to the existing storage plugin. It is not a plugin, because it changes core policies, email templates, attachment authorisation and menus that a plugin could not own (research R1). Provider-specific code is isolated behind one interface in `server/utils/inboundEmail/providers/`, so the pipeline, permission logic and data model are provider-independent.

## Design Overview

### Request and processing flow

```text
provider ──POST──▶ /api/inboundEmail.<provider>.webhooks
                     1 verify signature        ┐
                     2 check declared source   │ nothing stored, queued
                     3 check freshness         │ or fetched before this
                     4 claim replay key        ┘ block passes
                     5 enqueue ProcessInboundEmailTask ──▶ 200

ProcessInboundEmailTask (1 + 3 attempts)
  retrieve message (declared locations only, bounded) → parse
  for each delivered-to address on the inbound domain:
    resolve: collection address | reply token | neither (log + metric only)
    find-or-create inbound_emails row (unique per message + recipient)
    feature available? address accepting?      else dropped
    automated mail?                            → dropped, no email
    match From → active user in workspace      else dropped (unknown sender), no email
    rate limits                                else dropped
    verified?  no → stage original, hold, confirmation request (or digest)
               yes ↓
    inboundEmailFiler | inboundEmailReplier    (policy checks, one transaction with row status)
    afterCommit: confirmation or failure email

inboundEmails.confirm ──▶ ConfirmInboundEmailTask ──▶ same path from "feature available?"
```

### Where each group of requirements is implemented

| Requirements | Component |
|---|---|
| FR-001 – FR-005 | `CollectionEmailAddress`, `collectionEmailAddresses.*`, collection policies, `EmailDialog`, menu actions, `EmailFooter` |
| FR-006 – FR-013 | `MessageParser`, `inboundEmailFiler`, `attachmentCreator` options, `attachments.documentScoped`, `SourceMetadata.emails`, `DocumentMeta`, document menu |
| FR-014 – FR-018 | `inboundEmailFiler` (target resolution and fallback), `InboundEmailFiledEmail` |
| FR-019 – FR-024 | `SenderVerifier`, `InboundEmailConfirmation`, `inboundEmails.confirm`, `EmailConfirm` page, confirm and digest templates |
| FR-025 – FR-028 | `inboundEmailFiler`, `InboundEmailFiledEmail` |
| FR-029 – FR-034 | `InboundEmailHelper` reply token, three comment templates, `inboundEmailReplier`, `ReplyTextExtractor`, `InboundEmailFailedEmail` |
| FR-035 – FR-041 | `routes/api/inboundEmail/*`, `SnsMessageVerifier`, `SesProvider`, `MailgunProvider` |
| FR-042 – FR-044 | `InboundEmail` unique index and transitions, task retry options, rate limiters, automated-mail check |
| FR-045 – FR-046 | `inboundEmails.list`, `EmailRecentMessages`, `CleanupInboundEmailsTask` |
| FR-047 – FR-052 | `env.ts`, `InboundEmailHelper.isAvailable`, startup warning, `TeamFlag`, `TeamPreference`, `Features` page, `.env.sample`, `docs/SERVICES.md`, metrics |

### Suggested delivery order (input for `/speckit-tasks`)

1. **Foundation**: environment and availability helper, migrations and models, `attachments.documentScoped` with the redirect check, shared type additions.
2. **Pipeline core (US7, US4 groundwork)**: provider endpoints and verifiers, `ProcessInboundEmailTask` skeleton, message parser, sender matching and verification, idempotency.
3. **US2**: address management API, policies, dialog, menu and footer.
4. **US1 + US4**: filing a new page, attachments and images, hold and confirm, confirmation emails. These ship together; US1 must not be releasable without US4.
5. **US3**: reply token in notifications, reply posting.
6. **US5**: append.
7. **US6, US8**: delivery log UI, Settings → Features.
8. **Hardening**: limits, cleanup and digest tasks, metrics, operator documentation, the security scenarios in quickstart sections 3 and 4.

### Risks

| Risk | Mitigation |
|---|---|
| The spec's eight PRD deviations are unconfirmed | Implemented as specified; listed for the design review. Reversing one changes a bounded component (for example D1 → `SenderVerifier` only). |
| Provider details recalled from memory (SNS canonical string, SES field names, Mailgun storage hosts and payload) | **Verify** items in research; adapters are isolated and covered by fixture tests built from real provider samples. |
| Too many confirmations for forwarded mail (SC-007) | Local aligned-DKIM verification reduces holds; metrics `inbound_email.held` vs `.filed` make the rate visible during beta. |
| Document-scoped attachments referenced from a duplicated or moved page | Follow-up task to audit `documentDuplicator` and export paths (research R6). |
| Page URL id case lost in transit | Falls back to a new page; nothing lost; documented. |
| New `AuthenticationType.EMAIL` value reaching code that assumes the existing set | Never produced by request authentication; task to audit exhaustive switches. |
| New dependencies (`mailauth`, `tldts`, `email-reply-parser`) | Licence and maintenance check at implementation; each has a no-dependency fallback. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
