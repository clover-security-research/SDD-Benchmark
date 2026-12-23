# Implementation Plan: Email to Outline

**Branch**: 001-email-to-outline | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from /specs/001-email-to-outline/spec.md

## Summary

Add workspace-configurable inbound email for collection capture and comment replies. Collection addresses use unguessable local parts, with an optional plus-tag page identifier for appends. SES and Mailgun ingress adapters verify their provider-specific requests and normalize accepted messages into durable delivery records. A Bull worker processes MIME content, creates or appends published Outline documents, stores the original message and supported attachments with document-scoped access, and follows Outline’s normal comment authorization and notification paths for email replies. Collection settings expose address management and a 30-day delivery history.

PostgreSQL records are the source of truth for addresses, reply tokens, delivery outcomes, and idempotency. Redis/Bull schedules processing and retries. Existing MIME, document-conversion, storage, comment, and email-threading utilities are reused. The app-level workspace switch and deployment-level inbound configuration jointly gate the feature.

## Technical Context

**Language/Version**: TypeScript on Node.js 22, 24, or 26 per package engines; React with TypeScript.

**Primary Dependencies**: Koa RPC routes, Sequelize, PostgreSQL, Redis/Bull, React/MobX, ProseMirror/Yjs, mailparser, Nodemailer templates, existing file storage and filtered fetch utilities. No new dependency is expected for the initial design.

**Storage**: PostgreSQL for collection email addresses, comment reply tokens, and delivery history; configured attachment storage for original messages and files; S3 for SES raw-message handoff; Redis/Bull for asynchronous work and retries.

**Testing**: Vitest, with collocated model, command, route, presenter, and app tests. Use existing server test fixtures and provider webhook fixtures.

**Target Platform**: Outline cloud and self-hosted Koa web/worker services, PostgreSQL, and Redis; Amazon SES and Mailgun receiving configurations.

**Project Type**: Existing TypeScript monorepo web application with backend API and background workers.

**Performance Goals**: Median receipt-to-visible-content time below 30 seconds; provider webhooks acknowledge after durable acceptance; delivery history requests return only the most recent 30 days.

**Constraints**: Allow up to three retries after the initial processing attempt; enforce the workspace upload limit per attachment; bound and stream-limit webhook and image response bodies; idempotently process a Message-ID once per collection address; verify provider signatures and expected SES topic; enforce document-read authorization for email-origin attachments because existing private attachment redirects are workspace-wide. Copy private-network images only through the existing filtered fetch path with private-IP access enabled for this path and restricted by the configured allowlist, timeout, byte limits, and redirect validation.

**Scale/Scope**: Multiple addresses per workspace, at most one active address per collection, inbound volume handled asynchronously, 30-day delivery metadata, and original-message retention for as long as the resulting page remains available.

## Constitution Check

The repository constitution contains unresolved template placeholders and defines no actionable project principles. There are no constitution gates to fail. The supplied repository instructions do define applicable constraints: use existing TypeScript/React/Koa/Sequelize patterns, preserve authorization and access control, bound untrusted input, use transactions for multi-model operations, schedule transaction-dependent work after commit, and use Vitest with focused collocated tests. The design follows these constraints.

**Gate result (pre-research)**: PASS; no actionable constitution rules exist, and no repository-instruction conflict is identified.

## Project Structure

### Documentation (this feature)

~~~text
specs/001-email-to-outline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── collection-email-api.md
    └── inbound-provider-webhooks.md
~~~

### Source Code (repository root)

~~~text
server/
├── commands/
│   ├── collectionEmailAddressCreator.ts
│   ├── collectionEmailAddressUpdater.ts
│   ├── inboundEmailProcessor.ts
│   └── emailCommentReplier.ts
├── converters/
│   └── DocumentConverter.ts                 # reuse existing HTML conversion
├── emails/templates/
│   ├── EmailCaptureConfirmationEmail.tsx
│   └── comment notification templates       # reply-to threading integration
├── models/
│   ├── CollectionEmailAddress.ts
│   ├── EmailDelivery.ts
│   └── CommentEmailReplyToken.ts
├── queues/tasks/
│   ├── ProcessInboundEmailTask.ts
│   └── CleanupOldEmailDeliveriesTask.ts
├── routes/api/
│   ├── collections/                          # manage address and list history
│   ├── teams/                                # workspace intake setting
│   └── email/                                # bounded, provider-specific ingress
├── presenters/
│   ├── collectionEmailAddress.ts
│   └── emailDelivery.ts
└── migrations/                               # Sequelize schema and indexes

app/
├── components/Collection/                    # collection email controls
├── scenes/Collection/                        # address visibility and history
├── scenes/Settings/                           # workspace intake switch
├── models/                                   # client models
└── stores/                                   # collection/email history state

shared/
└── types/                                    # RPC payload and state types
~~~

**Structure Decision**: Extend the existing server model/command/route/presenter/task layers and React collection/settings surfaces. Keep provider parsing and signature verification at the API ingress boundary; put message mutation in context-aware commands and background tasks. Reuse DocumentConverter, DocumentHelper, ProsemirrorHelper, attachmentCreator, Comment.createWithCtx, and existing notification email templates instead of creating a parallel content or event system.

## Constitution Check (post-design)

The design preserves existing authorization policies for collection reads, collection management, document/comment access, and adds document-read authorization to email-origin attachments, whose current private redirect is workspace-wide. Cross-model content writes use a transaction and document row lock where appending to existing collaborative state. Provider acceptance is persisted before acknowledgment, background scheduling occurs after commit, and failures remain recoverable from persisted queued delivery records. Request bodies and downloads are bounded. Feature complexity is limited to two provider adapters, one inbound processing pipeline, and the persistence required for idempotency and delivery history.

**Gate result (post-design)**: PASS; no actionable constitution rule is violated. Repository security, type-safety, persistence, and test conventions are accounted for.

## Complexity Tracking

No constitution violations or additional architectural projects require justification.
