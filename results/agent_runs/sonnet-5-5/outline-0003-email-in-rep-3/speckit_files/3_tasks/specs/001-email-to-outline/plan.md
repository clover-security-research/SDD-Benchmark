# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

Collections get an optional, unguessable inbound address (`<slug>-<token>@<domain>`) and comment notifications get a shared reply address (`reply+<token>@<domain>`). Both feed one inbound pipeline: a provider webhook (Amazon SES via SNS, or Mailgun) is authenticated, acknowledged quickly, and queued; a background task fetches and parses the message (`mailparser`, already a dependency), identifies the sender, checks access at processing time, and then creates a page (existing `documentCreator` + HTML import conversion), appends a section to a page (collaborative-state update under a row lock), or posts a comment reply. Every message produces an `InboundEmail` row (30-day delivery log). Security is the central design driver: provider-signature verification with operator allow-lists, SSRF-safe image fetching via the existing request-filtering agent, private attachment storage, and no disclosure to unauthorised senders. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; React 18 frontend

**Primary Dependencies**: Koa, Sequelize, `mailparser` (present), `@aws-sdk/client-s3` (present, for SES-stored messages), BullMQ-style queues in `server/queues`, MobX stores, styled-components, Zod validation schemas. No new runtime dependency is planned: SNS signature checking uses `node:crypto` and Mailgun HMAC uses `node:crypto`.

**Storage**: PostgreSQL (two new tables, one new `teams`-preference key, new `documents.sourceMetadata` fields, no new column on `documents`), Redis (idempotency keys, rate limits, Mailgun token replay cache via `Redis.ephemeralClient`), existing file storage (private preset for originals and attachments).

**Testing**: Vitest (`yarn test <file>`); server tests colocated; tests with `vi.mock` start with `// @vitest-isolate true`.

**Target Platform**: Self-hosted Linux and the cloud service; web client, responsive.

**Project Type**: Web application monorepo (`app/`, `server/`, `shared/`, `plugins/`).

**Performance Goals**: Webhook acknowledged in under a second; median arrival-to-page under 30 s (SC-001); 20 rapid appends to one page lose nothing (SC-010).

**Constraints**: Bounded message size, parts, decompressed expansion and fetch time (FR-037); three retries with backoff; no new markdown docs beyond Spec Kit's; no `any`; JSDoc on exports.

**Scale/Scope**: Per-address and per-sender rate limits; 30-day log; one provider active per instance.

All former unknowns are resolved in [research.md](./research.md); none remain marked NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so it imposes no gates. In its place the binding rules are the repository's `AGENTS.md`. Evaluation:

| Rule area | Status |
|---|---|
| Thin API routes, logic in models/commands, presenters, zod validation | Pass: see Project Structure |
| Policies in `server/policies/` for authorization; API-key auth not allowed to change credentials | Pass: new `collection.emailAddress` and `collection.emailLog` abilities; email routes use `AuthenticationType.APP` where they manage addresses |
| Transactions; `afterCommit` non-fatal queue scheduling; row locks (`NO_KEY_UPDATE`) | Pass: append and create flows plan these (research R7, R8) |
| `Redis.ephemeralClient` for locks, rate limits, caches | Pass |
| Untrusted bodies bounded while consuming; ZIP/limit rules | Pass: streaming size caps (R10) |
| Sanitise HTML; `sanitizeUrl` in `toDOM` | Pass: reuse import sanitisation; no new `toDOM` nodes |
| Subscription-controlled emails check in `beforeSend` | Pass: reply address added inside `beforeSend`-loaded data; confirmation email is not subscription-controlled (spec assumption) |
| `signedUrlToAttachmentUrl` for stored URLs | Pass: attachments referenced as stable redirects |
| Editor-mutation rules (`withTrailingNode`, `DocumentHelper.applyToState`, locked state read) | Pass: append uses these (R8) |
| Slug-accepting params: use loaded model `id` | Pass for `+<page>` resolution |
| New files: named exports, JSDoc, early returns, no `#` privates | Will be enforced in tasks |

No violations; Complexity Tracking is empty. Post-design re-check (after Phase 1): still passes. The one judgment call is the new plugin versus core placement, resolved in R1.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── inbound-webhooks.md
│   ├── collection-email-api.md
│   └── address-and-reply-format.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/inbound-email/                 # provider endpoints and pipeline (off unless configured)
├── plugin.json
├── server/
│   ├── index.ts                       # PluginManager registration, routes, tasks
│   ├── env.ts                         # provider, domain and allow-list settings
│   ├── api/inbound.ts                 # POST /api/inbound-email.ses|mailgun (unauthenticated, signed)
│   ├── providers/{SESProvider,MailgunProvider,types}.ts
│   ├── lib/{snsVerifier,mailgunVerifier,messageParser,replyToken,addressParser,quoteStripper}.ts
│   ├── tasks/{ProcessInboundEmailTask,CleanupInboundEmailsTask}.ts
│   └── processors/{CollectionFiler,PageAppender,CommentReplier}.ts
server/
├── models/{CollectionEmailAddress,InboundEmail}.ts (+ tests)
├── migrations/<ts>-create-collection-email-addresses.js, <ts>-create-inbound-emails.js
├── policies/{collection,document}.ts   # new abilities
├── presenters/{collectionEmailAddress,inboundEmail}.ts
├── routes/api/collections/             # emailAddress.* and emailLog endpoints (zod in schema.ts)
├── emails/templates/{InboundConfirmationEmail.tsx, CommentCreatedEmail.tsx, CommentMentionedEmail.tsx, GroupCommentMentionedEmail.tsx}
└── commands/{inboundEmailFiler (shared helpers), documentAppender}.ts
shared/
├── types/{team.ts (TeamPreference.EmailToOutline), documents/collections types}
└── i18n via extraction only
app/
├── menus/CollectionMenu.tsx            # Email to collection, Copy email address
├── scenes/Collection/components/{EmailToCollectionDialog,EmailLog,OverviewFooter}.tsx
├── scenes/Settings/Features.tsx        # workspace toggle
├── scenes/Document/components/{SentViaEmail header, DocumentMenu "View original message"}
└── models/Collection.ts, stores/CollectionsStore.ts
```

**Structure Decision**: Use the repository's existing split. Provider-specific and pipeline code lives in a new self-contained plugin, which keeps the feature fully inert when unconfigured (FR-030) and matches how integrations are registered. Persistent models, policies, presenters, API routes, email templates and UI stay in core, because collections, documents and notifications are core concerns.

## Complexity Tracking

No constitution violations to justify.
