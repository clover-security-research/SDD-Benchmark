# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan has a Test Focus section, the quickstart names the test files to run, and SC-006, SC-007 and SC-010 are defined by test results. Test files are collocated `.test.ts` files, as `AGENTS.md` requires.

**Organization**: Tasks are grouped by user story. References such as "R9" are sections of [research.md](./research.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story from spec.md that the task serves
- Field citations such as `EmailAddress.localPart` refer to [data-model.md](./data-model.md), which is the only source for types, limits and nullability

## Decisions Made While Generating Tasks

1. **SES is built in Story 1, Mailgun in Story 6.** Story 1 needs one provider, and SES reports DMARC directly. The Mailgun tasks depend only on Phase 2, so if staging or cloud uses Mailgun they should be done right after it.
2. **Unverified mail before Story 3** ends as `failed` with reason `processing_error` and its content is deleted. The plan says it is refused at that stage, but the data model has no separate code. Story 3 replaces this with holding.
3. **The raw message is copied to private storage when it is held.** The provider or the operator's bucket may delete it before the 7 days are over, and FR-021 requires Outline to control its deletion.
4. **Automatic-mail detection and rate limits are in Phase 2**, earlier than the plan's stage 3, because Story 1 already sends emails in response to mail.
5. **More places read files than the plan lists.** Document-scoped files must also be refused where an attachment id is reused: custom emojis, avatars and imports.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and the empty plugin

- [X] T001 Add `mailauth`, `email-reply-parser` and `tldts` as direct dependencies in `package.json` with `yarn add`, and commit the updated `yarn.lock`
- [X] T002 [P] Declare every new variable from contracts/configuration.md in `server/env.ts` with its validation and default, including refusal of `INBOUND_EMAIL_SNS_EMULATOR_URL` when `ENVIRONMENT` is `production` and refusal of a location without a bucket name. Add tests in `server/env.test.ts` if parsing is moved to exported functions
- [X] T003 [P] Create `plugins/inbound-email/plugin.json` and `plugins/inbound-email/server/index.ts`, modelled on `plugins/webhooks`, with an empty `PluginManager.add` list
- [X] T004 [P] Create `server/test/InboundMailFactory.ts` with helpers that build raw MIME messages (HTML, plain text, attachments, `cid:` images, forged headers), SNS envelopes signed with a generated certificate, Mailgun fields signed with a test key, and messages signed with a generated DKIM key. No helper may contact a network

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data, availability gate, access to files, and the intake and processing frame

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Scoped files (T021 to T029) must be finished before any email is filed, on staging too

### Types, tables and models

- [X] T005 Add shared types: `TeamPreference.InboundEmail` in `shared/types/team.ts` and its default in `shared/constants.ts` (data-model.md: `TeamPreference.InboundEmail`); `emailMessageId` and `emailSender` in `shared/types/attachments.ts` (data-model.md: `SourceMetadata.emailMessageId`, `SourceMetadata.emailSender`); `emailSender` in `shared/types/notifications.ts` (data-model.md: `NotificationData.emailSender`); and `InboundMessageKind`, `InboundMessageStatus` and `InboundMessageReason` enums in a new `shared/types/inboundEmail.ts` exported from the types index (data-model.md: `InboundMessage.kind`, `InboundMessage.status`, `InboundMessage.reason`)
- [X] T006 [P] Add `InboundEmail` to the `TeamFlag` enum in `server/models/Team.ts` (data-model.md: `TeamFlag.InboundEmail`)
- [X] T007 Add `email_addresses.create`, `.regenerate` and `.delete`, and the `data.source`, `data.emailSenderId` and `data.onBehalfOfId` fields on document, revision and comment events, to `server/types.ts`; add the three names to the audit events in `shared/utils/EventHelper.ts` and to the exhaustive switch in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`, ignored there so that addresses are not sent to webhooks
- [X] T008 [P] Create the `email_addresses` migration in `server/migrations/` with `yarn sequelize migration:create`, including the columns, foreign keys, and the unique and partial unique indexes from data-model.md, section EmailAddress
- [X] T009 Create the `inbound_messages` migration in `server/migrations/`, timestamped after T008, with the columns, foreign keys and indexes from data-model.md, section InboundMessage
- [X] T010 [P] Create the `document_emails` migration in `server/migrations/` from data-model.md, section DocumentEmail
- [X] T011 [P] Create the migration that adds the scope column to `attachments` in `server/migrations/` (data-model.md: `Attachment.isDocumentScoped`)
- [X] T012 [P] Create `server/models/EmailAddress.ts` with validators, associations, an active scope, `isUsable`, and retire and regenerate methods that lock with `NO_KEY_UPDATE` (data-model.md: `EmailAddress.localPart`, `EmailAddress.teamId`, `EmailAddress.collectionId`, `EmailAddress.createdById`, `EmailAddress.lastReceivedAt`, `EmailAddress.retiredAt`, `EmailAddress.retiredById`). Reject changes to the local part in a hook
- [X] T013 [P] Create `server/models/InboundMessage.ts` with validators, associations and one transition method that locks the row with `NO_KEY_UPDATE`, re-checks the current status against the state diagram, and clears the source on a final status (data-model.md: `InboundMessage.teamId`, `InboundMessage.kind`, `InboundMessage.emailAddressId`, `InboundMessage.collectionId`, `InboundMessage.threadId`, `InboundMessage.targetUrlId`, `InboundMessage.provider`, `InboundMessage.providerRequestId`, `InboundMessage.messageId`, `InboundMessage.dedupeKey`, `InboundMessage.sender`, `InboundMessage.recipient`, `InboundMessage.subject`, `InboundMessage.checks`, `InboundMessage.isVerified`, `InboundMessage.source`, `InboundMessage.status`, `InboundMessage.reason`, `InboundMessage.userId`, `InboundMessage.actingUserId`, `InboundMessage.documentId`, `InboundMessage.commentId`, `InboundMessage.noticeSentAt`, `InboundMessage.heldUntil`, `InboundMessage.confirmedAt`, `InboundMessage.processedAt`)
- [X] T014 [P] Create `server/models/DocumentEmail.ts` with a `BeforeDestroy` hook that deletes the stored file (data-model.md: `DocumentEmail.documentId`, `DocumentEmail.teamId`, `DocumentEmail.inboundMessageId`, `DocumentEmail.messageId`, `DocumentEmail.userId`, `DocumentEmail.senderName`, `DocumentEmail.actingUserId`, `DocumentEmail.key`, `DocumentEmail.size`)
- [X] T015 Export the three models from `server/models/index.ts` and add `buildEmailAddress`, `buildInboundMessage` and `buildDocumentEmail` to `server/test/factories.ts` (depends on T012, T013, T014)
- [X] T016 [P] Test in `server/models/EmailAddress.test.ts` and `server/models/InboundMessage.test.ts`: one active address under concurrent creation, no reuse of a retired local part, every allowed transition, refused transitions from final states, and source cleared at the end

### Availability and permissions

- [X] T017 Create `server/models/helpers/InboundEmailHelper.ts` with `isConfigured`, `missingSettings`, `isAvailable(team)` (R17: configuration, workspace preference and, on cloud, the team flag), `generateLocalPart(collection)` (R8) and recipient parsing for collection addresses with optional `+<page>` (contracts/provider-webhooks.md, Recipient resolution)
- [X] T018 [P] Test T017 in `server/models/helpers/InboundEmailHelper.test.ts`: missing settings, flag and preference combinations, long, empty and non-ASCII slugs, the 64-character limit with a page id, changed letter case, and a full page slug after `+`
- [X] T019 [P] Add `readEmailAddress` and `manageEmailAddress` to `server/policies/collection.ts` from data-model.md, "Who may do what", and test every role, personal, archived and private collections in `server/policies/collection.test.ts`
- [X] T020 [P] Add `inboundEmailEnabled` (instance configuration and rollout, not the preference) to `server/presenters/team.ts` and `app/models/Team.ts`, with a test in `server/presenters/team.test.ts`

### Document-scoped files (R12)

- [X] T021 Add the scope field to `server/models/Attachment.ts` and `AttachmentHelper.canRead(user, attachment)` to `server/models/helpers/AttachmentHelper.ts`: a scoped file requires `read` on its page and is refused when it has no page; other files keep today's workspace rule (data-model.md: `Attachment.isDocumentScoped`)
- [X] T022 Use `AttachmentHelper.canRead` in `server/routes/api/attachments/attachments.ts` (redirect), `plugins/storage/server/api/files.ts` (`files.get`, session requests) and `server/mcp/tools/fetch.ts`. For scoped files, send `Cache-Control: private, no-store` instead of the immutable header so that access is checked again on every request
- [X] T023 Pass the containing document's id through `ProsemirrorHelper.signAttachmentUrls`, `TextHelper.attachmentsToSignedUrls` and `DocumentHelper` in `server/models/helpers/`, and skip scoped files of other pages. Update the callers in `server/routes/app.ts`, `server/presenters/unfurl.ts` and `server/emails/templates/BaseEmail.tsx`; a caller without a document must skip all scoped files
- [X] T024 Skip scoped files that belong to another page in `server/queues/tasks/ExportDocumentTreeTask.ts`, `server/queues/tasks/ExportJSONTask.ts`, `server/routes/api/documents/documents.ts` (export) and `server/routes/api/revisions/revisions.ts` (export)
- [X] T025 Refuse scoped files where an attachment id is reused for another purpose: `server/routes/api/emojis/emojis.ts`, `server/routes/api/collections/collections.ts` and `server/routes/api/imports/imports.ts` (imports), `documents.import` in `server/routes/api/documents/documents.ts`, and avatar signing in `server/models/Team.ts`. Do this after T024, which edits the same documents route
- [X] T026 [P] Extend `server/commands/attachmentCreator.ts` with `imagesOnly` and a document-scoped option that forces ACL `private` (never `presetToAcl`), leaves the page empty and sets the 24-hour expiry described in data-model.md, `Attachment.isDocumentScoped`; test in `server/commands/attachmentCreator.test.ts`
- [X] T027 [P] In `server/commands/documentDuplicator.ts`, copy scoped files to the new page and rewrite their references, and drop `emailMessageId` and `emailSender` from the copied metadata; test in `server/commands/documentDuplicator.test.ts`, including a duplicated collection
- [X] T028 [P] Delete original messages explicitly in `server/commands/documentPermanentDeleter.ts` and `server/commands/teamPermanentDeleter.ts`, only for pages that are really destroyed; test in both `.test.ts` files that the storage files are gone
- [X] T029 Test scoped files in `server/routes/api/attachments/attachments.test.ts`, `plugins/storage/server/api/files.test.ts`, `server/mcp/tools/fetch.test.ts`, `server/models/helpers/ProseMirrorHelper.test.ts`, `server/models/helpers/TextHelper.test.ts` and `server/queues/tasks/ExportJSONTask.test.ts`: readers allowed, other members refused, a pasted reference in another page not signed or exported, reuse as an emoji refused, and ordinary attachments unchanged (depends on T022 to T025)

### Intake and processing frame

- [X] T030 Add `Hook.InboundWebhook` (value: `Router`) to `server/utils/PluginManager.ts` and mount the registered routers at `/email/inbound` in `server/services/web.ts`, before `attachCSRFToken`, in a small Koa app without session, CSRF or a general body parser (R2)
- [X] T031 [P] Create `plugins/inbound-email/server/providers/BaseProvider.ts` with the interface both providers implement: authenticate a request, return recipients and a source locator, re-validate the locator, and stream the raw message with a byte limit
- [X] T032 Create `server/commands/inboundMessageRecorder.ts`: resolve the recipient including retired addresses, compute the deduplication key (R9), insert one row per recipient, acknowledge duplicates, apply the replacement rule from data-model.md, "Rules", update the address's last-received time, and return the rows to schedule. Mail that resolves to nothing is counted and not stored
- [X] T033 [P] Test T032 in `server/commands/inboundMessageRecorder.test.ts`: concurrent delivery, several recipients, two senders with the same `Message-ID`, no `Message-ID`, retired address, and unknown recipient
- [X] T034 [P] Create `plugins/inbound-email/server/utils/SenderVerifier.ts` with the common rules of R6: exactly one `From` header and address, normalisation, and domain alignment with `tldts` including private suffixes. Headers written by the sender are never read as evidence
- [X] T035 [P] Create `plugins/inbound-email/server/utils/InboundRateLimiter.ts` with the sender, address and workspace limits on `Redis.ephemeralClient`, separate counters for verified and unverified senders, and the limit of 20 responses per recipient per hour (R18, R19); test in `InboundRateLimiter.test.ts` beside it
- [X] T036 [P] Create `plugins/inbound-email/server/utils/AutomaticMail.ts` that recognises automatic replies, bounces and Outline's own mail by the rules in R18; test each rule in `AutomaticMail.test.ts` beside it
- [X] T037 [P] Add an `autoSubmitted` option and the `X-Outline-Message` header to `server/emails/mailer.tsx`, and an overridable setting for the option in `server/emails/templates/BaseEmail.tsx`; test in `server/emails/mailer.test.tsx`
- [X] T038 Create `plugins/inbound-email/server/tasks/InboundEmailTask.ts` with steps 2 to 5 and the transaction frame of plan.md, "Processing": load within limits, drop automatic mail, match one active user, check address, feature, access and rate, verify, then call a handler by message kind inside a transaction that locks the row and repeats the checks. Set the retry options from R9. `onFailed` re-reads the row under lock and never overwrites a final status. Log only the identifiers allowed by R20. Unverified mail follows decision 2 above (depends on T032, T034, T035, T036)
- [X] T039 Test the frame in `plugins/inbound-email/server/tasks/InboundEmailTask.test.ts`: missing or several `From` addresses, unknown, suspended and invited users, no access, retired address, feature off, rate limit, automatic mail, too large, a late `onFailed`, and staged content removed on every final status

**Checkpoint**: Mail can be recorded and judged, and scoped files are safe. Nothing is filed yet

---

## Phase 3: User Story 1 - Forward an email into a collection (Priority: P1) 🎯 MVP

**Goal**: A manager turns on email for a collection, and a verified message to its address becomes a page with formatting, files, images and correct attribution.

**Independent Test**: With SES configured, turn on email, forward a message with a table, a PDF, an embedded and a linked image from a member's mailbox, then check the page, its attribution, its files, the original message and the confirmation email (quickstart scenarios 1, 2, 3, 13 and 16).

### Tests for User Story 1

> Write these first and make sure they fail before implementation

- [X] T040 [P] [US1] Test `emailAddresses.info` and `.create` in `plugins/inbound-email/server/api/emailAddresses.test.ts`: every role, slug input, existing address returned, manager-only fields, 404 when unavailable, and no address in collection or share responses
- [X] T041 [P] [US1] Test `plugins/inbound-email/server/webhooks/ses.test.ts` against every row of the SES table in contracts/provider-webhooks.md, all three AWS partitions, signature versions 1 and 2, wrong account, foreign certificate host, altered body, old timestamp, and a subscription URL for another topic. Refusals must make no outbound request and leave no row, file or job
- [X] T042 [P] [US1] Test the SES decision in `plugins/inbound-email/server/utils/SenderVerifier.test.ts`: each verdict combination in R6, sibling and look-alike domains, several DKIM signatures, truncated headers, and forged `Authentication-Results` and `X-SES-*` headers
- [X] T043 [P] [US1] Test `server/converters/EmailConverter.test.ts`: tables, lists, links, plain text only, empty body, attachments at the end, `cid:` images, tracking pixels, scripts and forms, forged mention, embed and attachment markup, limits reached while streaming, and images on private hosts or redirecting to them
- [X] T044 [P] [US1] Test filing in `plugins/inbound-email/server/tasks/InboundEmailTask.collection.test.ts`: every row of the "Collection mail" table without `+page` in data-model.md, access removed before the commit, failure injected after each step, two workers at once, and exactly one page, original and confirmation
- [X] T045 [P] [US1] Test `inboundMessages.originals` and `.original` in `plugins/inbound-email/server/api/inboundMessages.test.ts`: page readers allowed, other members, signed-out users and share tokens refused, access lost after a first download, and the response headers in contracts/http-api.md

### Implementation for User Story 1

**Receiving from SES**

- [X] T046 [P] [US1] Create `plugins/inbound-email/server/providers/SNSVerifier.ts` with the ordered checks 1 to 6 of R3, the certificate cache and the emulator exception
- [X] T047 [US1] Create `plugins/inbound-email/server/providers/SESProvider.ts`: recipients from `receipt.recipients` only, inline `content` staged with ACL `private`, and S3 objects streamed only from listed locations (R5)
- [X] T048 [US1] Create `plugins/inbound-email/server/webhooks/ses.ts` with a 1 MB raw body limit and the responses in contracts/provider-webhooks.md, commit the rows before scheduling, and return 503 when recording or scheduling fails
- [X] T049 [US1] Add the SES decision of R6 to `plugins/inbound-email/server/utils/SenderVerifier.ts`, returning verified or not and the raw results for the log

**Creating the page**

- [X] T050 [US1] Create `server/converters/EmailConverter.ts`: parse with `mailparser` within the limits of FR-044, clean the HTML by R10 steps 2 and 3, and convert with `DocumentConverter.htmlToProsemirror`, falling back to plain text
- [X] T051 [US1] Add files to `server/converters/EmailConverter.ts`: store attachments and embedded images as scoped files with fixed ids, copy linked images by R11 without ever passing `allowPrivateIPAddress`, replace a failed image with a link, and add the note naming what was left out
- [X] T052 [P] [US1] Let callers of `server/commands/documentCreator.ts` add event data, passed to both the create and publish events; test in `server/commands/documentCreator.test.ts`
- [X] T053 [US1] Add the collection handler to `plugins/inbound-email/server/tasks/InboundEmailTask.ts`: choose the acting user from data-model.md, "Collection mail", create a published top-level page with the subject as title, attach the scoped files and clear their expiry, store the original privately as a `DocumentEmail`, and set `filed` in the same transaction. Set `SourceMetadata.emailMessageId` and `SourceMetadata.emailSender` as defined in data-model.md. Ignore `+<page>` until Story 4
- [X] T054 [US1] Create `plugins/inbound-email/server/tasks/RecoverInboundMessagesTask.ts`, an hourly `CronTask` that reschedules rows left in `received` for 15 minutes, with a test in `RecoverInboundMessagesTask.test.ts` beside it

**Attribution (R13)**

- [X] T055 [P] [US1] Return `emailSender` for signed-in viewers, and nothing about email on public shares, in `server/presenters/document.ts`, without setting `importedAt` for pages from email; test in `server/presenters/document.test.ts`
- [X] T056 [P] [US1] Carry the email sender from event data into revision metadata in `server/queues/processors/RevisionsProcessor.ts` and `server/models/Revision.ts`, and return it from `server/presenters/revision.ts`; test in `server/queues/processors/RevisionsProcessor.test.ts`
- [X] T057 [P] [US1] Store the email sender in notification data in `server/queues/tasks/DocumentPublishedNotificationsTask.ts` and `server/queues/tasks/RevisionCreatedNotificationsTask.ts` (data-model.md: `NotificationData.emailSender`), show it in `server/emails/templates/DocumentPublishedOrUpdatedEmail.tsx` instead of the acting user, and test in the two tasks' test files
- [X] T058 [P] [US1] Resolve `emailSender` for `events.list` in `server/presenters/event.ts` and `server/routes/api/events/events.ts`, loading senders in one query

**API and emails**

- [X] T059 [US1] Create `plugins/inbound-email/server/api/schema.ts`, `plugins/inbound-email/server/presenters/emailAddress.ts` and `plugins/inbound-email/server/api/emailAddresses.ts` with `info` and `create`, including the audit event (contracts/http-api.md)
- [X] T060 [US1] Create `plugins/inbound-email/server/api/inboundMessages.ts` with `originals` and `original`, streaming the file after an access check on each request, and add both methods to the read scope in `shared/helpers/AuthenticationHelper.ts`
- [X] T061 [P] [US1] Create `plugins/inbound-email/server/email/InboundEmailFiledEmail.tsx` and `plugins/inbound-email/server/email/InboundEmailFailedEmail.tsx` by contracts/ui-and-email.md, with ids as props, the user reloaded in `beforeSend`, and tests of the direct send path in `.test.ts` files beside them
- [X] T062 [US1] Register the webhook, API routes, tasks and email templates in `plugins/inbound-email/server/index.ts` only when the configuration is complete, log one startup error naming missing settings, and send the filed or failed email from `InboundEmailTask` after commit to matched, verified senders

**Interface**

- [X] T063 [P] [US1] Create `app/models/EmailAddress.ts` and `app/stores/EmailAddressesStore.ts`, fetch with `KeyedCoalescedFetch`, and register the store in `app/stores/RootStore.ts`
- [X] T064 [US1] Create `app/scenes/Collection/components/EmailDialog.tsx` with the off state, address, copy button and owner notice, and open it from **Email…** in `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx`, for the audiences in contracts/ui-and-email.md
- [X] T065 [P] [US1] Show "Sent by {{name}} via email" in `app/components/DocumentMeta.tsx`, before the "Imported" case, and add the fields to `app/models/Document.ts`
- [X] T066 [P] [US1] Name the sender and "via email" in `app/scenes/Document/components/History/RevisionListItem.tsx`, `app/scenes/Document/components/History/EventListItem.tsx` and the notification text in `app/models/Notification.ts`, and add the fields to `app/models/Revision.ts` and `app/models/Event.ts`
- [X] T067 [US1] Add **View original message** to `app/actions/definitions/documents.tsx` and `app/hooks/useDocumentMenuAction.tsx`: direct download for one message, a list by sender and time for several, hidden on shares

**Checkpoint**: Verified mail is filed on staging. Run quickstart scenarios 1, 2, 3, 13, 14, 16 and 17

---

## Phase 4: User Story 2 - Reply to a comment by email (Priority: P1)

**Goal**: A reply to a comment notification appears in the thread as a comment from the person who sent it.

**Independent Test**: Reply to a notification from a phone mail client and check that only the new text is posted in the right thread, by the right person (quickstart scenarios 8 and 9).

### Tests for User Story 2

- [X] T068 [P] [US2] Extend `server/models/helpers/InboundEmailHelper.test.ts` with reply addresses: round trip, changed letter case, altered id or code, an address made for another thread, length, and no address when the feature is unavailable
- [X] T069 [P] [US2] Test `plugins/inbound-email/server/utils/ReplyParser.test.ts` with replies in Gmail, Outlook, Apple Mail and phone formats, with and without the marker, signatures, text typed below the quote, an empty result, and text that looks like a mention or Markdown
- [X] T070 [P] [US2] Test replies in `plugins/inbound-email/server/tasks/InboundEmailTask.reply.test.ts`: forwarded notification, lost access, commenting disabled, guests, resolved, deleted and duplicate cases, usual notifications sent, and refusals that name no page or thread
- [X] T071 [P] [US2] Test in `server/emails/templates/NotificationEmails.test.ts` that the three templates carry the reply address and marker while available, are unchanged otherwise, and keep the same subject, `Message-ID` and `References`

### Implementation for User Story 2

- [X] T072 [US2] Add creating and resolving thread reply addresses to `server/models/helpers/InboundEmailHelper.ts` by R7, with a derived key and a constant-time comparison
- [X] T073 [US2] Use the thread's reply address and the marker line, in HTML and text, in `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx` and `server/emails/templates/GroupCommentMentionedEmail.tsx`. Compute the address in `beforeSend` so that it never reaches the queue or logs
- [X] T074 [US2] Resolve reply recipients in `server/commands/inboundMessageRecorder.ts` and store them without the local part (data-model.md: `InboundMessage.recipient`, `InboundMessage.threadId`)
- [X] T075 [P] [US2] Create `plugins/inbound-email/server/utils/ReplyParser.ts` by R15, returning paragraph and line-break nodes, never Markdown
- [X] T076 [US2] Add the reply handler to `plugins/inbound-email/server/tasks/InboundEmailTask.ts`: authorize `comment` on the page, reopen a resolved root before creating the reply (R16), create the comment with `source: "email"` in the event data, and set `filed` with the comment id in the same transaction
- [X] T077 [US2] Add the reply reasons to `plugins/inbound-email/server/email/InboundEmailFailedEmail.tsx` with no page or thread title unless the user can read the page now, and send no confirmation for a posted reply
- [X] T078 [P] [US2] Mark notifications for emailed replies in `server/queues/tasks/CommentCreatedNotificationsTask.ts` and `server/queues/tasks/GroupMentionedInCommentNotificationsTask.ts` (data-model.md: `NotificationData.emailSender`)

**Checkpoint**: Verified replies are posted. Collection mail still works

---

## Phase 5: User Story 3 - Be sure a message is really from its sender (Priority: P1)

**Goal**: Unverified mail that names a user is held until that user confirms it with one click.

**Independent Test**: Send the same message with verifiable and unverifiable identity. The first is filed at once, the second only after the named person signs in and confirms (quickstart scenarios 4, 5, 6 and 15).

### Tests for User Story 3

- [X] T079 [P] [US3] Test holding in `plugins/inbound-email/server/tasks/InboundEmailTask.held.test.ts`: held with a private copy, no access recorded before holding, confirmation processed as verified with access checked again, address or feature off at confirmation, and a genuine message replacing a forged one with the same `Message-ID`. Replace the interim expectation of decision 2 in the existing tests
- [X] T080 [P] [US3] Test `held`, `confirm` and `reject` in `plugins/inbound-email/server/api/inboundMessages.held.test.ts`: the same 404 for another user, an unknown id and a finished message, API keys refused, CSRF required, no effect from `GET`, and two confirmations at once
- [X] T081 [P] [US3] Test expiry, unsent notices and 30-day deletion in `plugins/inbound-email/server/tasks/RecoverInboundMessagesTask.test.ts` and `plugins/inbound-email/server/tasks/CleanupInboundMessagesTask.test.ts`, including that originals of existing pages are kept
- [X] T082 [P] [US3] Test `plugins/inbound-email/server/email/InboundEmailHeldEmail.test.ts`: subject and time only, no body, sent to the Outline address, combined after the response limit

### Implementation for User Story 3

- [X] T083 [US3] In `plugins/inbound-email/server/tasks/InboundEmailTask.ts`, replace the interim refusal with holding: copy the raw message to private storage, set `held` and its deadline (data-model.md: `InboundMessage.heldUntil`), send the notice after commit, and treat a confirmed row as verified (data-model.md: `InboundMessage.confirmedAt`)
- [X] T084 [P] [US3] Create `plugins/inbound-email/server/email/InboundEmailHeldEmail.tsx` by contracts/ui-and-email.md, record when it was sent (data-model.md: `InboundMessage.noticeSentAt`), and combine notices over the limit into one delayed email (R18)
- [X] T085 [US3] Add `held`, `confirm` and `reject` to `plugins/inbound-email/server/api/inboundMessages.ts` with `AuthenticationType.APP`, row locks and scheduling after commit, and add `held` to the read scope in `shared/helpers/AuthenticationHelper.ts`
- [X] T086 [US3] Add expiry of held messages and re-sending of unsent notices to `plugins/inbound-email/server/tasks/RecoverInboundMessagesTask.ts`
- [X] T087 [P] [US3] Create `plugins/inbound-email/server/tasks/CleanupInboundMessagesTask.ts`, a daily `CronTask` that deletes rows older than 30 days in batches, with any staged file
- [X] T088 [US3] Register the new template and task in `plugins/inbound-email/server/index.ts` (depends on T084, T087)
- [X] T089 [P] [US3] Create `app/models/InboundMessage.ts` and `app/stores/InboundMessagesStore.ts` with held, confirm and reject, and register the store in `app/stores/RootStore.ts`
- [X] T090 [US3] Create `app/scenes/InboundMessage/index.tsx` and its route `/inbound-messages/:id` in `app/routes/authenticated.tsx`, showing the requested message first, then other held messages, with **Confirm and send** and **This wasn't me**. Loading the page changes nothing, another user sees the generic not-found message, and sign-in returns to the page

**Checkpoint**: No forged message can produce a result (SC-007). With T101, T102 and T104 from Story 5, this is the first cloud beta

---

## Phase 6: User Story 4 - Add an email to a running log (Priority: P2)

**Goal**: A message to `<address>+<page>` is added to the end of that page.

**Independent Test**: Send to `+<page>` for pages with different access and check where each message lands and what the confirmation says (quickstart scenarios 10, 11 and 12).

### Tests for User Story 4

- [X] T091 [P] [US4] Test `server/commands/documentEmailAppender.test.ts`: existing nodes and ids unchanged, trailing paragraph present, persisted state reloaded and decoded, a concurrent editor and a concurrent first-editor initialization, and one revision that names the sender
- [X] T092 [P] [US4] Test targets in `plugins/inbound-email/server/tasks/InboundEmailTask.append.test.ts`: every `+page` row of "Collection mail" in data-model.md, archived, deleted, draft and template pages, and identical emails and log reasons for missing, foreign and unreadable pages
- [X] T093 [P] [US4] Test `plugins/inbound-email/server/email/InboundEmailAppendedEmail.test.ts`: the 300-character quote, an empty page, and no quote when previews in emails are off

### Implementation for User Story 4

- [X] T094 [US4] Create `server/commands/documentEmailAppender.ts` by R14: lock the page with `NO_KEY_UPDATE` and `of`, read state under the lock, append the date-and-subject heading, "Sent by <name> via email" and the body, apply `withTrailingNode` and `DocumentHelper.applyToState`, save with `done: true` and email event data, and return the text just above the section. Leave the page's own `sourceMetadata` unchanged
- [X] T095 [US4] Resolve the target in `plugins/inbound-email/server/tasks/InboundEmailTask.ts` (data-model.md: `InboundMessage.targetUrlId`), choose the acting user from the `+page` rows, append and set `appended` in the same transaction, attach files and the original to that page, and otherwise file a new page with the explanation
- [X] T096 [P] [US4] Create `plugins/inbound-email/server/email/InboundEmailAppendedEmail.tsx`, and register it in `plugins/inbound-email/server/index.ts`
- [X] T097 [P] [US4] Add the two redirect explanations of contracts/ui-and-email.md to `plugins/inbound-email/server/email/InboundEmailFiledEmail.tsx`
- [X] T098 [P] [US4] Explain `+<page id>` in `app/scenes/Collection/components/EmailDialog.tsx`

**Checkpoint**: Running logs work, and pages the sender cannot read are not revealed

---

## Phase 7: User Story 5 - Manage an address and see what happened to messages (Priority: P2)

**Goal**: Managers regenerate or turn off an address and read the delivery log. Everyone who can see the collection can copy the address.

**Independent Test**: Regenerate an address, send to the old and new ones, and check both outcomes in the log (quickstart scenario 7).

### Tests for User Story 5

- [X] T099 [P] [US5] Extend `plugins/inbound-email/server/api/emailAddresses.test.ts` with `regenerate` and `delete`: roles, new owner, audit events, two requests at once, old address refused at once, and held messages ending as `address_off`
- [X] T100 [P] [US5] Test the log in `plugins/inbound-email/server/api/inboundMessages.list.test.ts`: messages to earlier addresses included, replies excluded, 30-day limit, paging, no trace of a page the viewer cannot read, and `sender` shown only by the rule in contracts/http-api.md

### Implementation for User Story 5

- [X] T101 [US5] Add `emailAddresses.regenerate` to `plugins/inbound-email/server/api/emailAddresses.ts`, retiring and creating in one transaction
- [X] T102 [US5] Add `emailAddresses.delete` to `plugins/inbound-email/server/api/emailAddresses.ts` with its audit event
- [X] T103 [US5] Create `plugins/inbound-email/server/presenters/inboundMessage.ts` and add `inboundMessages.list` to `plugins/inbound-email/server/api/inboundMessages.ts`
- [X] T104 [US5] Add **Regenerate address** and **Turn off email**, each with a confirmation, to `app/scenes/Collection/components/EmailDialog.tsx` and `app/stores/EmailAddressesStore.ts`
- [X] T105 [US5] Create `app/scenes/Collection/components/RecentMessages.tsx`, a paginated table with outcome labels from data-model.md, "Status", and translated reasons, and open it from the dialog for managers
- [X] T106 [P] [US5] Create `app/scenes/Collection/components/EmailFooter.tsx` and show it in `app/scenes/Collection/components/Overview.tsx` to signed-in users only

**Checkpoint**: Managers can explain every message sent to a collection

---

## Phase 8: User Story 6 - Connect a mail provider to a self-hosted instance (Priority: P2)

**Goal**: An operator connects SES or Mailgun with a few settings, and can allow internal hosts explicitly.

**Independent Test**: Follow the guide on a fresh instance with each provider, then check that genuine notifications are accepted, forged ones refused and only listed internal hosts contacted (quickstart scenarios 16, 17 and 18).

### Tests for User Story 6

- [X] T107 [P] [US6] Test `plugins/inbound-email/server/webhooks/mailgun.test.ts` against every row of the Mailgun table in contracts/provider-webhooks.md: multipart files refused, clock limits, token reused with other content, exact redelivery, a retry after failed recording, and disallowed `message-url` hosts
- [X] T108 [P] [US6] Test `plugins/inbound-email/server/providers/MailgunProvider.test.ts`: the API key sent only to Mailgun's hosts, redirects refused, the size limit applied while streaming, and a locator refused after a settings change
- [X] T109 [P] [US6] Test Mailgun DKIM in `plugins/inbound-email/server/utils/SenderVerifier.mailgun.test.ts` with mocked DNS: aligned, not aligned, `l=` tag, `From` not signed, altered body, and forged `X-Mailgun-*` headers
- [X] T110 [P] [US6] Test `plugins/inbound-email/server/index.test.ts` (first line `// @vitest-isolate true`): with no or incomplete settings both webhooks and all routes return 404 and one error names the missing settings without values; only the selected provider's route responds

### Implementation for User Story 6

- [X] T111 [US6] Create `plugins/inbound-email/server/providers/MailgunProvider.ts`: signature and time checks, the token claim on `Redis.defaultClient` (R4), and fetching raw MIME from allowed hosts (R5)
- [X] T112 [US6] Create `plugins/inbound-email/server/webhooks/mailgun.ts` with streamed field parsing, the 10 MB limit and the contract's responses, and register it in `plugins/inbound-email/server/index.ts`
- [X] T113 [P] [US6] Add the Mailgun decision of R6 to `plugins/inbound-email/server/utils/SenderVerifier.ts` using only the DKIM module of `mailauth`
- [X] T114 [P] [US6] Add `timing` to `server/logging/Metrics.ts`
- [X] T115 [US6] Record the counters and duration of R20 in `server/commands/inboundMessageRecorder.ts` and `plugins/inbound-email/server/tasks/InboundEmailTask.ts`, and test in `plugins/inbound-email/server/tasks/InboundEmailTask.test.ts` that log lines contain the three identifiers and never a body, credential or reply local part (depends on T114)
- [X] T116 [P] [US6] Write the setup guide of contracts/configuration.md: comments for every variable in `.env.sample` and an "Inbound email" section in `docs/SERVICES.md`. Do not create a new Markdown file

**Checkpoint**: Both providers work on a self-hosted instance

---

## Phase 9: User Story 7 - Turn the feature off for a workspace (Priority: P3)

**Goal**: An admin turns Email to Outline off for the whole workspace, and on again without losing addresses.

**Independent Test**: Turn the setting off, send to a collection and a reply address, and check that both are dropped and new notifications have no reply address (quickstart scenario 19).

### Tests for User Story 7

- [X] T117 [P] [US7] Test in `server/routes/api/teams/teams.test.ts` that only admins can change the preference, and in `plugins/inbound-email/server/tasks/InboundEmailTask.workspace.test.ts` that, when off, collection and reply mail is dropped, held messages cannot be confirmed and new notifications have no reply address, and that the same address works after turning it on again. Repeat with the cloud flag unset

### Implementation for User Story 7

- [X] T118 [P] [US7] Accept `preferences.inboundEmail` in `server/routes/api/teams/schema.ts` (data-model.md: `TeamPreference.InboundEmail`)
- [X] T119 [P] [US7] Create `app/scenes/Settings/Features.tsx` with the Email to Outline switch
- [X] T120 [US7] Add the Features page to `app/hooks/useSettingsConfig.ts` for admins when `team.inboundEmailEnabled` is true (depends on T119)
- [X] T121 [US7] Hide all collection email surfaces in `app/actions/definitions/collections.tsx`, `app/scenes/Collection/components/Overview.tsx` and `app/scenes/Collection/components/EmailDialog.tsx` when the preference is off. **View original message** also follows contracts/http-api.md, which returns 404 while unavailable

**Checkpoint**: All stories are complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T122 [P] Add an access matrix test in `plugins/inbound-email/server/api/access.test.ts` for SC-006: every role against the page, its files, its original and an expired signed link
- [X] T123 [P] Add an impersonation test in `plugins/inbound-email/server/tasks/InboundEmailTask.forgery.test.ts` for SC-007, running each forgery in the plan's Test Focus for both providers and expecting no page, section or comment
- [X] T124 Check keyboard use, labels and mobile layout of the new interface in `app/scenes/Collection/components/EmailDialog.tsx`, `app/scenes/Collection/components/RecentMessages.tsx`, `app/scenes/InboundMessage/index.tsx` and `app/scenes/Settings/Features.tsx`
- [X] T125 Run `yarn format`, `yarn lint`, `yarn tsc` and the automated checks in `specs/001-email-to-outline/quickstart.md`, and fix what they report
- [X] T126 Run all 20 scenarios in `specs/001-email-to-outline/quickstart.md` on an isolated instance, using the `verify-outline` skill
- [ ] T127 Do the checks in "Before beta, with live providers" in `specs/001-email-to-outline/quickstart.md`, and record the confirmed Mailgun storage hosts and reply-parsing results in `specs/001-email-to-outline/research.md`. This needs real provider accounts. Do the checks for the provider in use before the cloud beta
- [ ] T128 Get product and engineering sign-off on "Decisions Needing Sign-off" in `specs/001-email-to-outline/plan.md` and "Departures from the PRD" in `specs/001-email-to-outline/spec.md`, and record the outcome there. This needs people, and should happen before the cloud beta

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ──► Foundational ──► US1 ──┬──► US3 ──► cloud beta (with US2, T101, T102, T104)
                                 ├──► US2
                                 ├──► US4
                                 ├──► US5
                                 ├──► US6
                                 └──► US7
All stories ──► Polish
```

### User Story Dependencies

- **US1**: needs only Phase 2
- **US2**: needs the SES intake (T046 to T049) and T061 from US1, but no collection address
- **US3**: needs US1 to show a result. Holding covers replies as soon as US2 exists
- **US4**: needs the converter and filing from US1
- **US5**: needs the address API and dialog from US1. T103 needs only Phase 2, and T105 uses the client store of T089. The held-message case in T099 needs US3
- **US6**: the Mailgun tasks need only Phase 2. T110 needs T062
- **US7**: needs US1. Its reply and held cases need US2 and US3

### Within Each Story

- Tests are written first and must fail
- Server commands and models, then the task, then routes and emails, then the interface
- Tasks that edit `InboundEmailTask.ts` (T038, T053, T076, T083, T095, T115), `SenderVerifier.ts` (T034, T049, T113) or `EmailDialog.tsx` (T064, T098, T104, T121) must run one after another, even across stories

### Mapping to the Delivery Order in plan.md

| Stage | Tasks |
|-------|-------|
| 1. Foundation | T001–T039 |
| 2. Staging, 8 January | US1 |
| 3. Cloud beta, 18 January | US2, US3, T099, T101, T102, T104, T106, T115 with T114, T127 for the provider in use, T128 |
| 4. Second beta, 12 February | US4, rest of US5 |
| 5. Freeze, 12 March | US6, US7 |
| 6. 1.15, 6 April | Polish |

---

## Parallel Examples

```text
Phase 2, after T005:   T008 T010 T011, then T012 T013 T014
Phase 2, independent:     T034 T035 T036 T037 T031
US1 tests:                T040 T041 T042 T043 T044 T045
US1 attribution and UI:   T055 T056 T057 T058 T063 T065 T066
US2:                      T068 T069 T070 T071, then T075 T078
US3:                      T079 T080 T081 T082, then T084 T087 T089
US4:                      T091 T092 T093, then T096 T097 T098
US5:                      T099 T100, then T106 beside T101
US6:                      T107 T108 T109 T110, then T113 T114 T116
US7:                      T118 T119
```

With three people after US1: one on US2, one on US3, one on T101, T102, T104 and then the Mailgun tasks.

---

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2, including all scoped-file tasks.
2. Complete US1.
3. **Stop and validate** with the US1 checkpoint scenarios on staging.

US1 alone is an MVP for staging only. The first release to customers also needs US2, US3 and the address management tasks, because mail that cannot be verified would otherwise be refused without notice.

### Incremental Delivery

Each later story is added, tested by its Independent Test and released in the order of the stage table. The cloud flag limits who sees it until general availability.

---

## Notes

- Commit after each task or logical group
- User-facing strings use `t()`. Do not add translation strings by hand
- Never pass `allowPrivateIPAddress` anywhere in this feature
- Keep email bodies, credentials, reply addresses and storage keys out of job data, logs and error messages
