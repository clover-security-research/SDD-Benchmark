# Implementation Plan: Email to Outline

**Feature** `001-email-to-outline` · **Checkout** detached HEAD · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Accept authenticated SES or Mailgun deliveries into a durable inbox and route verified workspace senders to collection filing, collaborative append, or comment reply. Use Outline's existing content conversion, commands, policies, storage, activity and notifications. Expose collection address controls, reader instructions, delivery history and page-scoped originals in the existing web app.

## Technical Context

| Area | Approach |
| --- | --- |
| Runtime | Repository-supported Node.js and TypeScript, Yarn, Koa RPC and provider HTTP routes |
| Application | React, MobX, styled-components, existing presenters and permission-aware actions |
| Storage | Sequelize/PostgreSQL for routing, inbox, contributions and confirmation state. Existing private S3 or local file storage for bounded MIME and assets. Redis-backed workers and cron |
| Editions | Cloud rollout enrollment and workspace preference. Self-hosted opt-in through valid provider/domain configuration and workspace preference |
| Verification | Targeted Vitest suites with PostgreSQL, Redis, fake provider transport and mail sink. Browser and live provider walkthroughs |
| Performance | Median receipt-to-page visibility under 30 seconds. Bound all downloads, parsing and history pagination. Track terminal failure rate below 1% |
| Scope | Workspace collection addresses and comment threads. Follow the spec's January beta, February append/history, March freeze and April GA milestones |

## Constitution Check

The constitution file is an unfilled template. Pre-design and post-design checks therefore use the repository's concrete conventions. Both pass for the proposed design.

- Keep Koa endpoints thin. Validate input and use existing authorization, command and presenter layers.
- Use transactional Sequelize writes, targeted row locks and existing collaboration normalization. Schedule post-commit work through existing workers with durable recovery.
- Use existing private storage with explicit page authorization and separate trusted provider and image source policies.
- Keep tests collocated. Use existing TypeScript, Yarn and localization conventions and add no new application tier.

## Project Structure

| Area | Repository locations |
| --- | --- |
| Provider receipt and configuration | `server/routes/`, `server/env.ts`, bounded provider adapters under `server/` |
| Data, transactions and delivery | `server/models/`, `server/migrations/`, `server/commands/`, `server/queues/tasks/`, `server/storage/files/` |
| Authorization and RPC | `server/policies/`, `server/routes/api/collections/`, `server/routes/api/comments/`, `server/routes/api/attachments/`, `server/presenters/` |
| Conversion and notification | `server/models/helpers/HTMLHelper.ts`, `server/models/helpers/DocumentHelper.tsx`, `server/queues/processors/NotificationsProcessor.ts`, `server/emails/templates/` |
| Web and mobile-width UI | `app/scenes/Collection/components/`, `app/actions/definitions/`, `app/scenes/Settings/`, document header and preview surfaces, `app/stores/` |
| Operator instructions | Extend existing `docs/SERVICES.md` and `.env.sample` during implementation |

## Implementation design

1. **Ingress and lifecycle (FR-001–003, FR-013–015).** Resolve recipient by the authenticated envelope and configured domain. Preserve token tombstones for late deliveries. Record a bounded private message or approved scoped storage reference, routing metadata and a unique delivery key before acknowledgment. Queue by delivery ID after commit. Sweep durable unscheduled work and reconcile expired worker leases. Validate provider identity and independently establish the mailbox identity before any write. Check provider/domain settings, workspace flag, address generation, account status and current policies again at the content write boundary. Serialize lifecycle changes and dependent writes on workspace and route rows in a consistent lock order.
2. **Filing and assets (FR-004–007).** Use existing HTML import conversion and a plain-text fallback. Stage files under attempt-owned private keys with cleanup, then promote references in the same database transaction as the content. Reuse the document creator for top-level publication and use the enabling manager only when the sender lacks create permission and the manager remains eligible. Store sender separately for attribution. Authorize every original or email asset read via current authenticated page policy.
3. **Append (FR-008–009).** Apply workspace-scoped slug or URL-ID resolution and authorize the sender against both resources. Treat an unreadable or missing destination uniformly as filing. Append through a narrow read-authorized ingestion command using existing document update primitives and an atomic collaborative-state mutation. Preserve active editor changes, live updates and the preceding paragraph snapshot.
4. **Reply (FR-010–011).** Add stable opaque thread routing in all comment-created, reply and comment-mention templates. Preserve existing threading headers. Clean quoted history and signatures before mutation. Check current commenting rules and reopen under the same transaction as normal comment creation. Preserve normal subscriber behavior.
5. **History, confirmation and rollout (FR-002, FR-009, FR-012, FR-015–016).** Present history through manager-only RPC with a separate destination policy check. Record content and one confirmation intent atomically. Recheck access at transmission, use the account mailbox, and handle ambiguous submission without a second send. Emit ordinary activity and audit events with email source metadata and aggregate receipt, latency, success and drop metrics. Apply a 30-day history purge independently of originals and deduplication.

## Design artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Quickstart validation](quickstart.md)
