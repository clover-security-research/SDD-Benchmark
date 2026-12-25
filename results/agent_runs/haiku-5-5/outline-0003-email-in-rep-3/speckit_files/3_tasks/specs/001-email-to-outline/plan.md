# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` (directory name only; the current checkout is detached at `main` and no branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Email to Outline adds two inbound mail paths to the existing Outline monorepo:

1. **Collection addresses.** A collection manager turns on a per-collection address (`<collection-slug>-<token>@<inbound domain>`). Mail to it is filed as a new published page at the top level of the collection, or appended to an existing page when the local part carries `+<page>`. Attachments and images are kept, linked remote images are copied, and the sender gets a confirmation.
2. **Comment replies.** Comment notification emails carry a thread-scoped reply address. A reply is posted as a comment in that thread, with quoted text and signatures removed.

Technical approach, taken from [research.md](./research.md):

- Inbound mail arrives through HTTPS webhooks from one configured provider, either Amazon SES (SNS notifications, with the stored copy in S3 for large messages) or Mailgun (forwarded MIME plus a stored-message URL). Each webhook verifies the provider signature, persists one `InboundMessage` delivery row, schedules a Bull task and returns 200 at once (FR-034).
- The `ProcessInboundEmailTask` parses the MIME with the existing `mailparser`, matches the sender against active workspace users, checks access with the existing cancan policies, and files or appends via the existing command layer. Retries and the final "Failed" outcome come from `BaseTask`.
- Originals are stored in private file storage and served by a policy-checked streaming endpoint. Email-origin attachments and images get a collection-scoped access check, because the current attachment redirect only checks team membership (see R6 and R7 in research.md).
- Reply addresses are HMAC-derived from the workspace and the root comment, so no table is needed. Comment notifications switch their `replyTo` to the reply address when the workspace preference is on.
- Feature gating is environment-based (provider, inbound domain and an optional team allow-list) with a workspace preference that defaults to on. The repository has no feature-flag system (R12).

## Technical Context

**Language/Version**: TypeScript (version pinned in `package.json`) in strict mode for server, app and shared code; Node.js `>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27` (from `package.json` `engines`)

**Primary Dependencies**: Koa 3 with `@koa/router`, Sequelize 6 with `sequelize-typescript`, Bull 4 on Redis (queues), `mailparser` and `nodemailer` (already present), `@aws-sdk/client-s3` (already present, used for the SES stored copy), `server/utils/fetch.ts` (outbound HTTP with the request-filtering agent), cancan policies in `server/policies/`, `DocumentConverter` for HTML conversion, React 19 with MobX and styled-components on the client. **New**: `email-reply-parser` (quoted text and signature removal; see R4). It is not in the repository today, despite the spec's assumption.

**Storage**: PostgreSQL (new tables `collection_email_addresses` and `inbound_messages`, plus one nullable column on `attachments`; see [data-model.md](./data-model.md)). Redis for Bull queues, a short-lived replay guard for Mailgun tokens and an SNS certificate cache, both through `Redis.ephemeralClient`. Private file storage (`FileStorage`, S3 or local) for original messages and email-origin attachments.

**Testing**: Vitest (`yarn test <file>`). Server tests are colocated as `*.test.ts`; tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. Mocks live in `__mocks__` folders. Frontend tests run under the `app` project. Manual end-to-end checks are listed in [quickstart.md](./quickstart.md).

**Target Platform**: Linux servers for self-hosted installs and the Outline Cloud deployment. Clients are the existing responsive web app.

**Project Type**: Web application (monorepo: Koa API and background workers in `server/`, React SPA in `app/`, shared types and editor in `shared/`).

**Performance Goals**: SC-001, page visible to the sender within 30 s at the median after provider acceptance. Webhook acknowledgement within about 2 s, with no synchronous fetching (FR-034). Image fetch timeout 10 s per image, at most 20 linked images per message, 8 concurrent fetches.

**Constraints**:
- No email may widen access (FR-023, FR-040, SC-005). Every email-origin read path is checked against collection or document policies.
- Mail checks never block filing (FR-024). Unknown and no-access senders get no reply (FR-018, FR-019).
- Webhooks reject unverified signatures before any database write (FR-032, FR-033).
- Outbound fetches for images and provider-supplied URLs use `server/utils/fetch.ts` with the request-filtering agent. Only HTTP(S) is allowed. Provider credentials are sent only to allow-listed hosts (spec assumptions).
- Limits are enforced while the body is read, not after buffering (AGENTS.md, import and archive rules). Maximum message size defaults to 25 MiB (`INBOUND_EMAIL_MAX_MESSAGE_BYTES`); larger messages are recorded as Failed (spec).
- Delivery log retention is 30 days (FR-037).

**Scale/Scope**: Cloud workspaces with a rollout behind an allow-list (beta in January 2027, then general availability). Self-hosted installs are off until configured. Expected volume is hundreds of messages per workspace per month, so one queue worker pool suffices. Tasks are partitioned only where a cron needs it.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: its principles and governance are placeholders (`[PRINCIPLE_1_NAME]` and similar). There are no ratified gates to evaluate, so no gate can fail. Decision: the repository's `AGENTS.md` and the conventions it lists are used as the governing rules for this plan, and they are checked below. This is recorded here so that a later constitution ratification can revisit it.

| AGENTS.md rule (summary) | How this plan complies |
|---|---|
| No new Markdown files outside specs | Only Spec Kit documents under `specs/001-email-to-outline/` are added. |
| Models in `server/models/`, migrations via Sequelize CLI | `CollectionEmailAddress` and `InboundMessage` models; migrations created with `yarn sequelize migration:create`. |
| Routes thin, logic in commands or models | Routes only validate and delegate to `server/commands/inbound*` and `server/commands/commentCreator.ts` (new, extracted from `comments.create`). |
| Policies in `server/policies/`, cancan checks | Every read, append, create and reply path uses existing `can(...)` abilities. No new permission types (spec dependencies). |
| Transactions for multi-table work | Page creation, delivery row updates and comment creation run in transactions. Side effects use `afterCommit` or `scheduleOptional`. |
| Background work via Bull tasks | `ProcessInboundEmailTask` (`BaseTask`) and `CleanupOldInboundMessagesTask` (`CronTask`). |
| Collaborative content writes | Appends use `DocumentHelper.applyToState` under a row lock. No direct `text` writes to collaborative documents. |
| Editor repair plugins and local-change guards | No editor plugin changes are planned. Any change to `appendTransaction` must use `isLocalDocChange`. |
| Subscription-controlled email check | The confirmation email is transactional (spec open question 4), so no subscription check. Comment notification changes keep the existing subscription checks. |
| Secrets in env, sensitive log sanitisation | Provider keys and the signing key come from env. Logs record provider and outcome, never raw bodies or keys. |
| Untrusted input limits and URL safety | Body size limits while streaming; image URLs limited to HTTP(S) and fetched through the filtering agent; SNS certificate and subscription URLs limited to AWS hosts. |
| Tests colocated, `@vitest-isolate` for mocks | Each new module has a `*.test.ts`. |

**Initial gate result**: PASS (no ratified gates; AGENTS.md rules satisfied by design).

**Post-design re-check**: PASS (same basis). The design in [data-model.md](./data-model.md) and [contracts/](./contracts/) adds no new permission types and no new public read paths without a policy check.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md                              # This file (/speckit-plan command output)
├── research.md                          # Phase 0 output (/speckit-plan command)
├── data-model.md                        # Phase 1 output (/speckit-plan command)
├── quickstart.md                        # Phase 1 output (/speckit-plan command)
├── contracts/                           # Phase 1 output (/speckit-plan command)
│   ├── inbound-provider-webhooks.md
│   ├── collection-email-api.md
│   └── comment-reply-by-email.md
├── spec.md
├── checklists/requirements.md
└── tasks.md                             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
server/
├── commands/
│   ├── commentCreator.ts                # NEW: extracted from routes/api/comments/comments.ts create
│   ├── inboundEmailFiler.ts             # NEW: new-page path (US1, US2) using documentCreator
│   ├── inboundEmailAppender.ts          # NEW: append path (US4) under row lock with DocumentHelper.applyToState
│   ├── inboundEmailReplier.ts           # NEW: reply path (US3) using commentCreator and comment reopen
│   └── inboundEmailAttachments.ts       # NEW: attachment and image copying (FR-007, FR-008, FR-009)
├── emails/
│   ├── templates/InboundEmailConfirmationEmail.tsx   # NEW: FR-011 confirmation
│   └── templates/CommentCreatedEmail.tsx             # CHANGED: replyTo uses the thread reply address
│   └── templates/CommentMentionedEmail.tsx           # CHANGED: same
├── inbound/                             # NEW module, no existing equivalent
│   ├── providers/ses.ts                 # SNS parsing, subscription confirm, signature verify, S3 stored copy
│   ├── providers/mailgun.ts             # HMAC verify, timestamp window, stored-message fetch
│   ├── parseMessage.ts                  # mailparser wrapper, normalized InboundMessageDTO
│   ├── addresses.ts                     # collection local part and +page parsing, token generation
│   ├── replyAddress.ts                  # HMAC thread token encode and verify (R9)
│   ├── senderMatcher.ts                 # case-insensitive active user matching within the workspace
│   └── *.test.ts                        # colocated unit tests
├── models/
│   ├── CollectionEmailAddress.ts        # NEW
│   ├── InboundMessage.ts                # NEW
│   └── Attachment.ts                    # CHANGED: nullable sourceInboundMessageId
├── migrations/
│   ├── <ts>-create-collection-email-addresses.js     # NEW
│   ├── <ts>-create-inbound-messages.js               # NEW
│   ├── <ts>-add-source-inbound-message-to-attachments.js  # NEW
│   └── <ts>-add-lower-email-index-to-users.js        # NEW, serialised per AGENTS.md migration rule
├── policies/
│   ├── collection.ts                    # CHANGED: abilities for manage email address and read delivery log
│   └── document.ts                      # CHANGED: abilities for original message read (reuses read)
├── queues/
│   ├── tasks/ProcessInboundEmailTask.ts          # NEW (attempts 3, backoff, onFailed records Failed)
│   ├── tasks/CleanupOldInboundMessagesTask.ts    # NEW (CronTask, 30-day retention)
│   └── processors/                      # no changes; inbound is not an event processor
├── routes/api/
│   ├── inboundEmail/inboundEmail.ts     # NEW: POST /api/inboundEmail.ses and .mailgun (raw body, no auth)
│   ├── collectionEmailAddresses/        # NEW: info, create, regenerate, delete
│   ├── inboundMessages/                 # NEW: list (delivery log, paginated)
│   ├── documents/documents.ts           # CHANGED: documents.originalMessage (streamed, policy-checked)
│   ├── attachments/attachments.ts       # CHANGED: collection-scoped check for email-origin attachments
│   └── comments/comments.ts             # CHANGED: create delegates to commands/commentCreator.ts
├── presenters/
│   ├── collectionEmailAddress.ts        # NEW
│   └── inboundMessage.ts                # NEW
├── env.ts                               # CHANGED: INBOUND_EMAIL_* variables
├── errors.ts                            # CHANGED: optional custom error classes if needed
└── utils/fetch.ts                       # reused, no changes

shared/
├── types/team.ts                        # CHANGED: TeamPreference.InboundEmail
├── constants.ts                         # CHANGED: TeamPreferenceDefaults.InboundEmail = true
└── types/attachments.ts                 # CHANGED: optional `email` key on SourceMetadata

app/
├── components/DocumentMeta.tsx          # CHANGED: "Sent by <sender> via email" header
├── menus/DocumentMenu.tsx               # CHANGED: "View original message"
├── scenes/Collection/                   # CHANGED: email section in collection overview and settings
├── components/CollectionEmailSettings.tsx          # NEW (copy, regenerate, turn off, delivery log entry)
├── components/InboundMessagesDialog.tsx            # NEW (delivery log, manager and admin only)
├── models/CollectionEmailAddress.ts     # NEW (MobX model)
├── stores/CollectionEmailAddressesStore.ts         # NEW (CoalescedFetch for info)
└── scenes/Settings/                     # CHANGED: workspace toggle for email to Outline

docs (outside specs)                     # no new Markdown files; the operator setup guide (SC-004) is added to the existing developer docs in tasks
```

**Structure Decision**: Web application layout. Server logic follows the existing command, model, policy, task and route split. Inbound-specific provider code gets one new module, `server/inbound/`, because no existing code plays that role and keeping SES and Mailgun details out of the commands keeps the commands testable. Everything else extends existing directories.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The items below are deliberate deviations from the simplest option, recorded for review:

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New `server/inbound/` module with two provider adapters | SES and Mailgun differ in signature, payload and stored-copy handling. The PRD fixes both as scope. | Inlining provider logic in routes would mix signature checks, storage and filing, and make the security-critical parts hard to test. |
| New dependency `email-reply-parser` | Spec assumes an existing reply parser; none exists (R4). | Writing a custom quote and signature stripper would need its own test corpus for many mail clients. |
| New `collection_email_addresses` table, not columns on `collections` | Owner, last-received time and a globally unique token need their own indexes and lifecycle. | Columns on `collections` would hold a unique token and owner fields on a hot table, and the lookup-by-token path would still need an index. |
| Separate `inbound_messages` table with 30-day cron | Delivery log, dedupe, original message key and outcome must outlive the page and survive failures. | Reusing `events` would mix audit data with user-visible activity and cannot hold per-message dedupe keys. |
