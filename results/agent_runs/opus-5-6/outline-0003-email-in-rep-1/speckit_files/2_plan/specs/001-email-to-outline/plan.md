# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

People can file email as pages, add email to existing pages, and answer comment notifications by email. Amazon SES or Mailgun posts each message to Outline. Outline authenticates the notification, stores it, and answers at once; workers then identify the sender, check permission, and create the page, section or comment in one transaction.

Four design points carry most of the risk:

1. **Sender verification fails closed.** Anything not proven to come from the `From` domain is held until the account holder confirms it (research R5, R17).
2. **Files from email follow the page's access.** Outline's files are open to the whole workspace today, and several code paths sign file links. All of them must use one shared check (R12).
3. **Exactly-once filing** uses database uniqueness and row locks, not queue behaviour (R16).
4. **Additions merge with live editing** through the existing collaborative state path (R14).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js 22, 24 or 26 as in `package.json`

**Primary Dependencies**: Existing: Koa, Sequelize, Bull, `mailparser`, `jsdom`, ProseMirror, Yjs, `@aws-sdk/client-s3`, `nodemailer`, React, MobX, styled-components. New: `email-reply-parser` (reply text) and `mailauth` (DKIM check for Mailgun), both MIT and loaded on demand

**Storage**: PostgreSQL (five new tables, two new columns), Redis (queues, rate counters), existing file storage (S3 or local) for raw messages and files

**Testing**: Vitest with collocated `.test.ts` files; [quickstart.md](./quickstart.md) for end-to-end and live provider checks

**Target Platform**: Linux server, cloud and self-hosted; responsive web client

**Project Type**: Web application in the existing monorepo (`app/`, `server/`, `shared/`)

**Performance Goals**: Median under 30 s from provider to page (SC-002); notifications answered in under 1 s at the median, with no message fetching in the request

**Constraints**: Limits in research R20. No message bodies, secrets or confirmation tokens in logs or task properties. No outbound request driven by unauthenticated input, except the SNS certificate from Amazon

**Scale/Scope**: 8 user stories, 55 requirements; 2 receiving endpoints, 9 API methods, 3 emails, about 6 UI places. Default limit of 1,000 filed messages per hour per workspace

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and sets no principles. The gates below come from `AGENTS.md`, which is binding for this repository.

| Gate | Before research | After design |
|---|---|---|
| No new Markdown files outside Spec Kit | Pass | Pass: guide goes in `docs/SERVICES.md` and `.env.sample` |
| Thin routes; logic in models and commands | Pass | Pass: four commands and one helper folder |
| Policies checked before data access | Pass | Pass: new abilities, checked again at processing time |
| Content updates locked and merged with `applyToState` | Pass | Pass: R14 |
| Transactions, `NO_KEY_UPDATE` locks, `afterCommit` for optional work | Pass | Pass: R16 |
| Untrusted input limited while reading | Pass | Pass: R20 |
| Slug input uses the loaded model's id | Pass | Pass: API contract |
| Email recipients rechecked in `beforeSend` | Pass | Pass: UI and email contract |
| Typed, documented exports; no manual translations | Pass | Pass: applies to all tasks |

No violations. Result: **pass**, both times.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── inbound-webhooks.md
│   └── ui-and-email.md
├── checklists/requirements.md
└── tasks.md               # created by /speckit-tasks
```

### Source Code (repository root)

New files, with tests beside them, and the main files to change (marked `~`):

```text
server/
├── env.ts ~                                 # settings
├── types.ts ~                               # events, data.source
├── services/web.ts ~                        # mount /email
├── routes/email/index.ts                    # receiving endpoints
├── routes/api/emailAddresses/               # emailAddresses.ts, schema.ts, index.ts
├── routes/api/inboundMessages/              # inboundMessages.ts, schema.ts, index.ts
├── routes/api/{index,attachments,documents,teams}  ~
├── utils/inboundEmail/
│   ├── InboundEmailHelper.ts                # configuration, availability, addresses, tokens
│   ├── SnsVerifier.ts
│   ├── SesProvider.ts
│   ├── MailgunProvider.ts
│   ├── evaluateSender.ts
│   ├── isAutomaticMessage.ts
│   ├── parseReply.ts
│   └── InboundEmailLimiter.ts
├── converters/InboundEmailConverter.ts
├── commands/
│   ├── inboundEmailProcessor.ts             # checks and routing for one message
│   ├── inboundEmailFiler.ts                 # new page
│   ├── documentEmailAppender.ts             # section on an existing page
│   ├── inboundEmailReplier.ts               # comment reply
│   ├── documentCreator.ts ~                 # event source
│   ├── documentDuplicator.ts ~              # copy grants
│   └── {documentPermanentDeleter,teamPermanentDeleter}.ts ~
├── models/
│   ├── CollectionEmailAddress.ts, InboundDelivery.ts, InboundMessage.ts
│   ├── DocumentEmailOrigin.ts, AttachmentGrant.ts
│   ├── {Attachment,Document,Team}.ts ~
│   └── helpers/{AttachmentHelper,ProsemirrorHelper,TextHelper,DocumentHelper} ~
├── policies/{collection,document}.ts ~
├── presenters/                              # emailAddress, inboundMessage; document ~, team ~, unfurl ~
├── queues/tasks/
│   ├── ReceiveInboundDeliveryTask.ts
│   ├── ProcessInboundMessageTask.ts
│   ├── SendHeldMessageRequestsTask.ts
│   ├── DeleteStoredFileTask.ts
│   ├── CleanupInboundMessagesTask.ts        # hourly: expiry, retention, stuck messages
│   └── ExportDocumentTreeTask.ts ~
├── emails/mailer.tsx ~, emails/templates/   # three new; BaseEmail ~, three comment templates ~
├── storage/files/S3Storage.ts ~             # honour private ACL
├── logging/Metrics.ts ~                     # timing metric
├── mcp/tools/fetch.ts ~
└── migrations/                              # three migrations

shared/
├── types/, constants.ts, validations.ts ~
├── helpers/AuthenticationHelper.ts ~
└── utils/EventHelper.ts ~

app/
├── models/, stores/                         # EmailAddress, InboundMessage
├── scenes/Collection/components/EmailToCollection.tsx, Overview.tsx ~
├── scenes/Settings/Features.tsx
├── scenes/InboundMessage.tsx                # public confirmation page
├── scenes/Document/components/DocumentMeta.tsx ~
├── actions/definitions/collections.tsx ~, hooks/{useCollectionMenuAction,useSettingsConfig} ~
├── menus/DocumentMenu.tsx ~
└── routes/index.tsx ~

plugins/webhooks/server/tasks/DeliverWebhookTask.ts ~   # ignore the new event names
.env.sample ~, docs/SERVICES.md ~, package.json ~
```

**Structure Decision**: Use the existing `server/`, `shared/` and `app/` layout. The feature is core code because it needs a route outside `/api` and changes core access rules (R1).

## Processing one message

1. `ReceiveInboundDeliveryTask` reads the raw message within limits, parses headers, and creates one `inbound_messages` row per recognised destination. A duplicate key ends that destination.
2. `ProcessInboundMessageTask` runs `inboundEmailProcessor`, which checks in this order and stops at the first match:

| Check | Outcome |
|---|---|
| Automatic message | Rejected, no email sent |
| Feature or address off; collection archived or deleted | Address turned off |
| No active account with that email in the workspace | Unknown sender, no email sent |
| Sender cannot see the collection, or cannot comment on the thread's page | No access, or Not posted |
| Over a rate limit | Rejected |
| Not verified and not confirmed | Held |

3. Files are converted and stored outside the transaction.
4. In one transaction the message row is locked, the status, address and permission checks are repeated, and the page, section or comment is written with its origin, grants, events and final status.
5. After commit the confirmation is queued and unneeded raw content is deleted.

An active account means not deleted, suspended or only invited. A verified sender whose reply cannot be posted is told; an unverified one is not. For replies, the thread root is unresolved before the reply is created, because replies copy the root's resolved state. Events use no authentication type, and must not record the sender's last known IP address, which `createContext` fills in by default.

## Files at risk of bypassing page access

This list is the review checklist for FR-022, FR-023 and SC-007. Every entry needs a test with a restricted file from another page.

| Path | Change |
|---|---|
| `attachments.redirect`, `files.get?key=`, MCP `fetch` | `authorizeRead`; workspace, owner and admin rules do not apply to restricted files |
| `ProsemirrorHelper.signAttachmentUrls`, `TextHelper.attachmentsToSignedUrls` | Require the page id; `filterForDocument` |
| Callers: document and collection presenters, `routes/app.ts`, unfurl, `BaseEmail.htmlForData`, `DocumentHelper` exports | Pass the page id; collections pass none |
| `documents.export`, `ExportDocumentTreeTask` | `filterForDocument` before embedding or archiving |
| `documentDuplicator`, `documents.templatize`, template duplication | Copy the source's own grants only |
| `documentPermanentDeleter` | For restricted files, use grants, not text search |

## Observability

Metrics: `inbound_email.received`, `.decided` (tags: provider, outcome, reason), `.rejected_request`, and timing `inbound_email.duration`. Logs carry the delivery id, provider message id and `Message-ID`, never addresses' tokens, bodies or links. Reasons are a fixed list, so the top drop reasons can be charted.

## Delivery order

Dates are the PRD's milestones.

| Phase | Content | Stories |
|---|---|---|
| A. Foundation | Settings, migrations, models, availability, restricted files (all paths above) | – |
| B. Receiving | SES and Mailgun endpoints, verification, limits, processing, holding and confirmation | US3, US6 protections |
| C. Cloud beta, 18 January 2027 | Addresses and UI, new pages, originals, comment replies | US1, US2, US5 |
| D. 12 February 2027 | Additions with page setting, delivery log | US4, US7 |
| E. Before freeze, 12 March 2027 | Settings page, setup guide, provider checks | US6 guide, US8 |

- Restricted files come first: files created without the flag would stay open to the workspace.
- Address turning-on must not reach any workspace before phase B is complete. The cloud flag and missing settings keep it off.
- Phase C is the largest and has little time before its date. Comment replies are independent of new pages and can move to a later beta if needed.

## Risks and sign-off

| Item | Handling |
|---|---|
| "Decisions that change the PRD" in the spec are unsigned | Product and Engineering must approve before phase C ships. The plan assumes approval |
| Mailgun senders without DKIM are always held | Documented for operators; measure the held share in the beta |
| Many held messages for workspaces that forward internally (Halden) | Metric by reason. Trusted forwarders are a possible follow-up |
| A pasted link to a restricted file is broken for readers without access to its page | Intended (R12). Duplicate the page or upload the file again |
| `mailauth` adds packages | Loaded on demand and only for Mailgun |
| The added section's sender name is visible on a public share | Part of the page content (R14); the manager can edit it |
| Provider behaviour taken from documentation | Live checks in quickstart section 4 block general availability |

## Complexity Tracking

No gate violations to justify.
