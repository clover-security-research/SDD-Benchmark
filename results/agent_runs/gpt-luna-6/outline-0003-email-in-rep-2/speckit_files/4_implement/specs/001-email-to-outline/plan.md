# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

Add inbound email capture for collections and email replies to comment notifications. Cryptographically verified Mailgun and Amazon SES deliveries enter a dedicated inbound route, are recorded for idempotency and audit, then processed by background tasks using the existing MIME parser and Outline document, comment, attachment, permission, and mail systems. Persist collection email endpoints and 30-day delivery outcomes, expose collection management and workspace controls through the existing RPC API, and surface addresses and delivery history in the collection and admin interfaces.

## Technical Context

**Language/Version**: TypeScript on the repository's supported Node.js runtime; React with TypeScript for the web client.

**Primary Dependencies**: Koa RPC routes, Sequelize, PostgreSQL, Redis-backed task queues, `mailparser` (already installed), Nodemailer (outbound, already installed), ProseMirror conversion helpers, and existing file storage and private-network-aware fetch utilities. No new dependency is planned.

**Storage**: PostgreSQL for collection email endpoints, inbound delivery records, team-level enablement, and references to created documents/comments; existing attachment/file storage for MIME source, mail attachments, and copied images; Redis-backed queues for asynchronous processing.

**Testing**: Vitest, with focused tests collocated with routes, commands, models, converters, tasks, and app components. Extend existing API/model test patterns; do not create test directories.

**Target Platform**: Outline's self-hosted and cloud deployments; Node.js/Koa server and responsive React client. Inbound provider webhooks require a publicly reachable configured endpoint.

**Project Type**: Full-stack monorepo web application.

**Performance Goals**: Meet the specification's median receive-to-result time below 30 seconds, fewer than 1% failed deliveries to valid enabled addresses, and at least 95% successful filing of eligible body content and in-limit attachments. Acknowledge provider requests after durable delivery registration and enqueueing, then process messages asynchronously.

**Constraints**: Verify Mailgun signatures and SES/SNS authenticity; use the SES envelope recipient rather than the message `To` header; cap request and raw-message sizes before parsing; isolate failures per delivery; deduplicate provider retries; keep attachment/image retrieval bounded and subject to `ALLOWED_PRIVATE_IP_ADDRESSES`; do not allow email ingestion to grant collection, document, or comment permissions; preserve page/collection ACLs for content and original messages; retain delivery records for 30 days.

**Scale/Scope**: One current email endpoint per enabled collection, provider retries treated as at-least-once delivery, one delivery log covering the most recent 30 days, and workspace-wide enable/disable. Throughput capacity is deployment-specific and will be monitored against the 30-second processing objective.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only unfilled template placeholders and sets no project-specific gates. The supplied repository instructions govern this plan.

| Gate | Status | Evidence |
|---|---|---|
| Reuse current languages, frameworks, and project structure | PASS | TypeScript, React, Koa RPC, Sequelize, PostgreSQL, Redis queues, and existing file storage are used. |
| Preserve authorization and confidentiality | PASS | Resolve an active sender in the addressed workspace, check collection/page visibility, and use a dedicated ingestion path without broadening normal permissions. |
| Durable and idempotent message processing | PASS | Persist delivery records and dedupe keys before queueing; atomically claim/process deliveries and retain outcomes for 30 days. |
| Secure parsing and external fetches | PASS | Authenticate provider callbacks, bound raw input, parse with existing `mailparser`, and route image fetches through existing outbound access policy. |
| No avoidable dependencies or unrelated scope | PASS | Existing mail, MIME, conversion, task, model, and UI patterns cover the design; no package addition or out-of-scope email mode is proposed. |

No constitution violations require justification.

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
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
server/
├── routes/api/                 # Authenticated collection/team RPC endpoints and provider ingress routes
├── commands/                   # Email endpoint management and trusted inbound content operations
├── models/                     # Collection endpoint and inbound delivery records
├── migrations/                 # Endpoint, delivery, and team enablement schema
├── queues/tasks/               # Inbound message processing and delivery-log cleanup
├── converters/                 # MIME/body conversion and inline-image handling
├── emails/templates/           # Capture confirmation and reply-capable comment notifications
└── policies/                    # Collection manager/admin and sender access checks
app/
├── scenes/Collection/           # Visible address, manager controls, and delivery history
├── scenes/Settings/             # Workspace email enablement control
├── models/                      # Collection/team observable fields
└── stores/                      # Collection/team RPC state
shared/
└── types/                       # Shared enums and response types, where required
docs/                            # Self-hosted SES and Mailgun setup guide updates
```

**Structure Decision**: Implement within the existing full-stack monorepo. Follow named RPC route and schema conventions under `server/routes/api`, keep business rules in commands and models, add persistence through Sequelize models/migrations, process inbound messages through Redis-backed tasks, and use current client stores/presenters and collection/settings scenes. Update an existing deployment/setup document in `docs/`; do not create a new repository-level Markdown document as part of this planning step.

## Phase 0: Research

See [research.md](research.md). Repository inspection and provider documentation resolved the implementation choices; no `NEEDS CLARIFICATION` items remain.

## Phase 1: Design & Contracts

- [Data model](data-model.md): collection endpoint generations, inbound delivery lifecycle and retention, team enablement, and links to existing documents/comments/attachments.
- [Inbound and RPC contracts](contracts/inbound-email.md): Mailgun and SES ingress, collection address management/log APIs, workspace control, and notification reply behavior.
- [Quickstart](quickstart.md): focused validation steps for capture, append, replies, access control, provider setup, idempotency, and retention.

## Constitution Check (post-design)

| Gate | Status | Design evidence |
|---|---|---|
| Authorization is applied before content access or mutation | PASS | The delivery worker matches a non-suspended user within the endpoint's workspace; collection/page/comment policies are checked before the trusted ingestion command mutates content. |
| Email-created content inherits destination access | PASS | Pages, append sections, comment replies, source messages, and attachments remain attached to the destination's normal access boundary; ingestion does not grant share or edit rights. |
| Retried operations do not duplicate content | PASS | Unique delivery idempotency keys and a locked delivery state transition guard page/append/comment creation. |
| External inputs and fetches are bounded | PASS | Provider verification, MIME size limits, per-attachment limits, safe image retrieval, and failure isolation are part of the contract. |
| Project conventions and scope are respected | PASS | Existing RPC validation, presenters, commands, policies, queue tasks, migrations, Vitest, and app stores are used. |

No post-design gate failures remain. Complexity is limited to the provider ingress adapters, endpoint/delivery persistence, and the distinct trusted ingestion path required to support view-only senders without granting their accounts additional privileges.
