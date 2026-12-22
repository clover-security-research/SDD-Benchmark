---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (api.md, provider-webhooks.md, email-interfaces.md, configuration.md), quickstart.md

**Tests**: Included. quickstart.md §1 lists the required automated suites and says they "must cover each scenario", and AGENTS.md requires collocated Vitest tests for business logic. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. Tests are collocated `*.test.ts` files; no new test directories are created. `.eml` and certificate fixtures go in the existing `server/test/fixtures/`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Both P1 stories come first. Story 2 (addresses) is placed before Story 1 (filing) because filing needs an address, matching plan.md "Delivery order"; Story 1 tests can still create addresses with a factory.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6, from spec.md)
- Every task names its exact file path(s)
- Field constraints are cited as `data-model.md` `Entity.field`; data-model.md is the canonical source and constraints are not restated

## Path Conventions

Monorepo web application (plan.md "Project Structure"):

- Server plugin: `plugins/inbound-email/server/`
- Core server: `server/` (models, migrations, policies, commands, routes, emails, presenters)
- Shared types: `shared/types/`
- Web client: `app/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and operator configuration

- [X] T001 Create `plugins/inbound-email/plugin.json` with `id: "inbound-email"`, `name: "Email to Outline"`, a priority and a description, following `plugins/slack/plugin.json`
- [X] T002 [P] Create `plugins/inbound-email/server/env.ts` as an `Environment` subclass declaring every variable in contracts/configuration.md (core, SES, Mailgun and limits sections) with class-validator decorators and the R18 defaults; add the derived `@Public` `INBOUND_EMAIL_ENABLED` (true only when provider and domain are both set); refuse startup when `INBOUND_EMAIL_SES_BUCKET` equals `AWS_S3_UPLOAD_BUCKET_NAME`; follow `plugins/slack/server/env.ts`
- [X] T003 [P] Add a commented `INBOUND_EMAIL_*` block to `.env.sample` listing every variable from contracts/configuration.md with one-line descriptions (setup steps are completed in US6, T099)
- [X] T004 Create `plugins/inbound-email/server/index.ts` that calls `PluginManager.add([...])` only when `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` are set (R1); start with an empty hook list that later tasks extend, following `plugins/webhooks/server/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, tables, models, policies, gating helper and webhook body parsing that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared types and flags

- [X] T005 [P] Add `EMAIL = "email"` to `AuthenticationType` in `shared/types/auth.ts` (data-model.md §4 `AuthenticationType.EMAIL`; no migration, R16)
- [X] T006 [P] Add optional `emailSourceId?: string` and `emailVerified?: boolean` to `SourceMetadata` in `shared/types/attachments.ts`, with JSDoc (data-model.md §4 `SourceMetadata.emailSourceId`, `SourceMetadata.emailVerified`)
- [X] T007 [P] Add `InboundEmail = "inboundEmail"` to `TeamPreference`, its boolean type in `TeamPreferences`, and default `true` in the team preference defaults in `shared/types/team.ts` (data-model.md §4 `TeamPreference.InboundEmail`)
- [X] T008 [P] Add `InboundEmail = "inboundEmail"` to `TeamFlag` in `server/models/Team.ts` (data-model.md §4 `TeamFlag.InboundEmail`, R17)
- [X] T009 [P] Add the event names `collection_email_addresses.create`, `collection_email_addresses.regenerate` and `collection_email_addresses.delete` to the event name union in `server/types.ts` and to the audit event list in `shared/utils/EventHelper.ts` (contracts/api.md "Events", FR-032)

### Migrations (create with `yarn sequelize migration:create`)

- [X] T010 [P] Create migration `server/migrations/<ts>-create-collection-email-addresses.js` for table `collection_email_addresses` with columns, types, nullability and foreign-key actions exactly as data-model.md defines `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.slug`, `CollectionEmailAddress.token`, `CollectionEmailAddress.ownerId`, `CollectionEmailAddress.createdById`, `CollectionEmailAddress.lastReceivedAt`, `CollectionEmailAddress.retiredAt`, `CollectionEmailAddress.createdAt` and `CollectionEmailAddress.updatedAt`; add the three indexes from data-model.md §1 "Indexes" (unique `token`, partial unique active `collectionId`, `teamId`); write a working `down`
- [X] T011 [P] Create migration `server/migrations/<ts>-create-inbound-messages.js` for table `inbound_messages` with enum types and columns exactly as data-model.md defines `InboundMessage.id`, `InboundMessage.teamId`, `InboundMessage.kind`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.commentId`, `InboundMessage.provider`, `InboundMessage.providerMessageId`, `InboundMessage.messageIdHeader`, `InboundMessage.dedupeKey`, `InboundMessage.recipient`, `InboundMessage.targetPage`, `InboundMessage.fromAddress`, `InboundMessage.fromName`, `InboundMessage.subject`, `InboundMessage.authResults`, `InboundMessage.status`, `InboundMessage.reason` (enum values from data-model.md §2 "Reason values"), `InboundMessage.senderId`, `InboundMessage.actorId`, `InboundMessage.documentId`, `InboundMessage.resultCommentId`, `InboundMessage.skippedAttachments`, `InboundMessage.receivedAt`, `InboundMessage.createdAt` and `InboundMessage.updatedAt`; add the four indexes from data-model.md §2 "Indexes"; write a `down` that also drops the enum types
- [X] T012 [P] Create migration `server/migrations/<ts>-create-document-email-sources.js` for table `document_email_sources` with columns exactly as data-model.md defines `DocumentEmailSource.id`, `DocumentEmailSource.teamId`, `DocumentEmailSource.documentId`, `DocumentEmailSource.inboundMessageId`, `DocumentEmailSource.kind`, `DocumentEmailSource.messageIdHeader`, `DocumentEmailSource.senderEmail`, `DocumentEmailSource.senderName`, `DocumentEmailSource.senderId`, `DocumentEmailSource.verified`, `DocumentEmailSource.originalKey`, `DocumentEmailSource.originalSize`, `DocumentEmailSource.createdAt` and `DocumentEmailSource.updatedAt`; add the `(documentId)` and `(teamId)` indexes; write a working `down`. Order the migration timestamps so T010 < T011 < T012

### Models

- [X] T013 [P] Create `server/models/CollectionEmailAddress.ts` (sequelize-typescript, `IdModel`) with attributes and associations matching data-model.md `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.slug`, `CollectionEmailAddress.token`, `CollectionEmailAddress.ownerId`, `CollectionEmailAddress.createdById`, `CollectionEmailAddress.lastReceivedAt` and `CollectionEmailAddress.retiredAt`; enforce the data-model.md §1 "Validation" patterns for `CollectionEmailAddress.slug` and `CollectionEmailAddress.token` with model validators; mark `token` with `@SkipChangeset` (contracts/api.md "Events"); add getters `localPart`, `address` and `isActive` from data-model.md §1 "Derived"; add a static `generateToken()` using `crypto.randomInt` over `[a-z0-9]` and a static `slugForCollection(collection)` using `server/utils/slugify` per R6 (task-specific narrowing: fall back to `collection` when the result is empty); JSDoc every export
- [X] T014 [P] Create `server/models/InboundMessage.ts` with attributes, string enums and associations matching data-model.md `InboundMessage.kind`, `InboundMessage.provider`, `InboundMessage.status`, `InboundMessage.reason`, `InboundMessage.authResults`, `InboundMessage.dedupeKey`, `InboundMessage.recipient`, `InboundMessage.skippedAttachments` and the remaining `InboundMessage` fields from T011; export TypeScript enums `InboundMessageKind`, `InboundMessageStatus`, `InboundMessageReason` and an interface for the `authResults` shape; add a static `terminalStatuses` list and a static `computeDedupeKey(recipient, messageIdHeader, providerMessageId)` implementing data-model.md `InboundMessage.dedupeKey`
- [X] T015 [P] Create `server/models/DocumentEmailSource.ts` with attributes and associations matching data-model.md `DocumentEmailSource.kind`, `DocumentEmailSource.verified`, `DocumentEmailSource.originalKey`, `DocumentEmailSource.originalSize`, `DocumentEmailSource.senderEmail` and the remaining `DocumentEmailSource` fields from T012; export enum `DocumentEmailSourceKind`; add a static `originalKeyFor(teamId, id)` returning `uploads/<teamId>/email/<id>/original.eml` (R11)
- [X] T016 Export `CollectionEmailAddress`, `InboundMessage` and `DocumentEmailSource` from `server/models/index.ts` (depends on T013–T015)
- [X] T017 [P] Add `buildCollectionEmailAddress`, `buildInboundMessage` and `buildDocumentEmailSource` factories to `server/test/factories.ts`, producing rows that satisfy data-model.md `CollectionEmailAddress.token`, `CollectionEmailAddress.slug` and `InboundMessage.dedupeKey`
- [X] T018 Write `server/models/CollectionEmailAddress.test.ts`: `generateToken` output matches data-model.md `CollectionEmailAddress.token`; slug generation and truncation match data-model.md `CollectionEmailAddress.slug`; a second active row for the same collection is rejected by the partial unique index; a retired row's token cannot be reused; `address`/`isActive` getters (depends on T013, T016, T017)

### Policies and gating

- [X] T019 Add `readEmailAddress` (= `read` ∧ not personal) and `manageEmail` (= `update` ∧ not personal) abilities to `server/policies/collection.ts` (data-model.md §4, R8) and cover admin, manager, member, viewer, guest and non-member cases, plus personal collections, in `server/policies/collection.test.ts`
- [X] T020 [P] Create `plugins/inbound-email/server/helpers/InboundEmailHelper.ts` with JSDoc'd, side-effect-free exports: `isConfigured()`, `isEnabledForTeam(team)` (R17: configured, `TeamPreference.InboundEmail !== false`, and `TeamFlag.InboundEmail` when `env.isCloudHosted`), `formatCollectionAddress(row)`, `formatReplyAddress(threadToken)` and `parseRecipient(address)` returning the data-model.md §5 `ParsedRecipient` value object per the contracts/email-interfaces.md grammar and parsing rules (domain compared case-insensitively, local part lowercased, `reply+` prefix, token = 10 chars before first `+` preceded by `-`)
- [X] T021 [P] Write `plugins/inbound-email/server/helpers/InboundEmailHelper.test.ts` covering every parsing rule in contracts/email-interfaces.md (slugs containing hyphens, `+page` with urlId and full slug, wrong domain, uppercase input, missing hyphen, `reply+` addresses, malformed input → `null`) and `isEnabledForTeam` for unconfigured, preference off, cloud with and without flag

### Webhook body parsing

- [X] T022 Raise `textLimit` and `formLimit` to `"512kb"` for the `.webhooks` body parser in `server/routes/api/index.ts` (R4), and add a case to `server/routes/api/index.test.ts` (or the nearest existing body-parser test) proving a 200 KB `text/plain` body reaches a `.webhooks` route with `rawBody` intact

**Checkpoint**: `yarn db:migrate` applies cleanly, `yarn test server/models/CollectionEmailAddress.test.ts server/policies/collection.test.ts plugins/inbound-email/server/helpers` passes — user stories can begin

---

## Phase 3: User Story 2 - Set up and manage a collection's email address (Priority: P1)

**Goal**: Managers and admins turn email on, regenerate and turn off a collection address; everyone who can read the collection can see and copy it.

**Independent Test**: As a manager, turn email on, copy, regenerate and turn off an address. As member, viewer, guest and non-member, verify what each can see and do (quickstart.md §2). Mail-to-old-address behavior is verified once US1's pipeline exists (T061).

### Tests for User Story 2 ⚠️

> Write these tests first and make sure they fail before implementation

- [X] T023 [P] [US2] Write `plugins/inbound-email/server/api/collectionEmailAddresses.test.ts` covering contracts/api.md for `collectionEmailAddresses.info/create/regenerate/delete`: manager and admin success; member/viewer/guest get `403` on create/regenerate/delete; non-member gets `404` on info; owner fields only with `manageEmail`; `ownerAvailable: false` when the owner is suspended; `400` for personal or archived collections; `400` regenerate with no active address; create and delete idempotent; API-key auth rejected on create/regenerate/delete; slug `collectionId` input yields the canonical UUID in the response and persisted `collectionId`; feature disabled → `404`; each event emitted once with no token or address in `data`/`changes`; regenerate leaves exactly one active row and the old token retired
- [X] T024 [P] [US2] Add state-transition cases to `server/models/CollectionEmailAddress.test.ts`: `turnOn`, `regenerate` (old row `retiredAt` set, new row `ownerId = actor`, event `data.previousId`) and `turnOff` run in one transaction and roll back together

### Implementation for User Story 2

- [X] T025 [US2] Add static methods `turnOn(ctx, collection)`, `regenerate(ctx, collection)` and `turnOff(ctx, collection)` to `server/models/CollectionEmailAddress.ts` implementing the data-model.md §1 "State transitions": lock the active row with `LOCK.NO_KEY_UPDATE` and `lock.of` the model, set data-model.md `CollectionEmailAddress.retiredAt`, create new rows with data-model.md `CollectionEmailAddress.ownerId` and `CollectionEmailAddress.createdById` set to the actor, and emit events through `createWithCtx`/`saveWithCtx` with the event names from T009 (regenerate passes `{ previousId }`)
- [X] T026 [P] [US2] Create `plugins/inbound-email/server/presenters/collectionEmailAddress.ts` producing the contracts/api.md `info` response shape (`collectionId`, `address`, `enabled`, and `owner`/`ownerAvailable` only when the caller passes `includeOwner`); `ownerAvailable` = owner active and `can(owner, "createDocument", collection)`
- [X] T027 [P] [US2] Create zod schemas `CollectionEmailAddressesInfoSchema`, `...CreateSchema`, `...RegenerateSchema` and `...DeleteSchema` (`collectionId`: uuid or urlId) in `plugins/inbound-email/server/api/schema.ts`
- [X] T028 [US2] Implement `plugins/inbound-email/server/api/collectionEmailAddresses.ts` with the four routes per contracts/api.md: `isEnabledForTeam` → `404`; load the collection from slug or id and use `collection.id` afterwards; `authorize` with `readEmailAddress`/`manageEmail`; create/regenerate/delete use `auth({ type: [AuthenticationType.APP] })`, `rateLimiter(RateLimiterStrategy.TenPerMinute)` and `transaction()`; reject personal and archived collections with `ValidationError`; delegate to T025 methods
- [X] T029 [US2] Register the `collectionEmailAddresses` router as a `Hook.API` entry in `plugins/inbound-email/server/index.ts`
- [X] T030 [P] [US2] Create client model `app/models/CollectionEmailAddress.ts` (fields from the `info` response, keyed by `collectionId`)
- [X] T031 [US2] Create `app/stores/CollectionEmailAddressesStore.ts` keyed by `collectionId` with `observable.map`, fetch deduplication through `KeyedCoalescedFetch`, and `fetch(collectionId)`, `turnOn`, `regenerate` and `turnOff` actions calling the API; register it in `app/stores/RootStore.ts` (R21)
- [X] T032 [US2] Create `app/components/CollectionEmail/CollectionEmailDialog.tsx`: an accessible toggle (turn on/off), the address with a copy button, the text “Anyone who can see this collection can send email here.”, a regenerate button with confirmation, and a prompt to regenerate when `ownerAvailable` is false; leave a tab slot for “Recent messages” filled in US5; functional component, `handle*` handlers, styled-components, no manual translation strings
- [X] T033 [US2] Add `copyCollectionEmailAddress` (visible when `INBOUND_EMAIL_ENABLED`, the `readEmailAddress` policy and an active address from the store) and `openCollectionEmailSettings` (visible with `manageEmail`; opens T032 dialog) actions to `app/actions/definitions/collections.tsx`, and add them to `app/menus/CollectionMenu.tsx` as **Copy email address** and **Email to collection**
- [X] T034 [US2] Add the “Send email to this collection” footer with the address and a copy button to `app/scenes/Collection/components/Overview.tsx`, shown only when `INBOUND_EMAIL_ENABLED`, `readEmailAddress` and an active address exist; read the address through the store with `useComputed`-style narrow selection
- [X] T035 [US2] Add the admin-only **Email to Outline** workspace toggle bound to `TeamPreference.InboundEmail` in `app/scenes/Settings/Preferences.tsx`, shown only when `INBOUND_EMAIL_ENABLED` (contracts/api.md `teams.update`); verify `teams.update` accepts `preferences.inboundEmail` with a case in `server/routes/api/teams/teams.test.ts`

**Checkpoint**: Address management works via API and UI; T023/T024 pass

---

## Phase 4: User Story 1 - Forward an email into a collection as a new page (Priority: P1) 🎯 MVP

**Goal**: Mail to a collection address becomes a published top-level page with converted content, attachments, private original message, attribution and a confirmation email, through SES or Mailgun.

**Independent Test**: With email on for a collection, deliver the `forwarded-vendor-notice.eml` fixture through `ProcessInboundEmailTask` and verify page, content, attachments, attribution, original message access and confirmation (quickstart.md §3, all variants).

### Fixtures and test helpers for User Story 1

- [X] T036 [P] [US1] Add `.eml` fixtures to `server/test/fixtures/`: `forwarded-vendor-notice.eml` (HTML, table, list, links, `cid:` image, public linked image, PDF), `plain-text-only.eml`, `empty-subject.eml`, `oversized-attachment.eml` (attachment larger than the test `FILE_STORAGE_UPLOAD_MAX_SIZE`), `private-linked-images.eml` (`http://169.254.169.254/…`, `http://10.0.0.5/…`), `auto-replied.eml` (`Auto-Submitted: auto-replied`), `bounce-report.eml` (`multipart/report`), `mailing-list-forward.eml` (`Precedence: list`, foreign DKIM `d=`), `multiple-from.eml`
- [X] T037 [P] [US1] Add a test SNS signing certificate and private key generated once with openssl as `server/test/fixtures/inbound-email-sns-cert.pem` and `server/test/fixtures/inbound-email-sns-key.pem`, and a helper `plugins/inbound-email/server/__mocks__/sns.ts` that builds signed SNS `Notification` and `SubscriptionConfirmation` envelopes (SignatureVersion 1 and 2) with the fixture key, plus a helper that builds Mailgun form posts signed with a test signing key

### Tests for User Story 1 ⚠️

- [X] T038 [P] [US1] Write `plugins/inbound-email/server/helpers/MailAuth.test.ts`: normalization of SES verdicts, Mailgun `X-Mailgun-Spf`/`X-Mailgun-Dkim-Check-Result` and Mailgun `Authentication-Results`; `verified` for DMARC pass; DKIM pass with all `d=` aligned (equal and dot-suffix); DKIM pass with one unaligned extra signature → unverified; unrelated suffix (`notexample.com` vs `example.com`) → unaligned
- [X] T039 [P] [US1] Write `plugins/inbound-email/server/helpers/AutoGenerated.test.ts` covering every R13 rule, including `Precedence: list` not dropped, `Auto-Submitted: no` not dropped, `From` equal to `SMTP_FROM_EMAIL`, and Outline-owned `Message-ID` domains
- [X] T040 [P] [US1] Write `server/converters/EmailConverter.test.ts` (`// @vitest-isolate true` if it mocks fetch): HTML body keeps table/list/links; plain-text body keeps paragraphs; `cid:` images become attachments with `documentId` and `/api/attachments.redirect` URLs; public linked images copied; private/metadata linked images not fetched and link kept, but fetched when listed in `ALLOWED_PRIVATE_IP_ADDRESSES`; failed fetch keeps link; `INBOUND_EMAIL_MAX_LINKED_IMAGES` and `INBOUND_EMAIL_MAX_ATTACHMENTS` caps; oversized attachments skipped and listed; file attachments appended as attachment nodes at the end; deterministic attachment ids so a second run creates no duplicates
- [X] T041 [P] [US1] Write `plugins/inbound-email/server/providers/SesProvider.test.ts`: every validation row in contracts/provider-webhooks.md SES table for `Notification` (bad JSON/type mismatch → 400; bad `SignatureVersion` → 400; cert host not SNS, port, userinfo, query, non-`.pem` → 403 with no fetch; bad signature → 403; untrusted account → 403; non-`Received` notification → 400); GovCloud and China hosts accepted; certificate cache hit; content decoding for `SNS` action with `BASE64` and `UTF8`; `S3` action reads only `INBOUND_EMAIL_SES_BUCKET` with the dedicated client, rejects bucket mismatch, and enforces `ContentLength` and streaming size limits (mock S3 in `__mocks__`)
- [X] T042 [P] [US1] Write `plugins/inbound-email/server/providers/MailgunProvider.test.ts`: every row in the contracts/provider-webhooks.md Mailgun table (missing fields → 400; wrong signature, 25 h old timestamp, replayed token, non-allowlisted host → 406); official hosts get `Authorization`, allowlisted relay hosts get none and use `allowPrivateIPAddress` only for that request; `http://` only for explicitly `http://`-prefixed hosts; `redirect: "error"`; streaming size limit; recipients and mail checks read from the stored message with `notifiedRecipient` fallback
- [X] T043 [P] [US1] Write `plugins/inbound-email/server/api/inboundEmail.test.ts`: valid SES `Notification` and valid Mailgun post return `200` and schedule exactly one `ProcessInboundEmailTask` with the data-model.md §5 `ProcessInboundEmailTask input` shape; invalid requests create no database rows; only the configured provider's route exists (other returns `404`); per-IP rate limiting applies
- [X] T044 [P] [US1] Write `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts` for the collection kind, one case per quickstart.md §3 expectation and variant: page created by Dana, published, top level, title kept with `Fwd:`; `Untitled` for empty subject; `documents.create` event with `authType = "email"`; `sourceMetadata.createdByName/emailSourceId/emailVerified`; viewer → created by owner with sender attribution; spoofed DMARC fail → created by owner, `emailVerified: false`, confirmation to Dana's account address; Nora/unknown/suspended/multiple-`From` → `dropped` + `unknown_sender`, no mail; retired token → `address_inactive`; archived collection → `address_inactive`; feature off → `feature_disabled`; auto-replied → `auto_generated`, no confirmation; 31st message in a minute → `rate_limited`; owner suspended and viewer sends → `failed` + `owner_unavailable`; oversize → `too_large`; unparseable → `parse_error`; same message twice and To+Cc duplicate → exactly one page; a crash after claim then retry reuses the pre-generated document id; retries exhausted → `failed` + `processing_error`; multiple Outline recipients processed independently; unknown tokens and foreign domains create no row
- [X] T045 [P] [US1] Write `server/routes/api/documentEmailSources/documentEmailSources.test.ts`: reader gets `302` to a signed URL with `Cache-Control: no-store` and attachment disposition; non-reader and missing id → `404`; signed out → `401`; feature disabled → `404`
- [X] T046 [P] [US1] Write `plugins/inbound-email/server/email/templates/InboundEmailConfirmationEmail.test.ts`: filed variant renders title, link and “Sent by you via email”; unverified and skipped-file notes; sent to the reloaded `User.email`; `beforeSend` returns false (mailer not called) for a suspended or deleted user or one who cannot read the document; `Auto-Submitted: auto-replied` header passed to the mailer
- [X] T047 [P] [US1] Add cases to `server/commands/attachmentCreator.test.ts` (persists optional `documentId`; supplied `id` stays idempotent) and to `server/emails/mailer.test.tsx` (optional `headers` reach the transport)
- [X] T048 [P] [US1] Add cases to `server/commands/documentPermanentDeleter.test.ts` and `server/commands/teamPermanentDeleter.test.ts` asserting `DocumentEmailSource` rows are removed and their `originalKey` objects deleted from `FileStorage`

### Implementation for User Story 1

- [X] T049 [P] [US1] Create `plugins/inbound-email/server/helpers/MailAuth.ts` producing the data-model.md §5 `MailAuthResults` value object (stored as data-model.md `InboundMessage.authResults`) from SES verdicts or Mailgun headers, with `isAligned(fromDomain, dkimDomains)` and `verified` per R5
- [X] T050 [P] [US1] Create `plugins/inbound-email/server/helpers/AutoGenerated.ts` with `isAutoGenerated(parsed, envelopeSender)` implementing R13
- [X] T051 [P] [US1] Add optional `documentId` to the props of `server/commands/attachmentCreator.ts` and persist it on the `Attachment`
- [X] T052 [P] [US1] Add an optional `headers?: Record<string, string>` field to `sendMail` in `server/emails/mailer.tsx` and to the render/send data of `server/emails/templates/BaseEmail.tsx` so templates can add headers (R13)
- [X] T053 [US1] Create `server/converters/EmailConverter.ts` per R9: `simpleParser(raw, { keepCidLinks: true })`; HTML or `textAsHtml` body through `DocumentConverter.htmlToProsemirror`; upload `cid:` parts as `Attachment`s with `documentId` and rewrite to `redirectUrl`; copy linked images via `attachmentCreator({ url })` up to `INBOUND_EMAIL_MAX_LINKED_IMAGES`, keeping the original link on failure; file attachments up to `FILE_STORAGE_UPLOAD_MAX_SIZE` and `INBOUND_EMAIL_MAX_ATTACHMENTS` become attachment nodes, others are returned as skipped entries in the data-model.md `InboundMessage.skippedAttachments` shape with a trailing note paragraph; attachment ids `uuidv5(inboundMessageId + ":" + partIndex)`; return `{ title, nodes, skippedAttachments, parsed }` (depends on T051)
- [X] T054 [P] [US1] Create `plugins/inbound-email/server/providers/BaseInboundProvider.ts` defining the normalized result interface `{ recipients, raw, authResults, providerMessageId, receivedAt, envelopeSender }` and abstract methods `verifyRequest(ctx)` and `retrieve(taskInput)`
- [X] T055 [US1] Create `plugins/inbound-email/server/providers/SesProvider.ts`: envelope parsing, `SigningCertURL` host rule, certificate fetch through `server/utils/fetch` (`redirect: "error"`, 5 s, 16 KB, 24 h in-memory cache, X.509 validation), SignatureVersion 1/2 canonical string verification with `node:crypto`, `TopicArn` account check against `INBOUND_EMAIL_SES_AWS_ACCOUNT_IDS`, `Received` notification parsing, and `retrieve()` for `SNS` (decode) and `S3` (bucket equality check, dedicated `S3Client`, `HeadObject` size check, streaming limit) per R2 and contracts/provider-webhooks.md (depends on T049, T054)
- [X] T056 [US1] Create `plugins/inbound-email/server/providers/MailgunProvider.ts`: field presence and token length, HMAC `safeEqual`, 24 h window, single-use token with `SET … NX EX 86400` on `Redis.ephemeralClient`, `message-url` host rules, and `retrieve()` that fetches with `Accept: message/rfc2822`, `redirect: "error"`, streaming size limit, `Authorization` only for official hosts and `allowPrivateIPAddress` only for allowlisted hosts, reading `body-mime`, `recipients` and mail-check headers per R3 (depends on T049, T054)
- [X] T057 [P] [US1] Add zod schemas for the SES text/JSON envelope and the Mailgun form fields to `plugins/inbound-email/server/api/schema.ts`
- [X] T058 [US1] Implement `plugins/inbound-email/server/api/inboundEmail.ts` with `inboundEmail.ses.webhooks` and `inboundEmail.mailgun.webhooks` (only the configured provider registered), unauthenticated, `rateLimiter(RateLimiterStrategy.OneThousandPerHour)`, verifying with the provider, mapping Mailgun `403` → `406`, rate-limited warning logs on rejection, and scheduling `ProcessInboundEmailTask` with the data-model.md §5 `ProcessInboundEmailTask input` shape before returning `200`; SES `SubscriptionConfirmation`/`UnsubscribeConfirmation` return `403`/`200` placeholders until US6; register the router in `plugins/inbound-email/server/index.ts` (depends on T055–T057)
- [X] T059 [US1] Create `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts` for new pages: match the sender by exact case-insensitive email among active users of the team (R8, FR-011, multiple `From` → unknown); require `read` on the collection (FR-012, else `unknown_sender`); choose the actor (verified + `createDocument` → sender; else owner, who must be active with `createDocument`, else `owner_unavailable`); upload the raw MIME to `DocumentEmailSource.originalKeyFor` with private ACL before the transaction; in one transaction create the document through the normal create path with `createContext({ user: actor, authType: AuthenticationType.EMAIL })`, using the pre-generated id stored on data-model.md `InboundMessage.documentId`, `publish: true`, top level, title per FR-005, `sourceMetadata` with `createdByName`, `emailSourceId` and `emailVerified` (data-model.md §4 `SourceMetadata.emailSourceId`, `SourceMetadata.emailVerified`), create the `DocumentEmailSource` row (data-model.md `DocumentEmailSource.kind` = `created`, `DocumentEmailSource.verified`, `DocumentEmailSource.originalKey`, `DocumentEmailSource.originalSize`, `DocumentEmailSource.senderEmail`, `DocumentEmailSource.senderId`), and set data-model.md `InboundMessage.status` to `filed` with a compare-and-set under `LOCK.NO_KEY_UPDATE`, recording data-model.md `InboundMessage.senderId` and `InboundMessage.actorId`; schedule the confirmation from `afterCommit` non-fatally (depends on T053)
- [X] T060 [US1] Create `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts` (`BaseTask`, `attempts: 4`, exponential backoff from 10 s): retrieve via the provider; for each recipient on `INBOUND_EMAIL_DOMAIN` parse with `InboundEmailHelper.parseRecipient`; resolve the address by token; insert the `InboundMessage` with `ON CONFLICT DO NOTHING` on data-model.md `InboundMessage.recipient` + `InboundMessage.dedupeKey` and reload; take `MutexLock` `inbound-email:<id>`; skip terminal rows; run the contracts/provider-webhooks.md gates in order (feature, address/collection active, size, parse, auto-generated, per-address and per-sender `RateLimiterRedis` on `Redis.ephemeralClient`, sender match) writing the matching data-model.md `InboundMessage.reason`; throttle data-model.md `CollectionEmailAddress.lastReceivedAt` updates to once per minute; dispatch `kind = collection` to T059 (`reply` added in US3); `onFailed` marks the row `failed` + `processing_error`; truncate stored values to the data-model.md limits of `InboundMessage.subject`, `InboundMessage.fromName`, `InboundMessage.messageIdHeader` and `InboundMessage.fromAddress`; log per R20 with no bodies, subjects or secrets; register it as `Hook.Task` in `plugins/inbound-email/server/index.ts` (depends on T055, T056, T059)
- [X] T061 [US1] Add US2 cross-checks to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`: mail to a regenerated (old) address and to a turned-off address is not filed and is logged `dropped` + `address_inactive` (spec US2 scenarios 4 and 5)
- [X] T062 [US1] Create `plugins/inbound-email/server/email/templates/InboundEmailConfirmationEmail.tsx` with the props from contracts/email-interfaces.md, the filed variant subject and body, `beforeSend` reloading the user and checking `read` on the document, `Auto-Submitted: auto-replied` header, and register it as `Hook.EmailTemplate` in `plugins/inbound-email/server/index.ts` (depends on T052)
- [X] T063 [P] [US1] Create `server/routes/api/documentEmailSources/schema.ts` and `server/routes/api/documentEmailSources/documentEmailSources.ts` with `GET`/`POST documentEmailSources.original` per contracts/api.md (auth, feature gate via `InboundEmailHelper.isEnabledForTeam`, load source then `Document.findByPk(documentId, { userId })`, `authorize(user, "read", document)`, `404` otherwise, `302` to `FileStorage.getSignedUrl(originalKey, 60)` with `Cache-Control: no-store` and attachment disposition), and mount it in `server/routes/api/index.ts`
- [X] T064 [P] [US1] Pass `sourceMetadata.createdByName`, `sourceMetadata.emailSourceId` and `sourceMetadata.emailVerified` through to clients in `server/presenters/document.ts` (data-model.md §4 `SourceMetadata.emailSourceId`, `SourceMetadata.emailVerified`), with a case in `server/presenters/document.test.ts`
- [X] T065 [P] [US1] Delete `DocumentEmailSource` rows and their `FileStorage` objects in `server/commands/documentPermanentDeleter.ts` and `server/commands/teamPermanentDeleter.ts`
- [X] T066 [US1] Render “Sent by <name> via email”, with “(unverified)” when `emailVerified` is false, and a **View original message** link to `/api/documentEmailSources.original?id=<emailSourceId>` in `app/components/DocumentMeta.tsx` (and the matching optional fields on `app/models/Document.ts` if `sourceMetadata` is typed there)

**Checkpoint**: Story 1 works end to end through both providers; T038–T048 and T061 pass. This plus US2 is the MVP.

---

## Phase 5: User Story 3 - Reply to a comment notification from the mail client (Priority: P2)

**Goal**: Comment notifications carry a `reply+<token>` address and replies are posted into the thread as the verified sender.

**Independent Test**: Trigger a comment notification; reply with quoted history and a signature; verify one stripped reply by that user, notifications to subscribers, and rejection of unverified, unauthorized and tampered replies (quickstart.md §5).

### Tests for User Story 3 ⚠️

- [X] T067 [P] [US3] Write `plugins/inbound-email/server/helpers/ThreadReplyToken.test.ts`: deterministic 52-char lowercase base32 token per thread; same for all recipients; local part ≤ 64 chars; parse round-trip; tampered MAC, wrong length, bad alphabet and other thread's MAC → `null`; different `SECRET_KEY` → `null`
- [X] T068 [P] [US3] Write `server/utils/EmailReplyParser.test.ts` with Gmail, Outlook, Apple Mail and mobile fixtures (inline strings or `server/test/fixtures/reply-*.txt`): `On … wrote:` (wrapped and non-English), `-----Original Message-----`, Outlook header block, Gmail forward separator, trailing `>` quotes, `-- ` signatures, “Sent from my …”, empty result
- [X] T069 [P] [US3] Write `server/commands/commentCreator.test.ts`: creates a reply with the context `authType`, emits `comments.create`, enforces `comment` authorization, rejects a `parentCommentId` that is itself a reply, and reopens a resolved parent with a `comments.unresolve` event
- [X] T070 [P] [US3] Extend `server/emails/templates/NotificationEmails.test.ts`: `CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` set `Reply-To` to `reply+<token>@<domain>` for the thread root when enabled, keep the previous `Reply-To` when disabled or unconfigured, and leave `Message-ID`/`References` unchanged
- [X] T071 [P] [US3] Add reply-kind cases to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`: verified subscriber reply posted once with stripped text and `authType = "email"`; forwarded colleague posts as themselves; no access/commenting disabled → `not_permitted`; unverified → `not_verified`; tampered token → no row; deleted thread or document → `invalid_thread`; empty after stripping → `empty_reply`; resolved thread reopened; duplicate delivery → one comment

### Implementation for User Story 3

- [X] T072 [P] [US3] Create `plugins/inbound-email/server/helpers/ThreadReplyToken.ts` implementing the data-model.md §5 `ThreadReplyToken` value object per R7 (`K = HKDF-SHA256(SECRET_KEY, "", "outline-inbound-email-reply-v1", 32)`, lowercase base32, `crypto.timingSafeEqual`); exports `encode(threadId)` and `parse(token): string | null`; no imports that register plugin hooks
- [X] T073 [P] [US3] Create `server/utils/EmailReplyParser.ts` per R14 returning stripped plain text, plus `toCommentData(text)` building ProseMirror JSON paragraphs for the comment schema (no Markdown parsing, no remote fetches)
- [X] T074 [US3] Extract the non-anchored branch of `comments.create` into `server/commands/commentCreator.ts` (authorization, `Comment.createWithCtx`, event flow, unresolve of a resolved parent via `saveWithCtx` when requested) and make `server/routes/api/comments/comments.ts` call it; keep `server/routes/api/comments/comments.test.ts` green
- [X] T075 [US3] In `server/emails/templates/CommentCreatedEmail.tsx`, `CommentMentionedEmail.tsx` and `GroupCommentMentionedEmail.tsx`, load the team in `beforeSend`, and when `InboundEmailHelper.isEnabledForTeam(team)` pass `inboundReplyTo = InboundEmailHelper.formatReplyAddress(ThreadReplyToken.encode(comment.parentCommentId ?? comment.id))` and use it in `replyTo`; otherwise keep today's behavior (import the helpers through the `plugins/*` path alias)
- [X] T076 [US3] Create `plugins/inbound-email/server/pipeline/replyMessageHandler.ts`: resolve the thread root from the token (missing/deleted → `invalid_thread`); require verified sender (`not_verified`), `read` and `comment` on the document (`not_permitted`); extract text (`empty_reply`); call `commentCreator` with `createContext({ user: sender, authType: AuthenticationType.EMAIL, transaction })`, reopening a resolved thread; in the same transaction set data-model.md `InboundMessage.status` to `replied` with compare-and-set and record data-model.md `InboundMessage.commentId` and `InboundMessage.resultCommentId`; no confirmation email (depends on T072–T074)
- [X] T077 [US3] Dispatch `kind = reply` recipients to `replyMessageHandler` in `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts`, resolving the team from the thread for the gates (depends on T060, T076)

**Checkpoint**: Reply-by-email works independently of collection addresses; T067–T071 pass

---

## Phase 6: User Story 4 - Append an email to an existing running-log page (Priority: P2)

**Goal**: Mail to `<address>+<page>` appends a dated section at the bottom of an allowed page, otherwise files a new page without revealing anything about the target.

**Independent Test**: quickstart.md §4: append by urlId and full slug as member and viewer, fallback for unreadable targets, cross-collection append with verified edit rights, live collaboration, confirmation quote.

### Tests for User Story 4 ⚠️

- [X] T078 [P] [US4] Add `appendNodesToDocument` cases to `server/models/helpers/DocumentHelper.test.ts`: existing content prefix is structurally identical after append; a trailing paragraph exists exactly once; collaborative state decodes to the new content
- [X] T079 [P] [US4] Write `server/commands/documentAppender.test.ts`: appends through `updateWithCtx` with a revision and `authType = "email"`; takes `LOCK.NO_KEY_UPDATE`; concurrent first-editor initialization and a concurrent append are serialized (reload and decode persisted state); `stateGeneration` mismatch handled like `documentUpdater`
- [X] T080 [P] [US4] Add append cases to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`: urlId and full slug target the same page; verified editor appends as self; viewer of the address's collection appends as owner with attribution; target in another collection the sender cannot read, a deleted, archived, draft or template target, or unverified cross-collection sender → new page in the address's collection with no target information in page, confirmation or log row; verified editor in another collection appends there; heading uses date only for empty subject; status `appended`
- [X] T081 [P] [US4] Add appended-variant cases to `plugins/inbound-email/server/email/templates/InboundEmailConfirmationEmail.test.ts`: subject `Added to “{{title}}”`, quote is the paragraph directly above the section, plain text, at most 300 characters, omitted when the user cannot read the page

### Implementation for User Story 4

- [X] T082 [US4] Add `DocumentHelper.appendNodesToDocument(document, nodes, actorId)` to `server/models/helpers/DocumentHelper.tsx` mirroring the `TextEditMode.Append` branch without merging paragraphs, then `assignMentionActors`, `assignMissingIds`, `withTrailingNode` and `DocumentHelper.applyToState` (R10)
- [X] T083 [US4] Create `server/commands/documentAppender.ts` that reloads the document under `LOCK.NO_KEY_UPDATE` (with `lock.of`), checks `stateGeneration` like `documentUpdater`, calls `appendNodesToDocument` and saves via `document.updateWithCtx` (depends on T082)
- [X] T084 [US4] Extend `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts` with `+<page>` resolution: parse data-model.md `InboundMessage.targetPage` with `parseDocumentSlug`, load with `Document.findByPk(id, { userId })`, require published, non-archived, non-deleted, non-template; apply FR-016 rules (a) and (b) per R10 with actor choice as in FR-014; build the section (level-2 heading `<yyyy-mm-dd> — <subject>` or date only, attribution paragraph with “(unverified)” and the **View original message** link, converted body, attachments, skipped-file note per contracts/email-interfaces.md "Appended section layout"); call `documentAppender` in the same transaction that creates the `DocumentEmailSource` (data-model.md `DocumentEmailSource.kind` = `appended`) and sets data-model.md `InboundMessage.status` to `appended` with data-model.md `InboundMessage.documentId` set to the target; on any rule failure fall back to the new-page path without writing any target-derived reason (depends on T083)
- [X] T085 [US4] Add the appended variant to `plugins/inbound-email/server/email/templates/InboundEmailConfirmationEmail.tsx`, computing the quoted paragraph in `beforeSend` from the persisted document and the `DocumentEmailSource` boundary

**Checkpoint**: Appends work and fall back safely; T078–T081 pass

---

## Phase 7: User Story 5 - Review the delivery log (Priority: P3)

**Goal**: Collection managers see the last 30 days of messages with outcome, mail checks and page links.

**Independent Test**: quickstart.md §6: send a mix of messages, verify the log entries and outcomes, `403` for non-managers, and 30-day cleanup that keeps “View original message” working.

### Tests for User Story 5 ⚠️

- [X] T086 [P] [US5] Write `plugins/inbound-email/server/api/inboundMessages.test.ts`: manager and admin see current and retired addresses' rows newest first with pagination (max 100); member/viewer/guest → `403`; outcome mapping per data-model.md §2 "Presentation"; `document` null when the viewer cannot read it; `targetPage`, `actorId`, `senderId` and the original never present; rows older than 30 days excluded
- [X] T087 [P] [US5] Write `plugins/inbound-email/server/tasks/CleanupInboundMessagesTask.test.ts`: rows with `createdAt` older than 30 days are deleted, newer rows kept, and the related `DocumentEmailSource` survives with `inboundMessageId` null

### Implementation for User Story 5

- [X] T088 [P] [US5] Create `plugins/inbound-email/server/presenters/inboundMessage.ts` producing the contracts/api.md `inboundMessages.list` item shape, mapping data-model.md `InboundMessage.status` and `InboundMessage.reason` to the five outcomes, presenting data-model.md `InboundMessage.authResults` without `dkimDomains`, and never presenting data-model.md `InboundMessage.targetPage`
- [X] T089 [US5] Add `InboundMessagesListSchema` to `plugins/inbound-email/server/api/schema.ts` and implement `plugins/inbound-email/server/api/inboundMessages.ts` (`auth()`, `pagination()`, feature gate, load collection and use its `id`, `authorize(user, "manageEmail", collection)`, query by all the collection's address ids with `kind = collection` and the 30-day window, `can(user, "read", document)` per row); register it in `plugins/inbound-email/server/index.ts`
- [X] T090 [P] [US5] Create `plugins/inbound-email/server/tasks/CleanupInboundMessagesTask.ts` as a daily `CronTask` partitioned like `plugins/webhooks/server/tasks/CleanupWebhookDeliveriesTask.ts`, and register it in `plugins/inbound-email/server/index.ts`
- [X] T091 [P] [US5] Create client model `app/models/InboundMessage.ts` and `app/stores/InboundMessagesStore.ts` (paginated fetch by `collectionId`), and register the store in `app/stores/RootStore.ts`
- [X] T092 [US5] Create `app/components/CollectionEmail/InboundMessageList.tsx` (time, sender, subject, outcome with reason label, SPF/DKIM/DMARC results, page link, “retired address” marker, load more) and add it as the **Recent messages** tab in `app/components/CollectionEmail/CollectionEmailDialog.tsx`

**Checkpoint**: Delivery log works for managers only; T086–T087 pass

---

## Phase 8: User Story 6 - Connect a mail provider on a self-hosted instance (Priority: P3)

**Goal**: Operators enable SES or Mailgun with env settings; SES subscriptions confirm automatically for trusted accounts; nothing appears when unconfigured.

**Independent Test**: quickstart.md §7: SES subscription confirmation trusted vs untrusted account and host, Mailgun accept/reject matrix, unconfigured instance shows nothing.

### Tests for User Story 6 ⚠️

- [X] T093 [P] [US6] Add `SubscriptionConfirmation` and `UnsubscribeConfirmation` cases to `plugins/inbound-email/server/providers/SesProvider.test.ts` and `plugins/inbound-email/server/api/inboundEmail.test.ts`: trusted account → one `GET` to `SubscribeURL` and `200`; untrusted account → `403` with no fetch; `SubscribeURL` on a non-SNS host → `403`; failed confirmation fetch → `502`; `INBOUND_EMAIL_SES_TEST_SNS_HOST` accepted (including `http:`) for certificates and `SubscribeURL`; unsubscribe acknowledged and logged only
- [X] T094 [P] [US6] Write `plugins/inbound-email/server/env.test.ts` (or extend an existing env test): enabled only with provider and domain; `INBOUND_EMAIL_ENABLED` derived; bucket equal to `AWS_S3_UPLOAD_BUCKET_NAME` rejected; invalid account ids rejected; warning logged when the test SNS host is set in production
- [X] T095 [P] [US6] Add an unconfigured-instance test to `plugins/inbound-email/server/api/inboundEmail.test.ts` and `server/emails/templates/NotificationEmails.test.ts`: webhook and address routes return `404` and comment notifications carry no reply address

### Implementation for User Story 6

- [X] T096 [US6] Implement SES `SubscriptionConfirmation` handling in `plugins/inbound-email/server/providers/SesProvider.ts` and `plugins/inbound-email/server/api/inboundEmail.ts`: after signature and account checks, follow `SubscribeURL` only when it passes the certificate host rule, with `GET` and no redirects; `UnsubscribeConfirmation` acknowledged and logged; support `INBOUND_EMAIL_SES_TEST_SNS_HOST` (`host[:port]`, the only host where `http:` is allowed) in the shared host rule
- [X] T097 [US6] Add the production warning for `INBOUND_EMAIL_SES_TEST_SNS_HOST` and validation of `INBOUND_EMAIL_SES_AWS_ACCOUNT_IDS` (12-digit, comma-separated) and `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` parsing in `plugins/inbound-email/server/env.ts`
- [X] T098 [US6] Hide all email-in UI when `INBOUND_EMAIL_ENABLED` is false by checking the public env value in `app/actions/definitions/collections.tsx`, `app/scenes/Collection/components/Overview.tsx`, `app/components/DocumentMeta.tsx` and `app/scenes/Settings/Preferences.tsx` (confirm each gate added in T033–T035 and T066 is present)
- [X] T099 [US6] Complete the operator setup notes in `.env.sample` as comments: SES receipt rule with SNS action (≤150 KB) and S3 + SNS action, the webhook URLs `/api/inboundEmail.ses.webhooks` and `/api/inboundEmail.mailgun.webhooks`, the Mailgun `store(notify=…)` route, and which variables each provider needs (SC-005; no new `.md` files)

**Checkpoint**: All six stories work independently

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Security, logging, quality gates and end-to-end validation across stories

- [X] T100 [P] Add an SC-007/SC-008 regression block to `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`: spoofed sender never becomes creator or commenter; replayed Mailgun token and forged SNS rejected; guessed token creates no row; cross-collection `+page` target leaks nothing; original-message access limited to readers; no fetch to private or metadata addresses unless allowlisted
- [X] T101 [P] Review logging in `plugins/inbound-email/server/**` against FR-033 and R20: every step logs `provider`, `providerRequestId`, `messageIdHash` and `inboundMessageId`; no subjects, bodies, attachments, signatures, tokens, addresses' tokens or API keys; spans via `traceFunction`
- [X] T102 [P] Confirm JSDoc with `@param`/`@return` on every export in `plugins/inbound-email/server/**`, `server/converters/EmailConverter.ts`, `server/utils/EmailReplyParser.ts`, `server/commands/commentCreator.ts`, `server/commands/documentAppender.ts` and the new models
- [X] T103 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix every issue in the changed files
- [X] T104 Run every suite listed in quickstart.md §1 (`yarn test plugins/inbound-email/server`, `server/utils/EmailReplyParser.test.ts`, `server/converters/EmailConverter.test.ts`, `server/commands/documentAppender.test.ts`, `server/commands/commentCreator.test.ts`, `server/routes/api/documentEmailSources`, `server/emails/templates/NotificationEmails.test.ts`) plus `server/policies/collection.test.ts` and `server/models/CollectionEmailAddress.test.ts`, and fix failures
- [ ] T105 Validate quickstart.md §2–§7 in the running app with the `verify-outline` skill (collection menu, Overview footer, dialog and Recent messages, `DocumentMeta` attribution and View original message, Preferences toggle), capturing screenshots as evidence

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — blocks all user stories
- **US2 (Phase 3, P1)**: Depends on Foundational
- **US1 (Phase 4, P1)**: Depends on Foundational. Its tests can use the `buildCollectionEmailAddress` factory, so it does not strictly need US2; T061 checks US2 behavior and needs T025
- **US3 (Phase 5, P2)**: Depends on Foundational and on the intake/task skeleton from US1 (T054–T058, T060). It does not use collection addresses
- **US4 (Phase 6, P2)**: Depends on US1 (extends `collectionMessageHandler` and the confirmation email)
- **US5 (Phase 7, P3)**: Depends on Foundational; meaningful data comes from US1 (and US2's dialog for the UI tab, T032)
- **US6 (Phase 8, P3)**: Depends on US1's provider and webhook code (T055, T058)
- **Polish (Phase 9)**: Depends on all desired stories

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─┬─▶ US2 (P1) ───────────────┐
                       ├─▶ US1 (P1, MVP) ─┬─▶ US4 (P2)
                       │                  ├─▶ US3 (P2)
                       │                  ├─▶ US6 (P3)
                       │                  └─▶ US5 (P3) ◀─ US2 (dialog tab)
                       └──────────────────────────────▶ Polish
```

### Within Each User Story

- Tests are written first and fail before implementation
- Helpers and models before handlers; handlers before tasks and routes; server before client
- Tasks touching the same file run sequentially (no [P])

### Parallel Opportunities

- Setup: T002 and T003
- Foundational: T005–T012 together; T013–T015 together; T017, T020, T021 alongside the models
- US2: T023/T024 tests; T026, T027, T030 together
- US1: fixtures T036/T037 and all tests T038–T048 together; then T049–T052, T054, T057 together; T063–T065 alongside the pipeline
- US3: T067–T071 tests; T072 and T073 together
- US4: T078–T081 tests together
- US5: T086/T087 tests; T088, T090, T091 together
- Once US1 is done, US3, US4, US5 and US6 can proceed in parallel by different developers, except where they edit the same file (`ProcessInboundEmailTask.ts`, `collectionMessageHandler.ts`, `InboundEmailConfirmationEmail.tsx`, `index.ts`), which must be merged in order

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together (after fixtures T036/T037):
Task: "Write MailAuth tests in plugins/inbound-email/server/helpers/MailAuth.test.ts"
Task: "Write AutoGenerated tests in plugins/inbound-email/server/helpers/AutoGenerated.test.ts"
Task: "Write EmailConverter tests in server/converters/EmailConverter.test.ts"
Task: "Write SesProvider tests in plugins/inbound-email/server/providers/SesProvider.test.ts"
Task: "Write MailgunProvider tests in plugins/inbound-email/server/providers/MailgunProvider.test.ts"
Task: "Write documentEmailSources tests in server/routes/api/documentEmailSources/documentEmailSources.test.ts"

# Then launch independent building blocks together:
Task: "Create MailAuth in plugins/inbound-email/server/helpers/MailAuth.ts"
Task: "Create AutoGenerated in plugins/inbound-email/server/helpers/AutoGenerated.ts"
Task: "Add documentId to server/commands/attachmentCreator.ts"
Task: "Add headers to server/emails/mailer.tsx and BaseEmail.tsx"
Task: "Create BaseInboundProvider in plugins/inbound-email/server/providers/BaseInboundProvider.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Write API tests in plugins/inbound-email/server/api/collectionEmailAddresses.test.ts"
Task: "Create presenter in plugins/inbound-email/server/presenters/collectionEmailAddress.ts"
Task: "Create client model app/models/CollectionEmailAddress.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Write ThreadReplyToken tests in plugins/inbound-email/server/helpers/ThreadReplyToken.test.ts"
Task: "Write EmailReplyParser tests in server/utils/EmailReplyParser.test.ts"
Task: "Write commentCreator tests in server/commands/commentCreator.test.ts"
Task: "Create ThreadReplyToken in plugins/inbound-email/server/helpers/ThreadReplyToken.ts"
Task: "Create EmailReplyParser in server/utils/EmailReplyParser.ts"
```

---

## Implementation Strategy

### MVP First (P1: User Stories 2 and 1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US2 — addresses can be managed
4. Complete Phase 4: US1 — mail becomes pages
5. **STOP and VALIDATE**: quickstart.md §2 and §3 with both providers' unit-level paths
6. Deploy behind `TeamFlag.InboundEmail` on cloud

Spec.md marks address management a release blocker that ships alongside Story 1, so the MVP is US2 + US1 together.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US2 + US1 → MVP (cloud beta capture flow)
3. US3 → reply by email (cloud beta)
4. US4 → running-log appends
5. US5 → delivery log
6. US6 → self-hosted provider setup polish
7. Each increment is tested with its quickstart.md section before the next

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US2 (API + UI); Developer B: US1 providers and converter; Developer C: US1 pipeline and task
3. After US1: Developer A → US5, Developer B → US6, Developer C → US4, a fourth developer → US3

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] labels map tasks to spec.md user stories for traceability
- **Decision (recorded here, nobody available to confirm)**: Core notification templates (T075) and the core `documentEmailSources.original` route (T063) import `InboundEmailHelper` and `ThreadReplyToken` from the plugin through the existing `plugins/*` TypeScript path alias. Those helpers must stay side-effect free so importing them never registers plugin hooks on unconfigured instances
- **Decision**: Fixtures go in the existing `server/test/fixtures/` rather than a new directory beside the plugin tests, to follow AGENTS.md "Do not create new test directories"
- **Decision**: The SNS test certificate is a static fixture (T037) because `node:crypto` can verify but not generate X.509 certificates, and no new dependency is allowed (plan G1)
- **Decision**: US2 is sequenced before US1 although both are P1, because filing needs an address (plan.md "Delivery order")
- Do not add translation strings manually; UI strings use US English and full grammar
- Commit after each task or logical group; stop at any checkpoint to validate a story independently

### Implementation notes (recorded during `/speckit-implement`, nobody available to confirm)

- **Decision**: Deterministic ids for attachments, the original-message record (`"source"`), the new page (`"document"`) and the emailed reply (`"comment"`) are derived as `sha256(inboundMessageId:part)` formatted as a v4-shaped UUID (`EmailConverter.attachmentId`), not `uuidv5` as R9 says, because Outline's models validate `isUUID(4)`
- **Decision**: The new page id is derived from the message instead of being written to `InboundMessage.documentId` at claim time (R12), because `documentId` is a foreign key and the page does not exist yet. Retries get the same id, so the idempotency goal of R12 holds; `documentId` is set when the result commits
- **Decision**: Reasons are recorded as `failed` for `too_large`, `parse_error`, `owner_unavailable`, `conversion_failed` and `processing_error`, and as `dropped` for every other reason (`plugins/inbound-email/server/pipeline/outcome.ts`). A conversion exception is terminal (`conversion_failed`); storage or database errors are thrown and retried, and `onFailed` records `processing_error`
- **Decision**: An S3 bucket mismatch is recorded as `failed` + `processing_error`; it is an operator error, not a property of the message
- **Decision**: Webhook routes are always registered when the plugin is configured, and check `INBOUND_EMAIL_PROVIDER` per request, returning `404` for the provider that is not configured. Rejections are logged at most once a minute per reason
- **Decision**: Unresolving a thread on an emailed reply emits `comments.update` through `saveWithCtx`, the same as the in-app route; there is no `comments.unresolve` event type
- **Decision**: Linked images that are not copied (cap reached, private address or fetch failure) are kept as links, not remote images
- **Decision**: `BaseEmail.send()` uses `to` from `beforeSend` when provided, so the confirmation always goes to the reloaded account address; `BaseEmail` gained an optional `headers()` hook and the mailer passes extra headers (`Auto-Submitted`). The plugin email-template hook type now allows templates whose `beforeSend` returns data (`server/utils/PluginManager.ts`)
- **Decision**: The `+<page>` part keeps its case; when the exact lookup fails, the url id is matched case-insensitively within the workspace and used only when exactly one page matches, as mail systems may lowercase local parts
- **Decision**: Mailgun `receivedAt` is the time the stored message was retrieved, as the stored message has no receive timestamp
- **Decision**: `inboundMessages.list` omits rows still in status `received`; they appear once they have one of the five outcomes
- **Decision**: Stored originals are deleted by a `BeforeDestroy` hook on `DocumentEmailSource`, and both permanent deleters destroy the rows individually so the hook runs
- **Decision**: SES and Mailgun request shapes are validated with zod schemas in `api/schema.ts` (T057), used by the providers because SNS posts `text/plain` bodies that the route validator cannot parse
- **Not done (T105)**: The `verify-outline` run could not happen in this environment. Playwright's Chromium downloads, but its system libraries (`libnspr4` and others) are missing and cannot be installed without root. The launcher also passes only a fixed environment (`env -i`), so it cannot enable `INBOUND_EMAIL_PROVIDER`/`INBOUND_EMAIL_DOMAIN` without changing the skill. The UI was checked with `tsc`, `oxlint` and the store test only; quickstart.md §2–§7 server behavior is covered by the automated suites
