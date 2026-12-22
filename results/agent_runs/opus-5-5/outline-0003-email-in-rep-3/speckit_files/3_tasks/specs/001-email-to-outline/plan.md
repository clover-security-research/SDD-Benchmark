# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Collections get an inbound address (`<slug>-<token>@<INBOUND_EMAIL_DOMAIN>`) that turns received mail into a published page, or appends it to a page in the same collection via `+<page>`. Comment notifications carry an HMAC-derived `reply+<token>` address so replies become thread comments. Managers get a 30-day delivery log. Mail arrives through Amazon SES (SNS + S3) or Mailgun (`store()` + notify).

Technical approach (details in [research.md](./research.md)):

- Two new Sequelize models in core: `CollectionEmailAddress` and `InboundEmail` (delivery log + idempotency record). New `AttachmentPreset.EmailMessage` that is always private. Optional `sourceMetadata.email` on documents and revisions.
- A new plugin `plugins/inbound-email/` provides provider env, two unauthenticated webhook endpoints with strict trust checks (SNS signature + host/topic allow-lists, Mailgun HMAC + 24 h replay cache), bounded fetchers restricted to operator-configured locations, `ProcessInboundEmailTask` (3 attempts, backoff) and `CleanupInboundEmailsTask` (daily).
- Content conversion reuses `mailparser` and `DocumentConverter.htmlToProsemirror`. Attachments and `cid:` images go through `attachmentCreator`. Linked images go through the filtering fetch agent (no private-network access unless in `ALLOWED_PRIVATE_IP_ADDRESSES`).
- Sender identity = exact case-insensitive `From` match in the address's workspace, and accepted only when the `From` domain authenticates (SES DMARC verdict, or local DKIM verification with `mailauth` + aligned SPF for Mailgun) or a trusted relay vouches for an allowed account domain.
- Authorization reuses existing policies (`read`/`createDocument`/`update` on Collection, `read`/`update`/`comment` on Document) with address-owner delegation for read-only senders.
- RPC endpoints `emailAddresses.info|create|regenerate|delete` and `inboundEmails.list`. UI in the collection menu, a dialog with Recent messages, the Overview footer, the document header and workspace settings.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js `>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27` (repo `engines`).

**Primary Dependencies**: Koa 3 (RPC API), Sequelize 6 (PostgreSQL), Bull-based task queue (`server/queues`), ioredis (`Redis.ephemeralClient`), `rate-limiter-flexible`, `@aws-sdk/client-s3`, `mailparser`, `nodemailer` (existing mailer), ProseMirror/`DocumentConverter`, React + MobX + styled-components (client). New: `mailauth` (DKIM verification/DMARC alignment, R7) and `email-reply-parser` (quoted text/signature removal, R17).

**Storage**: PostgreSQL (tables `collection_email_addresses`, `inbound_emails`; JSONB `sourceMetadata` and team `preferences`); existing file storage for attachments and original messages (private ACL); Redis for Mailgun token replay cache, rate limits and SNS certificate cache (in memory).

**Testing**: Vitest, collocated `*.test.ts` files; server tests that `vi.mock` start with `// @vitest-isolate true`; `yarn test <file>`, `yarn tsc`, `yarn lint`.

**Target Platform**: Linux server (self-hosted and cloud), modern browsers for the web client.

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`, `plugins/`).

**Performance Goals**: Webhook acknowledgment < 1 s (verification + enqueue only). Median provider-to-page < 30 s, p95 < 2 min (SC-002). Linked image budget 60 s per message.

**Constraints**: Message size cap enforced while reading (40 MB SES / 25 MB Mailgun default). Rate limits 60/h per address and 30/h per sender. No private-network fetches from sender-controlled URLs. Provider credentials only sent to allow-listed hosts. Original messages never public. Webhook responses reveal nothing about workspaces.

**Scale/Scope**: Cloud workspaces at 25% adoption (SC-001); per-address volume bounded by rate limits; log retained 30 days. Roughly 40 new/changed files across server, plugin, shared and app.

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md) (R1–R26).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). The gates below therefore come from the repository's binding instructions in `AGENTS.md`, which act as the project constitution.

| Gate (from AGENTS.md) | Pre-design | Post-design | How the design complies |
|---|---|---|---|
| Use existing monorepo structure and conventions | ✅ | ✅ | Models/policies/commands/routes in `server/`, provider code as a plugin like `plugins/webhooks`, UI in `app/` |
| Strict TypeScript, no `any`, interfaces for shapes, JSDoc on exports | ✅ | ✅ | Contracts define typed inputs (`ProcessInboundEmailTaskInput`, `MailChecks`) |
| Migrations via Sequelize CLI, indexes, transactions for multi-table ops | ✅ | ✅ | Two migrations; unique/partial indexes; transaction per recipient; `afterCommit` for emails |
| Row locks with `LOCK.NO_KEY_UPDATE` | ✅ | ✅ | Collection lock on enable/regenerate; `InboundEmail` status update; document lock during append |
| Server content replacement: `withTrailingNode` + `DocumentHelper.applyToState` under row lock | ✅ | ✅ | Append path (R20) |
| Slug-accepting params → use loaded model `id` | ✅ | ✅ | `collectionId` params and `+<page>` slugs (R20, rpc-api) |
| Thin routes, validation schemas, presenters, rate limiter on sensitive endpoints | ✅ | ✅ | `schema.ts` per route, `presentCollectionEmailAddress`, `presentInboundEmail`, `rateLimiter` |
| Mutating credential-like routes use `AuthenticationType.APP` | ✅ | ✅ | `emailAddresses.create/regenerate/delete` |
| Policies in `server/policies/`, verify permissions before data access | ✅ | ✅ | New `collectionEmailAddress.ts`; delegation checks re-evaluated per message |
| Exact case-insensitive email matching within the workspace | ✅ | ✅ | FR-012 lookup |
| `Redis.ephemeralClient` for rate limits and replay cache | ✅ | ✅ | R12, R14 |
| Enforce size limits while consuming untrusted bodies | ✅ | ✅ | `readBounded` (R9) |
| Protected fetch (no unrestricted mode) for untrusted URLs | ✅ | ✅ | R6, R12 |
| Optional background work non-fatal and scheduled after commit | ✅ | ✅ | Confirmation/notice emails, image copying before transaction |
| Subscription-style emails check recipient in `beforeSend` | ✅ | ✅ | Confirmation/notice templates reload recipient and return false if suspended/deleted |
| Sanitize URLs in output; no active content | ✅ | ✅ | Schema-based conversion + `sanitizeUrl` (R3) |
| Retryable task: persisted input compatibility; `Promise.allSettled` for parallel work | ✅ | ✅ | Versioned input shape; image copies use `allSettled` |
| Tests collocated, no new test directories | ✅ | ✅ | Listed in quickstart |
| No new non-Spec-Kit Markdown files | ✅ | ✅ | Operator setup goes in `.env.sample` comments and the docs site, not new `.md` files in the repo |

**Result**: PASS. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rpc-api.md
│   ├── provider-webhooks.md
│   ├── processing.md
│   ├── configuration.md
│   └── ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/attachments.ts            # + AttachmentPreset.EmailMessage, SourceMetadata.email
└── types/team.ts                   # + TeamPreference.EmailIn, EmailTrustedRelays

server/
├── migrations/
│   ├── <ts>-create-collection-email-addresses.js
│   └── <ts>-create-inbound-emails.js
├── models/
│   ├── CollectionEmailAddress.ts (+ .test.ts)
│   ├── InboundEmail.ts (+ .test.ts)
│   ├── Team.ts                     # + TeamFlag.EmailIn
│   ├── index.ts                    # register models
│   └── helpers/
│       ├── AttachmentHelper.ts     # EmailMessage preset → private
│       └── DocumentHelper.ts       # appendProsemirror (append section under lock)
├── policies/
│   ├── collectionEmailAddress.ts (+ .test.ts)
│   └── index.ts
├── presenters/
│   ├── collectionEmailAddress.ts
│   ├── inboundEmail.ts
│   └── document.ts / team.ts       # sourceMetadata.email, inboundEmailAvailable
├── commands/
│   ├── collectionEmailAddressCreator.ts / Regenerator / Disabler (+ tests)
│   ├── emailDocumentFiler.ts (+ .test.ts)    # new page or append from parsed email
│   └── commentReplier.ts (+ .test.ts)
├── utils/
│   ├── crypto.ts                   # secureRandomString
│   └── InboundEmailHelper.ts       # isConfigured, isEnabledForTeam, reply token sign/verify, address parsing
├── emails/templates/
│   ├── InboundEmailFiledEmail.tsx
│   ├── InboundEmailNotFiledEmail.tsx
│   ├── CommentCreatedEmail.tsx     # replyTo → thread address
│   └── CommentMentionedEmail.tsx   # replyTo → thread address
└── routes/api/
    ├── emailAddresses/ (emailAddresses.ts, schema.ts, emailAddresses.test.ts)
    ├── inboundEmails/  (inboundEmails.ts, schema.ts, inboundEmails.test.ts)
    └── index.ts                    # mount routers

plugins/inbound-email/
├── plugin.json
└── server/
    ├── index.ts                    # PluginManager.add: API, Tasks
    ├── env.ts                      # contracts/configuration.md
    ├── api/inboundEmail.ts (+ .test.ts, schema.ts)   # inboundEmail.ses, inboundEmail.mailgun
    ├── providers/
    │   ├── SesProvider.ts          # SNS verify, S3 location check, S3 read
    │   └── MailgunProvider.ts      # HMAC verify, replay cache, storage host check, fetch
    ├── utils/
    │   ├── SnsVerifier.ts (+ .test.ts)
    │   ├── MailgunVerifier.ts (+ .test.ts)
    │   ├── MailChecks.ts (+ .test.ts)          # SPF/DKIM/DMARC + relays (mailauth)
    │   ├── InboundMessageReader.ts (+ .test.ts) # bounded reads
    │   ├── EmailContentConverter.ts (+ .test.ts) # MIME → ProseMirror + attachments + images
    │   ├── ReplyParser.ts (+ .test.ts)
    │   └── InboundRateLimiter.ts
    └── tasks/
        ├── ProcessInboundEmailTask.ts (+ .test.ts)
        └── CleanupInboundEmailsTask.ts (+ .test.ts)

app/
├── actions/definitions/collections.tsx       # email actions
├── menus/CollectionMenu.tsx                  # menu entries
├── models/CollectionEmailAddress.ts, InboundEmail.ts
├── stores/CollectionEmailAddressesStore.ts, InboundEmailsStore.ts, RootStore.ts
├── scenes/Collection/components/
│   ├── CollectionEmailDialog.tsx
│   ├── InboundEmailLog.tsx
│   └── Overview.tsx                          # footer
├── scenes/Document/components/DocumentMeta.tsx  # "Sent by … via email", View original message
└── scenes/Settings/Details.tsx               # Features → Email to Outline, trusted relays

.env.sample                                   # inbound email variables
```

**Structure Decision**: Use the existing monorepo layout. Data, authorization and user-facing business logic live in core `server/` and `app/` because collection menus and comment notification emails depend on them. Provider integrations live in `plugins/inbound-email/` so they load only when configured, following `plugins/webhooks` and `plugins/slack`.

## Implementation Phases (for /speckit-tasks)

1. **Foundation**: shared types, migrations, models, policy, `InboundEmailHelper`, plugin skeleton and env.
2. **US2 (P1)**: `emailAddresses.*` endpoints, events, dialog, menu, Overview footer, settings toggle.
3. **US1 (P1)**: webhooks (start with Mailgun for local testing, then SES), bounded readers, mail checks, content conversion, filing, original message, confirmation/notice emails, idempotency.
4. **US6 (P2)**: SES/SNS trust hardening tests, S3 location checks, Mailgun storage hosts, `.env.sample`.
5. **US3 (P2)**: reply token, `replyTo` change, `commentReplier`, reply parser.
6. **US4 (P2)**: `+<page>` resolution, append under lock, quoted paragraph confirmation.
7. **US5 (P3)**: `inboundEmails.list`, log UI, cleanup task.
8. **Polish**: rate limits, cloud flag, security tests mapped to SC-006, docs in `.env.sample`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
