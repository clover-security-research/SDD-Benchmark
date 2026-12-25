# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

Collections get an optional email address (`<slug>-<token>@<inbound domain>`). Mail sent to it becomes a published page, or with `+<page>` is appended to an existing page. Comment notification emails gain a `reply+<token>@<domain>` address so replies become thread comments. Inbound mail arrives through Amazon SES (SNS notifications, optional S3 for large messages) or Mailgun (signed webhooks, optional stored-message fetch).

Approach: a new first-party plugin `plugins/inbound-email` (server and client) registers the inbound API routes, a processor/task pipeline and settings UI through the existing `PluginManager` hooks. Core touch points are small: a `CollectionEmailAddress` model and `InboundEmail` log model, a `Document.sourceMetadata` extension for "via email" attribution, a team preference, policies, comment-notification reply addresses, a private attachment preset for the original message, and UI in the collection menu, Overview footer, collection settings and document header. Existing building blocks are reused: `DocumentConverter` (HTML import), `attachmentCreator`, `documentCreator`, comment creation logic, the SSRF-filtering `fetch` with `ALLOWED_PRIVATE_IP_ADDRESSES`, `mailparser`, `mailer`, `BaseEmail`, and cron cleanup tasks.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js (repo version), React 18 with MobX on the client

**Primary Dependencies**: Koa and `@koa/router`, Sequelize with PostgreSQL, Redis and Bull queues, `mailparser` (already present), `@aws-sdk/client-s3` (already present, used to fetch SES large messages), `zod`, styled-components. Node `crypto` for SNS and Mailgun signature verification, with no new SNS dependency. Reply quote/signature stripping: no such library exists in `package.json`, so a small in-repo helper is written (see research.md R6).

**Storage**: PostgreSQL (two new tables, one new column on `collections`-adjacent data, `sourceMetadata` JSONB extension), Redis (idempotency and replay keys, using `Redis.ephemeralClient`), file storage (private ACL for original messages, attachments)

**Testing**: Vitest (`yarn test <file>`), colocated `.test.ts` files, server tests with `// @vitest-isolate true` where `vi.mock` is used; the `verify-outline` skill for end-to-end checks

**Target Platform**: Self-hosted Linux/Docker and Outline cloud; web client including mobile

**Project Type**: Web application monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Median under 30 s from provider receipt to visible page (SC-001); webhook endpoints respond in well under the provider timeout by recording and enqueueing only (FR-026)

**Constraints**: Fewer than 1% Failed for valid mail (SC-002); no SSRF to private hosts unless operator-allowed (FR-008); original message privately stored with access-checked retrieval (FR-009); append must never alter existing content (FR-012); idempotent per Message-ID and address with up to 3 retries (FR-026)

**Scale/Scope**: Per-workspace volume in the tens to hundreds of messages per day; messages bounded by provider limits and a configurable max size; 30-day log retention

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no enforceable principles. The binding project rules in `AGENTS.md` are used as the gates instead:

| Gate (AGENTS.md) | Status | How the design satisfies it |
|---|---|---|
| Use existing stack and structure (Koa, Sequelize, plugins, MobX) | Pass | New plugin under `plugins/`, models in `server/models/`, policies in `server/policies/` |
| Thin API routes, logic in commands/models | Pass | Routes only verify, record, enqueue; logic lives in `InboundEmailProcessor` tasks and commands |
| Authorization via policies, verify before data access | Pass | New `collectionEmailAddress` and `inboundEmail` policies; sender access checked with `can()` at processing time (FR-015/016) |
| Validate input with schemas; rate limit sensitive endpoints | Pass | zod schemas per endpoint; `rateLimiter` on inbound endpoints |
| Transactions; afterCommit scheduling of background work, non-fatal | Pass | Queue enqueue from `afterCommit`; record row is created first for idempotency |
| Migrations via Sequelize CLI, indexes | Pass | Two migrations, unique and lookup indexes |
| Slug params resolve to canonical id for later queries | Pass | `+<page>` target resolved once, canonical `id` used thereafter (FR-011) |
| Replacing/adding to document content must keep collaborative state in sync | Pass | Append uses `DocumentHelper.applyToState` under a row lock, `withTrailingNode` normalization |
| Untrusted response/archive limits enforced while reading | Pass | Streaming size caps on large-message and linked-image fetches |
| Do not persist expiring signed URLs | Pass | Images are copied to attachments and stored as stable attachment URLs |
| Subscription-controlled email checks in `beforeSend` | Pass | Reply-address addition and confirmation emails re-check team setting and recipient in `beforeSend` |
| Redis ephemeral client for locks/caches | Pass | Replay tokens and idempotency locks use `Redis.ephemeralClient` |
| Sanitize logs, no secrets in errors | Pass | Provider keys never logged; message bodies are not logged |
| No new markdown files outside Spec Kit | Pass | Only Spec Kit documents under `specs/` |
| JSDoc, named exports, exports at top, tests collocated | Pass | Applied during implementation |

Result: no violations; Complexity Tracking is empty. Re-check after Phase 1: still passing (see end of research.md for the two items that were hardened during design).

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── inbound-endpoints.md   # provider-facing webhooks
│   ├── api.md                 # authenticated RPC endpoints
│   └── email-formats.md       # addresses, headers, confirmation emails
├── checklists/          # from earlier steps
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
plugins/inbound-email/
├── plugin.json
├── server/
│   ├── index.ts                      # PluginManager registration, gated on provider+domain
│   ├── env.ts                        # provider, domain, SES/Mailgun settings
│   ├── api/
│   │   ├── inbound.ts                # /api/inboundEmail.ses, .mailgun (unauthenticated, signature-verified)
│   │   ├── collectionEmails.ts       # info/enable/regenerate/disable/messages
│   │   └── schema.ts
│   ├── providers/
│   │   ├── SesProvider.ts            # SNS signature, cert host allow-list, subscription confirm, S3 fetch
│   │   └── MailgunProvider.ts        # signature, timestamp window, token replay, stored message fetch
│   ├── helpers/
│   │   ├── ParsedMessage.ts          # mailparser wrapper, automated-sender detection
│   │   ├── ReplyToken.ts             # HMAC thread token
│   │   ├── QuoteStripper.ts          # quoted text and signature removal
│   │   └── ImageCopier.ts            # linked/cid image copying via filtering fetch
│   ├── processors/
│   │   └── CollectionEmailProcessor.ts   # event hooks: team setting, collection delete/archive
│   ├── tasks/
│   │   ├── ProcessInboundEmailTask.ts    # main pipeline, retries
│   │   └── CleanupInboundEmailsTask.ts   # 30-day retention (cron)
│   ├── emails/
│   │   └── EmailFiledEmail.tsx           # confirmation (beforeSend re-checks)
│   └── presenters/
├── client/
│   ├── index.tsx                     # settings registration
│   └── components/                   # address panel, delivery log, copy controls
└── shared/                           # address format helpers shared with client

server/models/CollectionEmailAddress.ts
server/models/InboundEmail.ts
server/migrations/<ts>-create-collection-email-addresses.js
server/migrations/<ts>-create-inbound-emails.js
server/policies/collectionEmailAddress.ts, inboundEmail.ts
shared/types/attachments.ts            # SourceMetadata extension, AttachmentPreset.InboundEmail
shared/types/team.ts                   # TeamPreference.InboundEmail
server/models/helpers/AttachmentHelper.ts   # private preset, size limits
server/emails/templates/CommentCreatedEmail.tsx (+ Mentioned, Group mention)  # reply address
server/emails/templates/BaseEmail.tsx  # optional reply-address hook
app/menus/CollectionMenu.tsx, app/scenes/Collection/...  # copy address, Overview footer
app/components/DocumentMeta (or header)   # "Sent by <name> via email", "View original message"
app/scenes/Settings/Preferences.tsx    # workspace toggle
```

**Structure Decision**: Implement as a plugin to keep provider code and the unauthenticated surface isolated and optional (off unless configured), with the minimum required changes in core files for models, policies, shared types, email templates and UI. This matches the existing `plugins/slack` and `plugins/webhooks` layouts.

## Complexity Tracking

No constitution violations to justify.
