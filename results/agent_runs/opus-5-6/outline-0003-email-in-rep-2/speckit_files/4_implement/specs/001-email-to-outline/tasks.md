---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (cited as R1 to R20), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec sets measurable forgery and access test sets (SC-005, SC-006, SC-010), and the plan and `AGENTS.md` require tests beside the code.

**Organization**: Tasks are grouped by user story, in the spec's priority order. Release order differs slightly; see [Implementation Strategy](#implementation-strategy).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks around it (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US8)
- Field rules are defined in data-model.md and only cited here as `Entity.field`

## Conventions for every task

- Paths are relative to the repository root. Files marked `+` in the plan's source tree are new.
- Follow `AGENTS.md`: no `any`, JSDoc on exports, named exports, no hand-edited translation files, no new Markdown files.
- Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. Tests that check persistence reload the model.
- Never put message content, inbound or reply addresses, confirmation tokens, or message and image URLs in logs, errors, job props or event payloads. Email job props hold only ids and `to`, the account address (contracts/email-and-ui.md).

## Decisions made while generating tasks

The design documents leave these points open. They are settled here so that tasks can be carried out without questions.

1. **How the client knows the feature is available**: the new abilities (`readEmail`, `manageEmail`, `manageEmailAppend`, and `manageEmailToOutline` on Team) are false when the feature is unavailable, so the UI hides itself through existing policies. Routes check availability first, so they still return 404 as contracts/api.md requires. `manageEmailToOutline` ignores the workspace preference, otherwise an admin could not turn it back on.
2. **`server/commands/documentCreator.ts` must change**, although the plan does not list it: it needs to pass event data through, and by default it credits `lastModifiedById` to `createdById`, which would credit the responsible person instead of the sender.
3. **Unverified mail is held from the first working version** (T018), before the confirmation email exists (US3). An incomplete build therefore never files unverified mail.
4. **`+<page>` before US5**: the message is filed as a new page (T056). US5 adds the append path.
5. **SES and Mailgun intake is foundational**, as in the plan's delivery phase 1. US6 holds the rest of the operator work: relay, emulator, configuration reporting and the guide.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, configuration and test fixtures

- [X] T001 Add `email-reply-parser` 3.x with `yarn add`, updating `package.json` and `yarn.lock`; confirm it is MIT licensed, has no native dependency and ships usable types (R15)
- [X] T002 Add optional `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` with JSDoc to `server/env.ts`, following `toOptionalString`. Do not add `class-validator` rules that exit the process on bad values (R19)
- [X] T003 [P] Create plugin manifests `plugins/ses/plugin.json` and `plugins/mailgun/plugin.json`, following `plugins/search-postgres/plugin.json`
- [X] T004 [P] Add raw message fixtures `server/test/fixtures/email-*.eml`: HTML with table, list, links, embedded and linked image and PDF; plain text only; attachments only; no subject; two `From` headers; two `From` mailboxes; two `DKIM-Signature` headers; automatic reply; Gmail, Outlook and Apple Mail replies with quotes

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Verified, durable intake from both providers, and a processor that decides who a message is from and whether it may proceed

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared types and storage

- [X] T005 Add `AuthenticationType.EMAIL = "email"` in `shared/types/auth.ts`; `TeamPreference.EmailToOutline` in `shared/types/team.ts` with default true in `shared/constants.ts`; optional `email: { messageId, senderId }` on `SourceMetadata` in `shared/types/attachments.ts`; and `TeamFlag.EmailToOutline` in `server/models/Team.ts`. Rules: data-model.md `Team.preferences`, `Event.authType`, `Document.sourceMetadata`
- [X] T006 [P] In `server/context.ts`, do not fall back to `user.lastActiveIp` when `authType` is `EMAIL` (R10). Cover this in `server/context.test.ts`
- [X] T007 [P] Add a `forcePrivate` option to `store` in `server/storage/files/BaseStorage.ts`, `S3Storage.ts` and `LocalStorage.ts`: ACL `private` when `AWS_S3_ACL` is set, no ACL when it is empty (R13). Test all three `AWS_S3_ACL` cases (`public-read`, `private`, empty) in `server/storage/files/S3Storage.test.ts`
- [X] T008 [P] Add a `timing(key, ms, tags)` method to `server/logging/Metrics.ts` (R19)

### Data

- [X] T009 Create the `collection_email_addresses` migration in `server/migrations/` with `yarn sequelize migration:create`, including the partial unique index. Columns per data-model.md `CollectionEmailAddress.localPart`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.responsibleId`, `CollectionEmailAddress.lastReceivedAt`, `CollectionEmailAddress.disabledAt`
- [X] T010 Create the `inbound_emails` migration in `server/migrations/` (after T009) with the unique keys, foreign keys and four indexes. Columns per data-model.md `InboundEmail.teamId`, `InboundEmail.kind`, `InboundEmail.collectionEmailAddressId`, `InboundEmail.collectionId`, `InboundEmail.commentId`, `InboundEmail.pageReference`, `InboundEmail.provider`, `InboundEmail.providerRequestId`, `InboundEmail.deliveryKey`, `InboundEmail.effectKey`, `InboundEmail.messageId`, `InboundEmail.fromAddress`, `InboundEmail.subject`, `InboundEmail.checks`, `InboundEmail.isAutomatic`, `InboundEmail.source`, `InboundEmail.rawKey`, `InboundEmail.status`, `InboundEmail.reason`, `InboundEmail.senderId`, `InboundEmail.onBehalfOfId`, `InboundEmail.documentId`, `InboundEmail.resultCommentId`, `InboundEmail.heldAt`, `InboundEmail.expiresAt`, `InboundEmail.confirmedAt`, `InboundEmail.requestSentAt`, `InboundEmail.confirmationSentAt`, `InboundEmail.processedAt`
- [X] T011 [P] Create `server/models/CollectionEmailAddress.ts`. Mark data-model.md `CollectionEmailAddress.localPart` with `@SkipChangeset`; add scopes or finders for the active address of a collection and for any address by local part
- [X] T012 [P] Create `server/models/InboundEmail.ts` with status and reason enums from data-model.md `InboundEmail.status` and `InboundEmail.reason`, and typed `InboundEmail.checks` and `InboundEmail.source`. Provide one transition method that does a conditional update on the current status and, for a final status, clears `source` and `rawKey` and deletes the raw file after commit unless told it became an original. It must not emit events
- [X] T013 Export both models from `server/models/index.ts`, and add `buildCollectionEmailAddress` and `buildInboundEmail` to `server/test/factories.ts` (depends on T011, T012)

### Core helpers

- [X] T014 Define the `InboundEmailProvider` interface and its source, checks and header types in `server/utils/InboundEmailProvider.ts` as in contracts/provider-webhooks.md; add `Hook.InboundEmailProvider` and its value type to `server/utils/PluginManager.ts`
- [X] T015 Create `server/models/helpers/InboundEmailHelper.ts` with: `isConfigured()` and `isAvailable(team)` (R19, including the cloud `TeamFlag`); the limits table from data-model.md as constants; collection address generation with the slug and `crypto.randomInt` token; recipient parsing that lower-cases the address but keeps the case of `+<page>`; thread address creation and verification; and purpose-derived HMAC keys from `SECRET_KEY` (R8, R18). Add `server/models/helpers/InboundEmailHelper.test.ts`: non-Latin and very long names, 64-character limit with a 10-character page id, lower-cased and altered thread addresses, no confusion between the two address kinds
- [X] T016 Create `server/models/helpers/InboundEmailParser.ts`: parse a raw buffer with `mailparser` within the size, node and depth limits applied while reading; return headers, the single `From` mailbox or none, text, HTML, parts, and `isAutomatic` (R11, R16). Also detect mail sent by Outline itself. Add `server/models/helpers/InboundEmailParser.test.ts` using the fixtures from T004, plus messages over each limit
- [X] T017 Add the pure sender verification function to `server/models/helpers/InboundEmailParser.ts` following R7: normalized provider checks in, `verified` out, false when anything is missing, repeated or conflicting. Test exact domain equality, DMARC failure overriding SPF and DKIM, and lookalike and subdomain cases in `server/models/helpers/InboundEmailParser.test.ts` (depends on T016)

### Decision

- [X] T018 Create `server/commands/inboundEmailProcessor.ts` with steps 1 to 7 of the plan's Processing Order for collection mail. Put the feature, address, sender and permission checks in one reusable function that accepts a transaction, because step 9 repeats them. Match `From` to exactly one active account in the workspace, case-insensitively (FR-006). Refused mail gets its final status; unverified mail from a permitted sender becomes `held`, setting data-model.md `InboundEmail.heldAt` and `InboundEmail.expiresAt`; unverified automatic mail becomes `not_confirmed`. Nothing linked in the message is fetched. Until T056 exists, an accepted row is released back to `received`. Tests use a stub provider, so this does not wait for the plugins
- [X] T019 Add per-address and per-sender limits to `server/commands/inboundEmailProcessor.ts` with separate counters for verified and unverified mail, consumed once per message, using `Redis.ephemeralClient` (R17)
- [X] T020 Create `server/queues/tasks/ProcessInboundEmailTask.ts` with `attempts: 4` and exponential backoff from 30 seconds. Permanent errors end at once with a reason code; `onFailed` records `internal_error` and deletes stored content (R3)
- [X] T021 [P] Write `server/commands/inboundEmailProcessor.test.ts`: suspended, deleted, invited and duplicate-case accounts; another workspace's account; `Reply-To` and `Sender` ignored; archived and deleted collection; address regenerated between receipt and processing; forged flood does not use up the verified allowance; an unverified sender without access gets no hold
- [X] T022 Create `server/queues/tasks/CleanupInboundEmailsTask.ts` as an hourly `CronTask`: reschedule rows unfinished for 30 minutes, and delete rows older than 30 days with any remaining content (R2). Test both in `server/queues/tasks/CleanupInboundEmailsTask.test.ts`

### Intake

- [X] T023 Create `server/commands/inboundEmailReceiver.ts` (contracts/provider-webhooks.md, R2, R3): resolve envelope recipients to collection addresses or thread addresses, store inline content with `forcePrivate`, insert one row per recipient in one transaction with data-model.md `InboundEmail.deliveryKey`, and schedule T020 after commit with only the row id. An unknown recipient stores nothing. Mail to a disabled address, inactive collection or unavailable team is recorded as `address_off` without content. Update `CollectionEmailAddress.lastReceivedAt` without hooks. A scheduling failure after commit is logged and does not fail the command; storage or insert failures throw
- [X] T024 [P] Write `server/commands/inboundEmailReceiver.test.ts`: several recipients in one message, simultaneous duplicate notifications give one row, failed insert leaves no stored file, queue failure still succeeds, job props contain only the id
- [X] T025 In `server/routes/api/index.ts`, add body limits for the two webhook paths: 1 MB of `text/plain` for `/api/ses.webhooks` (the parser's text limit is lower by default) and 30 MB of form data, including the field size limit, for `/api/mailgun.webhooks`. Keep the raw body, and leave the limits of other routes unchanged
- [X] T026 [P] Create `plugins/ses/server/sns.ts` implementing R4 in the stated order, and building the subscription confirmation URL from the verified ARN and token. Write `plugins/ses/server/sns.test.ts` with generated certificates: versions 1 and 2, every partition suffix, unlisted account, host `sns.s3-us-west-2.amazonaws.com`, altered body, expired certificate, old timestamp. Assert that refused cases for unlisted accounts and bad hosts make no outbound request
- [X] T027 Create `plugins/ses/server/env.ts` (SES variables from contracts/configuration.md) and `plugins/ses/server/SESProvider.ts`: `fetchMessage` from inline content or an allowed S3 bucket within the byte limit (R6), and `getChecks` from the receipt verdicts (R7). Test in `plugins/ses/server/SESProvider.test.ts`, including an unlisted bucket, Base64 and plain inline content, and `GRAY` verdicts
- [X] T028 Create `plugins/ses/server/api/schema.ts`, `plugins/ses/server/api/ses.ts` and `plugins/ses/server/index.ts` for `POST /api/ses.webhooks`, registering `Hook.API` and `Hook.InboundEmailProvider` only when SES is selected and complete. Apply the rate limits from R17. Test every row of the response table in contracts/provider-webhooks.md in `plugins/ses/server/api/ses.test.ts` (depends on T023, T026, T027)
- [X] T029 [P] Create `plugins/mailgun/server/env.ts` and `plugins/mailgun/server/MailgunProvider.ts`: signature and timestamp validation (R5), `fetchMessage` from the fixed Mailgun host list only, with `redirect: "error"` and a byte limit (R6), and `getChecks` from `Authentication-Results` or `X-Mailgun-*` headers above the topmost `Received` line (R7). Test in `plugins/mailgun/server/MailgunProvider.test.ts`, including sender-written result headers and `message-url` on another host, with a port, with credentials, or redirecting. Assert that no request carries the API key elsewhere
- [X] T030 Create `plugins/mailgun/server/api/schema.ts`, `plugins/mailgun/server/api/mailgun.ts` and `plugins/mailgun/server/index.ts` for `POST /api/mailgun.webhooks`, registered as in T028. Consume the token through `InboundEmail.deliveryKey` in the row's transaction, not through Redis. Test every row of the response table in contracts/provider-webhooks.md, and a retry after a 5xx, in `plugins/mailgun/server/api/mailgun.test.ts` (depends on T023, T029)

**Checkpoint**: Signed provider notifications are recorded, and each is refused, held or accepted correctly. Nothing is filed yet

---

## Phase 3: User Story 1 - Turn on email for a collection (Priority: P1) 🎯 MVP

**Goal**: Managers turn email on and off, regenerate and take over the address; everyone who can see the collection can copy it

**Independent Test**: Call each endpoint and open each screen as manager, viewer and outsider. Regenerate and turn off, then check that mail to the old address is recorded as `address_off` (quickstart scenario 1)

### Tests for User Story 1

- [X] T031 [P] [US1] Write `server/routes/api/collectionEmails/collectionEmails.test.ts`: every endpoint as manager, workspace admin, viewer, outsider and signed out; identical 403 for outsiders with email on and off; manager-only fields; simultaneous enable and regenerate leave one active address; old local parts stay disabled; 404 when unavailable; `collections.info`, `collections.list` and share endpoints never contain the address
- [X] T032 [P] [US1] Add `readEmail` and `manageEmail` cases to `server/policies/collection.test.ts`, including archived and personal collections and the feature being unavailable

### Implementation for User Story 1

- [X] T033 [US1] Add `readEmail` and `manageEmail` to `server/policies/collection.ts` as in contracts/api.md, false when `InboundEmailHelper.isAvailable` is false
- [X] T034 [US1] Add the four `collection_emails.*` events to `server/types.ts` and to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`, and ignore them in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`
- [X] T035 [US1] Create `server/commands/collectionEmailUpdater.ts` with enable, regenerate, take over and disable. Lock the active row with `NO_KEY_UPDATE`, follow the transitions in data-model.md for `CollectionEmailAddress.disabledAt` and `CollectionEmailAddress.responsibleId`, retry on a `CollectionEmailAddress.localPart` collision, and emit the events without the address (depends on T034)
- [X] T036 [US1] Create `server/presenters/collectionEmail.ts` and export it from `server/presenters/index.ts`. `needsTakeOver` is true when the responsible person is missing, inactive, or fails `createDocument` on the collection
- [X] T037 [US1] Create `server/routes/api/collectionEmails/{index,schema,collectionEmails}.ts` with the five endpoints in contracts/api.md and register them in `server/routes/api/index.ts` (depends on T033, T035, T036)
- [X] T038 [P] [US1] Create `app/models/CollectionEmail.ts` and `app/stores/CollectionEmailsStore.ts`, keyed by collection and with `KeyedCoalescedFetch` for loading; register the store in `app/stores/RootStore.ts`
- [X] T039 [US1] Create the dialog and copyable address field in `app/components/EmailToCollection/` as described in contracts/email-and-ui.md: exact helper text, switch, regenerate and turn off with confirmations, take over, a warning when view-only senders will be refused, labels and a copy toast (depends on T038)
- [X] T040 [US1] Add an "Email to collection" action to `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx`; load the address on pointer enter and on open in `app/menus/CollectionMenu.tsx`. Managers always see it; others only when an address exists
- [X] T041 [P] [US1] Add the "Send email to this collection" footer to `app/scenes/Collection/components/Overview.tsx`. Do not render or request it in shared views. It must also appear for people who can only read the collection
- [X] T042 [P] [US1] Add the take-over notice for managers to `app/scenes/Collection/components/Notices.tsx`

**Checkpoint**: Addresses can be managed and shared

---

## Phase 4: User Story 2 - Forward an email into a collection (Priority: P1)

**Goal**: A verified email becomes one published page with its content, images, files, attribution and original, and the sender gets a confirmation

**Independent Test**: Quickstart scenarios 2, 3, 4, 10 and 11

### Tests for User Story 2

- [X] T043 [P] [US2] Write `server/models/helpers/InboundEmailContent.test.ts`: tables, lists and links kept; scripts, `javascript:` links, fake mention, attachment and embed nodes, template variables and links to this instance's `/api/` files are inert; Markdown characters in plain text stay literal; HTML over the limit is refused; image limits, timeouts, redirects to private addresses, SVG and non-images become plain links; image URLs are not logged
- [X] T044 [P] [US2] Write `server/commands/inboundEmailFiler.test.ts`: editor and view-only sender; responsible person suspended, removed or demoted; permission lost between gate and transaction; address regenerated during filing; no subject, long subject, attachments only, oversized attachment, oversized body; same message with a new provider id gives one page and one email; retry after a failure at each step leaves no duplicate page, file or email
- [X] T045 [P] [US2] Write `server/routes/api/emailMessages/emailMessages.test.ts`: reader, non-reader, signed out, API key, share id, access removed later, feature off, exact bytes and all headers from contracts/api.md; `files.get?key=` rejects the storage key

### Data for User Story 2

- [X] T046 [US2] Create the `email_messages` migration in `server/migrations/`. Columns per data-model.md `EmailMessage.documentId`, `EmailMessage.teamId`, `EmailMessage.kind`, `EmailMessage.senderId`, `EmailMessage.onBehalfOfId`, `EmailMessage.revisionId`, `EmailMessage.key`, `EmailMessage.size`
- [X] T047 [US2] Create `server/models/EmailMessage.ts`, export it from `server/models/index.ts`, and add `buildEmailMessage` to `server/test/factories.ts`. Data-model.md `EmailMessage.key` must never be presented

### Content for User Story 2

- [X] T048 [US2] Create `server/models/helpers/InboundEmailContent.ts` with HTML and plain text conversion and the allow-list pass (R11). Use `DocumentConverter.htmlToProsemirror`, not `DocumentConverter.convert`. Enforce the page size limit and report `content_too_large`
- [X] T049 [P] [US2] Add an `acl` override, `forcePrivate` and `expiresAt` to `server/commands/attachmentCreator.ts` without changing existing callers; extend `server/commands/attachmentCreator.test.ts`
- [X] T050 [US2] Add embedded and linked image copying to `server/models/helpers/InboundEmailContent.ts` following R12: detected type only, one shared abort signal, empty private allow-list on the cloud, plain link on failure. Do not use `storeFromUrl` or `replaceImagesWithAttachments` (depends on T048, T049)
- [X] T051 [US2] Add attachments as file blocks at the end to `server/models/helpers/InboundEmailContent.ts`, keep `message/rfc822` parts as files, and return the names of omitted oversized files for the page text and the confirmation. Derive attachment ids from row id and part index and remove leftover objects before storing again (R3)

### Filing for User Story 2

- [X] T052 [US2] Extend `server/commands/documentCreator.ts` to accept event data and pass it to the create and publish events, alongside the existing import data. Extend `server/commands/documentCreator.test.ts`
- [X] T053 [US2] Create `server/commands/inboundEmailFiler.ts`. In one transaction: lock the address row `FOR SHARE`, repeat the gate checks, choose sender or on-behalf filing (R9, FR-013 to FR-015), create and publish the page at the top level in the sender's `EMAIL` context, link the attachments and clear their expiry, create the EmailMessage, and set data-model.md `InboundEmail.effectKey`, `InboundEmail.documentId` and `InboundEmail.onBehalfOfId`. Set `createdById` to the responsible person only in the on-behalf case and `lastModifiedById` always to the sender. An `effectKey` collision rolls back and marks the row `duplicate` (depends on T047, T051, T052)
- [X] T054 [P] [US2] Support automatic-mail headers (`Auto-Submitted`, `X-Auto-Response-Suppress`) in `server/emails/mailer.tsx` and opt-in from `server/emails/templates/BaseEmail.tsx` (R16)
- [X] T055 [US2] Create `server/emails/templates/InboundEmailFiledEmail.tsx` and `server/emails/templates/InboundEmailFailedEmail.tsx` following contracts/email-and-ui.md. Reload the recipient and claim data-model.md `InboundEmail.confirmationSentAt` in `beforeSend`, and release the claim if sending fails. Tell a rate-limited verified sender at most once per hour. Test in `server/emails/templates/InboundEmails.test.ts` that nothing is sent for unknown senders, no access, automatic mail and duplicates, and that the failure text reveals no page or collection (depends on T054)
- [X] T056 [US2] Complete steps 8 to 10 in `server/commands/inboundEmailProcessor.ts`: convert, file, set `InboundEmail.processedAt`, schedule the emails after commit, and delete content no longer needed. File messages with a `pageReference` as a new page for now (depends on T053, T055)

### Originals and attribution for User Story 2

- [X] T057 [US2] Create `server/routes/api/emailMessages/{index,schema,emailMessages}.ts` with `GET emailMessages.original` as in contracts/api.md, streaming the file through the server, and register it in `server/routes/api/index.ts`
- [X] T058 [US2] Create `server/queues/tasks/DeleteEmailMessageTask.ts`; schedule it from `server/commands/documentPermanentDeleter.ts` for the pages actually deleted, remove rows with their files in `server/commands/teamPermanentDeleter.ts` before the team, and remove rows without a page in `server/queues/tasks/CleanupInboundEmailsTask.ts`. Extend the existing tests of both deleters: a page restored meanwhile keeps its original
- [X] T059 [P] [US2] Drop `sourceMetadata.email` in `server/commands/documentDuplicator.ts` and test it in `server/commands/documentDuplicator.test.ts`
- [X] T060 [US2] Present `email` for non-public documents in `server/presenters/document.ts`, loading senders in one query in `presentDocuments`, and do not present these pages as imported. Resolve `onBehalfOfName` in `server/presenters/event.ts` without one query per event. Test that public shares contain no email data and that no sender address or storage key is presented, in `server/presenters/document.test.ts`
- [X] T061 [P] [US2] Show "Sent by {{ name }} via email" and **View original message** in `app/scenes/Document/components/DocumentMeta.tsx`, adding the field to `app/models/Document.ts`
- [X] T062 [P] [US2] Show "via email" and "on behalf of {{ name }}" in `app/scenes/Document/components/History/utils.ts`, `EventListItem.tsx` and `RevisionListItem.tsx`

**Checkpoint**: Verified mail is filed end to end; unverified mail is held

---

## Phase 5: User Story 3 - Confirm a message that cannot be verified (Priority: P1)

**Goal**: The account owner files a held message with one explicit click, or it is deleted

**Independent Test**: Quickstart scenarios 5 and 6

### Tests for User Story 3

- [X] T063 [P] [US3] Write `server/routes/api/inboundEmails/inboundEmails.test.ts`: `info` changes nothing; confirm works once, also when called twice at the same time; decline deletes the content; expired, used, wrong token and unknown id respond as in contracts/api.md; permissions lost before confirming are respected; GET requests change nothing; responses name no collection, page or thread
- [X] T064 [P] [US3] Write `server/queues/tasks/InboundEmailDigestTask.test.ts`: nine separate requests then one combined message with a link for each, across workspaces; rows that miss a digest are in the next; messages no longer held are left out

### Implementation for User Story 3

- [X] T065 [US3] Create `server/emails/templates/InboundEmailConfirmEmail.tsx` for one or several messages. Build the link in the template (R18), never in job props; claim data-model.md `InboundEmail.requestSentAt`; send only while the row is still `held` and only to the account address
- [X] T066 [US3] Create `server/queues/tasks/InboundEmailDigestTask.ts` with the hourly limit of 10 per email address (R17, FR-038)
- [X] T067 [US3] Send or defer the request after commit when `server/commands/inboundEmailProcessor.ts` holds a message, and let a row with data-model.md `InboundEmail.confirmedAt` set pass the verification step only; every other check runs again (depends on T065, T066)
- [X] T068 [US3] Create `server/routes/api/inboundEmails/{index,schema,inboundEmails}.ts` with `info`, `confirm` and `decline`, POST only, ten requests per minute per IP, and register it in `server/routes/api/index.ts`. Confirming is a conditional update from `held` that schedules `ProcessInboundEmailTask`
- [X] T069 [US3] Expire held rows past data-model.md `InboundEmail.expiresAt` in `server/queues/tasks/CleanupInboundEmailsTask.ts`, deleting their content, and extend `server/queues/tasks/CleanupInboundEmailsTask.test.ts`
- [X] T070 [US3] Create `app/scenes/EmailConfirm.tsx` and add `/email/confirm/:id` to `app/routes/index.tsx` before the signed-in routes and the team switcher. Remove the token fragment from the address bar on load, act only on a button press, and show done, expired and invalid states (depends on T068)

**Checkpoint**: No legitimate mail is lost, and no forged mail is filed. Stories 1 to 3 together are the MVP

---

## Phase 6: User Story 4 - Reply to a comment from the mail client (Priority: P2)

**Goal**: A reply to a comment notification is posted in the thread as its actual sender

**Independent Test**: Quickstart scenario 7

### Tests for User Story 4

- [X] T071 [P] [US4] Write `server/models/helpers/EmailReplyHelper.test.ts` with the reply fixtures: Gmail, Outlook and Apple Mail quotes, signatures, HTML only, unsupported language cut at the marker, and empty results
- [X] T072 [P] [US4] Write `server/commands/inboundEmailCommenter.test.ts`: recipient; colleague with and without access; access removed; commenting disabled for the workspace or collection; guest; resolved thread reopened; deleted thread or page; automatic reply; empty reply; over the comment length; duplicate; unverified reply held and posted after confirming; mention and image syntax stays text
- [X] T073 [P] [US4] Extend `server/emails/templates/NotificationEmails.test.ts`: the three templates use the thread address when available, `Message-ID` and `References` are unchanged, and `Reply-To` is as before when the feature is unavailable

### Implementation for User Story 4

- [X] T074 [P] [US4] Create `server/models/helpers/EmailReplyHelper.ts` with reply text extraction and plain paragraph nodes (R15)
- [X] T075 [US4] Create `server/commands/inboundEmailCommenter.ts`. In one transaction: lock the thread root, repeat the gate checks including `comment` on the page with the workspace commenting rule, create the comment in the sender's `EMAIL` context, reopen a resolved thread before creating the reply (a new reply otherwise inherits the resolved state), and set data-model.md `InboundEmail.effectKey` and `InboundEmail.resultCommentId` (depends on T074)
- [X] T076 [US4] Handle `reply` mail in `server/commands/inboundEmailProcessor.ts`: thread checks, dropped automatic replies, hold, `posted`, and `cannot_comment`, `empty_reply` and `thread_missing` outcomes. Data-model.md `InboundEmail.collectionId` stays null. No original is kept and no confirmation is sent for posted comments (depends on T075)
- [X] T077 [US4] Use the thread address as `replyTo` and add the marker and "Reply to this email to add a comment" as the first line, in HTML and text, in `server/emails/templates/CommentCreatedEmail.tsx`, `CommentMentionedEmail.tsx` and `GroupCommentMentionedEmail.tsx`. Show the line only when the feature is available

**Checkpoint**: Replies reach the thread; forwarded notifications grant nothing

---

## Phase 7: User Story 5 - Add an email to a running log (Priority: P2)

**Goal**: Mail to `<address>+<page>` is added at the bottom of that page when the sender may do so, and otherwise filed as a new page

**Independent Test**: Quickstart scenarios 8 and 9

### Tests for User Story 5

- [X] T078 [P] [US5] Write `server/commands/documentEmailAppender.test.ts`: existing nodes unchanged, including adjacent paragraphs; persisted state decoded after reload has the section and trailing paragraph; simultaneous collaborative save, append and first-editor initialization lose nothing; two simultaneous appends both survive; prior edits credited to their editor and the section to the sender; page over the size limit
- [X] T079 [P] [US5] Add append cases to `server/commands/inboundEmailProcessor.test.ts`: editor; viewer with and without opt-in; page in another collection; missing, other workspace, unreadable, draft, template, archived and deleted page; exact, lower-cased and ambiguous page ids; full page slug. The three "cannot use this page" confirmations must be identical
- [X] T080 [P] [US5] Add `documents.updateEmailAppend` cases to `server/routes/api/documents/documents.test.ts`: slug input, editor without sharing rights refused, `documents.update` ignores or rejects the field, duplicates start with it off

### Implementation for User Story 5

- [X] T081 [US5] Create two migrations in `server/migrations/`: the `emailAppendEnabled` column (data-model.md `Document.emailAppendEnabled`), and the `("teamId", lower("urlId"))` index created concurrently outside a transaction in its own file
- [X] T082 [US5] Add `emailAppendEnabled` and a page reference finder (exact `urlId`, then a single case-insensitive match, live published pages of one workspace only) to `server/models/Document.ts` (R8, depends on T081)
- [X] T083 [US5] Add `manageEmailAppend` to `server/policies/document.ts` as in contracts/api.md, false when the feature is unavailable, with cases in `server/policies/document.test.ts`
- [X] T084 [US5] Add `documents.updateEmailAppend` to `server/routes/api/documents/documents.ts` and `schema.ts`, using the loaded model's id, and present `emailAppendEnabled` for non-public documents in `server/presenters/document.ts` (depends on T082, T083)
- [X] T085 [US5] Create `server/commands/documentEmailAppender.ts` following R14: lock the row with `NO_KEY_UPDATE`, append nodes, normalize with `withTrailingNode`, apply `DocumentHelper.applyToState`, save in the sender's context, and write the prior and the new revision. The section has a level 2 heading with date (sender's time zone or UTC) and subject, the sender line with the original message link, body and files. Do not use `documentUpdater`
- [X] T086 [US5] Choose between adding and a new page inside the filing transaction in `server/commands/inboundEmailProcessor.ts`, checking all of FR-024 for data-model.md `InboundEmail.pageReference`. Create the EmailMessage with kind `appended` and `EmailMessage.revisionId`, and record `added` (depends on T082, T085)
- [X] T087 [US5] Extend `server/emails/templates/InboundEmailFiledEmail.tsx` with the quoted paragraph and the fixed "couldn't add" sentence. Derive the paragraph when sending, only if the sender can still read the page and `PreviewsInEmails` is on; add cases to `server/emails/templates/InboundEmails.test.ts`
- [X] T088 [P] [US5] Add the "People who can view this page can add to it by email" switch to `app/components/Sharing/Document/SharePopover.tsx` and the field and update call to `app/models/Document.ts`

**Checkpoint**: Running logs work, and nobody gains read or edit access through email

---

## Phase 8: User Story 6 - Connect a mail provider on a self-hosted instance (Priority: P2)

**Goal**: An operator connects either provider, including through a private relay, by configuration and a short guide

**Independent Test**: Follow the guide on a clean instance with each provider, send a small and a large message, then send the forged notifications from quickstart.md

### Tests for User Story 6

- [X] T089 [P] [US6] Add relay cases to `plugins/mailgun/server/MailgunProvider.test.ts`: listed origin on a private address is fetched without credentials; other scheme, host or port, and any redirect, are refused with no request
- [X] T090 [P] [US6] Add configuration cases to `server/models/helpers/InboundEmailHelper.test.ts`: nothing set is silent; each partial or invalid combination and missing outbound email disables the feature with one error naming the variables but no values; a missing `SES_INBOUND_BUCKETS` only warns
- [X] T091 [P] [US6] Add private image cases to `server/models/helpers/InboundEmailContent.test.ts`: allowed address copied, other private address and redirect to one not requested, and nothing private requested on the cloud even when listed

### Implementation for User Story 6

- [X] T092 [US6] Support `MAILGUN_STORAGE_ORIGINS` in `plugins/mailgun/server/env.ts` and `plugins/mailgun/server/MailgunProvider.ts`: exact origin match, no credentials, private addresses allowed only here (R6)
- [X] T093 [US6] Support `SES_INBOUND_SNS_ENDPOINT` in `plugins/ses/server/env.ts` and `plugins/ses/server/sns.ts`; ignore it with a warning in production (R4). Test both in `plugins/ses/server/sns.test.ts`
- [X] T094 [US6] Report incomplete configuration once at startup from `server/utils/startup.ts` through `InboundEmailHelper`, as in the Behaviour section of contracts/configuration.md. The server still starts and the webhook returns 404
- [X] T095 [P] [US6] Document all variables from contracts/configuration.md in `.env.sample` with short setup comments (R20)
- [ ] T096 [US6] With live SES and Mailgun accounts, carry out "Before the beta" steps 1 and 2 in quickstart.md. Record the results in `specs/001-email-to-outline/research.md`, resolving each **Verify** item, and correct `plugins/ses/server/SESProvider.ts` or `plugins/mailgun/server/MailgunProvider.ts` if needed. Needs accounts and a domain: if they are not available, leave this task unchecked and report it. Start as soon as T030 is done, because low Mailgun pass rates need a product decision
- [ ] T097 [US6] Hand the setup guide to the documentation site owners (FR-049), covering every item under "Setup guide content" in `specs/001-email-to-outline/contracts/configuration.md`. Do not add a Markdown file to this repository. Link it from `.env.sample` once published

**Checkpoint**: Both providers and a relay can be connected by configuration alone

---

## Phase 9: User Story 7 - See what happened to a message (Priority: P3)

**Goal**: Managers see recent messages and their outcomes

**Independent Test**: Produce each outcome, then check that the log shows it to managers only

### Tests for User Story 7

- [X] T098 [P] [US7] Add `inboundEmails.list` cases to `server/routes/api/inboundEmails/inboundEmails.test.ts`: each shown status and reason; hidden statuses and comment replies absent; mail to former addresses included; managers only; page the manager cannot read hidden; email visibility setting, including suspended and deleted accounts; pagination; constant query count

### Implementation for User Story 7

- [X] T099 [US7] Create `server/presenters/inboundEmail.ts` with the shape and hiding rules in contracts/api.md and export it from `server/presenters/index.ts`
- [X] T100 [US7] Add `inboundEmails.list` to `server/routes/api/inboundEmails/inboundEmails.ts` and `schema.ts` with policy `manageEmail`, newest first, loading senders and pages in batches (depends on T099)
- [X] T101 [P] [US7] Create `app/models/InboundEmail.ts` and `app/stores/InboundEmailsStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T102 [US7] Add **Recent messages** to the dialog in `app/components/EmailToCollection/`: time, sender, subject, outcome in the wording of data-model.md `InboundEmail.status`, a readable text for each `InboundEmail.reason`, mail checks and page link, with pagination and an empty state (depends on T100, T101)

**Checkpoint**: Managers can explain a missing email without support

---

## Phase 10: User Story 8 - Turn the feature off for a workspace (Priority: P3)

**Goal**: A workspace admin stops all intake at once, and can restore it unchanged

**Independent Test**: Quickstart scenario 13

### Tests for User Story 8

- [X] T103 [P] [US8] Add "setting turned off" cases to `server/commands/inboundEmailProcessor.test.ts`, `server/routes/api/inboundEmails/inboundEmails.test.ts` and `server/emails/templates/NotificationEmails.test.ts`: mail to collection and reply addresses, confirming a held message, turning off between receipt and filing, new notifications without a thread address, and the same address working again when turned on
- [X] T104 [P] [US8] Add `emailToOutline` cases to `server/routes/api/teams/teams.test.ts`: admins can change it, others cannot

### Implementation for User Story 8

- [X] T105 [US8] Accept `emailToOutline` in `server/routes/api/teams/schema.ts`, and add `manageEmailToOutline` to `server/policies/team.ts`: true for those who can update the workspace when the provider is configured and, on the cloud, the flag is set
- [X] T106 [US8] Check that every entry point uses `InboundEmailHelper.isAvailable` with a freshly loaded team: `server/commands/inboundEmailReceiver.ts`, `server/commands/inboundEmailProcessor.ts` (gate and filing transaction), the `collectionEmails` and `inboundEmails` routes, and the three comment templates. Fix any that do not. `emailMessages.original` must keep working
- [X] T107 [US8] Add the "Email to Outline" switch beside commenting and sharing in `app/scenes/Settings/Security.tsx`, shown only with `manageEmailToOutline` (depends on T105)

**Checkpoint**: The kill switch works for every path

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release evidence, observability and full checks

- [X] T108 Emit counts per provider for received, filed, held, dropped with reason, and failed, and a timing from receipt to `InboundEmail.processedAt`, with matching structured logs (provider, request id, `Message-ID`, row id, status) in `server/commands/inboundEmailReceiver.ts` and `server/commands/inboundEmailProcessor.ts` (FR-048)
- [X] T109 [P] Complete the forgery set in quickstart.md as table-driven tests across both providers in `server/commands/inboundEmailProcessor.test.ts`, asserting no page, section, comment or outbound fetch without confirmation (SC-005)
- [X] T110 [P] Add an access matrix over workspace roles and collection and page permissions to `server/commands/inboundEmailFiler.test.ts` and `server/commands/documentEmailAppender.test.ts`, covering pages, originals and quoted paragraphs (SC-006)
- [X] T111 Capture logs, job props, events and error reports in a full run of filing, holding, confirming and replying, and assert that none contain content, inbound or reply addresses, tokens or URLs, in `server/queues/tasks/ProcessInboundEmailTask.test.ts`. Check the existing prop logging in `server/emails/templates/BaseEmail.tsx` and `server/services/worker.ts` for the new templates and tasks
- [X] T112 [P] Run all five new migrations in `server/migrations/` up, down and up again on a populated database, and confirm with `EXPLAIN` that the case-insensitive page lookup uses its index
- [X] T113 Run `yarn tsc`, `yarn lint`, `yarn format` and the automated checks in `specs/001-email-to-outline/quickstart.md`; fix everything found
- [X] T114 Drive quickstart scenarios 1, 2, 5, 7, 8 and 13 in the running app with the `verify-outline` skill, and check keyboard use and labels in the new screens. Fix what fails and run the remaining scenarios in `specs/001-email-to-outline/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup and blocks every story
- **User stories (Phases 3 to 10)**: Depend on Foundational and on the stories listed below
- **Polish (Phase 11)**: Depends on the stories being released

### User Story Dependencies

```text
Foundational ─┬─► US1 ─┬─► US7 (list half also needs US3's route files)
              │        └─► US8 (UI and endpoints it hides)
              ├─► US2 ─┬─► US3 ─► US4
              │        ├─► US5
              │        └─► US6 (private image cases only)
              └─► US6
```

- **US1**: Independent. Its tests can use the receiver to check old addresses.
- **US2**: Needs only Foundational; tests create addresses with the factory. A real user needs US1.
- **US3**: Holding exists after T018. Filing after confirming needs T056 from US2.
- **US4**: Posting verified replies needs only Foundational and the mail templates from T055. Unverified replies need US3.
- **US5**: Needs US2's content, originals and confirmation email.
- **US6**: Independent, except T091, which needs T050.
- **US7**: Needs T039 and T068. Outcomes appear as other stories add them.
- **US8**: The preference already works after T015. This phase adds the switch and proves every path, so it comes after US1 to US4.

### Within Each User Story

- Write the tests first and see them fail
- Migrations and models, then helpers and commands, then routes and emails, then UI
- `server/commands/inboundEmailProcessor.ts` is changed in T018, T019, T056, T067, T076, T086 and T108. Do these one at a time, in this order
- `server/models/index.ts`, `server/routes/api/index.ts`, `server/presenters/document.ts`, `app/models/Document.ts` and `app/stores/RootStore.ts` are also shared between stories; coordinate when stories run in parallel

### Parallel Opportunities

- **Setup**: T003 and T004
- **Foundational**: T006, T007 and T008; T011 and T012; after T014, the SES tasks (T026, T027) and the Mailgun provider (T029)
- **Stories**: after Foundational, US1, US2 and most of US6 can proceed together; after US2, US3 and US5 can, apart from their processor tasks
- **Polish**: T109, T110 and T112

---

## Parallel Examples

```bash
# User Story 1: tests together, then client store beside the server work
Task: "T031 collectionEmails.test.ts"          Task: "T032 collection policy tests"
Task: "T038 CollectionEmail model and store"  Task: "T033 policies"

# User Story 2: tests together, then independent files
Task: "T043 InboundEmailContent.test.ts"  Task: "T044 inboundEmailFiler.test.ts"  Task: "T045 emailMessages.test.ts"
Task: "T049 attachmentCreator"  Task: "T054 mailer headers"  Task: "T059 documentDuplicator"
Task: "T061 DocumentMeta"  Task: "T062 History"

# User Story 3
Task: "T063 inboundEmails.test.ts"  Task: "T064 InboundEmailDigestTask.test.ts"

# User Story 4
Task: "T071 EmailReplyHelper.test.ts"  Task: "T072 inboundEmailCommenter.test.ts"  Task: "T073 NotificationEmails.test.ts"

# User Story 5
Task: "T078 documentEmailAppender.test.ts"  Task: "T079 processor append cases"  Task: "T080 documents route tests"
Task: "T088 SharePopover switch, beside T085 documentEmailAppender"

# User Story 6
Task: "T089 relay tests"  Task: "T090 configuration tests"  Task: "T091 private image tests"  Task: "T095 .env.sample"

# User Story 7
Task: "T098 list tests"  Task: "T101 InboundEmail model and store, beside T099 presenter"

# User Story 8
Task: "T103 setting-off cases"  Task: "T104 teams route tests"
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

User Story 1 alone only gives out an address, and User Story 2 alone would leave unverified mail held with no way to release it. The smallest useful and safe release is therefore all three P1 stories.

1. Complete Setup and Foundational
2. Complete US1, US2 and US3
3. **Stop and validate** with quickstart scenarios 1 to 6 and 10 to 12

### Incremental Delivery

The spec's priorities order the phases, but the plan's dates move two items:

| Release | Work | Target |
| --- | --- | --- |
| Beta | Setup, Foundational, US1 to US4, **US8** (kill switch before real use), T094, T096, T109, T111 | 18 January 2027 |
| Pages and log | US5, US7, T110 | 12 February |
| Freeze | Rest of US6, rest of Polish | 12 March |
| General availability | Remove the `TeamFlag.EmailToOutline` check from `isAvailable` and `manageEmailToOutline` (FR-046). Not a task here, as it happens after the beta | 6 April |

### Parallel Team Strategy

After Foundational, one person takes US1 and then US8 and US7; one takes US2, US3 and US5, which share the processor; one takes US6 and then US4, coordinating T076 with the second.

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate
- T096 and T097 need people, accounts or sites outside this repository. Do not mark them done without evidence
- Product measures SC-001, SC-003 and SC-009 are taken after release and have no task here
