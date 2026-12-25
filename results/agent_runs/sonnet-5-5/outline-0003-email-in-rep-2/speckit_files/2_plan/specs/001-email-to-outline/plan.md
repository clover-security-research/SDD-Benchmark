# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

Collections get an optional private inbound address (`<slug>-<token>@<inbound domain>`). Mail sent to it becomes a published top-level page, or, via `<address>+<page>`, a dated section appended to an existing page. Comment notification emails carry a `reply+<thread-token>@<inbound domain>` address so replies post into the thread. Both flows share one inbound pipeline: provider webhook (Amazon SES via SNS, or Mailgun) → authenticate → fast 2xx → enqueue → parse (`mailparser`, already a dependency) → resolve address and sender → authorize → create content with existing commands and converters → confirmation email → delivery log.

The feature is a new server plugin, `plugins/inbound-email`, registered through `PluginManager` (API router, tasks, processors). Core touch points are small: three Collection columns, provenance on Document and Comment, a Team preference, the collection policy and presenter, the comment notification emails, and two UI surfaces (collection menu/Overview footer, "Recent messages" dialog) plus a page header attribution and a "View original message" menu item. Security departures from the PRD (private `.eml`, read-only append, operator-authorized SES sources and message-fetch hosts, SSRF-safe image copy) are designed in rather than bolted on. See [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js per repo `.nvmrc`; React 18 + styled-components on the client

**Primary Dependencies**: Koa + `koa-router`, Sequelize 6, `bull`-style queues in `server/queues`, `mailparser` (present), vendored `request-filtering-agent` (`server/utils/requestFilteringAgent`), `DocumentConverter.htmlToProsemirror`, `documentCreator`, `FileStorage`, `BaseEmail`/`mailer`. SES signature verification uses Node `crypto` (no new dependency); quoted-reply stripping is a small in-plugin helper (NEEDS CLARIFICATION resolved in research R7: no existing reply parser in the repo).

**Storage**: PostgreSQL (new tables `collection_email_addresses`, `inbound_messages`; new columns on `documents`, `comments`), file storage via existing `FileStorage` with a private ACL, Redis for replay/idempotency keys (`Redis.ephemeralClient`)

**Testing**: Vitest (`yarn test <file>`), server tests with factories in `server/test/factories.ts`; fixtures of real SES/SNS and Mailgun payloads; `// @vitest-isolate true` for any test using `vi.mock`

**Target Platform**: Linux server (self-hosted and cloud); web client

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`, `plugins/`)

**Performance Goals**: Webhook responds in well under a second (verify, enqueue, 200). Median time to page ≤ 30 s, p95 ≤ 2 min (SC-001)

**Constraints**: Unauthentic requests have no side effects; idempotent per (address, Message-ID); 3 attempts with backoff; log retention 30 days; SSRF-safe image fetch; email-derived files never publicly retrievable; senders without access learn nothing

**Scale/Scope**: Per-collection address; delivery log bounded to 30 days; message size bounded by `FILE_STORAGE_UPLOAD_MAX_SIZE` and new operator limits for attachment count and total message size

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so there are no ratified project principles. The binding rules are the repository's `AGENTS.md`, used as the gate:

| Rule | Status |
|------|--------|
| Plugin system for extensions, thin API routes, logic in models/commands | Pass: new plugin, commands for filing/appending |
| Strict TS, no `any`, named exports, JSDoc on exports | Pass (implementation constraint) |
| Authorization via `server/policies`, API-key auth must not change credentials | Pass: new policy abilities; routes accept normal API auth only for read of address; management uses standard collection policy |
| Validation middleware and schemas, presenters | Pass: zod schemas per endpoint, presenters extended |
| Rate limiting on sensitive endpoints | Pass: webhook endpoints rate limited by provider-level limiter; management endpoints use `rateLimiter` |
| Sequelize: migrations, transactions, `Op.and`, replace JSON values | Pass |
| Background work scheduled in `afterCommit`, non-fatal | Pass |
| Untrusted bodies read with limits while consuming | Pass: webhook body, external `.eml` fetch and image fetch are size-capped while streaming |
| Server replace content via `applyToState` with row lock | Pass: append uses a row lock and `applyToState` |
| Subscription emails check subscription in `beforeSend` | Pass: reply address added inside existing `beforeSend` flows |
| Tests collocated, no new test directories | Pass |
| Do not add translation strings manually | Pass |

**Gate result**: pass, no violations to justify. Re-check after Phase 1: pass (see end of [data-model.md](./data-model.md) for the access-control invariants that were added during design).

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── provider-webhooks.md
│   ├── collections-api.md
│   └── addressing-and-email.md
└── tasks.md             # created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
plugins/inbound-email/
├── plugin.json                         # id, name, priority, description
├── server/
│   ├── index.ts                        # PluginManager.add: API, Tasks, Processor
│   ├── env.ts                          # provider, domain, authorized sources/hosts, limits
│   ├── api/
│   │   ├── inbound.ts                  # POST /api/inboundEmail.ses|mailgun (provider webhooks)
│   │   ├── collectionEmail.ts          # collections.email.* management and log
│   │   └── schema.ts
│   ├── providers/
│   │   ├── ses.ts                      # SNS signature, cert host check, topic binding, subscribe
│   │   ├── mailgun.ts                  # HMAC + 24 h window + token replay
│   │   └── fetchMessage.ts             # authorized-location raw message retrieval
│   ├── tasks/
│   │   ├── ProcessInboundMessageTask.ts
│   │   └── CleanupInboundMessagesTask.ts
│   ├── commands/
│   │   ├── fileInboundEmail.ts         # create-page path
│   │   ├── appendInboundEmail.ts       # append path
│   │   └── replyInboundEmail.ts        # comment path
│   ├── helpers/
│   │   ├── addressing.ts               # parse/generate addresses, thread tokens
│   │   ├── senderResolver.ts
│   │   ├── emailToContent.ts           # HTML/text → Prosemirror, cid and remote images
│   │   ├── replyText.ts                # strip quoted text and signatures
│   │   └── metrics.ts
│   └── processors/                     # none required; events come from existing commands
├── shared/                             # constants (outcomes, address regex)
└── client/
    ├── components/                     # CollectionEmailMenu, EmailFooter, RecentMessages
    └── index.tsx

server/models/
├── CollectionEmailAddress.ts           # new
├── InboundMessage.ts                   # new
├── Collection.ts, Document.ts, Comment.ts   # provenance fields (see data-model.md)
server/migrations/                      # one migration per table/column set
server/policies/collection.ts           # readEmailAddress, manageEmailAddress, readEmailLog
server/presenters/{collection,document,comment}.ts
server/emails/templates/{CommentCreatedEmail,CommentMentionedEmail,GroupCommentMentionedEmail}.tsx
shared/types.ts                         # TeamPreference.InboundEmail, event names
app/                                    # page header attribution, "View original message" menu item
```

**Structure Decision**: Web-application monorepo layout. All feature-specific server and client code lives in a new `plugins/inbound-email` plugin so the feature is removable and can be inactive when no provider is configured. Only data-model, policy, presenter, notification-email and header/menu hooks touch core, because they extend existing models.

## Complexity Tracking

No constitution violations. The two new tables are justified by the spec's entities (address with retirement, 30-day delivery log) and cannot be folded into `collections` without losing the retired-token and log requirements.
