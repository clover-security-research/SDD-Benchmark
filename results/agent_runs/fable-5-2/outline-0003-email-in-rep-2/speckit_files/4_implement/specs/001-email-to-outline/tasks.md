---

description: "Task list for the Email to Outline feature"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD by name, but plan.md makes "tests for critical paths" a gate and quickstart.md section 1 names the test files that must pass, and the repository rules require collocated tests. Test tasks therefore appear first in each story and should fail before the implementation tasks that follow them.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 – US8, as numbered in spec.md)
- Every description names the exact file path

## Path Conventions

- Monorepo web application: `server/`, `app/`, `shared/`, `plugins/` at the repository root, as laid out in plan.md "Project Structure".
- Tests are collocated `.test.ts` files; no new test directories. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.
- Field constraints are defined once, in [data-model.md](./data-model.md). Tasks cite `Entity.field` there instead of repeating them.
- Interface details are in [contracts/](./contracts/); decisions and limits are in [research.md](./research.md) (R1 – R15).

## Decisions made while generating these tasks

Nobody was available to answer questions, so these were decided here and are recorded for review.

1. **Tests are included** (see **Tests** above).
2. **Order of the four P1 stories**: US2 → US1 → US4 → US3, following plan.md "Suggested delivery order". US1 needs an address to send to, so US2 comes first. Spec numbering is kept for the labels.
3. **Unverified mail is never filed, from the first task that processes mail.** The verification gate and a minimal hold (T026) are in the Foundational phase, so US1 cannot act on a forged `From` address at any point. US4 then adds the confirmation that releases held mail. US1 must not be released without US4 (plan.md).
4. **Document-scoped attachment access (T015 – T019) is Foundational**, as in plan.md, so the access check exists before any email-derived file can be created.
5. **Provider endpoints stay in US7 (P2)**, where the specification puts them. US1 – US6 are testable without a live provider through the provider interface (T022) and `.eml` fixtures. Real mail needs at least one provider adapter, so US7 is part of the suggested MVP release (see Implementation Strategy).
6. `CleanupInboundEmailsTask` is created in US4 (7-day hold expiry) and extended in US6 (30-day retention), because each story owns one of its two duties.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and test fixtures

- [X] T001 Add `mailauth`, `tldts` and `email-reply-parser` with yarn in `package.json` and run `yarn install` to update `yarn.lock`; check each package's licence and maintenance first, and where one is unsuitable use the fallback in research.md R7 or R10 instead of adding it
- [X] T002 [P] Add `.eml` fixtures under the existing fixtures directory in `server/test/fixtures/inbound/`: `html-with-attachment.eml` (HTML with table, list, links, PDF, embedded image, linked image), `plain-text.eml`, `aligned-dkim.eml` (signed with a test key), `auto-replied.eml`, `no-subject.eml`, `linked-internal-image.eml`, `oversized-attachment.eml`, `reply-with-quote.eml`, `reply-html-only.eml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, schema, document-scoped file access and the provider-independent pipeline that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Configuration and shared types

- [X] T003 Add the `INBOUND_EMAIL_*` variables and the computed, public `INBOUND_EMAIL_ENABLED` to `server/env.ts` per contracts/configuration.md "Variables" and "Enablement rule" (research.md R2); expose a list of unmet conditions for the startup warning; an incomplete set leaves the feature off and never fails startup
- [X] T004 [P] Add `EmailSource` and `SourceMetadata.emails` to `shared/types/attachments.ts` as defined in data-model.md "Changed: shared types" (`SourceMetadata.emails`)
- [X] T005 [P] Add `TeamPreference.InboundEmail` to `shared/types/team.ts` and its default to `TeamPreferenceDefaults` in `shared/constants.ts`, as defined in data-model.md "Changed: shared types" (`TeamPreference.InboundEmail`)
- [X] T006 [P] Add `AuthenticationType.EMAIL` to `shared/types/auth.ts` as defined in data-model.md "Changed: shared types" (`AuthenticationType.EMAIL`)
- [X] T007 [P] Add `TeamFlag.InboundEmail` to `server/models/Team.ts` as defined in data-model.md "Changed: shared types" (`TeamFlag.InboundEmail`)

### Schema and models

- [X] T008 Generate with `yarn sequelize migration:create` and write the migration in `server/migrations/` creating `collection_email_addresses` with every column and index of data-model.md `CollectionEmailAddress` (`CollectionEmailAddress.id`, `.teamId`, `.collectionId`, `.ownerId`, `.localPart`, `.token`, `.retiredAt`, `.retiredById`, `.lastReceivedAt`, `.createdAt`, `.updatedAt`, and the "Indexes" line including the partial unique index)
- [X] T009 Generate and write the migration in `server/migrations/` creating `inbound_emails` with every column, enum and index of data-model.md `InboundEmail` (`InboundEmail.id`, `.teamId`, `.kind`, `.collectionEmailAddressId`, `.collectionId`, `.provider`, `.providerMessageId`, `.providerRequestId`, `.messageId`, `.recipient`, `.fromAddress`, `.subject`, `.authResults`, `.verified`, `.status`, `.reason`, `.senderId`, `.actorId`, `.documentId`, `.commentId`, `.threadId`, `.rawKey`, `.skippedFiles`, `.receivedAt`, `.processedAt`, `.createdAt`, `.updatedAt`, and the "Indexes" line)
- [X] T010 Generate and write the migration in `server/migrations/` creating `inbound_email_confirmations` with every column and index of data-model.md `InboundEmailConfirmation` (`InboundEmailConfirmation.id`, `.inboundEmailId`, `.userId`, `.tokenHash`, `.expiresAt`, `.requestSentAt`, `.digestSentAt`, `.confirmedAt`, `.createdAt`, `.updatedAt`, and the "Indexes" line)
- [X] T011 Generate and write the migration in `server/migrations/` adding `attachments.documentScoped` as defined in data-model.md "Changed: `attachments`" (`Attachment.documentScoped`), with no backfill
- [X] T012 [P] Create the `CollectionEmailAddress` model in `server/models/CollectionEmailAddress.ts` with the fields of data-model.md `CollectionEmailAddress` (same field list as T008), its associations, scopes for active and retired rows, and lookup by lower-cased `CollectionEmailAddress.localPart` including retired rows (data-model.md "Rules")
- [X] T013 [P] Create the `InboundEmail` model in `server/models/InboundEmail.ts` with the fields of data-model.md `InboundEmail` (same field list as T009), exported enums for `InboundEmail.kind`, `InboundEmail.provider`, `InboundEmail.status` and `InboundEmail.reason`, a static list of terminal states, and a transition method that locks the row with `LOCK.NO_KEY_UPDATE` and refuses to leave a terminal state (data-model.md "Transitions")
- [X] T014 [P] Create the `InboundEmailConfirmation` model in `server/models/InboundEmailConfirmation.ts` with the fields of data-model.md `InboundEmailConfirmation` (same field list as T010) and its associations
- [X] T015 Add the `documentScoped` column to `server/models/Attachment.ts` per data-model.md "Changed: `attachments`" (`Attachment.documentScoped`)
- [X] T016 Register the three new models in `server/models/index.ts` (depends on T012 – T014)
- [X] T017 Add `buildCollectionEmailAddress`, `buildInboundEmail` and `buildInboundEmailConfirmation` factories to `server/test/factories.ts` (depends on T016)

### Document-scoped file access (FR-011)

- [X] T018 [P] Add failing tests to `server/routes/api/attachments/attachments.test.ts` and `plugins/storage/server/api/files.test.ts`: for an attachment with `documentScoped` true, a reader of the document is served, and a workspace member without access to the document, a user of another workspace and a signed-out caller all receive the same authorisation error; a missing or deleted document is refused; attachments with `documentScoped` false behave as today
- [X] T019 Add the document-scoped read rule to `server/policies/attachment.ts` and enforce it in the redirect handler in `server/routes/api/attachments/attachments.ts`, loading the document with the user's memberships (research.md R6, contracts/api.md "Changes to existing endpoints")
- [X] T020 Enforce the same check on the unsigned path of `files.get` in `plugins/storage/server/api/files.ts`
- [X] T021 Add `documentId`, `documentScoped` and `imagesOnly` options to `server/commands/attachmentCreator.ts`, keeping creation idempotent by a caller-supplied id, with cases in `server/commands/attachmentCreator.test.ts`

### Provider-independent pipeline

- [X] T022 [P] Define the `InboundEmailProvider` interface (authenticated notification → job input; bounded retrieval of the raw message; provider verdicts; delivered-to recipients) in `server/utils/inboundEmail/providers/InboundEmailProvider.ts`, with a lookup of the configured provider that returns nothing when the feature is off
- [X] T023 [P] Create `InboundEmailHelper` in `server/models/helpers/InboundEmailHelper.ts` with `isAvailable(team)` (the only place per-workspace availability is computed, research.md R2), `buildAddress(localPart)`, local-part generation from a collection name and a CSPRNG token per data-model.md `CollectionEmailAddress.localPart` and `CollectionEmailAddress.token`, and `parseRecipient(address)` implementing the collection and append grammar of contracts/webhooks.md "Address grammar" (part before `+` and domain case-insensitive, `+tag` case preserved); tests in `server/models/helpers/InboundEmailHelper.test.ts`
- [X] T024 [P] Create `MessageParser` in `server/utils/inboundEmail/MessageParser.ts`, a bounded `mailparser` wrapper returning the single `From` mailbox (or none), subject, HTML and text bodies, inline parts, file attachments, `Message-ID` and the automated-mail decision of research.md R11 (`Precedence: list` and `List-Id` are not automated); tests in `server/utils/inboundEmail/MessageParser.test.ts` using the T002 fixtures
- [X] T025 [P] Create `SenderVerifier` in `server/utils/inboundEmail/SenderVerifier.ts` implementing research.md R7: verified only on a provider DMARC pass or an Outline-verified DKIM signature aligned with the `From` organisational domain; SPF/DKIM verdicts without a domain and sender-supplied headers never verify; returns the value stored in `InboundEmail.authResults` and `InboundEmail.verified` (data-model.md); tests in `server/utils/inboundEmail/SenderVerifier.test.ts` covering pass, fail, missing, and pass for a different domain
- [X] T026 Create `ProcessInboundEmailTask` in `server/queues/tasks/ProcessInboundEmailTask.ts` following plan.md "Request and processing flow": retrieve through the provider interface, parse, handle each delivered-to address on `INBOUND_EMAIL_DOMAIN` separately, resolve the collection address, find-or-create the row on the unique index of data-model.md `InboundEmail` (`InboundEmail.provider`, `InboundEmail.providerMessageId`, `InboundEmail.recipient`) with pre-allocated `InboundEmail.documentId`, then in order: availability and address-accepting checks (`address_off`, `feature_off`), automated mail (`automated`, no email), sender match by exact case-insensitive equality to an active user of the owning workspace (`unknown_sender`, no email, research.md R7), verification; an unverified matched message is staged at `inbound-email/<id>/message.eml` (`InboundEmail.rawKey`) and moved to `awaiting_confirmation` and is never passed on; a verified message is passed to a handler that is a no-op until US1; 1 + 3 attempts with 30 s exponential backoff and `onFailed` marking rows `failed` (research.md R12); every log line carries `providerRequestId` and `messageId` and no body, token or credential (depends on T013, T022 – T025)
- [X] T027 Add tests in `server/queues/tasks/ProcessInboundEmailTask.test.ts` with a fake provider for T026: one row per message and recipient on repeat delivery, a message to two addresses yields two rows, retired address → `address_off`, unknown or suspended sender → `unknown_sender` with no email, automated mail → `automated` with no email, unverified matched sender → `awaiting_confirmation` with nothing filed, terminal rows are not reprocessed
- [X] T028 [P] Add an optional extra-headers argument to `sendMail` in `server/emails/mailer.tsx` and a headers hook to `server/emails/templates/BaseEmail.tsx`, with a case in `server/emails/templates/BaseEmail.test.tsx`; existing templates send no new headers

**Checkpoint**: Foundation ready. Mail can be received by the task from a fake provider, is matched and verified, and unverified mail is held; nothing is filed yet.

---

## Phase 3: User Story 2 - Turn on and manage a collection's email address (Priority: P1)

**Goal**: A collection manager can turn email on, see and copy the address, regenerate it and turn it off; every reader of the collection can see and copy the address.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it, and turn it off; as a non-manager, confirm the address is visible but the controls are not.

### Tests for User Story 2 ⚠️

> Write these first and confirm they fail before implementing.

- [X] T029 [P] [US2] Add cases to `server/policies/collection.test.ts` for `readEmailAddress`, `manageEmailAddress` and `readEmailLog` per contracts/api.md "New policy abilities": reader, manager, workspace admin, non-member, personal collection, feature unavailable for the team
- [X] T030 [P] [US2] Create `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts` covering `info`, `create`, `regenerate` and `delete` per contracts/api.md: address form, at most one active address (400 on a second create), slug input stores and returns the canonical collection id, non-manager refused, non-reader gets the same error as a missing collection, regenerate retires the old row and never reuses a token, delete retires, `ownerId` and `needsReactivation` only for managers, audit events written, everything refused when the feature is unavailable

### Implementation for User Story 2

- [X] T031 [US2] Add the `readEmailAddress`, `manageEmailAddress` and `readEmailLog` abilities to `server/policies/collection.ts` per contracts/api.md "New policy abilities", using `InboundEmailHelper.isAvailable`, so they are part of the collection's serialised policies
- [X] T032 [US2] Add static `turnOn`, `regenerate` and `turnOff` methods taking a request context to `server/models/CollectionEmailAddress.ts`: one transaction, the collection's active row locked with `LOCK.NO_KEY_UPDATE` and `lock.of` the model, caller recorded in `CollectionEmailAddress.ownerId` or `CollectionEmailAddress.retiredById` and `CollectionEmailAddress.retiredAt` set per data-model.md "Rules" and "State", emitting the audit events of research.md R15
- [X] T033 [P] [US2] Add the `collectionEmailAddresses.create`, `.regenerate` and `.delete` event names and their event type to `server/types.ts`, and include them in `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`
- [X] T034 [P] [US2] Create the presenter in `server/presenters/collectionEmailAddress.ts` returning the shape in contracts/api.md "`CollectionEmailAddress` (presented)", with derived `address` and `needsReactivation` per data-model.md "Derived (presenter only)", and export it from `server/presenters/index.ts`
- [X] T035 [US2] Create the router with `info`, `create`, `regenerate` and `delete` in `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.ts`, zod schemas in `server/routes/api/collectionEmailAddresses/schema.ts` and `server/routes/api/collectionEmailAddresses/index.ts`; routes stay thin and call T032 (depends on T031 – T034)
- [X] T036 [US2] Mount the `collectionEmailAddresses` router in `server/routes/api/index.ts`
- [X] T037 [P] [US2] Create the client model in `app/models/CollectionEmailAddress.ts`
- [X] T038 [US2] Create `app/stores/CollectionEmailAddressesStore.ts` with lazy fetch by collection through `KeyedCoalescedFetch`, `create`, `regenerate` and `delete` actions, and a keyed lookup by collection id that does not scan `orderedData`; register it in `app/stores/RootStore.ts`
- [X] T039 [US2] Add the "Email to collection…" action (requires `manageEmailAddress`) and the "Copy email address" action (requires `readEmailAddress` and an existing address) to `app/actions/definitions/collections.tsx`
- [X] T040 [US2] Add both actions to the collection menu in `app/hooks/useCollectionMenuAction.tsx`
- [X] T041 [US2] Create the dialog in `app/scenes/Collection/components/EmailDialog.tsx` per contracts/api.md "Web UI contract": on/off switch, the consent sentence, address with copy button, **Regenerate address** with confirmation, and the reactivation notice when `needsReactivation`
- [X] T042 [P] [US2] Create the "Send email to this collection" footer in `app/scenes/Collection/components/EmailFooter.tsx` (requires `readEmailAddress` and an existing address) and render it in `app/scenes/Collection/components/Overview.tsx`

**Checkpoint**: Addresses can be created, shown, copied, regenerated and turned off. Mail to a retired address is logged as "Address turned off" by the foundational task.

---

## Phase 4: User Story 1 - Forward an email into a collection (Priority: P1) 🎯 MVP

**Goal**: A verified message from a workspace member to a collection address becomes a published page with its attachments, images and original message, attributed to the sender, with a confirmation email.

**Independent Test**: With an address turned on, process an email with an HTML body, an attachment and an embedded image from a member's mailbox, and verify the page, its attribution, its attachments, the original message and the confirmation.

### Tests for User Story 1 ⚠️

- [X] T043 [P] [US1] Create `server/commands/inboundEmailFiler.test.ts` for the new-page path: title equals the subject exactly (including "Fwd:"), empty and over-long subjects, HTML and plain-text bodies, sanitised HTML (no scripts or unsafe link schemes), published at the collection root, sender with `createDocument` is the creator, view-only sender filed as the address owner with the sender in `sourceMetadata.emails`, owner unable to file → `failed` / `owner_cannot_file`, sender who cannot read the collection → `dropped` / `not_permitted`, empty message → `dropped` / `empty`, oversized attachment skipped and named, attachment-count and page-size limits, every created attachment has `documentScoped` true and the document id, original `.eml` attached, a repeated call for the same row creates nothing new
- [X] T044 [P] [US1] Add image cases to `server/models/helpers/TextHelper.test.ts` : the image-count cap, images-only, an internal address is not fetched and stays a link, a failed copy does not fail the conversion
- [X] T045 [P] [US1] Add US1 cases to `server/queues/tasks/ProcessInboundEmailTask.test.ts`: a verified message ends `filed` with `documentId` and `actorId` set, the confirmation email is scheduled once and only to the user's Outline address, no email for `not_permitted`, and a retry after a partial failure produces exactly one page

### Implementation for User Story 1

- [X] T046 [P] [US1] Expose the parsed-message → HTML step (inlining `cid:` parts, with its part-count and byte limits) from `server/converters/MimeArchiveConverter.ts` for reuse without changing its existing behaviour
- [X] T047 [P] [US1] Add the image-count cap and images-only options to `replaceImagesWithAttachments` in `server/models/helpers/TextHelper.ts`, passing `documentId` and `documentScoped` through to `attachmentCreator`; an image that cannot be copied stays a link (research.md R9, R12; FR-009, FR-010)
- [X] T048 [US1] Create `server/commands/inboundEmailFiler.ts` for the new-page path per research.md R9: permission decision with memberships loaded (`read` to send, `createDocument` for sender else owner), a context for the filed-as user with `AuthenticationType.EMAIL`, content conversion (T046 → `DocumentConverter.htmlToProsemirror` → T047), file attachments within the limits of research.md R12 appended as attachment blocks with deterministic ids, skipped names stored in `InboundEmail.skippedFiles` (data-model.md), the original message stored as a document-scoped attachment and `InboundEmail.rawKey` cleared, `sourceMetadata.emails` written per data-model.md `SourceMetadata.emails`, `documentCreator` with the pre-allocated `InboundEmail.documentId`, and the row's move to `filed`, `dropped` or `failed` with `InboundEmail.actorId` and `InboundEmail.reason` in the same transaction as the page write (depends on T021, T046, T047)
- [X] T049 [P] [US1] Create `server/emails/templates/InboundEmailFiledEmail.tsx` for the "new page" variant per contracts/emails.md: common rules (recipient reloaded and availability re-checked in `beforeSend`, automated-mail and marker headers), page title, link and skipped files
- [X] T050 [P] [US1] Create `server/emails/templates/InboundEmailFailedEmail.tsx` with the reasons and texts of contracts/emails.md "`InboundEmailFailedEmail`" and the same common rules
- [X] T051 [US1] Replace the no-op handler in `server/queues/tasks/ProcessInboundEmailTask.ts` with `inboundEmailFiler` for collection addresses, update `CollectionEmailAddress.lastReceivedAt` when a message is accepted, and schedule `InboundEmailFiledEmail` or `InboundEmailFailedEmail` from `afterCommit` with non-fatal scheduling; `onFailed` tells a matched, verified sender (depends on T048 – T050)
- [X] T052 [P] [US1] Add new-template cases to `server/emails/templates/NotificationEmails.test.ts`: each template's send path does not call the mailer for a suspended or missing recipient or when the feature is unavailable, and sets the automated-mail headers
- [X] T053 [P] [US1] Show "Sent by <name> via email" in `app/components/DocumentMeta.tsx` when `sourceMetadata.emails` has a `create` entry, using the stored `senderName`
- [X] T054 [US1] Add the **View original message** action to `app/actions/definitions/documents.tsx`, opening the original through `attachments.redirect`, and add it to the page menu in `app/hooks/useDocumentMenuAction.tsx`; visible when `sourceMetadata.emails` is not empty

**Checkpoint**: Verified mail is filed as pages. Unverified mail is still held with no way to release it until US4, so this phase is not releasable on its own.

---

## Phase 5: User Story 4 - Messages are attributed only to the person who really sent them (Priority: P1)

**Goal**: A held message is offered to the account holder for confirmation at their Outline address; a deliberate confirmation files it exactly as a verified message, and nothing is ever bounced.

**Independent Test**: Process one message that passes mail checks and one that fails them with the same `From`; the first is filed at once, the second is held, confirming it files it, and ignoring it files nothing.

### Tests for User Story 4 ⚠️

- [X] T055 [P] [US4] Create `server/routes/api/inboundEmails/inboundEmails.test.ts` for `inboundEmails.confirm` per contracts/api.md: success schedules processing once; unknown id, wrong token, used, expired and inactive user all return the same generic 400; a session for a different user is refused; two concurrent confirms succeed once; there is no GET variant
- [X] T056 [P] [US4] Add hold cases to `server/queues/tasks/ProcessInboundEmailTask.test.ts`: a held message creates one confirmation and one request to the user's Outline address; the sixth held message in 24 hours sends no individual request; the 51st pending message is dropped with `held_limit`; no request for automated mail; a confirmed message is re-evaluated with current access (sender who lost access → `not_permitted`, suspended sender → `unknown_sender`)
- [X] T057 [P] [US4] Create `server/queues/tasks/CleanupInboundEmailsTask.test.ts` for hold expiry: a hold older than 7 days becomes `not_confirmed` and its staged message is deleted from storage; younger holds are untouched

### Implementation for User Story 4

- [X] T058 [US4] Complete the hold step in `server/queues/tasks/ProcessInboundEmailTask.ts` per research.md R8: create the `InboundEmailConfirmation` row with a 32-byte random secret stored only as `InboundEmailConfirmation.tokenHash` and `InboundEmailConfirmation.expiresAt` per data-model.md, apply the 5-per-24-hours request limit (setting `InboundEmailConfirmation.requestSentAt` or leaving it null for the digest) and the 50-pending limit, and schedule the request email from `afterCommit`
- [X] T059 [P] [US4] Create `server/emails/templates/InboundEmailConfirmRequestEmail.tsx` per contracts/emails.md: subject line, message details with destination names only when the recipient can currently read them, the link to `/email/confirm` with the id in the query and the secret in the URL fragment, guidance text, common rules
- [X] T060 [US4] Add a static `confirm(id, token)` method to `server/models/InboundEmailConfirmation.ts` implementing data-model.md `InboundEmailConfirmation` "Rules": constant-time hash comparison, a single conditional update under a row lock setting `InboundEmailConfirmation.confirmedAt`, and the inbound row returned to `received`
- [X] T061 [P] [US4] Create `server/queues/tasks/ConfirmInboundEmailTask.ts`, which re-runs the processing path from the availability check with the staged original and current permissions, with the same retry options as T026
- [X] T062 [US4] Create the `inboundEmails` router with `confirm` in `server/routes/api/inboundEmails/inboundEmails.ts`, `server/routes/api/inboundEmails/schema.ts` and `server/routes/api/inboundEmails/index.ts` per contracts/api.md: optional authentication, strict per-IP `rateLimiter`, one generic error, `ConfirmInboundEmailTask` scheduled from `afterCommit`; mount it in `server/routes/api/index.ts` (depends on T060, T061)
- [X] T063 [P] [US4] Create the public page in `app/scenes/EmailConfirm.tsx`: renders with no API call and no side effect, reads the id from the query and the secret from the fragment, and posts `inboundEmails.confirm` only when the "File this message" button is pressed; register `/email/confirm` in `app/routes/index.tsx` as a lazily loaded route
- [X] T064 [P] [US4] Create `server/emails/templates/InboundEmailHeldDigestEmail.tsx` per contracts/emails.md and the daily cron task `server/queues/tasks/InboundEmailDigestTask.ts`, which sends at most one digest per user per day for confirmations with null `InboundEmailConfirmation.requestSentAt` and `InboundEmailConfirmation.digestSentAt` and then sets `digestSentAt`; test in `server/queues/tasks/InboundEmailDigestTask.test.ts`
- [X] T065 [P] [US4] Create the hourly cron task `server/queues/tasks/CleanupInboundEmailsTask.ts` with hold expiry per research.md R14: holds past `InboundEmailConfirmation.expiresAt` move to `not_confirmed`, and the staged message at `InboundEmail.rawKey` is deleted

**Checkpoint**: US2 + US1 + US4 together are the releasable core: verified mail is filed, unverified mail is held and filed only on confirmation.

---

## Phase 6: User Story 3 - Reply to a comment from the mail client (Priority: P1)

**Goal**: Comment notifications carry a thread reply address, and a reply from a matched, verified and permitted sender is posted in the thread as that user.

**Independent Test**: Trigger a comment notification, process a reply to it from the recipient's mailbox, and verify a reply by that user appears in the same thread and subscribers are notified.

### Tests for User Story 3 ⚠️

- [X] T066 [P] [US3] Add reply-token cases to `server/models/helpers/InboundEmailHelper.test.ts`: round trip, lower-case 52 characters, the same token for every recipient, one altered character is rejected, a token made with a different key is rejected, `reply` never parses as a collection local part
- [X] T067 [P] [US3] Add cases to `server/emails/templates/NotificationEmails.test.ts`: the three comment templates set `Reply-To` to the thread reply address when the feature is available for the team and keep today's value otherwise; `Message-ID` and `References` are unchanged in both cases
- [X] T068 [P] [US3] Create `server/commands/inboundEmailReplier.test.ts`: reply posted as the sender with quoted text and signature removed; a colleague with access posts as themselves; a sender without `comment` on the document posts nothing; a resolved thread is reopened; deleted thread or document → `thread_unavailable`; empty reply → `reply_empty` with no email; over-long reply → `reply_too_long`; attachments ignored; a repeated call creates one comment
- [X] T069 [P] [US3] Create `server/utils/inboundEmail/ReplyTextExtractor.test.ts` using `reply-with-quote.eml` and `reply-html-only.eml`: "On … wrote:" blocks, `>` quotes, signatures and HTML `blockquote` containers are removed

### Implementation for User Story 3

- [X] T070 [US3] Add `buildReplyAddress(rootCommentId)` and reply-token verification to `server/models/helpers/InboundEmailHelper.ts` per research.md R10 (HMAC with a key derived from `SECRET_KEY` under a fixed context label, `safeEqual` comparison), and extend `parseRecipient` with the `reply` grammar of contracts/webhooks.md
- [X] T071 [P] [US3] Return the thread reply address from `replyTo` in `server/emails/templates/CommentCreatedEmail.tsx` when `InboundEmailHelper.isAvailable(team)`, otherwise keep current behaviour (contracts/emails.md "Changed templates")
- [X] T072 [P] [US3] Make the same change in `server/emails/templates/CommentMentionedEmail.tsx`
- [X] T073 [P] [US3] Make the same change in `server/emails/templates/GroupCommentMentionedEmail.tsx`
- [X] T074 [P] [US3] Create `server/utils/inboundEmail/ReplyTextExtractor.ts` per research.md R10: new text from the plain-text part, or from HTML converted to text after removing quote containers, with quoted text and signature removed
- [X] T075 [US3] Create `server/commands/inboundEmailReplier.ts` per research.md R10: thread and document loaded, `can(sender, "comment", document)` with memberships loaded, text from T074 checked against `CommentValidation.maxLength`, a resolved root unresolved in the same transaction, `Comment.createWithCtx` with the pre-allocated `InboundEmail.commentId` and a context using `AuthenticationType.EMAIL`, and the row's move to `replied`, `dropped` or `failed` with `InboundEmail.reason` in that transaction (depends on T074)
- [X] T076 [US3] Extend `server/queues/tasks/ProcessInboundEmailTask.ts` to resolve reply recipients: verify the token (an invalid token creates no row and only a log line and metric), create the row with `InboundEmail.kind` `reply` and `InboundEmail.threadId`, run the same availability, automated, matching, verification and hold steps, call `inboundEmailReplier`, and send `InboundEmailFailedEmail` only for the reasons contracts/emails.md allows (depends on T070, T075)
- [X] T077 [US3] Add reply cases to `server/queues/tasks/ProcessInboundEmailTask.test.ts`: an altered token creates no row; an unverified reply is held and posted after confirmation; a confirmation request for a reply names the document only when the recipient can read it

**Checkpoint**: All four P1 stories work together.

---

## Phase 7: User Story 5 - Add an email to an existing page (Priority: P2)

**Goal**: A message to `<address>+<page>` is appended as a new section at the bottom of a page the sender may read and is allowed to append to; otherwise it is filed as a new page with no hint about the target.

**Independent Test**: Process a message to `<address>+<page id>` for a page in the address's collection and verify the appended section, the unchanged earlier content and the confirmation; repeat for pages the sender cannot read and ids that match nothing.

### Tests for User Story 5 ⚠️

- [X] T078 [P] [US5] Add append cases to `server/commands/inboundEmailFiler.test.ts`: URL id and full slug both resolve; the section is a date-and-subject heading (or "(no subject)"), attribution line, body and file blocks, and earlier content is byte-for-byte unchanged after reload; persisted collaborative state decodes to the same content; view-only sender in the address's collection appends as the owner; editor of a page in another collection appends as themselves; read-only page in another collection, unreadable page, other-workspace page, unknown id, and draft, archived, deleted and template pages all fall back to a new page; attachments belong to the target document; `sourceMetadata.emails` is replaced with a new array, capped at 50, and persists after reload; a repeated call appends once
- [X] T079 [P] [US5] Add cases to `server/emails/templates/NotificationEmails.test.ts`: the append variant includes the paragraph above truncated to 300 characters; the rendered email for every fallback case is identical to an ordinary new-page email apart from the new page's title and link

### Implementation for User Story 5

- [X] T080 [US5] Add target resolution to `server/commands/inboundEmailFiler.ts` per research.md R9 and FR-015 – FR-017: parse the `+<page>` tag with the existing document-slug parser, look up by exact `urlId` within the workspace excluding draft, archived, deleted and template pages, require `read` for the sender, then choose append-as-sender, append-as-owner (address's own collection only) or fall back to the new-page path with no record of the target visible to the sender
- [X] T081 [US5] Add the append path to `server/commands/inboundEmailFiler.ts`: build the section, write it with `documentUpdater` in `TextEditMode.Append`, attach files and the original to the target document as document-scoped attachments, replace `sourceMetadata.emails` with a new array including a `mode: "append"` entry per data-model.md `SourceMetadata.emails`, set `InboundEmail.documentId` to the target, capture the last non-empty text block before the append, and move the row to `appended` in the same transaction (depends on T080)
- [X] T082 [US5] Add the "was added to the page" variant with the paragraph above the new section to `server/emails/templates/InboundEmailFiledEmail.tsx` per contracts/emails.md, and pass the mode and paragraph from `server/queues/tasks/ProcessInboundEmailTask.ts`
- [X] T083 [P] [US5] Make **View original message** in `app/actions/definitions/documents.tsx` a submenu listing originals by date when `sourceMetadata.emails` has more than one entry

**Checkpoint**: Appending works and reveals nothing about pages the sender cannot read.

---

## Phase 8: User Story 6 - See what happened to recent messages (Priority: P2)

**Goal**: Collection managers see the last 30 days of messages sent to the collection's address, with outcome, mail checks and a link to the page.

**Independent Test**: Produce messages with each outcome and verify a manager sees one accurate entry for each and a non-manager sees none.

### Tests for User Story 6 ⚠️

- [X] T084 [P] [US6] Add `inboundEmails.list` cases to `server/routes/api/inboundEmails/inboundEmails.test.ts` per contracts/api.md: newest first, paginated, last 30 days, `collection` kind only, entries from before a regeneration still listed, `documentId` and `documentUrl` only for `filed` and `appended`, no page title, body, recipient tag, token or provider identifier in the response, non-manager refused, slug input accepted
- [X] T085 [P] [US6] Add retention cases to `server/queues/tasks/CleanupInboundEmailsTask.test.ts`: rows older than 30 days after `receivedAt` are deleted with their confirmations, and orphaned staged messages are removed

### Implementation for User Story 6

- [X] T086 [P] [US6] Create the presenter in `server/presenters/inboundEmail.ts` returning the shape in contracts/api.md "`InboundEmail` (presented)" and export it from `server/presenters/index.ts`
- [X] T087 [US6] Add `inboundEmails.list` to `server/routes/api/inboundEmails/inboundEmails.ts` and its schema to `server/routes/api/inboundEmails/schema.ts`, authorised by `readEmailLog` and using the loaded collection's id (depends on T086)
- [X] T088 [US6] Add 30-day row deletion and orphaned staged-message removal to `server/queues/tasks/CleanupInboundEmailsTask.ts` per research.md R14
- [X] T089 [P] [US6] Create the client model in `app/models/InboundEmail.ts` and add a paginated recent-messages fetch by collection to `app/stores/CollectionEmailAddressesStore.ts`
- [X] T090 [US6] Create the delivery log table in `app/scenes/Collection/components/EmailRecentMessages.tsx`: time, sender address, subject, plain-language outcome from the "Shown in the log as" column of data-model.md `InboundEmail.status` with the reason from `InboundEmail.reason`, mail-check results, and a link to the page; paginated; no page content
- [X] T091 [US6] Add the **Recent messages** tab to `app/scenes/Collection/components/EmailDialog.tsx`, shown with `readEmailLog`

**Checkpoint**: Managers can answer "where did my message go?".

---

## Phase 9: User Story 7 - Connect a mail provider on a self-hosted instance (Priority: P2)

**Goal**: An operator connects Amazon SES or Mailgun with environment variables in under ten minutes, and forged, replayed or misdirected notifications are refused before anything is stored, queued or fetched.

**Independent Test**: On a fresh instance, follow the setup guide for each provider; then send forged notifications and confirm they are refused.

### Tests for User Story 7 ⚠️

- [X] T092 [P] [US7] Create `server/utils/inboundEmail/SnsMessageVerifier.test.ts` with an injected certificate fetcher: valid `Notification` and `SubscriptionConfirmation` for signature versions 1 and 2; wrong signature; certificate URL with a non-Amazon host, `http`, non-default port, user-info or a path not ending `.pem` is refused before any fetch; undeclared account and undeclared topic refused; declared account accepted in any region
- [X] T093 [P] [US7] Create `server/routes/api/inboundEmail/ses.test.ts` following the check order of contracts/webhooks.md: each failure returns the listed status with a fixed body and leaves the database, storage and queue untouched and no outbound request made; stale and future timestamps refused; replay returns 200 with no second job; `SubscribeURL` visited once only when it is on `sns.<region>.amazonaws.com` for the topic's region; inline content staged and queued; 404 when Mailgun or no provider is configured
- [X] T094 [P] [US7] Create `server/routes/api/inboundEmail/mailgun.test.ts` following contracts/webhooks.md: missing or repeated fields → 400; wrong signature → 401; stale timestamp → 401; `message-url` on an undeclared host → 403 with no request made and the API key not sent; declared host accepted; replay has no effect; only `message-url` reaches the job; 404 when SES or no provider is configured
- [X] T095 [P] [US7] Create `server/utils/inboundEmail/providers/providers.test.ts`: SES S3 retrieval refused with `source_not_allowed` for a bucket other than `INBOUND_EMAIL_SES_S3_BUCKET`, for a key outside the prefix and for the file-storage bucket; reads stop at `INBOUND_EMAIL_MAX_SIZE` while consuming; Mailgun retrieval sends the API key only to allowed hosts, follows no redirects, and takes recipient and sender from the retrieved message
- [X] T096 [P] [US7] Create `server/env.test.ts` beside `server/env.ts` with cases for the enablement rule of contracts/configuration.md: each unmet condition keeps `INBOUND_EMAIL_ENABLED` false and is named in the list of unmet conditions, including an S3 bucket equal to `AWS_S3_UPLOAD_BUCKET_NAME`

### Implementation for User Story 7

- [X] T097 [P] [US7] Create `server/utils/inboundEmail/SnsMessageVerifier.ts` per research.md R4: certificate-URL validation before any request, certificate fetch through `server/utils/fetch.ts` with redirects disabled, a size cap and an in-memory cache, canonical-string signature verification with `node:crypto` for versions 1 and 2, and `TopicArn` source binding; check the canonical field order against current SNS documentation (research.md R4 **Verify**)
- [X] T098 [P] [US7] Create `server/utils/inboundEmail/providers/SesProvider.ts`: SES receipt notification parsing (recipients, verdicts, message id), inline content, and S3 retrieval restricted to the declared bucket and prefix with a bounded stream (research.md R4); check field names against current SES documentation
- [X] T099 [P] [US7] Create `server/utils/inboundEmail/providers/MailgunProvider.ts`: signature check, `message-url` host validation, and retrieval with the API key, `Accept: message/rfc2822`, redirects disabled and a bounded read, taking all message data from the retrieved message (research.md R5); check storage hostnames and the retrieved payload against current Mailgun documentation, using the documented fallback for the envelope recipient
- [X] T100 [P] [US7] Create zod schemas for the SNS envelope and the Mailgun form fields in `server/routes/api/inboundEmail/schema.ts`
- [X] T101 [US7] Create `server/routes/api/inboundEmail/ses.ts` implementing checks 1 – 7 and the per-type handling of contracts/webhooks.md, with the replay key claimed on `Redis.ephemeralClient` and `ProcessInboundEmailTask` enqueued only after acceptance (depends on T097, T098, T100)
- [X] T102 [US7] Create `server/routes/api/inboundEmail/mailgun.ts` implementing checks 1 – 6 of contracts/webhooks.md, enqueueing a job with `message-url` only (depends on T099, T100)
- [X] T103 [US7] In `server/routes/api/index.ts`, add the body-parser branch for the two inbound paths (unparsed body kept, raised text and form limits for these paths only) and mount only the configured provider's router, so the other path and both paths when the feature is off answer 404 (research.md R3); confirm the CSRF middleware does not reject these cookie-less POSTs
- [X] T104 [P] [US7] Log one startup warning naming every unmet condition when `INBOUND_EMAIL_PROVIDER` is set but the feature is off, in `server/utils/startup.ts` (FR-048)
- [X] T105 [P] [US7] Add the metrics of contracts/configuration.md "Metrics and logs" through the existing `Metrics` client in `server/queues/tasks/ProcessInboundEmailTask.ts`, `server/routes/api/inboundEmail/ses.ts` and `server/routes/api/inboundEmail/mailgun.ts`
- [X] T106 [P] [US7] Create the development-only fixture sender in `server/scripts/inbound-email-fixture.ts` per quickstart.md sections 2 and 4: signs a notification with the configured key, serves the `.eml` from a declared host, supports the `--tamper` modes, and refuses to run when `NODE_ENV` is `production`
- [X] T107 [P] [US7] Document every new variable, the limits table of research.md R12 and the enablement rule in `.env.sample`
- [X] T108 [P] [US7] Add the SES and Mailgun setup guides, the internal-images note and the behaviour-when-off list from contracts/configuration.md as a new section of the existing `docs/SERVICES.md`

**Checkpoint**: Real mail flows from either provider, and the endpoint security checks of quickstart.md section 4 pass.

---

## Phase 10: User Story 8 - Switch the feature off for a workspace (Priority: P3)

**Goal**: A workspace admin can switch Email to Outline off and on; while off, mail and replies are dropped and notifications carry no reply address, and existing addresses work again when it is switched back on.

**Independent Test**: Turn the setting off, process mail to a previously working address and a reply to an earlier notification, and verify both are dropped; turn it on and verify the same address works.

### Tests for User Story 8 ⚠️

- [X] T109 [P] [US8] Add cases to `server/routes/api/teams/teams.test.ts`: an admin can set `preferences.inboundEmail`, a non-admin cannot, and the preference defaults to on
- [X] T110 [P] [US8] Add cases to `server/queues/tasks/ProcessInboundEmailTask.test.ts` and `server/emails/templates/NotificationEmails.test.ts`: with the preference off, collection mail and replies end `dropped` / `feature_off` with no email and comment notifications carry no reply address; switched back on, the same address files mail; with `INBOUND_EMAIL_ROLLOUT=flag`, only teams with `TeamFlag.InboundEmail` have the feature

### Implementation for User Story 8

- [X] T111 [US8] Accept `preferences.inboundEmail` in the `teams.update` schema in `server/routes/api/teams/schema.ts` (contracts/api.md "Changes to existing endpoints")
- [X] T112 [P] [US8] Create `app/scenes/Settings/Features.tsx` with one "Email to Outline" switch bound to `TeamPreference.InboundEmail`
- [X] T113 [US8] Register the Features page in `app/hooks/useSettingsConfig.ts`, shown to admins only when the public `INBOUND_EMAIL_ENABLED` value is true and the feature is rolled out to the workspace (depends on T112)

**Checkpoint**: All user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Limits, audits and validation that span stories (plan.md "Hardening")

- [X] T114 Add per-sender (30 per hour) and per-address (120 per hour) rate limits with `rate-limiter-flexible` on `Redis.ephemeralClient`, keyed per workspace, to `server/queues/tasks/ProcessInboundEmailTask.ts`, ending excess messages as `dropped` / `rate_limited` with no email (research.md R12, FR-043), with cases in `server/queues/tasks/ProcessInboundEmailTask.test.ts` showing one workspace's flood does not affect another
- [X] T115 [P] Audit every `switch` and comparison on `AuthenticationType` across `server/` and `app/` for the new `EMAIL` value (research.md R15), starting from `server/middlewares/authentication.ts`, and confirm request authentication can never produce it
- [X] T116 [P] Audit `server/commands/documentDuplicator.ts` and the document move and export paths so a duplicated or moved page never references a document-scoped attachment its readers cannot open (research.md R6 follow-up), adding cases to `server/commands/documentDuplicator.test.ts`
- [X] T117 [P] Confirm in `server/commands/documentPermanentDeleter.test.ts` that permanently deleting a page removes its email-derived attachments and original message (FR-011)
- [X] T118 [P] Review every log call in `server/utils/inboundEmail/`, `server/routes/api/inboundEmail/` and `server/queues/tasks/ProcessInboundEmailTask.ts` for FR-052: provider request id and message id present, and no body, confirmation token, reply token or credential logged
- [X] T119 Run `yarn tsc`, `yarn lint` and `yarn format` from the repository root and fix every finding in the files touched by this feature (JSDoc on all exported members, no `any`, named exports)
- [X] T120 Run the automated checks listed in `specs/001-email-to-outline/quickstart.md` section 1 file by file and fix failures
- [ ] T121 Run the local end-to-end walk-through and scenario checklist in `specs/001-email-to-outline/quickstart.md` sections 2 and 3 with the fixture script, and the endpoint security checks in section 4 — **Not completed in this run**: the automated equivalents of the scenarios pass (quickstart section 1), but the browser walk-through was not performed because the environment has no browser and the verification harness starts instances without the feature settings.
- [ ] T122 Run the real-provider smoke test in `specs/001-email-to-outline/quickstart.md` section 5 on staging for both providers, timing the setup against the ten-minute target (SC-005) and resolving the remaining **Verify** items of research.md R3 – R5 — **Not run**: requires a staging environment with real SES and Mailgun accounts. The SES notification fields and the Mailgun signature, multipart and `Body-mime` behaviour were checked against the providers' documentation; the SNS canonical string and Mailgun storage hosts remain to be confirmed on staging.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **US2 (Phase 3)**: Depends on Foundational only.
- **US1 (Phase 4)**: Depends on Foundational. Uses the address model from Foundational; end-to-end validation needs US2's API and dialog to create an address (tests use the factory).
- **US4 (Phase 5)**: Depends on Foundational and on US1's handler (T051) to have something to file after confirmation. **US1 must not be released without US4.**
- **US3 (Phase 6)**: Depends on Foundational, on `InboundEmailFailedEmail` (T050) and, for held replies, on US4.
- **US5 (Phase 7)**: Depends on US1 (extends `inboundEmailFiler` and `InboundEmailFiledEmail`).
- **US6 (Phase 8)**: Depends on US2 (dialog and store) and on US4 (`inboundEmails` router and cleanup task files).
- **US7 (Phase 9)**: Depends on Foundational only. May be started at any time after Phase 2 and is required before any real mail can be received.
- **US8 (Phase 10)**: Depends on Foundational only for the switch; its tests need US1 and US3.
- **Polish (Phase 11)**: Depends on all stories being complete.

### Story completion order

```text
Setup ─▶ Foundational ─┬─▶ US2 ──────────────┬─▶ US6
                       ├─▶ US1 ─▶ US4 ─┬─▶ US3
                       │       └──────▶ US5  │
                       │        US4 ─────────┘
                       ├─▶ US7  (any time; needed for real mail)
                       └─▶ US8  (switch any time; full test after US1, US3)
```

### Within Each User Story

- Tests are written first and fail before implementation.
- Migrations before models; models before commands; commands before routes and tasks; server before client.
- Tasks that touch the same file run in the listed order. `server/queues/tasks/ProcessInboundEmailTask.ts`, `server/commands/inboundEmailFiler.ts`, `server/routes/api/index.ts`, `server/models/helpers/InboundEmailHelper.ts` and `app/scenes/Collection/components/EmailDialog.tsx` are each changed by several stories and are never marked [P] against one another.

### Parallel Opportunities

- Phase 1: T002 alongside T001.
- Phase 2: T004 – T007 together; T012 – T014 together after the migrations; T022 – T025 and T028 together; T018 alongside the pipeline tasks.
- After Phase 2: US2, US1 and US7 can be worked on by different people at once. US8's implementation tasks (T111 – T113) can also start then.
- Within each story, every test task marked [P] can be written at once, and the [P] implementation tasks touch different files.

---

## Parallel Example: Foundational

```bash
# Shared types and flag, all in different files:
Task: "T004 Add EmailSource and SourceMetadata.emails to shared/types/attachments.ts"
Task: "T005 Add TeamPreference.InboundEmail to shared/types/team.ts and shared/constants.ts"
Task: "T006 Add AuthenticationType.EMAIL to shared/types/auth.ts"
Task: "T007 Add TeamFlag.InboundEmail to server/models/Team.ts"

# Pipeline building blocks, once the models exist:
Task: "T022 InboundEmailProvider interface in server/utils/inboundEmail/providers/InboundEmailProvider.ts"
Task: "T023 InboundEmailHelper in server/models/helpers/InboundEmailHelper.ts"
Task: "T024 MessageParser in server/utils/inboundEmail/MessageParser.ts"
Task: "T025 SenderVerifier in server/utils/inboundEmail/SenderVerifier.ts"
```

## Parallel Example: User Story 2

```bash
# Tests together:
Task: "T029 Policy cases in server/policies/collection.test.ts"
Task: "T030 API cases in server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts"

# Independent files together:
Task: "T033 Event names in server/types.ts and shared/utils/EventHelper.ts"
Task: "T034 Presenter in server/presenters/collectionEmailAddress.ts"
Task: "T037 Client model in app/models/CollectionEmailAddress.ts"
```

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T043 server/commands/inboundEmailFiler.test.ts"
Task: "T044 server/models/helpers/TextHelper.test.ts"
Task: "T045 server/queues/tasks/ProcessInboundEmailTask.test.ts"

# Independent files together:
Task: "T046 Expose parsed-message → HTML in server/converters/MimeArchiveConverter.ts"
Task: "T047 Image options in server/models/helpers/TextHelper.ts"
Task: "T049 server/emails/templates/InboundEmailFiledEmail.tsx"
Task: "T050 server/emails/templates/InboundEmailFailedEmail.tsx"
Task: "T053 app/components/DocumentMeta.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "T059 server/emails/templates/InboundEmailConfirmRequestEmail.tsx"
Task: "T061 server/queues/tasks/ConfirmInboundEmailTask.ts"
Task: "T063 app/scenes/EmailConfirm.tsx and app/routes/index.tsx"
Task: "T064 Digest template and server/queues/tasks/InboundEmailDigestTask.ts"
Task: "T065 server/queues/tasks/CleanupInboundEmailsTask.ts"
```

## Parallel Example: User Story 3

```bash
Task: "T071 server/emails/templates/CommentCreatedEmail.tsx"
Task: "T072 server/emails/templates/CommentMentionedEmail.tsx"
Task: "T073 server/emails/templates/GroupCommentMentionedEmail.tsx"
Task: "T074 server/utils/inboundEmail/ReplyTextExtractor.ts"
```

## Parallel Example: User Story 5

```bash
Task: "T078 Append cases in server/commands/inboundEmailFiler.test.ts"
Task: "T079 Email cases in server/emails/templates/NotificationEmails.test.ts"
Task: "T083 Originals submenu in app/actions/definitions/documents.tsx"
```

## Parallel Example: User Story 6

```bash
Task: "T086 server/presenters/inboundEmail.ts"
Task: "T089 app/models/InboundEmail.ts and store fetch"
```

## Parallel Example: User Story 7

```bash
Task: "T097 server/utils/inboundEmail/SnsMessageVerifier.ts"
Task: "T098 server/utils/inboundEmail/providers/SesProvider.ts"
Task: "T099 server/utils/inboundEmail/providers/MailgunProvider.ts"
Task: "T100 server/routes/api/inboundEmail/schema.ts"
Task: "T106 server/scripts/inbound-email-fixture.ts"
Task: "T107 .env.sample"
Task: "T108 docs/SERVICES.md"
```

## Parallel Example: User Story 8

```bash
Task: "T109 server/routes/api/teams/teams.test.ts"
Task: "T112 app/scenes/Settings/Features.tsx"
```

---

## Implementation Strategy

### MVP First

The first demonstrable increment is **US1 through the foundation and US2**: Phases 1 – 4, validated with fixtures through the task-level tests. Stop there and validate US1 on its own.

That increment is **not releasable**: unverified mail is held with no way to confirm it, and no provider endpoint exists. The smallest release that can receive real mail safely is:

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US2 (addresses)
4. Phase 4: US1 (filing)
5. Phase 5: US4 (hold and confirm)
6. Phase 9: US7 for at least one provider (T097, T098, T100, T101 for SES, or T099, T100, T102 for Mailgun, plus T103, T104, T107, T108 and the matching tests)
7. T114 (rate limits) from Phase 11

### Incremental Delivery

1. Setup + Foundational → mail is received, matched, verified and held; nothing is filed.
2. US2 → addresses exist and are managed.
3. US1 + US4 → verified mail filed, unverified mail confirmed. With one US7 provider: cloud beta candidate.
4. US3 → reply by email (the PRD's other beta capability).
5. US5 → append.
6. US6 → delivery log. US7 second provider and operator documentation → self-hosted release.
7. US8 → workspace switch.
8. Polish → limits, audits, quickstart validation.

### Parallel Team Strategy

After Foundational:

- Developer A: US2, then US6
- Developer B: US1, then US4, then US5
- Developer C: US7, then US3 once US4's hold step is merged
- US8 fits wherever there is spare capacity

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- Do not add translation strings by hand; they are extracted from the code. UI strings use US English and full sentences.
- No new Markdown files outside `specs/`; operator documentation goes into the existing `.env.sample` and `docs/SERVICES.md`.
- The eight PRD deviations (D1 – D8 in spec.md) are still unconfirmed by stakeholders. These tasks implement the specification as written; reversing a deviation changes a bounded set of tasks (for example D1 → T025, T026 and Phase 5).
- Research items marked **Verify** (R3, R4, R5, R7, R10) are attached to T001, T097 – T099 and T103 and must be checked against current provider and package documentation before those tasks are closed.
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.
