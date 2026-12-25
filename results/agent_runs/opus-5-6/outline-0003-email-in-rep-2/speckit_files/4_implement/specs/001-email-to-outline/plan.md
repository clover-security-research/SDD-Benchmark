# Implementation Plan: Email to Outline

**Branch**: `001-email-to-outline` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-to-outline/spec.md`

## Summary

Mail sent to a collection's address becomes a page or a section of an existing page, and replies to comment notifications become comments. Amazon SES and Mailgun deliver mail to webhooks provided by two new plugins. The webhook verifies the notification and records it in PostgreSQL. A background task then identifies the sender, checks current permissions, and files the message, or holds it until the account owner confirms.

Three rules shape the design:

1. **The sender's own access decides.** Processing always runs as the sender. The person responsible for an address lends only the right to create a page in that collection.
2. **Nothing from an unproven source is acted on.** Notifications are verified before use, fetches go only to allowed locations, and unverified senders cause no side effects.
3. **Effects happen once.** A unique key is written in the same transaction as the page, section or comment.

## Technical Context

**Language/Version**: TypeScript, strict mode; Node.js 22, 24 or 26 as in `package.json`

**Primary Dependencies**: Koa, Sequelize, Bull, `mailparser`, `@aws-sdk/client-s3`, Yjs, ProseMirror; React, MobX, styled-components. One new package: `email-reply-parser`

**Storage**: PostgreSQL (three new tables, one new column, one new index); Redis for the queue and rate limits; existing file storage (S3 or local) for raw messages

**Testing**: Vitest, with tests beside the code; `server/test/factories.ts`; msw for provider requests

**Target Platform**: Linux server, self-hosted and cloud; web client

**Project Type**: Web application, existing monorepo

**Performance Goals**: Median under 30 seconds from provider to visible page (SC-002). The webhook answers before slow work begins

**Constraints**: 40 MB messages; content conversion within document size limits; no content, addresses or tokens in logs or job props; must work behind a proxy and on private networks

**Scale/Scope**: 8 user stories, 49 requirements; 300 messages per hour per address; about 13 endpoints

No open clarifications remain. Provider behaviours to confirm with live accounts are marked **Verify** in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no principles. The project rules in `AGENTS.md` are used as the gates.

| Gate | Before | After design |
| --- | --- | --- |
| Existing structure: thin routes, commands, policies, presenters, plugins | Pass | Pass |
| Strict types, no `any`, JSDoc, class member order | Pass | Pass; enforced by `tsc` and `oxlint` |
| Permissions checked before access; canonical ids after slug lookup | Pass | Pass; checked in the filing transaction (R9) |
| Row locks use `NO_KEY_UPDATE` with `lock.of`; `afterCommit` for follow-up work | Pass | Pass. The address row uses a shared lock while filing (R9) |
| Document replacement uses `withTrailingNode` and `applyToState` under a lock | Pass | Pass (R14) |
| Untrusted input limited while reading; private addresses blocked | Pass | Pass (R6, R11, R12) |
| Emails check the recipient in `beforeSend` | Pass | Pass |
| `Redis.ephemeralClient` for rate limits | Pass | Pass (R17) |
| Indexes created concurrently; no blocking migrations | Pass | Pass |
| No new Markdown files | Pass | Pass. Spec Kit documents are exempt by instruction; the setup guide goes to the documentation site (R20) |
| Tests beside code; persistence checked after reload | Pass | Pass |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-to-outline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── configuration.md
│   ├── email-and-ui.md
│   └── provider-webhooks.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; the others are changed.

```text
plugins/
├── ses/                                  + plugin.json, server/{index,env,sns,SESProvider}.ts,
│                                           server/api/{ses,schema}.ts, tests
└── mailgun/                              + plugin.json, server/{index,env,MailgunProvider}.ts,
                                            server/api/{mailgun,schema}.ts, tests

server/
├── env.ts                                INBOUND_EMAIL_PROVIDER, INBOUND_EMAIL_DOMAIN
├── context.ts                            no default IP for email
├── types.ts                              new events
├── migrations/                           + five migrations
├── models/
│   ├── CollectionEmailAddress.ts         +
│   ├── InboundEmail.ts                   +
│   ├── EmailMessage.ts                   +
│   ├── Document.ts, Team.ts, index.ts
│   └── helpers/
│       ├── InboundEmailHelper.ts         + availability, addresses, tokens
│       ├── InboundEmailParser.ts         + limits, headers, automatic mail, sender verification
│       ├── InboundEmailContent.ts        + conversion, allow-list, images, attachments
│       └── EmailReplyHelper.ts           + reply text
├── commands/
│   ├── inboundEmailReceiver.ts           + record a verified notification
│   ├── inboundEmailProcessor.ts          + decide the outcome
│   ├── inboundEmailFiler.ts              + create a page
│   ├── documentEmailAppender.ts          + add a section
│   ├── inboundEmailCommenter.ts          + post a reply
│   ├── collectionEmailUpdater.ts         + enable, regenerate, take over, disable
│   ├── attachmentCreator.ts              acl override
│   ├── documentDuplicator.ts             drop email metadata
│   └── documentPermanentDeleter.ts, teamPermanentDeleter.ts
├── policies/                             collection.ts, document.ts
├── presenters/                           + inboundEmail.ts, collectionEmail.ts; document.ts, event.ts
├── emails/
│   ├── mailer.tsx                        automatic-mail headers
│   └── templates/                        + InboundEmail{Confirm,Filed,Failed}Email.tsx;
│                                           BaseEmail and three comment templates
├── queues/tasks/
│   ├── ProcessInboundEmailTask.ts        +
│   ├── InboundEmailDigestTask.ts         +
│   ├── DeleteEmailMessageTask.ts         +
│   └── CleanupInboundEmailsTask.ts       + hourly: recover, expire, delete
├── routes/api/
│   ├── collectionEmails/, inboundEmails/, emailMessages/   +
│   ├── documents/                        updateEmailAppend
│   ├── teams/schema.ts
│   └── index.ts                          routes; body limits for the two webhooks
├── storage/files/                        private storage option
├── logging/Metrics.ts                    timing
└── utils/PluginManager.ts                Hook.InboundEmailProvider

shared/
├── types/{auth,team,attachments}.ts, constants.ts
└── utils/EventHelper.ts

app/
├── models/CollectionEmail.ts, InboundEmail.ts, and their stores   +
├── models/Document.ts
├── components/EmailToCollection/         + dialog, address field, recent messages
├── actions/definitions/collections.tsx, hooks/useCollectionMenuAction.ts, menus/CollectionMenu.tsx
├── scenes/Collection/components/         Overview.tsx, Notices.tsx
├── scenes/Document/components/           DocumentMeta.tsx, History/
├── components/Sharing/Document/SharePopover.tsx
├── scenes/EmailConfirm.tsx               +
├── routes/index.tsx                      public route
└── scenes/Settings/Security.tsx

plugins/webhooks/server/tasks/DeliverWebhookTask.ts   ignore the new events
.env.sample, package.json, yarn.lock
```

**Structure Decision**: Core code follows the existing monorepo folders, and only provider-specific code is in plugins (R1).

## Processing Order

`inboundEmailProcessor` applies these steps in order. The order matters for privacy and for FR-008.

1. Claim the row. Stop if it is already final.
2. Check the feature, address and collection, or the thread. Otherwise `address_off` or `thread_missing`.
3. Fetch and parse within limits. Ignore mail from Outline itself. Drop automatic replies to threads.
4. Match the single `From` address to one active account in the workspace. Otherwise `unknown_sender`, with no reply.
5. Evaluate the sender checks and apply rate limits.
6. Check permission: `read` on the collection (`no_access`, no reply), or `comment` on the page. For an unverified sender who fails, stop without sending anything.
7. If unverified and not confirmed: hold, and request confirmation. Stop here, before any image is fetched.
8. Convert the content and store files.
9. In one transaction: lock the address or thread, repeat the checks from steps 2, 4 and 6, choose the action, write the page, section or comment, set `effectKey`, create the EmailMessage, and record the outcome.
10. After commit: send the confirmation and delete content no longer needed.

For step 9 with `+<page>`: add to the page if all of FR-024 holds; otherwise create a new page. For a new page: file as the sender if they can add pages; otherwise on behalf of the responsible person; otherwise `responsible_unavailable`.

## Delivery Order

| Phase | Stories | Target |
| --- | --- | --- |
| 1. Foundation: tables, provider interface, SES and Mailgun intake, parser, verification | 6 (connection), base for all | Beta, 18 January 2027 |
| 2. Collection addresses, filing, holding and confirming | 1, 2, 3 | Beta |
| 3. Reply by email | 4 | Beta |
| 4. Workspace switch | 8 | Beta, as the kill switch is needed before real use |
| 5. Adding to pages; delivery log | 5, 7 | 12 February |
| 6. Relay support, setup guide, metrics, live checks | 6 (rest) | Freeze, 12 March |

Phase 1 comes first; phases 2 and 3 then depend only on it, except that phase 3 also needs holding and confirming from phase 2.

## Main Risks

| Risk | Mitigation |
| --- | --- |
| Mailgun may not report usable checks, so most Mailgun mail would need confirming | Test in the first week with real mail (R7). It fails safe, but would harm the product goal and needs a product decision if confirmed |
| Existing files are readable by any workspace member with the link | Known and accepted in the spec; originals use the stricter check |
| Operators with public storage buckets | Private ACL forced; warning in the guide (R13) |
| Conversion of hostile or huge HTML blocks a worker | Size, node and depth limits; attempts are bounded (R11) |
| Rotating `SECRET_KEY` breaks old reply addresses and pending confirmations | Accepted; it already ends sessions and signed links |

## Complexity Tracking

No violations to justify.
