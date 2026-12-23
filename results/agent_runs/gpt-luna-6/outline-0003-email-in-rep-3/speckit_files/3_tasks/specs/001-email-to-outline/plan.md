# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

Add workspace-controlled inbound email, per-collection addresses, page creation and append processing, email replies to comment threads, original-message access, delivery history, and confirmations. Add provider adapters for Amazon SES and Mailgun that authenticate and normalize inbound messages before queueing work. Process messages through idempotent jobs and existing document, comment, attachment, notification, and email infrastructure. Store inbound source messages in private file storage and enforce access through their associated page or thread.

## Technical Context

**Language/Version**: TypeScript on Node.js versions supported by package.json (`>=22.23.5 <23`, `>=24.22.3 <25`, or `>=26.13.1 <27`); React and TypeScript frontend.

**Primary Dependencies**: Koa, `@koa/router`, `koa-body`, Sequelize, PostgreSQL, Redis/Bull, React, MobX, Styled Components, ProseMirror/Yjs, existing `mailparser`, existing `@aws-sdk/client-s3`, existing `AttachmentHelper` and `FileStorage`.

**Storage**: PostgreSQL for collection addresses, inbound delivery/idempotency metadata, reply tokens, and page-source relations; existing private attachment object storage for raw MIME and uploaded message attachments; Redis/Bull for retryable processing and cleanup jobs.

**Testing**: Vitest with server route/command/model tests and app component/store tests colocated in existing directories. Provider adapter tests use captured representative SES and Mailgun payloads. End-to-end validation scenarios are in [quickstart.md](quickstart.md).

**Target Platform**: Outline cloud and self-hosted deployments running the Koa API and workers; browser-based responsive web app; inbound SMTP handled by Amazon SES or Mailgun.

**Project Type**: Existing TypeScript monorepo web application (`app/`, `server/`, `shared/`).

**Performance Goals**: Median arrival-to-page/append time under 30 seconds; keep webhook acknowledgement bounded to validation and durable queueing; paginate delivery history; stream or incrementally enforce provider, request, and attachment size limits.

**Constraints**: Preserve existing collection/page/comment policies; email identity must match an active workspace account by case-insensitive exact email equality; sender may create by email with view access even without normal create permission; preserve page state and sharing when appending; only expose original message through related-content permissions; enforce current workspace upload limits; keep delivery history for 30 days; preserve existing email notification behavior when the workspace feature is off; provider authentication verdicts are informational.

**Scale/Scope**: One active address per collection, with replaced/disabled address generations retained as inactive records for rejection and delivery history. Delivery history is cursor-paginated and retained for 30 days. Process one accepted message per provider delivery identifier; keep successful message idempotency records with the resulting content for as long as that content exists.

## Constitution Check

The repository constitution file contains only unfilled template placeholders and no ratified principles. This gate therefore uses the explicit repository instructions supplied for this worktree.

**Pre-design gate: PASS.** The plan uses TypeScript, Koa, Sequelize, existing authorization policies, provider webhook validation, queued work, normal attachment storage, and existing document/comment services. It records tests for critical permission, idempotency, size-limit, persistence, and retry paths. No new package or schema choice conflicts with the supplied instructions.

**Post-design gate: PASS.** The design keeps routes thin, puts cross-model work in commands, scopes collection and page access before reading/writing, uses transactions and row locks for append/reply operations, avoids rejecting based only on SPF/DKIM/DMARC, applies streamed size limits, and scopes stored originals to existing content permissions. No unjustified constitution violation is identified.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── inbound-email.md
└── tasks.md                 # Created by the separate tasks step
```

### Source Code (repository root)

```text
server/
├── commands/                # Address management, page filing/appending, reply handling
├── emails/templates/        # Filing confirmations and comment notification Reply-To headers
├── migrations/              # Address, delivery, source-message, and reply-token schema
├── models/                  # Collection email, delivery, source, and reply-token records
├── models/helpers/          # MIME-to-ProseMirror and email reply normalization
├── presenters/              # Permission-filtered address and delivery views
├── queues/tasks/            # Process inbound message, comment reply, and log cleanup
├── routes/api/              # Collection-email API plus public provider webhook endpoints
└── services/                # SES and Mailgun inbound adapters and shared message DTO

app/
├── models/                  # Collection email and delivery client models
├── scenes/Collection/       # Address instructions and manager controls/history
└── stores/                  # Address mutation and paginated delivery fetches

shared/
├── types/                   # Shared address, delivery status, and provider-check types
└── validations/             # Shared limits and user-facing validation schemas
```

**Structure Decision**: Extend the existing monorepo. Keep public inbound provider endpoints separate from authenticated collection settings RPCs, normalize both providers to a shared DTO, and put each cross-model workflow in a command invoked by a queue task. Reuse `documentCreator`/`DocumentHelper`, `Comment.createWithCtx`, attachment storage, existing presenters, and collection UI patterns where their normal authorization semantics fit. Use dedicated commands for inbound operations whose approved permissions intentionally differ from interactive create/edit routes.

## Complexity Tracking

No constitution violations require justification.
