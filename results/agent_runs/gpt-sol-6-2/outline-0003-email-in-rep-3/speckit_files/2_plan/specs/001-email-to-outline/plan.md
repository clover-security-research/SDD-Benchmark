# Implementation Plan: Email to Outline

**Feature**: `001-email-to-outline` | **Checkout**: detached at `a172a1775` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

## Summary

Accept authenticated SES or Mailgun deliveries and process them asynchronously into published pages, appended sections or comment replies. Reuse Outline’s document conversion, collaboration, policies and notifications. Add collection address management, recent delivery history, protected originals and assets, durable processing, and workspace rollout controls.

## Technical Context

| Area | Choice |
|---|---|
| Language and runtime | TypeScript and the Node versions supported by package.json |
| Server and client | Koa RPC, Sequelize, Bull/Redis, React, MobX, styled-components and existing i18n extraction |
| Content and storage | PostgreSQL, private Outline file storage, ProseMirror, Yjs, existing HTML/.eml converter and bounded MIME parsing |
| Testing | Collocated Vitest tests, PostgreSQL and Redis integration fixtures, provider request fixtures and signed-in browser/mobile acceptance |
| Target | Cloud and self-hosted Outline with a single configured provider and inbound domain per instance |
| Performance | Median receipt-to-publication under 30 seconds, with bounded parsing and retrieval, indexed history and low-cardinality metrics |
| Scope | Three inbound effects, one live address per collection, 30-day manager history, up to four processing attempts and an independent confirmation lifecycle |

## Constitution Check

**Before research:** The constitution is an unratified template with no project-specific gates. Apply repository conventions and specification acceptance criteria. Use existing stack, authorization middleware and policies, transactional writes, approved storage and bounded reads, and collocated validation.

**After design:** Pass. Existing application boundaries are preserved. New persistence covers durable receipt and deduplication, routing, page-bound assets and the independent confirmation lifecycle. Tests cover transaction and permission races, retry recovery, provider boundaries and user-facing contracts. No constitution exceptions require tracking.

## Project Structure

```text
specs/001-email-to-outline/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── inbound-email.md

app/
├── hooks/useCollectionMenuAction.tsx
├── models/ and stores/                # collection settings and manager history
└── scenes/{Collection,Document,Settings}/
server/
├── routes/api/{collections,teams,comments,attachments}/
├── routes/                           # dedicated inbound provider route
├── models/ and migrations/
├── policies/ and presenters/
├── commands/ and converters/
├── queues/{processors,tasks}/
├── emails/templates/
└── storage/files/
shared/
└── types/ and constants/              # shared preferences and presentation types
```

**Structure decision:** Add server-only provider adapters and inbound processing utilities alongside existing server utilities. Use RPC model/presenter/store patterns for management and shared types for settings. Route all content writes through existing commands or narrowly factored transactional helpers. No standalone service is required.

## Design and implementation boundaries

1. **Availability and routing (FR-001–002, 011, 014).** Layer validated instance configuration, server-only cloud TeamFlag eligibility, and default-on TeamPreference. Add a collection management ability for current collection managers and workspace admins. Present active address to authorized readers in the collection menu and Overview footer. Expose history independently of active address. Keep revoked aliases resolvable for history. Stage design partner access for January 18, 2027, appends/history for February 12, freeze for March 12 and 1.15 GA for April 6, subject to rollout decisions.
2. **Provider receipt and recovery (FR-007, 012–013).** Follow the [provider contract](contracts/inbound-email.md). Validate provider authenticity before acknowledgment, durably persist bounded input and unique transport receipt, and use the final message/destination effect key to dedupe across provider retries. Fast-enqueue after commit, recover due receipts and leases on startup and periodically, and reserve cron for cleanup. A failed enqueue cannot discard accepted input. Use three retries after the initial attempt, starting at 5 seconds and doubling. Keep distinct terminal outcomes for policy drops and processing failures.
3. **Commit-time access (FR-006–010, 014).** Resolve the exact, case-insensitive From to a unique active account in the routed workspace after verifying mailbox entitlement. Serialize workspace setting changes and address revocation with inbound commits using shared row locks on Team and route records and conflicting locks on writers. Serialize changes to other authorization inputs through the same workspace barrier where they cannot be covered by locked rows, including membership changes and account suspension. Lock and reload the target and thread where relevant. Reevaluate policies in the transaction after staging content, and use canonical model IDs for writes.
4. **Filing, append and assets (FR-003–006, 008–009).** Use DocumentConverter, documentCreator and existing file storage. File as sender when allowed, otherwise as the currently authorized enabling manager, preserving actual sender attribution and activity. Append to a readable published same-workspace document after verifying addressed collection read access. For ineligible suffixes use the base address flow. Derive the preceding paragraph and append under a document row lock. Use trailing-node normalization and DocumentHelper.applyToState with the existing collaborative update broadcast. Record assets, source link, event and effect in the transaction. An explicit document-bound attachment scope takes precedence over workspace visibility in existing attachment routes. Stream authorized content with private/no-store headers without issuing direct storage links. Cover copying, previews, shares, exports and signed-in mobile rendering.
5. **Replies (FR-010).** Add a thread Reply-To to CommentCreatedEmail, CommentMentionedEmail and GroupCommentMentionedEmail when eligible, preserving existing Message-ID and References. Resolve and lock the live root, check document visibility and comment permission, and extract the reply without quoted text or signature. Unresolve only as part of an authorized nonempty reply under the actual sender. Use Comment.createWithCtx and normal asynchronous comment notifications.
6. **Confirmation and observability (FR-009, 011, 015).** Dispatch one independent confirmation intent per successful collection effect after reauthorizing access. Include the actual page title, link and the previous paragraph for appends when present. Keep failure visible without changing the filing outcome. Log request and message identifiers without raw body, address tokens or credentials. Audit address lifecycle, annotate ordinary content events with email source and sender, and emit per-provider counts, bounded reason tags and a receipt-to-commit latency distribution. Track live-address adoption, email reply share and unique final-failure rates against SC-001–005. Validate first-attempt flows against SC-006.

FR-016 is reflected in the three effects and interface surface above. [Research decisions](research.md) · [Data model](data-model.md) · [Validation guide](quickstart.md)
