---

description: "Task list for implementing Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (rpc-api.md, provider-webhooks.md, processing.md, configuration.md, ui.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Constitution Check: "Tests collocated"), research.md R26 and quickstart.md §1 name the collocated test files this feature must ship, and `AGENTS.md` requires collocated unit tests for business logic. Decision made without a reviewer: test tasks are generated for every story and written before the code they cover. Server tests that use `vi.mock` or `vi.resetModules` MUST start with `// @vitest-isolate true`. No new test directories.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6, see spec.md)
- Every task names the exact file path(s) it touches

## Path Conventions

Outline monorepo (plan.md → Project Structure): `shared/`, `server/`, `app/`, `plugins/inbound-email/`. Tests are collocated `*.test.ts` files next to the code.

## Decisions recorded while generating tasks

- **Story order**: US1 and US2 are both P1. US2 (turn on an address) is implemented first because US1's end-to-end path needs an address, as plan.md "Implementation Phases" states. US1's tests create addresses with factories, so US1 stays independently testable.
- **Provider split between US1 and US6**: US1 (MVP) ships the Mailgun path, including signature, timestamp, replay and Mailgun-host checks, because it can be tested locally (quickstart.md §2). US6 adds the SES/SNS path, operator-declared Mailgun storage hosts and the "not configured" behaviour.
- **Rate limits**: plan.md puts rate limits in the Polish phase. Decision-table row 4 in contracts/processing.md is therefore wired in during Polish, for both pipelines.
- **HTML preprocessing** (research.md R3 `EmailHtmlPreprocessor`) lives inside `EmailContentConverter.ts` as an exported function, to keep the file list of plan.md.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, plugin skeleton and operator configuration

- [X] T001 Add the `mailauth` and `email-reply-parser` dependencies with `yarn add mailauth email-reply-parser` and run `yarn install` so `package.json` and `yarn.lock` update (research.md R7, R17)
- [X] T002 [P] Create the plugin manifest `plugins/inbound-email/plugin.json` (id `inbound-email`, name "Email to Outline", modelled on `plugins/webhooks/plugin.json`) and an empty registration module `plugins/inbound-email/server/index.ts` that calls `PluginManager.add` only when the plugin env validates (hooks are filled in by later tasks)
- [X] T003 [P] Implement `plugins/inbound-email/server/env.ts` as a class extending `Environment` with every variable, default and `@CannotUseWithout` rule in contracts/configuration.md, plus an exported `isProviderConfigured()` helper; follow `plugins/slack/server/env.ts`
- [X] T004 [P] Document every inbound variable from contracts/configuration.md (with the provider setup summary as comments) in `.env.sample`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared types, tables, models, policy, gating helper and test factories that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared types and flags

- [X] T005 [P] Add `AttachmentPreset.EmailMessage = "emailMessage"` (data-model.md §3 `Attachment.preset`) and the optional `email` block on `SourceMetadata` (data-model.md §4 `SourceMetadata.email`, with `senderName`, `senderEmail`, `senderUserId`, `messageId`, `inboundEmailId`, `originalAttachmentId`) in `shared/types/attachments.ts`
- [X] T006 [P] Add `TeamPreference.EmailIn` and `TeamPreference.EmailTrustedRelays` with their value types in `shared/types/team.ts` and their defaults in `TeamPreferenceDefaults` in `shared/constants.ts` (data-model.md §5 `Team.TeamPreference.EmailIn`, `Team.TeamPreference.EmailTrustedRelays`)
- [X] T007 [P] Add `TeamFlag.EmailIn` to the `TeamFlag` enum in `server/models/Team.ts` (data-model.md §5 `Team.TeamFlag.EmailIn`)
- [X] T008 [P] Add the event names `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled` and their `data` shapes to the event types in `server/types.ts` (data-model.md §7)

### Crypto helper

- [X] T009 [P] Write tests for `secureRandomString(length, alphabet)` (length, alphabet membership, uses `crypto.randomInt`, no `Math.random`) in `server/utils/crypto.test.ts`
- [X] T010 [P] Implement and JSDoc `secureRandomString(length, alphabet)` built on `crypto.randomInt` in `server/utils/crypto.ts` (research.md R15)

### Database

- [X] T011 Create the migration with `yarn sequelize migration:create --name=create-collection-email-addresses` and implement table `collection_email_addresses` in `server/migrations/<ts>-create-collection-email-addresses.js` with columns, nullability, foreign-key delete rules, enum and indexes from data-model.md §1: `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.createdById`, `CollectionEmailAddress.slug`, `CollectionEmailAddress.token`, `CollectionEmailAddress.lastReceivedAt`, `CollectionEmailAddress.disabledAt`, `CollectionEmailAddress.disabledReason`, `CollectionEmailAddress.createdAt`, `CollectionEmailAddress.updatedAt` (including the partial unique index on `collectionId WHERE disabledAt IS NULL`)
- [X] T012 Create the migration with `yarn sequelize migration:create --name=create-inbound-emails` and implement table `inbound_emails` in `server/migrations/<ts>-create-inbound-emails.js` with columns, nullability, foreign-key delete rules, enums and indexes from data-model.md §2: `InboundEmail.id`, `InboundEmail.teamId`, `InboundEmail.kind`, `InboundEmail.collectionEmailAddressId`, `InboundEmail.collectionId`, `InboundEmail.commentThreadId`, `InboundEmail.provider`, `InboundEmail.providerMessageId`, `InboundEmail.messageId`, `InboundEmail.dedupeKey`, `InboundEmail.recipient`, `InboundEmail.targetDocumentRef`, `InboundEmail.fromAddress`, `InboundEmail.fromName`, `InboundEmail.subject`, `InboundEmail.mailChecks`, `InboundEmail.status`, `InboundEmail.reason`, `InboundEmail.reasonDetail`, `InboundEmail.senderUserId`, `InboundEmail.actorUserId`, `InboundEmail.documentId`, `InboundEmail.commentId`, `InboundEmail.originalAttachmentId`, `InboundEmail.processedAt`, `InboundEmail.createdAt`, `InboundEmail.updatedAt` (depends on T011 for the `collection_email_addresses` foreign key)

### Models

- [X] T013 [P] Write model tests in `server/models/CollectionEmailAddress.test.ts`: validation of `CollectionEmailAddress.token` and `CollectionEmailAddress.slug` (data-model.md §1), `CollectionEmailAddress.disabledReason` required when `CollectionEmailAddress.disabledAt` is set, `address` and `isActive` getters, `findByLocalPart` with and without `+suffix` and with a slug that differs from the stored slug, `disable()` and a second active row for the same collection failing on the partial unique index
- [X] T014 [P] Write model tests in `server/models/InboundEmail.test.ts`: `InboundEmail.reason` required for `dropped`/`failed` `InboundEmail.status`, enum rejection for `InboundEmail.kind`, `InboundEmail.provider`, `InboundEmail.status` and `InboundEmail.reason`, unique `InboundEmail.dedupeKey`, `InboundEmail.subject` truncation, and that terminal states cannot move back to `received` (data-model.md §2 state transitions)
- [X] T015 [P] Implement the Sequelize model `server/models/CollectionEmailAddress.ts` for all fields of data-model.md §1 (`CollectionEmailAddress.id` … `CollectionEmailAddress.updatedAt` as in T011), the validators for `CollectionEmailAddress.token` and `CollectionEmailAddress.slug`, the `address`/`isActive` getters, `static findByLocalPart(localPart)`, `disable(reason, { transaction })`, and the relationships `belongsTo` Team, Collection, User (`createdBy`) and `hasMany` InboundEmail, with JSDoc on every public member
- [X] T016 [P] Implement the Sequelize model `server/models/InboundEmail.ts` for all fields of data-model.md §2 (`InboundEmail.id` … `InboundEmail.updatedAt` as in T012), exported `InboundEmailKind`, `InboundEmailStatus`, `InboundEmailReason` enums, the `MailChecks` interface for `InboundEmail.mailChecks` (research.md R7), a `static terminalStates` list, a validator that requires `InboundEmail.reason` for dropped/failed, truncation of `InboundEmail.subject`, and `belongsTo` Team, CollectionEmailAddress, Collection, Comment (thread and reply), User (sender, actor), Document, Attachment (original)
- [X] T017 Register `CollectionEmailAddress` and `InboundEmail` in `server/models/index.ts` and add `hasMany(() => CollectionEmailAddress)` on `server/models/Collection.ts` (depends on T015, T016)
- [X] T018 [P] Add `buildCollectionEmailAddress` and `buildInboundEmail` factories (defaults that satisfy data-model.md §1 and §2 constraints, token generated with `secureRandomString`) in `server/test/factories.ts`

### Attachments

- [X] T019 Make `AttachmentPreset.EmailMessage` (data-model.md §3 `Attachment.preset`) always `"private"` in `presetToAcl`, use `INBOUND_EMAIL_MAX_SIZE` in `presetToMaxUploadSize` and no expiry in `presetToExpiry` in `server/models/helpers/AttachmentHelper.ts`, with cases added to the existing helper tests (or a new collocated `server/models/helpers/AttachmentHelper.test.ts`) proving the ACL stays private when `AWS_S3_ACL=public-read`

### Gating helper and policy

- [X] T020 [P] Write tests in `server/utils/InboundEmailHelper.test.ts` for `isConfigured()`, `isEnabledForTeam(team)` (provider + domain set, `TeamPreference.EmailIn` on, `TeamFlag.EmailIn` required only when `env.isCloudHosted`) and `parseRecipient(address)` (domain check, lowercasing, `reply+` classification, base local part, `+suffix` extraction)
- [X] T021 Implement `server/utils/InboundEmailHelper.ts` with `isConfigured()`, `isEnabledForTeam(team)` and `parseRecipient(address)` per research.md R15, R22 and contracts/processing.md step 3 (depends on T003, T006, T007)
- [X] T022 [P] Write policy tests in `server/policies/collectionEmailAddress.test.ts` for every row of the Policies table in contracts/rpc-api.md (admin, manager, editor, viewer, non-member, other team; `createEmailAddress` false when `inboundEmailAvailable` is false)
- [X] T023 Implement `server/policies/collectionEmailAddress.ts` (abilities `read`, `update`, `delete` on CollectionEmailAddress; `createEmailAddress`, `readInboundEmails` on Collection) and import it in `server/policies/index.ts` (depends on T015, T021)

### Availability flag for clients

- [X] T024 Expose `inboundEmailAvailable` (contracts/rpc-api.md "Auth payload addition") on the team payload in `server/presenters/team.ts` / `server/routes/api/auth/auth.ts`, add the observable field to `app/models/Team.ts`, and add a test asserting `false` when unconfigured, preference off or (cloud) flag missing in `server/routes/api/auth/auth.test.ts` (depends on T021)

**Checkpoint**: Foundation ready. Migrations run (`yarn db:migrate`), models and policy tests pass, and the client can tell whether email-in is available.

---

## Phase 3: User Story 2 - Turn on and manage a collection email address (Priority: P1) 🎯 MVP

**Goal**: Managers turn email on, copy, regenerate and turn off a collection address. Readers can copy it. Non-readers learn nothing. Admins can turn the feature off for the workspace.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it and turn it off. Check the actions shown to a viewer, a non-manager editor and a non-member, and that an old token resolves to a disabled row (spec.md US2).

### Tests for User Story 2 ⚠️

> Write these tests first and make sure they fail before implementing.

- [X] T025 [P] [US2] Write route tests in `server/routes/api/emailAddresses/emailAddresses.test.ts` for `emailAddresses.info|create|regenerate|delete` (contracts/rpc-api.md): manager and admin succeed; editor without Manage gets `403` (US2-6); non-reader gets `404` (US2-3); viewer `info` omits `owner`; `create` twice → `400`; regenerate makes the caller the owner and disables the old row with `regenerated`; delete sets `turned_off`; API-key auth refused for mutations; slug `collectionId` input returns the canonical UUID; `404` when `isConfigured()` is false; events are written
- [X] T026 [P] [US2] Write command tests in `server/commands/collectionEmailAddressCreator.test.ts`, `server/commands/collectionEmailAddressRegenerator.test.ts` and `server/commands/collectionEmailAddressDisabler.test.ts`: token format, slug derivation and `reply` suffixing, partial-unique-index safety under two concurrent creates (separate transactions), events with data from data-model.md §7
- [X] T027 [P] [US2] Add `teams.update` tests for `preferences.emailIn` and `preferences.emailTrustedRelays` (admin only, lowercase hostnames, max 20) in `server/routes/api/teams/teams.test.ts`

### Implementation for User Story 2

- [X] T028 [P] [US2] Implement `server/commands/collectionEmailAddressCreator.ts`: lock the collection with `LOCK.NO_KEY_UPDATE`, reject when an active address exists, derive `CollectionEmailAddress.slug` and generate `CollectionEmailAddress.token` with `secureRandomString` (data-model.md §1; research.md R15), set `CollectionEmailAddress.createdById` to the user, emit `collections.email_enabled`
- [X] T029 [P] [US2] Implement `server/commands/collectionEmailAddressRegenerator.ts`: in one transaction disable the active row with `CollectionEmailAddress.disabledReason` `regenerated` and `CollectionEmailAddress.disabledAt` (data-model.md §1), insert a new row owned by the caller, emit `collections.email_regenerated` with `previousEmailAddressId`
- [X] T030 [P] [US2] Implement `server/commands/collectionEmailAddressDisabler.ts`: disable the active row with `CollectionEmailAddress.disabledReason` `turned_off` (data-model.md §1) and emit `collections.email_disabled`
- [X] T031 [P] [US2] Implement `presentCollectionEmailAddress(address, { includeOwner })` returning the `emailAddresses.info` shape (including `ownerNeedsReplacement` from data-model.md §6) in `server/presenters/collectionEmailAddress.ts` and export it from `server/presenters/index.ts`
- [X] T032 [US2] Implement zod schemas in `server/routes/api/emailAddresses/schema.ts` and the routes `emailAddresses.info` (`auth()`), `emailAddresses.create`, `emailAddresses.regenerate`, `emailAddresses.delete` (`auth({ type: AuthenticationType.APP })`, `rateLimiter(RateLimiterStrategy.TenPerMinute)`, `transaction()`) in `server/routes/api/emailAddresses/emailAddresses.ts`, using the loaded `collection.id` after slug lookup and returning `404` when the feature is unavailable (depends on T028–T031)
- [X] T033 [US2] Mount the `emailAddresses` router in `server/routes/api/index.ts`
- [X] T034 [P] [US2] Accept `preferences.emailIn` and `preferences.emailTrustedRelays` in `server/routes/api/teams/schema.ts`, narrowing data-model.md §5 `Team.TeamPreference.EmailTrustedRelays` input to lowercased, de-duplicated values before save
- [X] T035 [P] [US2] Create the client model `app/models/CollectionEmailAddress.ts` (fields of the `emailAddresses.info` response)
- [X] T036 [US2] Create `app/stores/CollectionEmailAddressesStore.ts` keyed by `collectionId` with `fetchForCollection` deduplicated by `KeyedCoalescedFetch`, plus `create`, `regenerate`, `disable` actions, and register it in `app/stores/RootStore.ts` (depends on T035)
- [X] T037 [US2] Add actions "Email to collection" (managers, opens the dialog) and "Copy email address" (readers when an address exists, toast "Email address copied") in `app/actions/definitions/collections.tsx`, hidden when `team.inboundEmailAvailable` is false
- [X] T038 [US2] Add the actions to `app/menus/CollectionMenu.tsx`, reading only a narrow `useComputed` "address exists" value (contracts/ui.md "State")
- [X] T039 [US2] Create `app/scenes/Collection/components/CollectionEmailDialog.tsx`: labelled on/off switch, address with copy button, help text "Anyone who can see this collection can send email here", **Regenerate address** with confirmation, owner name, `ownerNeedsReplacement` warning banner, and a placeholder slot for the Recent messages tab (filled in US5)
- [X] T040 [P] [US2] Add the "Send email to this collection: <address>" footer with copy button for readers in `app/scenes/Collection/components/Overview.tsx`
- [X] T041 [P] [US2] Add a "Features" section with the "Email to Outline" switch (`TeamPreference.EmailIn`) and a trusted relay domains input (`TeamPreference.EmailTrustedRelays`) for admins in `app/scenes/Settings/Details.tsx`, shown only when the instance is configured

**Checkpoint**: Managers can manage addresses end to end; US2 acceptance scenarios 1–3 and 6 pass. Scenarios 4–5 ("Address turned off" logged) are proven by US1's pipeline tests.

---

## Phase 4: User Story 1 - Forward an email into a collection as a new page (Priority: P1) 🎯 MVP

**Goal**: Mail to a collection address from a verified member becomes a published top-level page with converted content, attachments, images, sender attribution, a private original message and a confirmation email.

**Independent Test**: With an address created by factory, POST a signed Mailgun notification for a stored `.eml` (quickstart.md §2–3). Exactly one page appears with the expected title, content, attachments and "Sent by … via email"; the sender gets a confirmation; re-delivery creates nothing.

### Tests for User Story 1 ⚠️

- [X] T042 [P] [US1] Write tests in `plugins/inbound-email/server/utils/InboundMessageReader.test.ts`: stream under the cap returns a buffer; a stream over the cap is destroyed and throws `MessageTooLargeError` before it is fully read; declared length above the cap fails before reading; abort signal stops reading
- [X] T043 [P] [US1] Write tests in `plugins/inbound-email/server/utils/MailgunVerifier.test.ts`: valid HMAC; wrong signature → reject; timestamp older than 86400 s → reject; replayed token → replay (Redis `NX`); constant-time compare used; `message-url` accepted only for HTTPS default-port `*.api.mailgun.net` / `*.api.eu.mailgun.net` hosts
- [X] T044 [P] [US1] Write tests in `plugins/inbound-email/server/utils/MailChecks.test.ts`: SES verdict mapping (`verified` only on DMARC pass); Mailgun local DKIM with aligned `d=` → verified; unaligned DKIM → not verified; aligned SPF pass → verified; forged `Authentication-Results` header ignored; trusted relay (operator list and `TeamPreference.EmailTrustedRelays`) verifies only when the user's email domain is an allowed `TeamDomain`, `verifiedBy = "relay:<domain>"`
- [X] T045 [P] [US1] Write tests in `plugins/inbound-email/server/utils/EmailContentConverter.test.ts`: HTML table, list, link and `cid:` image kept (US1-2); plain-text paragraphs and hard breaks without Markdown interpretation (US1-4); `<script>`, `onclick`, `javascript:` links, forms, iframes and tracking pixels removed; attachments over the upload limit skipped and listed by name; linked public image copied (US1-3); linked image at `127.0.0.1`/`169.254.169.254` not fetched and left as a link; image budget and count limit honoured; one failed image copy does not reject before the others settle; no-subject default title; attachment-only message produces a page
- [X] T046 [P] [US1] Write tests in `server/commands/emailDocumentFiler.test.ts` for the new-page path: editor sender → page created by sender (FR-017); viewer sender → page created by address owner with `sourceMetadata.email` naming the viewer (US1-5); owner lacking `createDocument` → `owner_lacks_access`; page is published at top level of the collection; original message stored with `AttachmentPreset.EmailMessage`, `message/rfc822`, `original.eml`, linked to the page; events carry `source: "email"`
- [X] T047 [P] [US1] Write tests in `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts` for collection decision-table rows 1–3, 5, 6, 9, 10, 11 in contracts/processing.md: unknown token (no row); regenerated, turned-off, archived-collection, workspace-off and missing cloud flag → `address_disabled`/`feature_disabled` (US2-4, US2-5); unknown/suspended/other-team sender → `unknown_sender` and no mail sent; not verified → `sender_not_verified` and `InboundEmailNotFiledEmail` to the account email; non-reader → `not_allowed` and no confirmation; filed outcomes set `documentId`, `actorUserId`, `senderUserId`, `lastReceivedAt`; same Message-ID twice → one page (US1-7); several recipient addresses → one page each; `too_large` → failed; Mailgun `storage_not_allowed` location → failed and nothing fetched; a terminal row is never changed by a retry
- [X] T048 [P] [US1] Write tests in `server/emails/templates/NotificationEmails.test.ts` (or new collocated tests next to the templates) that `InboundEmailFiledEmail` and `InboundEmailNotFiledEmail` reload the recipient in `beforeSend`, return false for suspended or deleted users, and are addressed to the account email, never the `From` header
- [X] T049 [P] [US1] Write endpoint tests in `plugins/inbound-email/server/api/inboundEmail.test.ts` for `POST /api/inboundEmail.mailgun`: `200` and task enqueued for a valid request; `401` bad signature or expired timestamp; `406` replay; `200` with a `rejected` location for a disallowed `message-url`; responses carry no workspace details; body limit 1 MB
- [X] T050 [P] [US1] Add tests to `server/routes/api/attachments/attachments.test.ts` that `attachments.redirect` for an `AttachmentPreset.EmailMessage` attachment redirects to a signed URL for a page reader and is refused for a non-reader and for an anonymous request (US1-6, FR-021)
- [X] T051 [P] [US1] Add tests to `server/presenters/document.test.ts` that `sourceMetadata.email` is presented with `senderName` and `originalAttachmentId`, and `senderEmail` only when the viewer may read emails

### Implementation for User Story 1

- [X] T052 [P] [US1] Implement `readBounded(stream, maxBytes, signal)` and `MessageTooLargeError` in `plugins/inbound-email/server/utils/InboundMessageReader.ts` (research.md R9)
- [X] T053 [P] [US1] Implement `plugins/inbound-email/server/utils/MailgunVerifier.ts`: HMAC-SHA256 with `safeEqual`, 24 h window, replay key `inbound:mg:tok:<sha256(token)>` with `SET NX EX 86400` on `Redis.ephemeralClient`, and `message-url` host classification against Mailgun hosts (contracts/provider-webhooks.md)
- [X] T054 [P] [US1] Implement `plugins/inbound-email/server/utils/MailChecks.ts`: build `InboundEmail.mailChecks` (data-model.md §2; shape in research.md R7) from SES verdicts or Mailgun signed fields plus local `mailauth` DKIM verification and relaxed alignment, and relay verification from `INBOUND_EMAIL_TRUSTED_RELAYS` and `TeamPreference.EmailTrustedRelays` (data-model.md §5 `Team.TeamPreference.EmailTrustedRelays`) gated on the user's allowed `TeamDomain` (research.md R8)
- [X] T055 [P] [US1] Implement `plugins/inbound-email/server/utils/EmailContentConverter.ts`: exported `preprocessEmailHtml` (research.md R3), HTML → `DocumentConverter.htmlToProsemirror`, plain text → schema paragraphs, `cid:` parts stored with `attachmentCreator` (`DocumentAttachment`, upload limit) and rewritten to `/api/attachments.redirect?id=…` (R5), remote images copied with `attachmentCreator({ url })` through the filtering agent without `allowPrivateIPAddress`, 10 s per image, 60 s budget, `INBOUND_EMAIL_MAX_REMOTE_IMAGES`, `image/*` only, awaited with `Promise.allSettled` (R6), attachments appended as `attachment` nodes and skipped names listed (R4), default title `Untitled email from <sender name> — <YYYY-MM-DD>`; all links and images passed through `sanitizeUrl`
- [X] T056 [P] [US1] Implement `plugins/inbound-email/server/providers/MailgunProvider.ts`: fetch `message-url` with `Accept: message/rfc822`, Basic `api:<MAILGUN_API_KEY>` only for Mailgun hosts, `redirect: "manual"` (3xx → failed), filtering agent, 30 s timeout, streamed through `readBounded`
- [X] T057 [P] [US1] Create `server/emails/templates/InboundEmailFiledEmail.tsx` (title, link; append fields optional for US4) and `server/emails/templates/InboundEmailNotFiledEmail.tsx` (explains sender verification and relays), both reloading the user in `beforeSend` and returning false when suspended or missing
- [X] T058 [US1] Implement `server/commands/emailDocumentFiler.ts` new-page path: choose the actor per contracts/processing.md rows 9–11 (re-checking the address owner per message, data-model.md §6), create the page with `documentCreator` (`publish: true`, `collectionId`, no parent, `createdById` = actor, `sourceMetadata.email` per data-model.md §4 `SourceMetadata.email`), store the original message with `AttachmentPreset.EmailMessage` (data-model.md §3 `Attachment.preset`; `contentType`, `name`, `documentId`, `userId` as defined there) and emit document events with `source: "email"` and `inboundEmailId` (depends on T055)
- [X] T059 [US1] Implement `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts` (`attempts: 3`, exponential backoff, input `ProcessInboundEmailTaskInput` from contracts/processing.md): read via the provider, parse with `mailparser`, compute mail checks, and per inbound-domain recipient insert `InboundEmail` by `InboundEmail.dedupeKey` with `ON CONFLICT DO NOTHING` (data-model.md §2; key formula research.md R13), skip terminal rows, run collection decision-table rows 1–3, 5, 6, 9–11, write `InboundEmail.status`, `InboundEmail.reason`, `InboundEmail.reasonDetail`, `InboundEmail.senderUserId`, `InboundEmail.actorUserId`, `InboundEmail.documentId`, `InboundEmail.originalAttachmentId`, `InboundEmail.processedAt` under `LOCK.NO_KEY_UPDATE`, update `CollectionEmailAddress.lastReceivedAt` (data-model.md §1), and schedule confirmation/notice emails non-fatally in `afterCommit` (depends on T052–T058)
- [X] T060 [US1] Implement the zod schema in `plugins/inbound-email/server/api/schema.ts` and `POST /api/inboundEmail.mailgun` in `plugins/inbound-email/server/api/inboundEmail.ts` (unauthenticated, no CSRF, 1 MB limit, file parts discarded, verify → enqueue → `200`/`401`/`406`), registered only when the provider is `mailgun` (depends on T053, T059)
- [X] T061 [US1] Register the API router and `ProcessInboundEmailTask` with `PluginManager.add` (`Hook.API`, `Hook.Task`) in `plugins/inbound-email/server/index.ts`
- [X] T062 [P] [US1] Present `sourceMetadata.email` (`senderName`, `originalAttachmentId`, `senderEmail` only when the viewer may read it) per data-model.md §4 `SourceMetadata.email` in `server/presenters/document.ts`
- [X] T063 [P] [US1] Show "Sent by {{ name }} via email" and a **View original message** link opening `/api/attachments.redirect?id=<originalAttachmentId>` in a new tab in `app/scenes/Document/components/DocumentMeta.tsx`
- [X] T064 [US1] If T050 fails, fix authorization of `AttachmentPreset.EmailMessage` in `server/routes/api/attachments/attachments.ts` / `server/policies/attachment.ts` so only users who can read the page get the short-lived signed URL

**Checkpoint**: US1 + US2 form the MVP. A message posted through the local Mailgun harness (quickstart.md §2–3) becomes a page with confirmation, and every outcome is recorded in `inbound_emails`.

---

## Phase 5: User Story 6 - Connect an inbound mail provider on a self-hosted instance (Priority: P2)

**Goal**: Operators can use Amazon SES (SNS + S3) or Mailgun, including self-hosted storage relays, with strict trust checks. Unconfigured instances show no email UI.

**Independent Test**: Configure SES against LocalStack and Mailgun with a declared storage host (quickstart.md §2 and §6); subscription is confirmed automatically, forged sources are rejected, disallowed locations are recorded as Failed without being read, and an unconfigured instance hides all email options.

### Tests for User Story 6 ⚠️

- [X] T065 [P] [US6] Write tests in `plugins/inbound-email/server/utils/SnsVerifier.test.ts` using a test key pair and mocked certificate fetch: SignatureVersion 1 and 2 accepted; topic not in `INBOUND_EMAIL_SES_ALLOWED_TOPICS` rejected before any fetch (US6-2); allowed topic matched in another region and partition; `SigningCertURL` with wrong host, `http:`, non-default port or non-`.pem` path rejected; `INBOUND_EMAIL_SES_SNS_ENDPOINT` origin override; certificate fetch bounded (5 s, 16 KB) and cached; `SubscribeURL` host and `TopicArn` checks
- [X] T066 [P] [US6] Add SES endpoint tests to `plugins/inbound-email/server/api/inboundEmail.test.ts`: subscription confirmed automatically; foreign topic → `403`; bad signature → `403`; `Received` S3 notification enqueues a task with an `s3` location; malformed body → `400`; 256 KB limit
- [X] T067 [P] [US6] Write tests in `plugins/inbound-email/server/providers/SesProvider.test.ts`: bucket not configured (e.g. the file-storage bucket) or key outside prefix or containing `..` → `storage_not_allowed` with no S3 call (US6-4); `ContentLength` above cap → `too_large`; file-storage credentials never used
- [X] T068 [P] [US6] Add tests to `plugins/inbound-email/server/utils/MailgunVerifier.test.ts` and `plugins/inbound-email/server/providers/MailgunProvider.test.ts` for `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`: declared host receives only its own key, Mailgun key never sent to it, undeclared host never fetched
- [X] T069 [P] [US6] Add tests to `server/emails/templates/NotificationEmails.test.ts` and `server/routes/api/auth/auth.test.ts` that with no provider configured `inboundEmailAvailable` is false and the plugin registers no webhook routes (US6-1)

### Implementation for User Story 6

- [X] T070 [P] [US6] Implement `plugins/inbound-email/server/utils/SnsVerifier.ts` per contracts/provider-webhooks.md steps 1–5 and research.md R10 (`node:crypto` verification, filtering-agent certificate fetch, 24 h in-memory cache)
- [X] T071 [P] [US6] Implement `plugins/inbound-email/server/providers/SesProvider.ts` with an inbound-only `S3Client` from `INBOUND_EMAIL_SES_S3_*` (default credential chain otherwise), location allow-list from `INBOUND_EMAIL_SES_S3_LOCATIONS`, `GetObject` streamed through `readBounded` (research.md R11)
- [X] T072 [US6] Add `POST /api/inboundEmail.ses` (text/plain JSON body, 256 KB, SNS verification, subscription confirmation, SES `Received` parsing into `ProcessInboundEmailTaskInput`) to `plugins/inbound-email/server/api/inboundEmail.ts` and `plugins/inbound-email/server/api/schema.ts`, registered only when the provider is `ses` (depends on T070)
- [X] T073 [US6] Read `s3` locations through `SesProvider` and pass SES verdicts to `MailChecks` in `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts` (depends on T071)
- [X] T074 [P] [US6] Support declared storage hosts (`host|apiKey` pairs) in `plugins/inbound-email/server/utils/MailgunVerifier.ts` and `plugins/inbound-email/server/providers/MailgunProvider.ts`
- [X] T075 [P] [US6] Log a startup warning in production when `INBOUND_EMAIL_SES_SNS_ENDPOINT` is set, and make the plugin skip registration with a clear log line when required provider settings fail validation, in `plugins/inbound-email/server/env.ts` and `plugins/inbound-email/server/index.ts`

**Checkpoint**: Both providers work; quickstart.md §6 passes against LocalStack.

---

## Phase 6: User Story 3 - Reply to a comment notification from the mail client (Priority: P2)

**Goal**: Comment notification emails carry a per-thread reply address; replies from verified members who may comment become thread replies, reopening resolved threads.

**Independent Test**: Trigger a comment notification, post a Mailgun notification for a reply from the recipient with quoted text and a signature, and check that only the new text appears as a reply from that user and subscribers are notified (quickstart.md §5).

### Tests for User Story 3 ⚠️

- [X] T076 [P] [US3] Add tests to `server/utils/InboundEmailHelper.test.ts` for `replyAddressForThread(threadId)` and `verifyReplyToken(token)`: 58-char local part, same for all recipients, flipped hex char rejected, token for thread A not accepted for thread B
- [X] T077 [P] [US3] Add tests to `server/emails/templates/NotificationEmails.test.ts` that `CommentCreatedEmail` and `CommentMentionedEmail` set `replyTo` to the thread address when enabled, keep the previous behaviour when unconfigured or `TeamPreference.EmailIn` is off, and keep `Message-ID`/`References` unchanged (US3-5, FR-031)
- [X] T078 [P] [US3] Write tests in `plugins/inbound-email/server/utils/ReplyParser.test.ts` with Gmail, Outlook and Apple Mail reply fixtures, signatures, the notification footer marker, and quote-only/signature-only bodies returning empty
- [X] T079 [P] [US3] Write tests in `server/commands/commentReplier.test.ts`: reply created in the thread as the sender; resolved thread reopened with `comments.unresolve` (US3-6); commenting disabled or `!can(user, "comment", document)` rejected (US3-3); `comments.create` event carries `source: "email"`
- [X] T080 [P] [US3] Add reply-pipeline tests (contracts/processing.md reply table rows 1–3 and 5–8) to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`: invalid token, deleted thread or document → `invalid_token`; feature off → `feature_disabled`; unknown sender → `unknown_sender` (US3-4); unverified → notice; forwarded colleague who can comment → posted as colleague (US3-2); empty after stripping → `empty_reply`; success → `replied` with `commentId`

### Implementation for User Story 3

- [X] T081 [US3] Implement `replyAddressForThread(threadId)` and `verifyReplyToken(token)` with an HKDF-derived key from `SECRET_KEY` and `safeEqual` in `server/utils/InboundEmailHelper.ts` (research.md R16)
- [X] T082 [P] [US3] Return the thread reply address (`comment.parentCommentId ?? comment.id`) from `replyTo()` when `InboundEmailHelper.isEnabledForTeam(team)` in `server/emails/templates/CommentCreatedEmail.tsx` and `server/emails/templates/CommentMentionedEmail.tsx` (research.md R19)
- [X] T083 [P] [US3] Implement `plugins/inbound-email/server/utils/ReplyParser.ts` with `email-reply-parser` plus the client-marker pre-pass (research.md R17)
- [X] T084 [P] [US3] Implement `server/commands/commentReplier.ts` (research.md R18): load the thread and document, check the team commenting setting and `can(user, "comment", document)`, create the reply from plain-text paragraphs via the comment schema, unresolve resolved threads, emit `comments.create` with `source: "email"` and `inboundEmailId`
- [X] T085 [US3] Add the reply pipeline to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts` writing `InboundEmail.kind` `reply`, `InboundEmail.commentThreadId`, `InboundEmail.commentId` and the reply-only `InboundEmail.reason` values (data-model.md §2) under the same dedupe and locking rules (depends on T081, T083, T084)

**Checkpoint**: Reply by email works independently of collection addresses.

---

## Phase 7: User Story 4 - Add an email to the bottom of an existing page (Priority: P2)

**Goal**: Mail to `<address>+<page>` appends a dated section to an eligible page in the same collection without changing existing content, and the confirmation quotes the paragraph above.

**Independent Test**: Send to `+<urlId>` and `+<full-slug>` for a page in the collection; compare ProseMirror JSON before and after; send to a page in another collection or a missing id and get a new page with a confirmation that reveals nothing (quickstart.md §4).

### Tests for User Story 4 ⚠️

- [X] T086 [P] [US4] Add tests for `DocumentHelper.appendProsemirror` to `server/models/helpers/DocumentHelper.test.ts`: section appended at the end, earlier nodes unchanged, trailing paragraph kept (`withTrailingNode`), collaborative state updated via `applyToState` and decodable after reload, returns the last non-empty paragraph above the section, concurrent first-editor initialization serialized by the row lock
- [X] T087 [P] [US4] Add append tests to `server/commands/emailDocumentFiler.test.ts`: urlId and full slug both work and persisted `InboundEmail.documentId` is the canonical UUID (US4-1, US4-2); viewer append on behalf of owner with "Sent by" paragraph (US4-3); missing, unreadable, other-collection, draft, archived or deleted page → new page with no mention of the target (US4-4); revision `sourceMetadata.email` set; `documents.update` event with `source: "email"`
- [X] T088 [P] [US4] Add decision-table rows 7–8 and append confirmation tests (title, link, quoted paragraph; fall-through confirmation mentions only the new page, US4-5) to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`

### Implementation for User Story 4

- [X] T089 [US4] Implement `DocumentHelper.appendProsemirror(document, section, { transaction })` in `server/models/helpers/DocumentHelper.tsx`: lock the document row through the save, normalize with `withTrailingNode`, apply with `DocumentHelper.applyToState`, return the quoted paragraph text (research.md R20)
- [X] T090 [US4] Add the append path to `server/commands/emailDocumentFiler.ts`: resolve `InboundEmail.targetDocumentRef` (data-model.md §2) as urlId or slug with `Document.findByPk`, use the loaded `document.id` afterwards, check eligibility and the sender/owner `update` abilities per contracts/processing.md rows 7–8, build the section (H2 `<YYYY-MM-DD> — <subject>`, "Sent by <sender> via email" paragraph, converted body, attachments), set `SourceMetadata.email` on the new revision (data-model.md §4 `SourceMetadata.email`) and fall through silently to the new-page path (depends on T089)
- [X] T091 [US4] Store `InboundEmail.targetDocumentRef` from the `+suffix` and record `appended` outcomes in `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts`
- [X] T092 [P] [US4] Render the page title, link and quoted paragraph for appends in `server/emails/templates/InboundEmailFiledEmail.tsx`
- [X] T093 [P] [US4] Present `sourceMetadata.email` on revisions in `server/presenters/revision.ts` so page history shows the sender (FR-019)

**Checkpoint**: Appends work; pages outside the collection are never touched or quoted.

---

## Phase 8: User Story 5 - Review recent deliveries (Priority: P3)

**Goal**: Managers see the last 30 days of deliveries for their collection's address; non-managers cannot; old entries are removed daily.

**Independent Test**: Seed `inbound_emails` rows with mixed outcomes, open Recent messages as a manager and as an editor, and run the cleanup task (quickstart.md §3 and §7).

### Tests for User Story 5 ⚠️

- [X] T094 [P] [US5] Write route tests in `server/routes/api/inboundEmails/inboundEmails.test.ts`: manager sees one entry per message with outcome, mail checks and page link (US5-1); editor without Manage → `403` (US5-2); non-reader → `404`; entries older than 30 days excluded; `status` filter; `document` null when the manager cannot read the page (US5-4); `reasonDetail` and `targetDocumentRef` never returned; reply-kind rows excluded; pagination
- [X] T095 [P] [US5] Write tests in `plugins/inbound-email/server/tasks/CleanupInboundEmailsTask.test.ts`: rows older than 30 days deleted in batches, newer rows kept, resulting pages and attachments intact (US5-3)

### Implementation for User Story 5

- [X] T096 [P] [US5] Implement `presentInboundEmail(inboundEmail, { canReadDocument })` in `server/presenters/inboundEmail.ts` (fields of `inboundEmails.list` in contracts/rpc-api.md, excluding `InboundEmail.reasonDetail` per data-model.md §2) and export it from `server/presenters/index.ts`
- [X] T097 [US5] Implement the schema in `server/routes/api/inboundEmails/schema.ts` and `inboundEmails.list` in `server/routes/api/inboundEmails/inboundEmails.ts` (`auth()`, `authorize(user, "readInboundEmails", collection)`, `pagination()`, query on `InboundEmail.kind`, `InboundEmail.collectionId`, `InboundEmail.createdAt` and optional `InboundEmail.status` per data-model.md §2), and mount it in `server/routes/api/index.ts` (depends on T096)
- [X] T098 [P] [US5] Implement `plugins/inbound-email/server/tasks/CleanupInboundEmailsTask.ts` (`TaskInterval.Day`, batches of 1000, like `CleanupOldImportsTask`) and register it in `plugins/inbound-email/server/index.ts`
- [X] T099 [P] [US5] Create `app/models/InboundEmail.ts` and the paginated `app/stores/InboundEmailsStore.ts`, registered in `app/stores/RootStore.ts`
- [X] T100 [US5] Create `app/scenes/Collection/components/InboundEmailLog.tsx`: semantic `<table>` with time, sender, subject, outcome label (labels from data-model.md §2 `InboundEmail.reason`/`InboundEmail.status` mapping), SPF/DKIM/DMARC text badges and page link when present, with pagination (depends on T099)
- [X] T101 [US5] Add the **Recent messages** tab rendering `InboundEmailLog` to `app/scenes/Collection/components/CollectionEmailDialog.tsx`

**Checkpoint**: All six stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Rate limits, security sweep, quality gates and validation

- [X] T102 [P] Write tests in `plugins/inbound-email/server/utils/InboundRateLimiter.test.ts` for per-address (60/h default) and per-sender-per-team (30/h default) limits and configurable values
- [X] T103 Implement `plugins/inbound-email/server/utils/InboundRateLimiter.ts` with `RateLimiterRedis` on `Redis.ephemeralClient` (research.md R14) and wire decision-table row 4 (`failed`/`rate_limited`, not retried) into both pipelines in `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts`, with tests added to `ProcessInboundEmailTask.test.ts` (depends on T102)
- [X] T104 [P] Add SC-006 security regression tests to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`: forged `From` without authentication produces nothing, forged provider notification and replayed request produce nothing, guessed slug with wrong token resolves nothing, copied images and the original message are unreadable by non-readers
- [X] T105 [P] Check every new exported function and class has JSDoc and every new user-facing string uses `t()` across `server/`, `plugins/inbound-email/` and `app/` files added above
- [X] T106 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix all issues in the changed files
- [X] T107 Run every test file listed in quickstart.md §1 with `yarn test <file>` and fix failures
- [X] T108 Walk through quickstart.md §2–§7 against a local instance, and optionally capture screenshots of the collection dialog, Overview footer, page header and Recent messages with the `verify-outline` skill (implementation note: §2–§7 server behaviour verified through the webhook, task, route and template integration tests; the optional browser screenshots were not captured because no Chromium/Playwright or openssl is available in this environment)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup (T003 env is used by T021). Blocks every user story.
- **US2 (Phase 3)** and **US1 (Phase 4)**: Both start after Phase 2. They can run in parallel; US1's end-to-end walkthrough needs US2's UI, but its tests use factories.
- **US6 (Phase 5)**: Depends on US1 (extends the endpoint, task and providers).
- **US3 (Phase 6)**: Depends on US1's task, endpoint and `MailChecks` (T052–T061); independent of US2, US4, US5, US6.
- **US4 (Phase 7)**: Depends on US1's `emailDocumentFiler` and task.
- **US5 (Phase 8)**: Server part depends only on Phase 2; the dialog tab (T101) depends on T039 (US2); meaningful data needs US1.
- **Polish (Phase 9)**: After the desired stories.

### User Story Dependencies

```text
Setup → Foundational ─┬─> US2 (P1) ───────────────┐
                      ├─> US1 (P1) ─┬─> US6 (P2)   ├─> Polish
                      │             ├─> US3 (P2)   │
                      │             └─> US4 (P2)   │
                      └─> US5 (P3, tab needs US2) ─┘
```

### Within Each User Story

- Tests first, failing before implementation
- Models/helpers before commands, commands before routes and tasks, server before client
- Tasks that edit the same file (`ProcessInboundEmailTask.ts`, `emailDocumentFiler.ts`, `inboundEmail.ts`, `InboundEmailHelper.ts`, `CollectionEmailDialog.tsx`) are sequential and never marked [P] against each other

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T005–T010 together; T013–T016 and T018 together after migrations; T020 and T022 together
- US2: tests T025–T027; commands and presenter T028–T031; client T035, T040, T041
- US1: all tests T042–T051; utilities and templates T052–T057; client/presenter T062–T063
- US6: tests T065–T069; T070, T071, T074, T075
- US3: tests T076–T080; T082, T083, T084
- US4: tests T086–T088; T092, T093
- US5: tests T094–T095; T096, T098, T099
- Different stories can be developed in parallel by different people once their dependencies are met

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "InboundMessageReader tests in plugins/inbound-email/server/utils/InboundMessageReader.test.ts"
Task: "MailgunVerifier tests in plugins/inbound-email/server/utils/MailgunVerifier.test.ts"
Task: "MailChecks tests in plugins/inbound-email/server/utils/MailChecks.test.ts"
Task: "EmailContentConverter tests in plugins/inbound-email/server/utils/EmailContentConverter.test.ts"
Task: "emailDocumentFiler tests in server/commands/emailDocumentFiler.test.ts"
Task: "ProcessInboundEmailTask tests in plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts"

# Then all independent US1 utilities together:
Task: "readBounded in plugins/inbound-email/server/utils/InboundMessageReader.ts"
Task: "MailgunVerifier in plugins/inbound-email/server/utils/MailgunVerifier.ts"
Task: "MailChecks in plugins/inbound-email/server/utils/MailChecks.ts"
Task: "EmailContentConverter in plugins/inbound-email/server/utils/EmailContentConverter.ts"
Task: "MailgunProvider in plugins/inbound-email/server/providers/MailgunProvider.ts"
Task: "Confirmation/notice templates in server/emails/templates/"
```

## Parallel Example: User Story 2

```bash
Task: "Creator command in server/commands/collectionEmailAddressCreator.ts"
Task: "Regenerator command in server/commands/collectionEmailAddressRegenerator.ts"
Task: "Disabler command in server/commands/collectionEmailAddressDisabler.ts"
Task: "Presenter in server/presenters/collectionEmailAddress.ts"
Task: "Overview footer in app/scenes/Collection/components/Overview.tsx"
Task: "Features section in app/scenes/Settings/Details.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "replyTo change in CommentCreatedEmail.tsx and CommentMentionedEmail.tsx"
Task: "ReplyParser in plugins/inbound-email/server/utils/ReplyParser.ts"
Task: "commentReplier in server/commands/commentReplier.ts"
```

---

## Implementation Strategy

### MVP First (US2 + US1)

1. Phase 1 Setup and Phase 2 Foundational
2. Phase 3 (US2): addresses can be turned on and managed
3. Phase 4 (US1): mail through Mailgun becomes pages
4. **STOP and VALIDATE**: quickstart.md §2–3 with the local Mailgun harness
5. Ship to cloud design partners behind `TeamFlag.EmailIn`

### Incremental Delivery

1. MVP (US2 + US1) → design-partner beta
2. US6 → self-hosted SES and relay support
3. US3 → reply by email (cloud beta headline G2)
4. US4 → running-log appends
5. US5 → delivery log for managers
6. Polish → rate limits, security sweep, quality gates

### Parallel Team Strategy

1. Everyone completes Setup and Foundational
2. Developer A: US2 (server then client); Developer B: US1 pipeline
3. After US1: A takes US3 and US5, B takes US6 and US4

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- [Story] labels map tasks to spec.md user stories
- data-model.md is the canonical source for field constraints; tasks cite `Entity.field` instead of repeating them
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own
