# Implementation Plan: Email to Outline

**Branch** `001-email-to-outline` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Accept authenticated SES or Mailgun receipts asynchronously. Resolve a collection address or conversation, check the actual sender’s current rights and publish through Outline commands. Keep page contributions private under the destination’s evolving permissions.

## Technical Context

- **Language and platform** — Strict TypeScript 7, Node 24.22.3+ within 24.x, Outline cloud and self-hosted web, responsive mobile client.
- **Dependencies** — Koa 3, Sequelize 6, Bull 4, mailparser, AWS S3 SDK, React 19, MobX, styled-components, ProseMirror and Y.js.
- **Storage** — PostgreSQL for authoritative state, Redis for jobs and ephemeral throttles, private Outline file storage for bytes.
- **Testing** — Collocated Vitest, real PostgreSQL concurrency cases, mocked provider and SMTP boundaries, browser and device acceptance.
- **Scale and constraints** — One job per envelope recipient, bounded streams and worker concurrency, indexed 30-day history. Target median receipt to publication below 30 seconds and fewer than 1% terminal failures for distinct valid-address messages.

## Constitution Check

Pre-design pass. The constitution contains only unratified placeholders. Apply repository instructions for typed commands, policy checks, transaction safety, private data and focused tests. The requested Spec Kit documents have an explicit Markdown exception.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [Data model](data-model.md) · [Provider contract](contracts/providers.md) · [Application contract](contracts/application.md) · [Validation guide](quickstart.md)

### Source Code (repository root)

- shared/types.ts and server/env.ts define preferences, event types and validated configuration. server/models, server/migrations, server/policies and server/presenters own persisted state and visibility.
- server/routes/index.ts mounts provider handlers. server/routes/api owns authenticated RPCs. server/queues/tasks handles retrieval, processing, confirmation and cleanup. server/commands owns mutations. server/converters and server/storage handle content and private files.
- server/emails/templates and server/queues/processors integrate notifications, activity and WebSocket updates. app/stores, app/scenes/Settings, app/menus/CollectionMenu.tsx and app/scenes/Collection/components/Overview.tsx expose settings and intake. Add mobile original actions and attribution in app/scenes/Document.

## Delivery design

1. **Availability and control (FR-001–005)**. Deploy additive migrations via Sequelize CLI before workers and web. Combine cloud eligibility or complete self-host configuration with a default-on TeamPreference. Start with zero addresses. Enforce management and read policies separately. Invalidate MobX address data on settings, membership and rotation events.
2. **Ingestion (FR-017–023)**. Authenticate, stage and commit receipts before acknowledging. Dispatch afterCommit non-fatally with a periodic pending-row sweep. Retrieve and parse outside locks. Record trusted verdicts independently of acceptance. Recheck availability, address version, active identity and fresh permissions in the mutation transaction. Serialize switch and address changes with publication using shared configuration locks and exclusive writes. Redact logs.
3. **Capture (FR-006–011)**. Prefer sanitized HTML through Outline’s import schema, otherwise escape plain text. Preserve tables, lists, links and prefixes. Replace CID and copied images in place, then add eligible file blocks. Publish via documentCreator with no parent and inherited privacy. Persist sender credit, actor, event and original together. Deny alternate asset routes including cached previews and public unfurls.
4. **Replies (FR-015–016)**. Generate root tokens atomically on notification demand independent of collection intake. Preserve BaseEmail threading. Lock and recheck live root and document, authorize commenting, strip history and signatures, reopen and create in one transaction. Emit normal notifications with email origin.
5. **Append and receipts (FR-012–014)**. Resolve canonical document UUID from the case-sensitive suffix within the team. Under LOCK.NO_KEY_UPDATE of Document only, reload latest content and collaborative state. Capture the previous paragraph reference, append structured nodes, normalize with withTrailingNode and use DocumentHelper.applyToState. Reuse documentUpdater save, revision and live synchronization semantics. Test simultaneous edits and initialization. Never grant general update access. Send confirmation separately after commit.
6. **Release**. Gate cloud capture, management and replies to design partners on 2027-01-18. Enable appends and Recent messages on 2027-02-12, then general availability on 2027-04-06. Drop unsupported plus routes before rollout. Publish both operator walkthroughs with the release. Roll back via availability gates before draining jobs, retaining keys, existing content and protected file serving.

## Constitution Check after design

Pass. Narrow commands preserve ordinary policies. Durable recovery, bounded reads, current access checks and focused validation cover the repository gates. No unresolved clarifications.

## Complexity Tracking

No gate exceptions. Durable receipts and separate contribution lifetimes support retry recovery and privacy after history expires.
