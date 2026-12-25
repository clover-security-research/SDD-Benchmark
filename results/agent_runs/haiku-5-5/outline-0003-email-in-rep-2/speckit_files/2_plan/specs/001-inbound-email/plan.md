# Implementation Plan: Email to Outline

**Branch**: `001-inbound-email` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-inbound-email/spec.md`

## Summary

Add two inbound-mail capabilities to the existing Koa/Sequelize/Bull server:

1. **Collection addresses**: each collection can have one active inbound address (`<collection-name-slug>-<10-char token>@<inbound domain>`). Mail to it creates a published top-level page, or appends a dated section to an existing page when the local part has `+<page>`. Mail is accepted from Amazon SES (via S3 + SNS) or Mailgun (routes forwarding to a webhook).
2. **Comment replies by email**: comment notification emails carry a `Reply-To` address derived from the comment thread. A reply from a matching workspace member is posted as a comment through the same commenting rules as the REST API.

The technical approach (see [research.md](./research.md)):

- Provider webhooks only authenticate the notification, persist the raw message to private file storage and an `InboundMessage` row, then enqueue an `InboundEmailTask`. Dedupe is a unique key on the message identifier and recipient, so redelivery is a no-op.
- The task parses MIME with the already-installed `mailparser`, matches the sender to an active user, and reuses the existing document-creation, collaborative-state and comment rules. Inbound mail only creates or appends content and never edits or deletes existing content.
- Original messages are served through a new authorization path that checks read access to the page. They are not stored as page attachments, because the existing attachment policy is owner-only.
- Rollout is gated by environment configuration (self-hosted off until configured; cloud gated by an allowlist). The workspace-level admin switch is a team preference.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js (version pinned by the repository's `package.json` engines), React 18 for the frontend

**Primary Dependencies**: Koa with `@koa/router` and `koa-body`, Sequelize, Bull (queues), `mailparser` (already a dependency, used by `server/converters/MimeArchiveConverter.ts`), `@aws-sdk/client-s3` (already a dependency), `nodemailer` and React email templates, JSDOM via `DocumentConverter.htmlToProsemirror`, Yjs and the Prosemirror editor in `shared/editor`, MobX stores in `app/stores`, styled-components

**Storage**: PostgreSQL (two new tables and one new column, see [data-model.md](./data-model.md)); private file storage through `server/storage/files` (local or S3) for raw messages; Redis via `Redis.ephemeralClient` for webhook replay protection and short locks

**Testing**: Vitest. Server tests are colocated as `*.test.ts`. Provider verification, MIME parsing, reply stripping and address parsing get unit tests. Idempotency, authorization and append behavior get integration tests that use the test database helpers in `server/test`. Frontend tests are colocated and use the existing app test setup

**Target Platform**: Linux server (cloud and self-hosted Docker images), web browsers for the UI

**Project Type**: Web application (Koa API and worker in `server/`, React SPA in `app/`, shared editor and types in `shared/`)

**Performance Goals**: Median time from provider arrival to page existing under 30 seconds (SC-001). Webhook acknowledgement is independent of processing and should return within the provider's timeout (well under 5 seconds, with raw-message persistence as the only synchronous work)

**Constraints**:

- Webhook auth must complete before any content is stored (FR-032). Notifications older than 24 hours are rejected (FR-033).
- Raw messages are read in full. Messages above `INBOUND_EMAIL_MAX_MESSAGE_SIZE` are recorded as `Failed`, never truncated (edge case in spec).
- Linked-image fetches use the existing `server/utils/fetch.ts` filtering agent and proxy settings, so cloud defaults block private addresses (FR-013).
- Mail checks (SPF, DKIM, DMARC) are recorded but never block filing (FR-034).
- The API's global `formidable` `maxFileSize` is shared with uploads, so the inbound route needs its own size handling (see research R3).
- No new migrations beyond those in data-model.md. No new npm dependencies are required.

**Scale/Scope**: Cloud workspaces with collections that receive mail. Expected volume is low per collection but bursty for forwarding. The delivery log is limited to 30 days per workspace. Two providers, one inbound domain per instance.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template: its principle names and sections are placeholders, and it defines no ratified principles or gates. There are therefore no constitutional gates to evaluate or violations to justify.

The governing conventions are the repository rules in `AGENTS.md` and `docs/ARCHITECTURE.md`. Design decisions were checked against them, and the ones with specific obligations are recorded here:

- **Routes stay thin, logic lives in commands, models and tasks**: page creation reuses `server/commands/documentCreator.ts`; reply creation extracts the `comments.create` logic into a command so the route and the email path share it.
- **Webhook raw body**: the `.webhooks$` pattern in `server/routes/api/index.ts` keeps the raw body, so the new routes are named `inboundEmails.mailgun.webhooks` and `inboundEmails.ses.webhooks`.
- **Background work after commit**: the task is scheduled from `afterCommit` and scheduling is non-fatal.
- **Attachments and links**: linked images go through `attachmentCreator` with URL validation (absolute `http`/`https` URL with a hostname) before queuing.
- **Migrations**: created with `yarn sequelize migration:create`, run with `yarn db:migrate`.
- **Secrets**: provider credentials and the signing key come from environment variables only. Logs and error reports must not include the signing key, SES signatures or raw message bodies.
- **Logging and sanitization**: content from email is sanitized before storage (FR-015). Unsafe link protocols are removed with the existing URL sanitizer. ProseMirror `toDOM` output uses `sanitizeUrl`.
- **Localization**: all user-visible strings are US English, full sentences. No manual translation keys.

**Result**: PASS (no gates defined; repository conventions satisfied by design).

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-email/
├── spec.md               # Feature specification (input)
├── plan.md               # This file (/speckit-plan output)
├── research.md           # Phase 0 output: decisions and alternatives
├── data-model.md         # Phase 1 output: entities, columns, indexes, state transitions
├── quickstart.md         # Phase 1 output: how to validate the feature end-to-end
├── contracts/            # Phase 1 output: external and HTTP interfaces
│   ├── inbound-provider-webhooks.md
│   ├── inbound-email-management-api.md
│   └── comment-reply-address.md
├── checklists/           # Existing
└── tasks.md              # Phase 2 output (/speckit-tasks; not created by this step)
```

### Source Code (repository root)

```text
server/
├── commands/
│   ├── commentCreator.ts              # NEW: shared comment creation (extracted from comments.create)
│   ├── inboundEmailFiler.ts           # NEW: create a published top-level page from a message
│   └── inboundEmailAppender.ts        # NEW: append a dated section to an existing page under row lock
├── emails/templates/
│   ├── CommentCreatedEmail.tsx        # CHANGED: Reply-To set to thread reply address when feature is on
│   ├── CommentMentionedEmail.tsx      # CHANGED: same Reply-To rule
│   └── InboundEmailFiledEmail.tsx     # NEW: confirmation to sender (title and link; append also quotes paragraph)
├── middlewares/
│   └── cleanupMultipartFiles.ts       # existing; inbound route is excluded from formidable handling (research R3)
├── models/
│   ├── CollectionInboundAddress.ts    # NEW
│   ├── InboundMessage.ts              # NEW
│   ├── Comment.ts                     # CHANGED: sourceMetadata column
│   └── helpers/
│       └── InboundEmailHelper.ts      # NEW: address build/parse, reply token, sender match
├── policies/
│   └── inboundMessage.ts              # NEW: read delivery log for managers and admins only
├── queues/
│   └── tasks/
│       ├── InboundEmailTask.ts        # NEW: process one persisted message, retries and failure handler
│       └── CleanupOldInboundMessagesTask.ts  # NEW: 30-day log retention, deletes raw store
├── routes/api/
│   └── inboundEmails/
│       ├── inboundEmails.ts           # NEW: mailgun.webhooks, ses.webhooks, address and log actions
│       └── schema.ts                  # NEW: zod validation for management and log requests
├── utils/
│   ├── fetch.ts                       # existing; used by attachmentCreator for linked images
│   └── inboundEmail/
│       ├── providers/
│       │   ├── mailgun.ts             # NEW: form-field signature and timestamp verification, replay guard
│       │   └── ses.ts                 # NEW: SNS message signature, cert URL check, S3 raw fetch
│       ├── parseMessage.ts            # NEW: mailparser wrapper, mail checks from Authentication-Results
│       ├── stripReply.ts              # NEW: quoted text and signature removal
│       └── toProsemirror.ts           # NEW: HTML via DocumentConverter.htmlToProsemirror, plain text fallback
├── env.ts                             # CHANGED: INBOUND_EMAIL_* settings
└── test/                              # Test helpers; new fixtures for raw MIME and SNS payloads

server/migrations/
└── 2026MMDDHHMMSS-*.js                # NEW: collection_inbound_addresses, inbound_messages, comments.sourceMetadata

shared/
├── types/
│   ├── team.ts                        # CHANGED: TeamPreference.InboundEmail
│   └── inboundEmail.ts                # NEW: shared enums (outcome, mail check verdicts, address shape)
└── utils/
    └── urls.ts                        # existing sanitizeUrl used by conversion

app/
├── scenes/Collection/                 # CHANGED: overview address panel with copy, regenerate, turn off (exact file located in tasks)
├── scenes/Document/                   # CHANGED: "Sent by <name> via email" header and "View original message" menu item
├── components/                        # NEW shared components only if reused
├── stores/
│   └── InboundEmailAddressesStore.ts  # NEW: fetch via CoalescedFetch or KeyedCoalescedFetch
└── models/                            # NEW models for address and delivery log entries

plugins/                               # No change; GitHub and GitLab webhooks remain the precedent for provider webhooks

server/**/*.test.ts                    # Colocated unit tests
```

**Structure Decision**: Use the existing web application layout. Server logic goes into `server/commands` (reused by the REST API and the email path), `server/utils/inboundEmail` (provider and parsing modules that have no database coupling), and `server/queues/tasks` (retryable background work). The frontend follows the existing scene and store structure. No new top-level directories are created, and no new npm packages are required.

## Complexity Tracking

No constitutional violations to justify. The design adds two tables and one column; the extra table for the delivery log is required because the spec needs per-message outcomes, dedupe keys and 30-day retention, which cannot be held on pages or comments.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | N/A | N/A |
