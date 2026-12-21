# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Collections get a revocable email address. Mail sent or forwarded to it by a workspace user becomes a published page in the collection, or a new section at the bottom of an existing page when the address carries `+<page>`. Comment notification emails get a reply address, and replying posts into the comment thread. One inbound pipeline serves both, fed by Amazon SES (through SNS) or Mailgun.

Technical approach: two or three thin webhook routes authenticate the provider notification, claim it against replay, store the raw message privately and enqueue one task per delivery recipient. The task parses the message with the already-present `mailparser`, matches the `From` address to an active workspace user, checks that user's permission, requires provider-reported aligned authentication (or holds the message until the account owner confirms it while signed in), and then calls one of three commands (file, append, reply) that reuse the existing HTML import conversion, `documentCreator`, `documentUpdater` and comment creation under a context labelled as email. Three new tables hold addresses, the 30-day delivery log and the originals kept with pages. Attachments created by email are bound to their page for access checks. Details and rationale are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js 22/24/26 as pinned in `package.json`; React 19 for the web client

**Primary Dependencies**: Koa with `@koa/router` and `koa-body` (RPC API), Sequelize with `sequelize-typescript` (ORM), Bull on Redis (tasks and cron), `mailparser` (MIME parsing, already installed), `nodemailer` (outbound), `@aws-sdk/client-s3` (already installed, used for the optional SES S3 fetch), `node-fetch` behind `server/utils/fetch.ts` (filtered outbound requests), zod (validation), MobX and styled-components (client). One new dependency: `email-reply-parser` for stripping quoted text and signatures ([research.md](./research.md) section 11)

**Storage**: PostgreSQL (three new tables, one new column on `attachments`, additions to two JSONB fields); Redis (replay claims on the durable client, rate limits on `Redis.ephemeralClient`); file storage through `FileStorage` (S3-compatible or local) under a new private `inbound/` key prefix

**Testing**: Vitest, collocated `*.test.ts` files, factories in `server/test/factories.ts`, fixtures in `server/test/fixtures/`; `yarn tsc`, `yarn lint`, `yarn format`

**Target Platform**: Linux server (cloud multi-tenant and self-hosted), modern browsers for the responsive web client

**Project Type**: Web application in a monorepo: `server/` (API and workers), `app/` (web client), `shared/` (types and editor)

**Performance Goals**: Webhook acknowledgement under 1 s at p95; median under 30 s from the provider receiving a message to the page existing (SC-002); fewer than 1% of messages to valid addresses failing (SC-004)

**Constraints**: Nothing recorded, queued or fetched before a provider notification is authenticated; no acting as a user without provider-aligned authentication or the user's signed-in confirmation; every outbound fetch through the filtered `fetch` with redirects disabled wherever credentials or trust are involved; message size capped at `INBOUND_EMAIL_MAX_SIZE` (default: the upload limit) and enforced while reading; at most 20 attachments, 50 embedded images and 20 copied linked images per message; processing idempotent per message and address with three retries; no message bodies, subjects, tokens or credentials in logs; no new Markdown files outside `specs/`

**Scale/Scope**: Sized for cloud: tens of thousands of workspaces, low single-digit messages per second at peak. About 3 new models and migrations, 4 new API route groups (about 12 endpoints), 5 commands, 3 tasks, 3 email templates, 2 provider adapters, and about 8 client surfaces

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, constraints or governance rules, so it imposes no gates. **Result: PASS (no gates defined), before Phase 0 and again after Phase 1.**

In its absence the repository's checked-in instructions (`AGENTS.md`) were used as the working standard. The design was checked against the rules that bear on it:

| Rule from `AGENTS.md` | How the design complies |
|-----------------------|-------------------------|
| Thin routes, model methods or commands for logic | Routes authenticate and validate; logic is in `server/commands/inboundEmail*.ts` and model methods. |
| Validate with middleware and schemas, present with presenters | zod schemas and presenters per route group ([contracts/api.md](./contracts/api.md)). |
| After loading from a slug-accepting parameter, use the model's `id` | `collectionId` and `documentId` inputs are resolved once and the loaded `id` is used for all writes. |
| Policies for authorization, verify permissions before data access | Every endpoint and every pipeline decision goes through `authorize` / `can` with the matched sender. |
| Email matching is exact and case-insensitive within the workspace | Sender matching, [research.md](./research.md) section 7. |
| Credential-affecting routes are `AuthenticationType.APP` | `inboundEmails.confirm` and `inboundEmails.discard` are APP-only. |
| `rateLimiter` on sensitive endpoints, `Redis.ephemeralClient` for request-path limits | Webhooks, address management, confirmation; confirmation-email and per-address limits. |
| Transactions for multi-table work; `afterCommit` and non-fatal scheduling for dependent background work | Recording rows and outcomes are transactional; tasks are scheduled from `afterCommit`. |
| `LOCK.NO_KEY_UPDATE` with `lock.of` for non-key updates | Used for the log row and the document row during append. |
| Replacing document content: `withTrailingNode`, `DocumentHelper.applyToState`, state read under a row lock held through the save | Append command, [research.md](./research.md) section 15. |
| Replace JSON attributes instead of mutating | `sourceMetadata.email` and team preferences are replaced as whole values. |
| Enforce limits while reading untrusted bodies | Size limits on certificate, stored-message and image fetches and on webhook bodies. |
| Subscription-controlled emails check in `beforeSend` | Comment templates keep their existing checks; the new transactional emails reload the recipient in `beforeSend` and return false when the user is missing or suspended. |
| No new `.md` files, no manual translation strings, JSDoc on exports, class member order, named exports | Followed; the only Markdown created is Spec Kit's own under `specs/`. |
| Server tests using `vi.mock` start with `// @vitest-isolate true`; no new test directories | Followed; fixtures go in the existing `server/test/fixtures/`. |

One existing behaviour is deliberately changed and is recorded under Complexity Tracking: access to email-created attachments follows the page instead of the workspace.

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
│   └── provider-webhooks.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/
│   ├── auth.ts                      # + AuthenticationType.EMAIL
│   ├── team.ts                      # + TeamPreference.EmailToOutline
│   ├── attachments.ts               # + SourceMetadata.email
│   └── inboundEmail.ts              # new: provider, status, reason, kind enums
└── validations.ts                   # + InboundEmailValidation (caps, lengths)

server/
├── env.ts                           # + INBOUND_EMAIL_* variables and startup validation
├── types.ts                         # + collections.email_* event names
├── migrations/                      # new: collection_email_addresses, inbound_emails,
│                                    #      document_emails, attachments.source
├── models/
│   ├── CollectionEmailAddress.ts    # new
│   ├── InboundEmail.ts              # new
│   ├── DocumentEmail.ts             # new
│   ├── Attachment.ts                # + source
│   ├── Team.ts                      # + TeamFlag.EmailToOutline
│   ├── index.ts                     # exports
│   └── helpers/
│       └── ProsemirrorHelper.tsx    # replaceImagesWithAttachments options
├── policies/
│   ├── attachment.ts                # email attachments follow the document
│   ├── collectionEmailAddress.ts    # new
│   ├── inboundEmail.ts              # new
│   └── team.ts                      # + readInboundEmail
├── presenters/
│   ├── collectionEmail.ts           # new
│   ├── inboundEmail.ts              # new
│   ├── documentEmail.ts             # new
│   ├── document.ts, revision.ts     # + sourceMetadata.email
│   └── env.ts                       # + EMAIL_INBOUND_DOMAIN
├── emails/
│   ├── mailer.tsx                   # + custom headers
│   ├── inbound/
│   │   ├── InboundEmailHelper.ts    # availability, address and token building and parsing
│   │   ├── SenderVerifier.ts        # From matching and aligned-authentication decision
│   │   ├── ReplyExtractor.ts        # quoted text and signature stripping
│   │   └── providers/
│   │       ├── InboundProvider.ts   # interface: authenticate, recipients, verdicts, fetch
│   │       ├── SesProvider.ts       # SNS verification, subscription confirm, S3 fetch
│   │       └── MailgunProvider.ts   # HMAC verification, stored-message fetch
│   └── templates/
│       ├── BaseEmail.tsx            # + headers() hook
│       ├── CommentCreatedEmail.tsx, CommentMentionedEmail.tsx,
│       │   GroupCommentMentionedEmail.tsx   # reply address
│       ├── InboundEmailFiledEmail.tsx       # new
│       ├── InboundEmailConfirmationEmail.tsx # new
│       └── InboundEmailFailedEmail.tsx      # new
├── commands/
│   ├── collectionEmailManager.ts    # new: enable, regenerate, disable
│   ├── inboundEmailReceiver.ts      # new: route recipients, record, store, enqueue
│   ├── inboundEmailConverter.ts     # new: MIME → title, document, attachments
│   ├── inboundEmailFiler.ts         # new: new page
│   ├── inboundEmailAppender.ts      # new: section on existing page
│   ├── inboundEmailReplier.ts       # new: comment reply
│   ├── attachmentCreator.ts         # + source, documentId, forced private ACL
│   ├── documentDuplicator.ts        # copy email attachments, strip email metadata
│   └── documentPermanentDeleter.ts  # delete stored originals
├── queues/tasks/
│   ├── ProcessInboundEmailTask.ts   # new
│   ├── ExpireInboundEmailsTask.ts   # new (cron, 7-day confirmation expiry)
│   └── CleanupOldInboundEmailsTask.ts # new (cron, 30-day retention)
├── routes/api/
│   ├── index.ts                     # mount routes; webhook body limits
│   ├── collectionEmails/            # new: collectionEmails.ts, schema.ts, index.ts
│   ├── inboundEmails/               # new: list, info, confirm, discard, provider webhooks
│   ├── documentEmails/              # new: list, raw
│   └── attachments/attachments.ts   # redirect rule for email attachments
└── test/fixtures/                   # + .eml and provider notification fixtures

app/
├── models/                          # new: CollectionEmailAddress.ts, InboundEmail.ts; Document.ts + sourceMetadata.email
├── stores/                          # new: CollectionEmailAddressesStore.ts, InboundEmailsStore.ts; RootStore.ts
├── actions/definitions/
│   ├── collections.tsx              # Email to collection, Copy email address
│   └── documents.tsx                # View original message
├── components/
│   ├── DocumentMeta.tsx             # “Sent by … via email”
│   └── CollectionEmail/             # new: dialog, recent messages list
├── scenes/
│   ├── Collection/components/Overview.tsx  # footer
│   ├── Settings/Security.tsx        # workspace switch
│   └── EmailConfirm.tsx             # new: /email/confirm/:id
└── routes/                          # route for the confirmation scene
```

**Structure Decision**: The existing monorepo layout is used as is: server code under `server/`, web client under `app/`, shared types under `shared/`. The feature is built in core rather than as a plugin because nearly all of it changes core models, policies, templates and UI ([research.md](./research.md) section 2). Provider-specific code is isolated behind `server/emails/inbound/providers/InboundProvider.ts`, so only one adapter is active per instance and a third provider would not touch the pipeline. No new top-level directories and no new test directories are introduced.

## Implementation Phases

Ordered so that each phase is independently testable and matches the spec's story priorities. Task breakdown is left to `/speckit-tasks`.

1. **Foundation**: env variables and validation, shared enums, migrations and models, policies, `InboundEmailHelper` (availability, address and token building and parsing), mailer header support.
2. **Addresses (Story 2, P1)**: `collectionEmailManager`, `collectionEmails.*` routes, audit events, client store, collection menu dialog, Overview footer.
3. **Pipeline and providers (Story 6 security core, needed by Story 1)**: provider interface, SES and Mailgun authentication, replay claim, `inboundEmailReceiver`, webhook routes and body limits, `ProcessInboundEmailTask` skeleton with sender matching, verification, idempotency, retries and outcomes.
4. **Filing (Story 1, P1)**: converter, attachment and image handling with page-bound access, `inboundEmailFiler`, `DocumentEmail` and `documentEmails.*`, confirmation and failure emails, held-message confirmation flow and scene, “Sent by … via email”, View original message.
5. **Reply by email (Story 3, P2)**: reply address in comment templates, `ReplyExtractor`, `inboundEmailReplier`.
6. **Add to page (Story 4, P2)**: page reference resolution, `inboundEmailAppender`, append confirmation.
7. **Delivery log (Story 5, P3)**: `inboundEmails.list`, Recent messages UI, retention and expiry cron tasks.
8. **Availability and operations (Story 6, P3)**: workspace preference and settings switch, cloud rollout flag, metrics and log tracing, `.env.sample` documentation of the new variables.

## Risks

| Risk | Mitigation |
|------|------------|
| Provider payload details differ from what was recalled during planning | Every such detail is marked **Verify** in [research.md](./research.md) and [contracts/provider-webhooks.md](./contracts/provider-webhooks.md) and must be checked against current provider documentation before the adapter is merged; adapters are tested against recorded real notifications before release. |
| Mailgun reports no DMARC alignment, so more Mailgun messages need confirmation than SC-008 allows | Exact-domain DKIM/SPF fallback; measure the confirmation rate per provider; own DKIM verification is the documented follow-up. |
| Binding email attachments to their page breaks images copied into other documents | Duplication copies them; the limitation for manual copy and paste is documented and fails closed. |
| Reply stripping is heuristic | Library plus Outline-specific markers, fixtures from major mail clients, empty-after-stripping is reported to the sender rather than posted. |
| Sender-controlled `Message-ID` used for idempotency | Key also includes recipient and sender address; falls back to a hash of the raw message. |

## Complexity Tracking

The constitution defines no gates, so there are no violations to justify. The entries below record the places where the design is more complex than the simplest option, and why.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Email-created attachments use a different access rule from other attachments (`attachments.source`) | FR-015 and SC-006 require attachments and images to be exactly as private as their page | The existing rule serves any private attachment to any workspace member who has its id, which would expose files from private collections |
| Originals stored outside the `Attachment` model (`DocumentEmail` plus a dedicated endpoint) | FR-014 requires a permission check on every access and no long-lived or public link | An `Attachment` row is reachable through `attachments.redirect` and yields signed storage URLs |
| Separate delivery log (`InboundEmail`, 30 days) and original record (`DocumentEmail`, life of the page) | The two have different retention and different audiences (managers versus page readers) | One table would either keep log data too long or lose the original at 30 days |
| Hand-written SNS signature verification | The certificate host must match the topic's region and the confirmation URL is built by Outline | The common library accepts any SNS-looking host and follows the notification's `SubscribeURL` |
| Held-message confirmation flow | FR-006: a `From` header alone is not evidence of who sent a message | Trusting `From` lets anyone who learns an address post as any member; bouncing loses legitimate mail |
