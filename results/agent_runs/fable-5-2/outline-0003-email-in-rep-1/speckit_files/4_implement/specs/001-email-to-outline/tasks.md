---

description: "Task list for implementing Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `contracts/provider-webhooks.md` requires an automated test for every row of its security test matrix, `quickstart.md` section 1 names the test files that must pass, and `AGENTS.md` requires collocated tests for business logic. Tests live next to the code as `.test.ts` files. No new test directories. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US6, as numbered in spec.md)
- Every description names the exact file paths

## Path Conventions

Outline monorepo, paths relative to the repository root:

- `server/` Koa API, models, commands, policies, emails, queues
- `app/` React client with MobX stores
- `shared/` types and utilities used by both
- `plugins/inbound-email/` new plugin for provider webhooks, retrieval and the processing task

## Decisions made while generating tasks

Nobody was available to consult. These choices were made from the design documents and can be challenged in review.

1. **Phase order follows plan.md "Suggested delivery order"**: US2 before US1 (both P1, and US1 cannot be exercised without an address), then US6, US3 (both P2), then US4, US5 (both P3). Story labels keep the numbering of spec.md.
2. **Provider verification and webhook routing are Foundational**, as in plan.md. Message retrieval and sender verification with `mailauth` land in US1. US6 holds the settings toggle, startup validation, the end-to-end security matrix and the operator guide.
3. **Until a handler exists**, `ProcessInboundMessageTask` ends rows that pass the gate as `failed` with reason `not_implemented`. US1 replaces this for `collection` rows, US3 for `reply` rows. Before US4, a `pageRef` is ignored and the message is filed as a new page, which is also the designed fallback.
4. **`.specify/memory/constitution.md` is an unfilled template**, so `AGENTS.md` is the governing rule set, as plan.md already records.
5. **The three "Verify" items in research.md are Setup tasks** (T003 to T005), because research.md says they must be confirmed before the provider code is written.

## Decisions made during implementation

Nobody was available to consult. These choices were made while implementing and can be challenged in review.

1. **T001**: The dependencies were added with `yarn add` and left in the working tree. Nothing was committed, as instructed for this step.
2. **T019, T046, T047**: `retrieve(source, maxBytes)` returns a `Buffer` that was read from the provider's stream with the byte limit enforced while reading (`readWithLimit`), not a stream. Parsing and DKIM verification both need the whole message.
3. **T020**: A virus verdict from SES is carried on the retrieval locator as `source.virusDetected`, and the task ends such rows as `failed` / `virus` without retrieving the message.
4. **T025**: A duplicate notification whose row is not yet terminal schedules the task again, so a notification that was stored but never queued is not lost. The row id is the job id, so an already queued job is not duplicated.
5. **T027, T056**: Decision 3 above ("`not_implemented`") was skipped, because the gate and all handlers were implemented together. Uploaded files are removed at the end of every failed attempt (not only in `onFailed`), unless another run already committed the page. `onFailed` records `failed` / `processing_error`.
6. **T027**: The `From` header of the retrieved message itself must also name the matched user. The provider's summary of the header is only used for the gate.
7. **T037**: `collectionEmailAddresses.info` responds with a validation error when the feature is off for the workspace. An archived collection gives 400.
8. **T049 to T051**: Attachment ids are random per attempt and storage keys are derived from the inbound message id and a position, so a retry overwrites its files. `attachmentCreator.ts` gained `storeAttachment`, an upload-only step, so that attachment rows are created inside the committing transaction.
9. **T050**: In addition to `attachments.redirect` and the `read` policy, document-scoped attachments are only signed or exported together with their own document (`AttachmentHelper.filterForDocument` in the signed-URL helpers, the export tasks and routes, and the MCP `fetch` tool). Otherwise referencing an email attachment id from another page would have made it readable through that page's share link or export.
10. **T052**: Outline mention markup in an email body is turned into plain text so that an email cannot notify users. Links other than `http`, `https` and `mailto` are removed.
11. **T061, T086**: The presented email origin is nested as `sourceMetadata.email`. A page that was only added to by email is presented with `sentBy: null`, `receivedAt: null` and `hasOriginal: true`. A page whose only source metadata is an email origin is not presented as an import.
12. **T062**: A duplicate gets its own copies of the email attachments that its content references. The original message and `sourceMetadata.email` are not copied.
13. **T080**: The reply address replaces the actor's address as `Reply-To` when the feature is on for the workspace.
14. **T083**: Target resolution and the append run in one transaction. A page reference in UUID form is not accepted, only a URL id or slug.
15. **T097**: No provider account and no browser session were available. Section 2 of quickstart.md is covered at HTTP level by `webhooks.test.ts`. Section 3 was not run. See the completion report.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, plugin scaffold and confirmation of recalled provider behaviour

- [X] T001 Add the two new dependencies with `yarn add mailauth email-reply-parser` and commit the resulting `package.json` and `yarn.lock` (research.md R6, R12). Do not add `resolutions` entries
- [X] T002 [P] Create the plugin scaffold: `plugins/inbound-email/plugin.json` with id `inbound-email`, and an empty `plugins/inbound-email/server/index.ts`, following `plugins/passkeys/plugin.json` and `plugins/passkeys/server/index.ts`
- [X] T003 [P] Confirm the research.md R3 **Verify** items against current Amazon SNS documentation (canonical string field order per message `Type`, signing-certificate host pattern for every partition in use, default HTTP retry duration behind the 2-hour window) and correct `specs/001-email-to-outline/research.md` R3 and `specs/001-email-to-outline/contracts/provider-webhooks.md` where they differ. If documentation cannot be reached, mark the item as still unverified in research.md and keep all field mapping inside `SesProvider`
- [X] T004 Confirm the research.md R5 **Verify** items against current Mailgun documentation (storage host names, the request header that returns raw MIME, field names of the `store(notify)` post) and correct `specs/001-email-to-outline/research.md` R5 and `specs/001-email-to-outline/contracts/provider-webhooks.md` in the same way as T003
- [X] T005 Confirm the research.md R6 **Verify** items (SES `dmarcVerdict` and `dmarcPolicy` values, the SES receipt notification field names marked **Verify** in the contract, and which authentication results Mailgun includes for stored messages) and correct `specs/001-email-to-outline/research.md` R6 and `specs/001-email-to-outline/contracts/provider-webhooks.md`. If Mailgun reports no DMARC verdict, record that verification rule 3 carries Mailgun alone so T072 can state it in the setup guide

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, the two tables, the shared helper, provider verification, webhook routing and the task's sender gate. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Configuration and feature switches

- [X] T006 Add the core settings from the "Core" table of `contracts/configuration.md` to `server/env.ts` with the listed defaults and validators, plus the derived `INBOUND_EMAIL_ENABLED` exposed with the `@Public` decorator (and listed in `server/presenters/env.ts` if public values are enumerated there). The inbound domain itself must not be public
- [X] T007 [P] Declare the SES and Mailgun settings from the "Plugin" tables of `contracts/configuration.md` in `plugins/inbound-email/server/env.ts`, following `plugins/github/server/env.ts`. Declarations only. The startup validation rules are added in T068
- [X] T008 [P] Add the workspace preference defined under "Changed: `Team`" in data-model.md (`Team.TeamPreference.EmailToOutline`) to `shared/types/team.ts`, and its default to `TeamPreferenceDefaults` in `shared/constants.ts`
- [X] T009 [P] Add the rollout flag defined under "Changed: `Team`" in data-model.md (`Team.TeamFlag.EmailToOutline`) to `server/models/Team.ts`

### Data model

- [X] T010 Generate with `yarn sequelize migration:create --name=create-collection-email-addresses` and write `server/migrations/<timestamp>-create-collection-email-addresses.js`. Columns, types, nullability, foreign-key actions and enum values are those in data-model.md for `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.localPart`, `CollectionEmailAddress.createdById`, `CollectionEmailAddress.disabledAt`, `CollectionEmailAddress.disabledById`, `CollectionEmailAddress.disabledReason`, `CollectionEmailAddress.lastReceivedAt`, `CollectionEmailAddress.createdAt` and `CollectionEmailAddress.updatedAt`. Create the three indexes listed under "Indexes" for that entity, including the partial unique index. Provide a working `down`
- [X] T011 Generate with `yarn sequelize migration:create --name=create-inbound-messages` and write `server/migrations/<timestamp>-create-inbound-messages.js`. Columns, types, nullability, defaults, foreign-key actions and enum values are those in data-model.md for `InboundMessage.id`, `InboundMessage.teamId`, `InboundMessage.provider`, `InboundMessage.providerEventId`, `InboundMessage.providerRequestId`, `InboundMessage.recipient`, `InboundMessage.kind`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.collectionId`, `InboundMessage.commentId`, `InboundMessage.pageRef`, `InboundMessage.messageIdHeader`, `InboundMessage.fromAddress`, `InboundMessage.envelopeSender`, `InboundMessage.subject`, `InboundMessage.authResults`, `InboundMessage.source`, `InboundMessage.status`, `InboundMessage.outcome`, `InboundMessage.reason`, `InboundMessage.senderId`, `InboundMessage.actorId`, `InboundMessage.documentId`, `InboundMessage.resultCommentId`, `InboundMessage.originalAttachmentId`, `InboundMessage.skipped`, `InboundMessage.attempts`, `InboundMessage.processedAt`, `InboundMessage.createdAt` and `InboundMessage.updatedAt`. Create the indexes listed under "Indexes" for that entity. Provide a working `down`. Run `yarn db:migrate` after T010 and T011
- [X] T012 [P] Create `server/models/CollectionEmailAddress.ts` with attributes for every field cited in T010, associations to `Team`, `Collection` and `User`, the format validation that data-model.md defines for `CollectionEmailAddress.localPart`, the enum that data-model.md defines for `CollectionEmailAddress.disabledReason`, an `isActive` getter derived from `CollectionEmailAddress.disabledAt`, and a scope or finder for the active address of a collection. Named export, JSDoc on all public members, class member order per `AGENTS.md`
- [X] T013 [P] Create `server/models/InboundMessage.ts` with attributes for every field cited in T011, the enums that data-model.md defines for `InboundMessage.provider`, `InboundMessage.kind`, `InboundMessage.status` and `InboundMessage.outcome`, the length limits it defines for `InboundMessage.messageIdHeader` and `InboundMessage.subject` (truncate on set), the JSON shapes it defines for `InboundMessage.authResults`, `InboundMessage.source` and `InboundMessage.skipped` as TypeScript interfaces, an `isTerminal` getter, and a transition method that reloads the row with `LOCK.NO_KEY_UPDATE` inside the caller's transaction and refuses to change a `done` row ("State transitions" in data-model.md)
- [X] T014 Register both models in `server/models/index.ts` and add `buildCollectionEmailAddress` and `buildInboundMessage` factories to `server/test/factories.ts`
- [X] T015 [P] Write `server/models/CollectionEmailAddress.test.ts`: `localPart` validation, global uniqueness of `localPart` including retired rows, a second active row for one collection is rejected by the database while retired rows are allowed, cascade on collection deletion
- [X] T016 [P] Write `server/models/InboundMessage.test.ts`: the unique index on `(provider, providerEventId, recipient)` rejects a duplicate, `subject` is truncated, a `done` row cannot transition, and transitions are verified by reloading the row

### Shared helper

- [X] T017 Create `server/models/helpers/InboundEmailHelper.ts` with JSDoc on every export: `isEnabledForTeam(team)` (research.md R14); `generateLocalPart(collection)` using `crypto.randomInt` (research.md R9, grammar in `contracts/email-addressing.md`); `parseRecipient(address)` returning the kind, local part and case-preserved page reference, splitting at the first `+`; `addressFor(localPart)`; `threadToken(commentId)`, `replyAddressFor(commentId)` and `verifyThreadToken(token)` with a key derived from `SECRET_KEY` under a fixed label and comparison through `safeEqual` from `server/utils/crypto.ts`; `parseFromHeader(value)` returning exactly one mailbox or null; `findSender(teamId, address)` using exact case-insensitive equality on the whole address among users who are not suspended, not deleted and have signed in (research.md R6); `isVerified(authResults, alignment)` implementing the three "Verified" rules of `contracts/email-addressing.md` as a pure function in which a provider fail is never overridden; and rate-limit counters for per-address, per-sender, confirmations and notices on `Redis.ephemeralClient` with the defaults of research.md R16
- [X] T018 Write `server/models/helpers/InboundEmailHelper.test.ts`: each condition of `isEnabledForTeam`; local part shape and length for long, empty and non-Latin collection names; recipient parsing with and without `+`, with mixed case and with several `+`; thread token round trip, rejection of a token altered by one character, of a wrong length and of a token for another thread; `From` with zero and with two mailboxes; sender match ignores case, never matches partially, never crosses workspaces, excludes suspended and never-signed-in users; the full truth table of `isVerified` including "provider fail plus local pass is not verified"; rate limits count and expire

### Provider verification and webhook routing

- [X] T019 [P] Define the provider interface in `plugins/inbound-email/server/providers/InboundProvider.ts`: `verify(ctx)` for checks 4 and 5, `normalise(body)` returning the envelope fields, per-recipient list, provider-reported `authResults` and a validated retrieval locator (check 6), and `retrieve(source, maxBytes)` returning a stream. Types as interfaces. No `any`
- [X] T020 Implement SNS verification and SES normalisation in `plugins/inbound-email/server/providers/SesProvider.ts` exactly as "POST /api/inboundEmail.ses.webhooks" in `contracts/provider-webhooks.md` and research.md R3 describe, using the values confirmed in T003 and T005: signing-certificate URL validation before any request, certificate fetch with redirects disabled and an in-memory cache by URL, signature versions 1 and 2 only, exact `TopicArn` match against `INBOUND_EMAIL_SES_TOPIC_ARNS` using the signed body field, the freshness window, automatic `SubscriptionConfirmation` only for a validated `SubscribeURL` in the topic's region, `UnsubscribeConfirmation` logged and ignored, the receipt field mapping, and the S3 locator check against `INBOUND_EMAIL_SES_BUCKET` and `INBOUND_EMAIL_SES_KEY_PREFIX`. `retrieve` is added in T046
- [X] T021 [P] Write `plugins/inbound-email/server/providers/SesProvider.test.ts` (`// @vitest-isolate true`, fetch layer mocked, notifications signed in the test with a generated key pair) covering every SNS and SES row of the security test matrix in `contracts/provider-webhooks.md` at provider level: certificate URL on another host, `http`, with user info, with a port, not `.pem` (certificate never fetched); unlisted topic; altered body; stale timestamp; `SubscribeURL` on another host or region (no request); wrong bucket and Outline's own upload bucket; unsupported signature version; plus a valid notification for each `Type`
- [X] T022 [P] Implement Mailgun verification and normalisation in `plugins/inbound-email/server/providers/MailgunProvider.ts` exactly as "POST /api/inboundEmail.mailgun.webhooks" in `contracts/provider-webhooks.md` and research.md R5 describe, using the values confirmed in T004 and T005: HMAC over `timestamp + token` compared with `safeEqual`, `timestamp` digits only and `token` at most 128 characters, the freshness window, `message-url` host validation against `mailgun.net`, `*.mailgun.net` and `INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS`, comma-separated recipients, and the field mapping. `retrieve` is added in T047
- [X] T023 [P] Write `plugins/inbound-email/server/providers/MailgunProvider.test.ts` covering every Mailgun row of the security test matrix at provider level: wrong signature, missing fields, non-numeric timestamp, timestamp 9 hours old and 6 minutes in the future, `message-url` on another host, `http`, with user info and with a port, an operator-listed host accepted, a host that merely ends with `mailgun.net` without the dot rejected
- [X] T024 Add request schemas for both endpoints in `plugins/inbound-email/server/api/schema.ts` (zod, tolerant of unknown fields, strict on the fields the contract uses)
- [X] T025 Implement both routes in `plugins/inbound-email/server/api/webhooks.ts` following "Common behaviour" in `contracts/provider-webhooks.md` in the stated order: 404 when not configured or when the provider does not match the endpoint, `rateLimiter` at 600 per minute per IP, the body limit, provider `verify`, locator check, then per delivery recipient on `INBOUND_EMAIL_DOMAIN`: thread-token check for `reply+` or lookup of the local part in `collection_email_addresses` (active or retired), per-address rate limit, insert of an `InboundMessage` row with the token stripped from `InboundMessage.recipient` for reply rows as data-model.md requires, unique-conflict treated as duplicate, and scheduling of `ProcessInboundMessageTask` with the row id as `jobId`. Set the Mailgun Redis `SET NX` fast path on `Redis.ephemeralClient` only after the row is committed. Respond 200 with an empty body for accepted, duplicate and skipped recipients, 401 or 403 with an empty body for failed checks, and 500 when a row cannot be written or the task cannot be queued. Nothing from a rejected request is stored, fetched, queued or written to a delivery log. Operational logs carry the provider, the failed check and the request id only
- [X] T026 Raise `textLimit` and `formLimit` to 512 KB for routes ending in `.webhooks` only in `server/routes/api/index.ts` (research.md R16) and reject larger bodies with 413
- [X] T027 Create `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts` with `attempts: 3`, exponential backoff, the row id as `jobId`, and stage 3 of "Processing design" in plan.md: lock the row with `NO_KEY_UPDATE` and return if terminal, increment `InboundMessage.attempts`, apply sender rules 1 and 2 of `contracts/email-addressing.md` (`address_off` when the feature is off for the team, the address is retired or the collection is archived or deleted; `unknown_sender` when `From` matches no eligible user) without retrieving the message, set `InboundMessage.senderId`, and end remaining rows as described in decision 3 above. Add `onFailed` that marks the row `failed` after the last attempt. Every log line carries the provider request id and the `Message-ID`, never bodies, credentials or tokens (FR-046)
- [X] T028 Register the webhook router through `Hook.API` and the task through `Hook.Task` in `plugins/inbound-email/server/index.ts`, only when `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` are set
- [X] T029 [P] Write `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts` for the gate: feature off for the team, retired address, archived collection, deleted collection, unknown sender, suspended sender, two mailboxes in `From`, an already terminal row is left untouched, and no provider `retrieve` call happens in any of these cases. Reload rows to assert outcomes
- [X] T030 [P] Create `server/queues/tasks/CleanupInboundMessagesTask.ts` as a `CronTask` (pattern: `server/queues/tasks/CleanupExpiredAttachmentsTask.ts`) that deletes `inbound_messages` rows older than 30 days in bounded batches and leaves attachments alone, with `server/queues/tasks/CleanupInboundMessagesTask.test.ts` covering rows at 29 and 31 days and an original attachment that survives (FR-035)

**Checkpoint**: A signed provider notification creates one `inbound_messages` row and one job. Forged notifications create nothing. The task records `address_off` and `unknown_sender`. User stories can now begin.

---

## Phase 3: User Story 2 - Turn on and manage a collection's email address (Priority: P1) 🎯 MVP (part 1)

**Goal**: A collection manager can turn email on, regenerate the address and turn it off. Everyone who can see the collection can see and copy the address. Nobody else can.

**Independent Test**: As a collection manager, turn email on, copy the address, regenerate it and turn it off. Check what a viewer, a non-member and a public share visitor can see and do at each step, and that mail to old or turned-off addresses is logged as "Address turned off".

### Tests for User Story 2

- [X] T031 [P] [US2] Write `server/policies/collectionEmailAddress.test.ts`: `readEmailAddress` for viewers, group members and guests with read access and not for users without access; `manageEmailAddress` and `readEmailLog` for collection managers and workspace admins only
- [X] T032 [P] [US2] Write `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts` against `contracts/api.md`: `info` returns the active address to a viewer, `null` when off, 403 without access, 401 unauthenticated; `create` is idempotent and records the event; two concurrent `create` or `regenerate` requests leave exactly one active row; `regenerate` retires the old row with reason `regenerated` and never reuses a local part; `delete` works while the feature is off for the workspace; viewers get 403 on `create`, `regenerate` and `delete`; archived collection gives 400; all four give 404 when the instance is not configured; a slug in `collectionId` succeeds and persisted foreign keys and response ids hold the canonical UUID; retired addresses are never returned; event data does not contain the local part

### Implementation for User Story 2

- [X] T033 [P] [US2] Create `server/policies/collectionEmailAddress.ts` defining `readEmailAddress`, `manageEmailAddress` and `readEmailLog` on `Collection` as in the "Policies" table of `contracts/api.md`, and import it in `server/policies/index.ts` so collection policies presented to the client include the three abilities
- [X] T034 [P] [US2] Add `collectionEmailAddresses.create`, `collectionEmailAddresses.regenerate` and `collectionEmailAddresses.delete` to the event union in `server/types.ts` and to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts` ("Changed: events" in data-model.md)
- [X] T035 [P] [US2] Create `server/presenters/collectionEmailAddress.ts` returning the `CollectionEmailAddress` shape of `contracts/api.md` and export it from `server/presenters/index.ts`
- [X] T036 [US2] Add `enableWithCtx`, `regenerateWithCtx` and `disableWithCtx` to `server/models/CollectionEmailAddress.ts`. Each runs in the request transaction, locks the collection row with `LOCK.NO_KEY_UPDATE` and `lock.of` the `Collection` model, follows the "State transitions" of `CollectionEmailAddress` in data-model.md, sets `CollectionEmailAddress.disabledAt`, `CollectionEmailAddress.disabledById` and `CollectionEmailAddress.disabledReason` as data-model.md defines them, retries local-part generation on a unique conflict, and emits the matching audit event with `actorId`, `collectionId` and `modelId` (FR-004)
- [X] T037 [US2] Create `server/routes/api/collectionEmailAddresses/schema.ts`, `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.ts` and `server/routes/api/collectionEmailAddresses/index.ts` with `info`, `create`, `regenerate` and `delete` as specified in `contracts/api.md`: `auth()`, `validate()`, `authorize` with the abilities from T033, `rateLimiter(RateLimiterStrategy.TenPerMinute)` on `create` and `regenerate`, the loaded collection's `id` for all later queries, 404 when not configured, validation error when the feature is off for the workspace (except `delete`), thin handlers that call T036. Mount the router in `server/routes/api/index.ts`
- [X] T038 [P] [US2] Create the client model `app/models/CollectionEmailAddress.ts` and store `app/stores/CollectionEmailAddressesStore.ts` (fetch by collection with `KeyedCoalescedFetch`, `create`, `regenerate`, `delete`, a keyed lookup of the active address per collection that does not scan `orderedData`), and register the store in `app/stores/RootStore.ts`
- [X] T039 [US2] Create `app/scenes/Collection/components/CollectionEmailDialog.tsx`: on/off switch, the address with a copy button, the sentence "Anyone who can see this collection can send email here.", regenerate with a confirmation step, and controls shown only when the collection policy has `manageEmailAddress`. Functional component, `observer`, styled-components, accessible labels, handlers prefixed `handle`
- [X] T040 [US2] Add the "Email to collection" action to `app/actions/definitions/collections.tsx` (visible when `env.INBOUND_EMAIL_ENABLED`, the workspace preference is on and the policy has `readEmailAddress`; opens the dialog from T039) and include it in `app/hooks/useCollectionMenuAction.tsx`
- [X] T041 [P] [US2] Create `app/scenes/Collection/components/EmailAddressFooter.tsx` ("Send email to this collection" with the address and a copy button, rendered only when an active address exists and the user has `readEmailAddress`) and render it in `app/scenes/Collection/components/Overview.tsx`. It must not render in shared (public) views
- [X] T042 [US2] Extend `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts` and `plugins/inbound-email/server/api/webhooks.test.ts` (create the file with this first case): mail to a regenerated address and to a turned-off address ends as `address_off` from the moment the change commits, and a local part that never existed gets 200 with no row

**Checkpoint**: Addresses can be issued, shown, regenerated and turned off with correct permissions. Run the US2 files from quickstart.md section 1.

---

## Phase 4: User Story 1 - Forward an email into a collection (Priority: P1) 🎯 MVP (part 2)

**Goal**: A verified message from a workspace member to a collection address becomes a published page with its content, attachments, images, attribution, private original and a confirmation email.

**Independent Test**: With email on for one collection, send a message with an HTML body, an inline image and a PDF from a member's mailbox. Verify the page, content, attachments, "Sent by … via email", **View original message** and the confirmation. Repeat as a viewer, as an unknown sender, with a forged `From`, and as a member without access to the collection.

### Tests for User Story 1

- [X] T043 [P] [US1] Write `server/models/helpers/InboundEmailContentHelper.test.ts` with fixture `.eml` strings defined in the test file: HTML body with a table, list and link converts like the HTML import; plain-text only; no subject gives the default title with the date; `script`, event-handler attributes and `javascript:` links do not survive (FR-014); `cid:` and `data:` images become attachments in place; attachments over the size limit or beyond the count limit are skipped and named; linked image rules of research.md R7 (non-HTTP scheme, URL with credentials, private, loopback, link-local and metadata addresses not fetched, redirect to a private address refused, the global `ALLOWED_PRIVATE_IP_ADDRESSES` list not applied, an operator-listed host fetched with redirects disabled, non-image bytes rejected, size, time and count limits, no `Authorization` or cookie header sent); one failed image fetch alongside an unfinished one does not reject until all have settled
- [X] T044 [P] [US1] Write `server/commands/inboundEmailFiler.test.ts`: a member becomes creator of a published top-level page; a viewer's message is filed as the address owner with `sourceMetadata.email.senderId` naming the viewer; a suspended owner or an owner who can no longer create documents gives `failed` with reason `owner_ineligible`; a sender without read access gives `failed` with a reason and no page; authorisation is rechecked inside the transaction; a second row with the same `Message-ID` for the same address ends as `duplicate`; a failure inside the transaction leaves no document and no attachment rows; every created attachment has `documentId` set, a key under `emails/` and ACL `private`; events carry `data.source = "email"` and `data.sentById`
- [X] T045 [P] [US1] Extend `server/routes/api/attachments/attachments.test.ts` and add cases to `server/routes/api/documents/documents.test.ts`: `attachments.redirect` for a document-scoped attachment succeeds for a reader of the page with `Cache-Control: private`, and gives 403 to a workspace member without access to the page, to an unauthenticated request, when the document is missing and when `documentId` is null; other attachments behave as before; `documents.email_original` returns a short-lived URL to a reader, refuses a non-reader, a share-link request, an attachment of another document and a non-email attachment; email attachments survive export of the page; a duplicated email-created page has readable images for a reader of the copy who cannot read the original

### Implementation for User Story 1

- [X] T046 [US1] Add `retrieve` to `plugins/inbound-email/server/providers/SesProvider.ts`: `GetObject` with a dedicated `S3Client` for `INBOUND_EMAIL_SES_REGION` (never Outline's file storage client), the bucket compared with `INBOUND_EMAIL_SES_BUCKET` again, the body streamed and aborted once `INBOUND_EMAIL_MAX_MESSAGE_SIZE` is exceeded. Add tests to `plugins/inbound-email/server/providers/SesProvider.test.ts` for a mismatched bucket in the stored locator and for an oversized object that stops being read
- [X] T047 [P] [US1] Add `retrieve` to `plugins/inbound-email/server/providers/MailgunProvider.ts`: host validated again, raw MIME requested, basic auth with `INBOUND_EMAIL_MAILGUN_API_KEY` attached to this request only, redirects disabled and a 3xx treated as failure, private addresses allowed only for operator-listed hosts, streamed with the same byte limit. Add tests to `plugins/inbound-email/server/providers/MailgunProvider.test.ts` for a redirect response (not followed, credential not resent), an oversized response that stops being read, and a non-listed host resolving to a private address
- [X] T048 [P] [US1] Add `AttachmentPreset.Email` and the optional `email` object to `SourceMetadata` in `shared/types/attachments.ts`, with the fields and types that data-model.md defines for `SourceMetadata.email.messageId`, `SourceMetadata.email.senderId`, `SourceMetadata.email.inboundMessageId`, `SourceMetadata.email.originalAttachmentId` and `SourceMetadata.email.receivedAt`
- [X] T049 [US1] Add `Buckets.emails` and the `AttachmentPreset.Email` mapping (always `private`, workspace upload limit, no expiry, key layout from "Changed: `Attachment`" in data-model.md) to `server/models/helpers/AttachmentHelper.ts`, and the `isDocumentScoped` getter to `server/models/Attachment.ts` next to `isStoredInPublicBucket`
- [X] T050 [US1] Apply the document-scoped rule of research.md R8 in `server/policies/attachment.ts` and in the `attachments.redirect` handler in `server/routes/api/attachments/attachments.ts`: a signed-in user who can `read` the attachment's document is required, a missing document or `documentId` refuses access, and the response is `Cache-Control: private` with the signed URL's lifetime. Other attachments are unchanged
- [X] T051 [P] [US1] Extend `server/commands/attachmentCreator.ts` with explicit `imagesOnly` and `maxUploadSize` options and support for a caller-supplied deterministic key, so a retried message overwrites its files (research.md R7, R10). Existing callers keep their behaviour
- [X] T052 [US1] Create `server/models/helpers/InboundEmailContentHelper.ts`: parse the raw message with `mailparser`; build title and ProseMirror content with `DocumentConverter.htmlToProsemirror`, falling back to the plain-text part; detect automatically generated messages; store the original as `message/rfc822`, file attachments and embedded images through T051 with keys derived from the inbound message id; append file blocks at the end and a final paragraph naming skipped items; copy linked images under every rule of research.md R7 with bounded concurrency and `Promise.allSettled`, leaving the original `src` on any failure; return the prepared content, attachment descriptors and the skipped list. No database transaction is opened here
- [X] T053 [US1] Add DKIM alignment to `server/models/helpers/InboundEmailHelper.ts`: verify the raw message with `mailauth`, return whether a valid signature's signing domain shares the organisational domain of the `From` domain, and whether the envelope sender domain does, for use by `isVerified` (research.md R6). Record `verifiedBy` in `InboundMessage.authResults` as data-model.md defines it, leaving the provider's values untouched (FR-008). Add cases to `server/models/helpers/InboundEmailHelper.test.ts` for a signature from an unrelated domain, a subdomain signature, and a broken signature
- [X] T054 [US1] Create `server/commands/inboundEmailFiler.ts`: choose the actor under research.md R11 with `createContext`, and in one transaction lock the `InboundMessage` row, recheck terminal state, the `Message-ID` duplicate rule of research.md R10 and the sender's and actor's permissions, create the attachment rows and the published top-level document with `sourceMetadata.email`, set `InboundMessage.outcome`, `InboundMessage.actorId`, `InboundMessage.documentId`, `InboundMessage.originalAttachmentId` and `InboundMessage.skipped`, update `CollectionEmailAddress.lastReceivedAt`, emit `documents.create` and `documents.publish` through the existing paths with `data.source = "email"` and `data.sentById`, and schedule the confirmation from `afterCommit` with non-fatal scheduling
- [X] T055 [US1] Add `data.source` and `data.sentById` to the affected document and comment event types in `server/types.ts` ("Changed: events" in data-model.md, FR-046)
- [X] T056 [US1] Extend `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts` with stages 4 to 9 of plan.md for `collection` rows: retrieve through the provider, `failed` with `too_large` or `virus` where the contract says so, verify the sender (`unverified` plus the optional notice from T059), apply sender rules 4 and 5 of `contracts/email-addressing.md`, prepare content with T052, commit with T054. Make `onFailed` remove uploaded files after the last attempt so no partial page or orphaned file remains (FR-043). Replace the `not_implemented` ending for `collection` rows
- [X] T057 [US1] Extend `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts` (`// @vitest-isolate true`, provider `retrieve` mocked with fixture messages and provider results): filed by a member; filed for a viewer as the owner; `unverified` for a forged `From` with nothing created; sender loses access between receipt and processing; per-sender rate limit; two runs of the same job and two rows with the same `Message-ID` give one page; an error on attempts 1 and 2 then success gives one page; three failures give `failed`, no document and no stored files; no email is sent for `unknown_sender` or for an automatically generated message
- [X] T058 [P] [US1] Allow optional auto-submitted headers on outbound mail: add the option to `server/emails/mailer.tsx` and pass it through `server/emails/templates/BaseEmail.tsx` so a template can set `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All` (research.md R17)
- [X] T059 [US1] Create `server/emails/templates/InboundEmailFiledEmail.tsx` (page title, link, skipped items) and `server/emails/templates/InboundEmailUnverifiedEmail.tsx` (a fixed explanation with nothing taken from the message). Both are addressed only to the matched user's stored email, set the headers from T058, and in `beforeSend` reload the recipient, return false when the user is missing or suspended, when the feature is off for the team, or when the per-user limit of research.md R16 is reached. Add direct send-path tests in `server/emails/templates/NotificationEmails.test.ts` asserting the mailer is not called in each of those cases
- [X] T060 [US1] Add `documents.email_original` to `server/routes/api/documents/schema.ts` and `server/routes/api/documents/documents.ts` as specified in `contracts/api.md`: `read` on the document, the attachment must be document-scoped, belong to this document and be referenced by `sourceMetadata.email` of the document or one of its revisions, and the response is a 5-minute signed URL with a download disposition. Without `attachmentId`, return the document's own original, or the most recent revision's when the document has none. Not available through share links
- [X] T061 [P] [US1] Present `sourceMetadata.email` in `server/presenters/document.ts` and `server/presenters/revision.ts` as `{ sentBy, receivedAt, hasOriginal }` per `contracts/api.md`, resolving the sender's name from `senderId`, never sending `messageId`, `inboundMessageId` or `originalAttachmentId`, and omitting the object in shared (public) presentations
- [X] T062 [US1] Close the duplication gap recorded in research.md R8 in `server/commands/documentDuplicator.ts`: copy email attachments so the duplicate owns its own files, and do not carry `sourceMetadata.email` (which the existing spread of `original.sourceMetadata` would copy) onto the duplicate
- [X] T063 [P] [US1] Type the presented `email` object on the client in `app/models/Document.ts` and `app/models/Revision.ts`, add the "View original message" action to `app/actions/definitions/documents.tsx` (visible when the document has `hasOriginal` and the user can read it; calls `documents.email_original` and opens the returned URL), and include it in `app/hooks/useDocumentMenuAction.tsx`
- [X] T064 [US1] Show "Sent by <sender> via email" in `app/components/DocumentMeta.tsx`, in document history in `app/scenes/Document/components/History/RevisionListItem.tsx`, and in the activity list in `app/scenes/Document/components/History/EventListItem.tsx`, from the presented `email.sentBy` and event `data.sentById` (FR-020, SC-009). Full-sentence US English strings, no manual translation entries

**Checkpoint**: Stories 1 and 2 together are the MVP. Run quickstart.md section 1 for the US1 files and section 3 scenarios 1 to 8 and 16.

---

## Phase 5: User Story 6 - Connect a mail provider and control the feature (Priority: P2)

**Goal**: An operator connects SES or Mailgun in under ten minutes. Misconfiguration stops startup with a clear message. A workspace admin can turn the feature off. Forged and replayed notifications achieve nothing.

**Independent Test**: On a fresh instance follow the guide for each provider and time it. Start with each invalid configuration. Send every forged and replayed notification from the security test matrix. Turn the workspace toggle off and send mail.

### Tests for User Story 6

- [X] T065 [P] [US6] Complete `plugins/inbound-email/server/api/webhooks.test.ts` (`// @vitest-isolate true`) with one named test per row of the security test matrix in `contracts/provider-webhooks.md` at HTTP level, each asserting the status code and that no row, no job and no outbound request resulted (except the validated certificate fetch and subscription confirmation): not configured; Mailgun post to the SES endpoint and the reverse; all SNS rows; SES bucket rows; all Mailgun rows; the same SNS `MessageId` and the same Mailgun `token` twice give 200 twice and one row; invalid thread token and unknown local part give 200 and no row; a 200 KB SNS notification is accepted and a body over 512 KB gets 413; the IP rate limit gives 429; a recipient taken from a `To` header but absent from the provider's delivery recipients is ignored (FR-041); a queue failure gives 500
- [X] T066 [P] [US6] Write `plugins/inbound-email/server/env.test.ts` with one case per bullet of "Startup validation" in `contracts/configuration.md`, asserting the error names the variable and that settings of the provider that is not selected are ignored
- [X] T067 [P] [US6] Add feature-switch tests: in `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts`, a message queued before the preference was turned off is dropped as `address_off` when processed, and with `INBOUND_EMAIL_REQUIRE_TEAM_FLAG` true a workspace without the flag is treated as off; in `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts`, `create` is refused while the preference is off; in `server/routes/api/teams/teams.test.ts`, only a workspace admin can change `preferences.emailToOutline`

### Implementation for User Story 6

- [X] T068 [US6] Implement every rule of "Startup validation" in `contracts/configuration.md` across `server/env.ts` (provider value, provider and domain set together, bare host names in `INBOUND_EMAIL_IMAGE_ALLOWED_HOSTS`) and `plugins/inbound-email/server/env.ts` (required SES and Mailgun settings, SNS topic ARN format, `INBOUND_EMAIL_SES_BUCKET` different from `AWS_S3_UPLOAD_BUCKET_NAME`, bare host names in `INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS`). Add no setting that relaxes any verification rule ("Not configurable")
- [X] T069 [US6] Accept `preferences.emailToOutline` in `server/routes/api/teams/schema.ts` and confirm `teams.update` applies it for workspace admins only
- [X] T070 [US6] Add the "Email to Outline" toggle to `app/scenes/Settings/Details.tsx`, shown only when `env.INBOUND_EMAIL_ENABLED`, with a one-sentence description, following the existing preference toggles in that file (FR-044)
- [X] T071 [US6] Hide every email entry point on the client when the instance is not configured or the workspace preference is off: review the visibility conditions in `app/actions/definitions/collections.tsx`, `app/actions/definitions/documents.tsx` and `app/scenes/Collection/components/EmailAddressFooter.tsx` (US6 scenario 1). **View original message** stays available for existing pages when the workspace preference is off
- [X] T072 [P] [US6] Add the operator setup guide for Amazon SES and for Mailgun as new sections of the existing `docs/SERVICES.md` (FR-047, research.md R18): DNS records, receipt rule or route, the settings to set, a test message, how to read "Sender not verified", and the note from T005 about Mailgun and DMARC if it applies. Each provider section must be completable in under ten minutes. Do not create a new Markdown file
- [X] T073 [P] [US6] Document every setting of `contracts/configuration.md` in `.env.sample`, commented out, with the secrets clearly marked

**Checkpoint**: Run quickstart.md section 2 and section 3 scenarios 17 and 18, and time the guide against SC-005.

---

## Phase 6: User Story 3 - Reply to a comment from the mail client (Priority: P2)

**Goal**: Replying to a comment notification email posts the reply in the thread as the verified sender, without quoted text or signature, with the usual notifications.

**Independent Test**: Trigger a comment notification, reply from the recipient's mailbox and verify the reply in the thread. Repeat from a forwarded copy by a colleague without access, with a forged `From`, to a resolved thread, with an empty reply and with an out-of-office auto-reply.

### Tests for User Story 3

- [X] T074 [P] [US3] Write `server/commands/inboundEmailReplier.test.ts`: reply posted as the sender in the right thread with `comments.create` carrying `data.source = "email"`; sender who cannot read or cannot comment on the document posts nothing; resolved thread is reopened with `comments.unresolve` when the sender may `unresolve`, otherwise nothing is posted; deleted thread or document posts nothing; empty and over-length text post nothing and schedule the notice; the same `Message-ID` for the same thread posts once; the comment contains plain paragraphs only, so `@` text, Markdown links and image syntax create no mention, link mark or fetch
- [X] T075 [P] [US3] Add cases to `server/emails/templates/NotificationEmails.test.ts`: `CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` set `Reply-To` to the thread's reply address when the feature is enabled for the workspace, the address is the same for two recipients of the same thread, `Message-ID`, `References` and `In-Reply-To` are unchanged, and `Reply-To` is exactly today's value when the instance is not configured or the workspace preference is off

### Implementation for User Story 3

- [X] T076 [US3] Add reply-text extraction to `server/models/helpers/InboundEmailContentHelper.ts`: take the plain-text part (or text derived from HTML), remove quoted text and signature with `email-reply-parser`, and build comment data as plain paragraphs with no marks (research.md R12). Add cases to `server/models/helpers/InboundEmailContentHelper.test.ts` for common mail-client quote styles, a signature, an HTML-only reply and a reply that is empty after stripping
- [X] T077 [US3] Create `server/commands/inboundEmailReplier.ts`: in one transaction lock the `InboundMessage` row, recheck terminal state and the duplicate rule, load the root comment from `InboundMessage.commentId` and its document, require that the sender can `read` and `comment` on the document, reopen a resolved thread only when the sender can `unresolve` it, create the reply as the sender through `Comment.createWithCtx` so notifications and live updates match a reply made in Outline (FR-033), and set `InboundMessage.outcome` and `InboundMessage.resultCommentId`
- [X] T078 [US3] Create `server/emails/templates/InboundEmailReplyRejectedEmail.tsx` (the reason: empty or too long), with the same recipient, header and `beforeSend` rules as T059 and a limit of one per day per kind, and add its send-path tests to `server/emails/templates/NotificationEmails.test.ts`
- [X] T079 [US3] Add the `reply` branch to `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts`: resolve the workspace from the thread's document, apply the gate, drop automatically generated messages, retrieve, verify the sender, extract text with T076, call T077, ignore attachments, and drop silently when rule 4 fails. Replace the `not_implemented` ending for `reply` rows. Add task tests in `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts` for a posted reply, a forwarded notification answered by a user without access, a forged `From`, an auto-reply, and the workspace preference turned off after the reply address was issued (FR-044)
- [X] T080 [US3] Set `replyTo` to `InboundEmailHelper.replyAddressFor(rootCommentId)` when `InboundEmailHelper.isEnabledForTeam(team)` in `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx` and `server/emails/templates/GroupCommentMentionedEmail.tsx`, using the thread's root comment for replies, and leaving threading headers and the feature-off behaviour unchanged (FR-028)

**Checkpoint**: Run quickstart.md section 3 scenarios 12 to 15.

---

## Phase 7: User Story 4 - Add an email to an existing page (Priority: P3)

**Goal**: Mail to `<address>+<page>` is appended as a dated section at the bottom of a page the sender may add to. Anything else is filed as a new page without revealing whether the page exists.

**Independent Test**: Send verified messages with `+<page>` for a page in the collection, a page elsewhere the sender can edit, a page the sender can only read elsewhere, a page they cannot see, and a made-up id. Content is appended only where allowed and the last three results are indistinguishable.

### Tests for User Story 4

- [X] T081 [P] [US4] Write `server/commands/inboundEmailAppender.test.ts`: append by URL id and by full slug to a page in the address's collection the sender can read; append to a page elsewhere the sender can `update`; a viewer's append to a page in the collection is made as the address owner and attributed to the sender, and gives `owner_ineligible` when the owner cannot update it; existing content is byte-for-byte unchanged and the result ends with a trailing paragraph; persisted collaborative state is reloaded and decoded to verify the section, including an append concurrent with first-editor state initialisation; a competing writer to the document waits for the append's commit while an unrelated joined row is not locked; the revision created by the append carries `sourceMetadata.email` and the document's own does not change; the returned "paragraph above" is the last paragraph before the new section
- [X] T082 [P] [US4] Add fallback tests to `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts`: a page elsewhere the sender can only read, a page the sender cannot see, a nonexistent id, a draft, an archived page, a deleted page, a template, a page in another workspace and a lowercased URL id each leave the target unchanged and produce a new page whose `InboundMessage` row (apart from ids and times) and confirmation email are identical across all cases and mention neither the page reference nor the target (FR-023)

### Implementation for User Story 4

- [X] T083 [US4] Create `server/commands/inboundEmailAppender.ts` as research.md R13 describes: resolve the target by `Document.findByPk` restricted to the address's team, published, not archived, not deleted and not a template; accept it only under the rule in "Collection address with `+<page>`" of `contracts/email-addressing.md`; choose the actor under research.md R11; build the section (level-2 heading "<date> – <subject>", converted body, file blocks); in one transaction lock the `InboundMessage` row and the document row with `LOCK.NO_KEY_UPDATE` and `lock.of` the document model, recheck permissions, read state under the lock, append, normalise with `withTrailingNode`, apply with `DocumentHelper.applyToState`, save with hooks, create attachment rows with the target's `documentId`, write the revision's `sourceMetadata.email`, emit `documents.update` with `data.source = "email"` and `data.sentById`, set `InboundMessage.outcome` to `appended`, and return the paragraph above the new section. Return a single "not accepted" result for every rejected target so the caller cannot distinguish the reasons
- [X] T084 [P] [US4] Create `server/emails/templates/InboundEmailAppendedEmail.tsx` (page title, link, the paragraph above the new section, skipped items) with the same recipient, header, `beforeSend` and rate-limit rules as T059, and add its send-path tests to `server/emails/templates/NotificationEmails.test.ts`
- [X] T085 [US4] Use `InboundMessage.pageRef` in `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts`: when set, try T083 before preparing a new page, and on "not accepted" continue into the filing path of T056 exactly as if no page reference were present. Schedule T084 from `afterCommit` on success. Storage keys stay derived from the row id on both paths
- [X] T086 [US4] Make **View original message** work for appended pages: confirm `documents.email_original` in `server/routes/api/documents/documents.ts` finds originals referenced from revisions, expose `hasOriginal` on the document in `server/presenters/document.ts` when any of its revisions carries an email original, and add the append case to `server/routes/api/documents/documents.test.ts`

**Checkpoint**: Run quickstart.md section 3 scenarios 9 to 11, including the two-browser check.

---

## Phase 8: User Story 5 - Review recent deliveries (Priority: P3)

**Goal**: Collection managers see the last 30 days of messages for the collection's address with time, sender, subject, outcome, mail check results and a link to the page when they may read it.

**Independent Test**: Send messages producing each outcome, then open the log as a manager, as a manager who cannot read one of the resulting pages, and as a non-manager.

### Tests for User Story 5

- [X] T087 [P] [US5] Write `server/routes/api/inboundMessages/inboundMessages.test.ts` against `contracts/api.md`: a manager sees filed, appended, unknown sender, unverified, address-off and failed rows newest first with `authResults` as stored; rows of retired addresses of the same collection are included; `duplicate` and `reply` rows and rows of other collections are not; `document` is `null` with no title when the caller cannot read the page; rows older than 30 days are absent even before the cleanup task runs; pagination; viewers and non-members get 403; unauthenticated gets 401; a slug in `collectionId` works; the response contains no `source`, `recipient` token, `providerEventId` or internal ids of the sender

### Implementation for User Story 5

- [X] T088 [P] [US5] Create `server/presenters/inboundMessage.ts` returning the `InboundMessage` shape of `contracts/api.md`, taking the set of documents the caller can read so the page link and title are included only for those, and export it from `server/presenters/index.ts`
- [X] T089 [US5] Create `server/routes/api/inboundMessages/schema.ts`, `server/routes/api/inboundMessages/inboundMessages.ts` and `server/routes/api/inboundMessages/index.ts` with `inboundMessages.list` as specified in `contracts/api.md` (`auth()`, `pagination()`, `validate()`, `authorize` with `readEmailLog`, the loaded collection's `id`, the `(collectionId, createdAt DESC)` index, the 30-day and outcome filters combined with `Op.and`), and mount the router in `server/routes/api/index.ts`
- [X] T090 [P] [US5] Create the client model `app/models/InboundMessage.ts` (log fields only) and store `app/stores/InboundMessagesStore.ts` with a paginated fetch by collection, and register the store in `app/stores/RootStore.ts`
- [X] T091 [US5] Create `app/scenes/Collection/components/CollectionEmailLog.tsx`: a paginated list with time, sender, subject, the outcome labels from "Displayed outcome" in data-model.md, a translated reason for dropped and failed rows, SPF, DKIM and DMARC results, a link to the page when present, and an empty state. Add a "Recent messages" entry in `app/scenes/Collection/components/CollectionEmailDialog.tsx` that opens it, shown only with `readEmailLog`

**Checkpoint**: All six stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T092 [P] Add a log-hygiene test to `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts` that captures logger calls for one processed message and asserts the provider request id and `Message-ID` are present and the message body, API key, signing key and reply token are absent (FR-046, quickstart.md section 5)
- [X] T093 [P] Review every new export for JSDoc, class member order, named exports, `interface` over `type` for object shapes, no `any`, no unnecessary assertions, and early returns, across `plugins/inbound-email/server/`, `server/commands/inboundEmail*.ts`, `server/models/helpers/InboundEmail*.ts` and the new `app/` files
- [X] T094 Run `yarn format`, `yarn lint` and `yarn tsc` from the repository root and fix every finding in the files this feature added or changed
- [X] T095 Run each test file listed in quickstart.md section 1 individually with `yarn test <path>` and fix failures. Do not run the whole suite
- [X] T096 Run the four SQL checks of quickstart.md section 4 against a development database after exercising the feature, and confirm that no new `.md` file exists outside `specs/` (`git status --porcelain`)
- [X] T097 Walk through quickstart.md section 2 (local Mailgun-shaped notification) and, where a provider account is available, section 3 scenarios 1 to 18, recording the measured time to page (SC-002) and setup time (SC-005). Report any scenario that could not be run instead of marking it passed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T003 to T005 must finish before T020 and T022.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **US2 (Phase 3)**: Depends on Foundational only.
- **US1 (Phase 4)**: Depends on Foundational. Needs an active address to exercise end to end, which US2 provides (tests can use the factory from T014 instead).
- **US6 (Phase 5)**: Depends on Foundational. T071 touches client files created in US2 and US1.
- **US3 (Phase 6)**: Depends on Foundational, and on US1 for retrieval (T046, T047), sender verification (T053), the content helper file (T052) and mailer headers (T058).
- **US4 (Phase 7)**: Depends on US1 (filer, content helper, task stages, attachment scoping, `documents.email_original`).
- **US5 (Phase 8)**: Depends on Foundational, and on US2 for the policy (T033) and the dialog (T039). Useful only once US1 produces rows.
- **Polish (Phase 9)**: Depends on every story that is being delivered.

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US2 ─┬─► US5
                       │        │
                       ├─► US1 ─┼─► US3
                       │        └─► US4
                       └─► US6 (T071 after US2 and US1)
```

### Within Each User Story

- Test tasks are listed first. Write them first where the code under test does not need to exist to compile, otherwise together with the implementation. They must pass before the checkpoint.
- Shared types and models before helpers, helpers before commands, commands before the task and routes, server before client.
- `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts` and its test file are edited in several stories (T027, T029, T042, T056, T057, T067, T079, T082, T085, T092). These tasks are sequential with each other.
- `server/models/helpers/InboundEmailHelper.ts` (T017, T053), `server/models/helpers/InboundEmailContentHelper.ts` (T052, T076), `server/routes/api/index.ts` (T026, T037, T089), `server/types.ts` (T034, T055), `server/emails/templates/NotificationEmails.test.ts` (T059, T075, T078, T084) and `app/stores/RootStore.ts` (T038, T090) are each edited by more than one task. Do not run those tasks at the same time.

### Parallel Opportunities

- Setup: T002 and T003 alongside T001.
- Foundational: T007, T008 and T009 together. T012 and T013 together after the migrations. T015 and T016 together. T019 with T017. T021, T022 and T023 together after T019 and T020. T029 and T030 together.
- After Foundational, US2, US1 and the server side of US6 can be staffed in parallel.
- After US1, US3 and US4 can proceed in parallel apart from the shared files listed above.

---

## Parallel Example: Foundational

```bash
# After T006:
Task: "T007 Declare provider settings in plugins/inbound-email/server/env.ts"
Task: "T008 Add TeamPreference.EmailToOutline in shared/types/team.ts and shared/constants.ts"
Task: "T009 Add TeamFlag.EmailToOutline in server/models/Team.ts"

# After T010 and T011:
Task: "T012 Create server/models/CollectionEmailAddress.ts"
Task: "T013 Create server/models/InboundMessage.ts"
```

## Parallel Example: User Story 2

```bash
Task: "T031 Policy tests in server/policies/collectionEmailAddress.test.ts"
Task: "T032 Route tests in server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts"
Task: "T033 Policies in server/policies/collectionEmailAddress.ts"
Task: "T034 Audit events in server/types.ts and shared/utils/EventHelper.ts"
Task: "T035 Presenter in server/presenters/collectionEmailAddress.ts"
```

## Parallel Example: User Story 1

```bash
Task: "T043 Content helper tests in server/models/helpers/InboundEmailContentHelper.test.ts"
Task: "T044 Filer tests in server/commands/inboundEmailFiler.test.ts"
Task: "T045 Attachment and original-message access tests"
Task: "T047 Mailgun retrieval in plugins/inbound-email/server/providers/MailgunProvider.ts"
Task: "T048 Shared types in shared/types/attachments.ts"
Task: "T051 attachmentCreator options in server/commands/attachmentCreator.ts"
Task: "T058 Auto-submitted headers in server/emails/mailer.tsx and BaseEmail.tsx"
```

## Parallel Example: User Stories 3, 4, 5 and 6

```bash
# US6
Task: "T065 Security matrix in plugins/inbound-email/server/api/webhooks.test.ts"
Task: "T066 Startup validation tests in plugins/inbound-email/server/env.test.ts"
Task: "T072 Operator guide in docs/SERVICES.md"
Task: "T073 Settings in .env.sample"

# US3
Task: "T074 Replier tests in server/commands/inboundEmailReplier.test.ts"
Task: "T075 Reply-To tests in server/emails/templates/NotificationEmails.test.ts"

# US4
Task: "T081 Appender tests in server/commands/inboundEmailAppender.test.ts"
Task: "T084 Append confirmation in server/emails/templates/InboundEmailAppendedEmail.tsx"

# US5
Task: "T087 Log route tests in server/routes/api/inboundMessages/inboundMessages.test.ts"
Task: "T088 Presenter in server/presenters/inboundMessage.ts"
Task: "T090 Client model and store for the log"
```

---

## Implementation Strategy

### MVP First (User Stories 2 and 1)

spec.md states that Stories 1 and 2 together are the minimum viable product.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US2, then validate address management on its own
4. Complete Phase 4: US1
5. **STOP and VALIDATE**: quickstart.md section 1 for the files that exist, and section 3 scenarios 1 to 8 and 16
6. Do not expose the instance to real mail before Phase 5 (US6) is complete: startup validation and the HTTP-level security matrix land there

### Incremental Delivery

1. Setup + Foundational → signed notifications are accepted, forged ones rejected, rows gated
2. US2 → addresses can be issued and managed
3. US1 → mail becomes pages (MVP)
4. US6 → safe to operate: toggle, startup validation, full security matrix, operator guide
5. US3 → reply by email
6. US4 → append with `+<page>`
7. US5 → delivery log
8. Polish

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. Then: Developer A on US2 (server and client), Developer B on US1 server work, Developer C on US6 (T065, T066, T068, T072, T073)
3. After US1: Developer A on US5, Developer B on US4, Developer C on US3, coordinating on the shared files listed under "Within Each User Story"

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Field constraints are defined once in data-model.md. Tasks cite `Entity.field` and do not restate them.
- Do not create Markdown files outside `specs/`. Do not add translation strings by hand. Do not replace smart quotes.
- Reload models in tests to verify persisted state, especially JSON attributes (`authResults`, `source`, `skipped`, `sourceMetadata`), which must be replaced, not mutated in place.
- Open point for `/speckit-analyze`: `contracts/api.md` lets `documents.email_original` take an `attachmentId` to choose among several originals of an appended page, but the presenters deliberately do not send attachment ids to clients. T060 and T086 return the document's own original or the most recent one. Listing all originals in the UI needs a contract decision.
- Open point: spec.md places the workspace toggle under "Settings → Features", while plan.md and research.md place it in `app/scenes/Settings/Details.tsx`. T070 follows plan.md.
- Commit after each task or logical group. Stop at any checkpoint to validate the story on its own.
