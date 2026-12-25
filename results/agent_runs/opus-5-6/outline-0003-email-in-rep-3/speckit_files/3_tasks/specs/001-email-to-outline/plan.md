# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

Mail to a collection address becomes a page or a section of a page. Replies to comment notifications become comments. Amazon SES or Mailgun posts a signed notification to a new endpoint, which authenticates it, records one row per recipient and acknowledges. A worker task then fetches the raw message, verifies the sender, and either files it, holds it for one-click confirmation, or drops it. The result and its outcome commit in one transaction, so retries cannot create duplicates.

The work reuses `documentCreator`, the HTML import conversion, `attachmentCreator`, `Comment`, the policies, the mailer and the filtering `fetch`. New parts are the intake, sender verification, the email converter, a safe append command, and page-level access for files.

## Technical Context

**Language/Version**: TypeScript 7 (strict), Node.js 22, 24 or 26

**Primary Dependencies**: Koa, Sequelize 6, Bull, ProseMirror, Yjs, React 19, MobX 6, styled-components, `mailparser`, `jsdom`, `@aws-sdk/client-s3`. New: `mailauth`, `email-reply-parser`; `tldts` becomes a direct dependency

**Storage**: PostgreSQL (3 new tables, 1 new column), Redis (queues, token claims, rate limits), existing file storage

**Testing**: Vitest, collocated `.test.ts` files; mocked DNS, SNS certificates and provider hosts

**Target Platform**: Linux server, cloud and self-hosted; responsive web client

**Project Type**: Web application (React client, Koa server, plugins) in one repository

**Performance Goals**: median under 30 s from provider receipt to page (SC-002); webhook acknowledges without fetching the message

**Constraints**: 40 MB messages, 100 images; local part at most 64 characters; no private hosts unless listed; no content, credentials or tokens in logs

**Scale/Scope**: 60 messages per hour per sender, 300 per address, 1,000 per workspace; 2 providers, 11 API methods, about 8 interface surfaces

No item is left as NEEDS CLARIFICATION; see [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate (AGENTS.md) | Before | After design |
|------------------|--------|--------------|
| Thin routes; logic in models and commands; authorization through policies | Pass | Pass: two new abilities, all others reused |
| Validate input; authenticate webhooks before any effect | Pass | Pass: ordered checks in the webhook contract |
| Bounded reads of untrusted data | Pass | Pass: limits apply while streaming |
| Row locks use `NO_KEY_UPDATE` with `of`; state read under lock; `withTrailingNode` and `applyToState` | Pass | Pass: research R9, R14 |
| Optional work scheduled from `afterCommit`; mandatory work recoverable | Pass | Pass: hourly task recovers messages and held notices |
| Credential-changing or identity routes are `AuthenticationType.APP` | Pass | Pass: confirm and reject |
| Email subscription and recipient reloaded in `beforeSend` | Pass | Pass |
| `Redis.ephemeralClient` for rate limits; no sensitive data in errors or logs | Pass | Pass |
| No new Markdown files (except Spec Kit documents) | Pass | Pass: guide goes in `docs/SERVICES.md` and `.env.sample` |
| JSDoc, named exports, no `any`, no manual translation strings | Pass | Applies during implementation |

**Result**: no violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── configuration.md
│   ├── http-api.md
│   ├── provider-webhooks.md
│   └── ui-and-email.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/inbound-email/
├── plugin.json
└── server/
    ├── index.ts                         # registers hooks when configured, logs missing settings
    ├── api/{emailAddresses,inboundMessages,schema}.ts
    ├── webhooks/{ses,mailgun}.ts
    ├── providers/{BaseProvider,SESProvider,MailgunProvider,SNSVerifier}.ts
    ├── email/                           # four response templates
    ├── presenters/{emailAddress,inboundMessage}.ts
    ├── tasks/
    │   ├── InboundEmailTask.ts          # verify, authorize, file, add, reply or hold
    │   ├── RecoverInboundMessagesTask.ts   # hourly: stuck rows, unsent notices, expiry
    │   └── CleanupInboundMessagesTask.ts   # daily: rows over 30 days
    └── utils/{SenderVerifier,ReplyParser,InboundRateLimiter}.ts

server/
├── migrations/                          # email_addresses, inbound_messages, document_emails,
│                                        # attachments.isDocumentScoped
├── models/{EmailAddress,InboundMessage,DocumentEmail}.ts
├── models/Attachment.ts, Team.ts
├── models/helpers/InboundEmailHelper.ts # availability, collection and reply addresses
├── models/helpers/{AttachmentHelper,ProsemirrorHelper,TextHelper,DocumentHelper}  # scoped files
├── converters/EmailConverter.ts
├── commands/
│   ├── documentEmailAppender.ts
│   ├── inboundMessageRecorder.ts        # deduplication and replacement rule
│   ├── attachmentCreator.ts             # imagesOnly, document scope
│   ├── documentCreator.ts               # event data from caller
│   ├── documentDuplicator.ts            # copy scoped files, drop email metadata
│   └── {document,team}PermanentDeleter.ts   # delete originals
├── policies/collection.ts
├── emails/{mailer.tsx,templates/BaseEmail.tsx}  # automatic marking
├── emails/templates/                    # reply address and marker in 3 comment templates
├── presenters/                          # document, revision, notification, team
├── queues/processors/RevisionsProcessor.ts, queues/tasks/*NotificationsTask.ts  # email sender
├── queues/tasks/Export*Task.ts          # scoped files
├── routes/api/attachments/attachments.ts, mcp/tools/fetch.ts
├── services/web.ts, utils/PluginManager.ts      # Hook.InboundWebhook
└── env.ts, types.ts, logging/Metrics.ts

plugins/storage/server/api/files.ts      # scoped files
plugins/webhooks/server/tasks/DeliverWebhookTask.ts  # new event names

shared/
├── types/team.ts, types/notifications.ts, constants.ts, utils/EventHelper.ts
└── helpers/AuthenticationHelper.ts      # read scope for new methods

app/
├── models/{EmailAddress,InboundMessage}.ts, stores/{EmailAddresses,InboundMessages}Store.ts
├── scenes/Collection/components/{EmailDialog,EmailFooter,RecentMessages}.tsx
├── scenes/InboundMessage/index.tsx      # confirmation page
├── scenes/Settings/Features.tsx
├── components/DocumentMeta.tsx, scenes/Document/components/History/
└── hooks/{useCollectionMenuAction,useDocumentMenuAction,useSettingsConfig}, routes/authenticated.tsx
```

**Structure Decision**: Follow the existing split. Provider-specific code is a plugin; anything core code depends on stays in `server/` (research R1). Client code goes in `app/` because the client plugin hooks cover neither collection nor page surfaces.

## Processing

1. **Intake**: authenticate → resolve recipients → record one row each → schedule → acknowledge.
2. **Load**: stream the raw message within limits → parse → drop automatic mail.
3. **Identify**: one `From` address → one active user in the workspace, otherwise `unknown_sender`.
4. **Check early**: address and feature on, sender may see the destination, rate limit.
5. **Verify**: verified or already confirmed → continue. Otherwise → `held` and send the notice.
6. **Prepare** (no transaction): convert, store files with fixed ids, store the original.
7. **Commit** (one transaction): lock the row, repeat step 4 and authorize, create the result, attach files, set the outcome.
8. **After commit**: normal events and notifications, confirmation email, staged file deleted.

The access check comes before holding, so someone without access is recorded as `no_access` and is not asked to confirm. A page outcome never depends on a decision made before step 7.

## Delivery Order

| Stage | Date | Content |
|-------|------|---------|
| 1. Foundation | – | settings, migrations, models, policies, gate, scoped files, webhook mount |
| 2. Staging | 8 Jan 2027 | Story 1 with SES or Mailgun, **including** sender verification with unverified mail refused |
| 3. Cloud beta | 18 Jan | Stories 2 and 3, regenerate and turn off, automatic-mail and rate protection, workspace flag |
| 4. Second beta | 12 Feb | Story 4, delivery log |
| 5. Freeze | 12 Mar | Stories 6 and 7: setup guide, settings page, operator metrics |
| 6. 1.15 | 6 Apr | general availability |

Scoped files must land before any email is filed. Applying them later would leave pages with files open to the whole workspace. The expiry and cleanup tasks ship with stage 3, since held content needs them.

## Test Focus

- Forgery: header injection, several `From` addresses, look-alike and sibling domains, `l=` signatures, truncated headers.
- Access: every role against every row of the two authorization tables in the data model, checked at commit time.
- Files: each reader and each signing helper refuses a scoped file from another page.
- Idempotency: failure injected after each step of processing; concurrent deliveries; late `onFailed`.
- Append: reload and decode the persisted state, with a concurrent editor.
- Intake: refusals make no outbound request and leave no row, file or job.

## Decisions Needing Sign-off

These do not block task creation.

1. **Mailgun verification uses our own DKIM check**, not Mailgun's reported result, which differs from the wording of FR-019 (R6).
2. **Commenters can reopen resolved threads by email.** The spec assumed this matches the app, but the app requires edit permission (R16).
3. **Files from email are limited to readers of the page.** Other private attachments stay readable by the whole workspace. References pasted into other pages will not load for people without access to the source (R12).
4. **Automatic replies appear as Failed** with a reason, because FR-035 has no outcome for them (R18).
5. The PRD departures already listed in the spec.

## Complexity Tracking

No violations to justify.
