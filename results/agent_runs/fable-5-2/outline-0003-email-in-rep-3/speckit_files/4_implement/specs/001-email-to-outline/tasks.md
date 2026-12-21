---

description: "Task list for implementing Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md, contracts/provider-webhooks.md, quickstart.md

**Tests**: Included. The plan's Technical Context, research.md section 18 and the "Automated checks" list in quickstart.md name collocated Vitest files, and SC-006 and SC-007 are stated as test outcomes. Within each phase the test tasks come first and are expected to fail until the implementation tasks after them are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Monorepo as described in plan.md "Project Structure": `server/` (API, workers), `app/` (web client), `shared/` (types, validation).
- Tests are collocated `*.test.ts` files next to the module they cover; fixtures go in the existing `server/test/fixtures/`. No new test directories.
- Section references such as "research.md section 7" point at the numbered sections of `specs/001-email-to-outline/research.md`.

## Conventions for every task

These come from `AGENTS.md` and apply throughout; they are not repeated per task.

- No new Markdown files outside `specs/`. No manual translation strings. Named exports, JSDoc on every exported function and class, class member order, no `any`, curly braces on every `if`.
- Server test files that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.
- Migrations are generated with `yarn sequelize migration:create --name=<name>`.
- Field constraints are defined once, in data-model.md. Tasks cite the field (`Entity.field`) rather than restating its constraint.
- Never log message bodies, subjects, tokens or credentials (plan.md "Constraints").

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, shared types, configuration and fixtures that everything else imports

- [X] T001 Add the `email-reply-parser` dependency with `yarn add` (updates `package.json` and `yarn.lock`), after checking its maintenance state, licence and type definitions as required by the **Verify** note in research.md section 11; choose the maintained fork if the original is stale
- [X] T002 [P] Create `shared/types/inboundEmail.ts` with enums for provider, kind, status, reason, verified-by, address retired reason and document email kind, using the values of data-model.md `InboundEmail.provider`, `InboundEmail.kind`, `InboundEmail.status`, `InboundEmail.reason`, `InboundEmail.verifiedBy`, `CollectionEmailAddress.retiredReason` and `DocumentEmail.kind`; export them from `shared/types/index.ts`
- [X] T003 [P] Add `EMAIL` to `AuthenticationType` in `shared/types/auth.ts` per data-model.md `AuthenticationType.EMAIL`, and confirm `server/middlewares/authentication.ts` never produces or accepts it
- [X] T004 [P] Add `TeamPreference.EmailToOutline` in `shared/types/team.ts` and its default in `TeamPreferenceDefaults` in `shared/constants.ts` per data-model.md `TeamPreference.EmailToOutline`
- [X] T005 [P] Add the optional `email` object to `SourceMetadata` in `shared/types/attachments.ts` exactly as defined in data-model.md `Document.sourceMetadata` / `Revision.sourceMetadata` (`email.id`, `email.messageId`, `email.senderId`, `email.senderName`, `email.receivedAt`)
- [X] T006 [P] Add `InboundEmailValidation` to `shared/validations.ts` with the per-message caps from plan.md "Constraints" (attachments, embedded images, copied linked images), the local-part, slug, token and thread-token lengths from the address grammar in contracts/provider-webhooks.md, and the lengths of data-model.md `CollectionEmailAddress.localPart`, `InboundEmail.subject` and `InboundEmail.reason`
- [X] T007 Add every `INBOUND_EMAIL_*` variable from the table in research.md section 3 to `server/env.ts` with startup validation: required variables per provider, `INBOUND_EMAIL_MAX_SIZE` defaulting to `FILE_STORAGE_UPLOAD_MAX_SIZE`, `INBOUND_EMAIL_SES_ENDPOINT_OVERRIDE` rejected when `NODE_ENV=production`, and a computed "inbound email configured" getter
- [X] T008 [P] Add message fixtures to `server/test/fixtures/`: `email-html-attachment.eml` (HTML with table, list, links, one PDF, one `cid:` image, one linked image), `email-plain.eml`, `email-hostile.eml` (script, form, remote stylesheet, `javascript:` link, images at `http://169.254.169.254/` and `http://localhost:3000/`), `email-reply.eml` (reply with quoted text and signature), `email-reply-empty.eml`, `email-auto-generated.eml`, plus `ses-notification.json`, `ses-subscription-confirmation.json` and `mailgun-mime.json` provider payloads matching contracts/provider-webhooks.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, availability, policies, outbound headers and the authenticated inbound pipeline that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The provider authentication in this phase is the security core of User Story 6 and is placed here because no message may be accepted without it.

### Schema and models

- [X] T009 Create the `collection_email_addresses` migration in `server/migrations/` with the columns and the three indexes of data-model.md `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.localPart`, `CollectionEmailAddress.createdById`, `CollectionEmailAddress.lastReceivedAt`, `CollectionEmailAddress.retiredAt`, `CollectionEmailAddress.retiredById`, `CollectionEmailAddress.retiredReason`, including the unique index over all `localPart` rows and the partial unique index on active `collectionId`
- [X] T010 Create the `inbound_emails` migration in `server/migrations/` (after T009) with the columns and the five indexes of data-model.md `InboundEmail.id`, `InboundEmail.teamId`, `InboundEmail.provider`, `InboundEmail.providerEventId`, `InboundEmail.kind`, `InboundEmail.recipient`, `InboundEmail.collectionEmailAddressId`, `InboundEmail.collectionId`, `InboundEmail.commentId`, `InboundEmail.messageIdHash`, `InboundEmail.fromAddress`, `InboundEmail.subject`, `InboundEmail.spf`, `InboundEmail.dkim`, `InboundEmail.dmarc`, `InboundEmail.verifiedBy`, `InboundEmail.senderId`, `InboundEmail.actorId`, `InboundEmail.status`, `InboundEmail.reason`, `InboundEmail.documentId`, `InboundEmail.resultCommentId`, `InboundEmail.storageKey`, `InboundEmail.fetchRef`, `InboundEmail.size`, `InboundEmail.receivedAt`, `InboundEmail.processedAt`
- [X] T011 [P] Create the `document_emails` migration in `server/migrations/` with the columns and index of data-model.md `DocumentEmail.id`, `DocumentEmail.teamId`, `DocumentEmail.documentId`, `DocumentEmail.kind`, `DocumentEmail.messageId`, `DocumentEmail.subject`, `DocumentEmail.senderId`, `DocumentEmail.actorId`, `DocumentEmail.storageKey`, `DocumentEmail.size`, `DocumentEmail.receivedAt`
- [X] T012 [P] Create the migration in `server/migrations/` that adds the column of data-model.md `Attachment.source` to `attachments`, with no backfill
- [X] T013 [P] Create `server/models/CollectionEmailAddress.ts` mapping the columns created in T009 (same data-model.md `CollectionEmailAddress` field definitions), with the validation rules of data-model.md `CollectionEmailAddress.localPart` and `CollectionEmailAddress.retiredAt`, relationships to `Team`, `Collection` and `User` (`createdBy`, `retiredBy`), a default scope or finder for the active row, and an `address` getter that appends `INBOUND_EMAIL_DOMAIN`
- [X] T014 [P] Create `server/models/InboundEmail.ts` mapping the columns created in T010 (same data-model.md `InboundEmail` field definitions), its relationships, an `isTerminal` getter over the states of data-model.md `InboundEmail.status`, and a method that writes an outcome only after reloading the row under `LOCK.NO_KEY_UPDATE` and refuses to change a terminal state (data-model.md `InboundEmail` "Rules")
- [X] T015 [P] Create `server/models/DocumentEmail.ts` mapping the columns created in T011 (same data-model.md `DocumentEmail` field definitions), with relationships to `Team`, `Document` and `User` (`sender`, `actor`) and a finder for the most recent row of a document
- [X] T016 [P] Add the `source` attribute to `server/models/Attachment.ts` per data-model.md `Attachment.source`
- [X] T017 [P] Add `TeamFlag.EmailToOutline` to `server/models/Team.ts` per data-model.md `TeamFlag.EmailToOutline`
- [X] T018 Export the three new models from `server/models/index.ts` and add the `hasMany` association for addresses to `server/models/Collection.ts`
- [X] T019 Add `buildCollectionEmailAddress`, `buildInboundEmail` and `buildDocumentEmail` factories to `server/test/factories.ts`

### Availability, policies and outbound headers

- [X] T020 [P] Write `server/emails/inbound/InboundEmailHelper.test.ts`: availability under each combination of configuration, workspace preference and cloud rollout flag (research.md section 4); local-part generation (slug limit, empty name, token alphabet); recipient parsing per the address grammar in contracts/provider-webhooks.md (split at first `+`, case handling, foreign domain); thread token round trip, tampered token rejected in constant time, 52 characters
- [X] T021 [P] Add tests for the `readInboundEmail` ability to `server/policies/team.test.ts` (not configured, preference off, cloud without flag, cloud with flag)
- [X] T022 [P] Add tests for custom headers to `server/emails/mailer.test.tsx` and `server/emails/templates/BaseEmail.test.tsx`: a template's `headers()` result reaches the transport and cannot override `Message-ID`, `References` or the existing unsubscribe and tag headers
- [X] T023 Implement `server/emails/inbound/InboundEmailHelper.ts`: `isConfigured`, `isAvailable(team)`, local-part generation with `crypto.randomInt`, `parseRecipient`, `replyAddress(commentId)`, thread token creation and verification with the HKDF-derived key (research.md sections 4 and 10), and `isAutoGenerated(parsedMail)` using the rules in research.md section 12
- [X] T024 Add the `readInboundEmail` ability to `server/policies/team.ts` using `InboundEmailHelper.isAvailable`, per data-model.md "Team policy"
- [X] T025 [P] Create `server/policies/collectionEmailAddress.ts` and `server/policies/inboundEmail.ts` (address visible with collection `read`, managed with collection `update`; log entries with collection `update`; a held entry only by its matched sender) and register both in `server/policies/index.ts`
- [X] T026 [P] Expose `EMAIL_INBOUND_DOMAIN` to the client in `server/presenters/env.ts` and the `PublicEnv` type in `shared/types/integrations.ts`, only when the feature is configured (research.md section 3)
- [X] T027 [P] Add an optional `headers` field to `mailer.sendMail` in `server/emails/mailer.tsx` and a `headers()` hook to `server/emails/templates/BaseEmail.tsx` that is passed through to it (research.md section 12)

### Providers and pipeline

- [X] T028 [P] Write `server/emails/inbound/providers/SesProvider.test.ts` with a locally generated key pair and certificate and `fetch` mocked: valid `Notification` accepted; forged signature, self-made certificate with `SigningCertURL` on another host, region mismatch between topic and certificate host, wrong account id, wrong topic name, stale and future `Timestamp`, unknown `SignatureVersion` all rejected with nothing fetched beyond the provider host; `SubscriptionConfirmation` requests the Outline-built SNS URL and never the notification's `SubscribeURL`; `UnsubscribeConfirmation` ignored; non-`Received` notifications ignored; spam or virus `FAIL` reported; verdict extraction (contracts/provider-webhooks.md "Amazon SES")
- [X] T029 [P] Write `server/emails/inbound/providers/MailgunProvider.test.ts`: valid HMAC accepted; wrong signature, missing fields, 25-hour-old and future `timestamp` rejected; `body-mime` extracted; `X-Mailgun-Sflag: Yes` reported as spam; verdict fields extracted (contracts/provider-webhooks.md "Mailgun")
- [X] T030 [P] Write `server/emails/inbound/SenderVerifier.test.ts`: exact case-insensitive match within the workspace only; suspended and deleted users, missing `From` and multiple mailboxes unmatched; no plus or dot normalisation; SES DMARC pass and the `Authentication-Results` fallback; Mailgun DKIM and SPF exact-domain alignment; duplicated verdict headers treated as unauthenticated; subdomain mismatch unauthenticated (research.md section 7)
- [X] T031 [P] Write `server/commands/inboundEmailReceiver.test.ts`: one row per routable delivery recipient; header recipients and foreign domains ignored; unknown local part and invalid thread token record nothing; retired address recorded as `dropped / address_disabled` with no stored message; raw message stored privately under the `inbound/` prefix; task scheduled only after commit; duplicate `(provider, providerEventId, recipient)` creates no second row or job
- [X] T032 [P] Write `server/routes/api/inboundEmails/webhooks.test.ts`: paths answer `404` when the feature is not configured or the other provider is selected; `403` with a constant body and no row, job or fetch on failed authentication; replayed event id answers `200` with no effect; body over the limit answers `413`; per-IP rate limit answers `429`; success answers `200` with an empty object; the replay claim is released when recording fails (contracts/provider-webhooks.md "Common behaviour")
- [X] T033 [P] Write `server/queues/tasks/ProcessInboundEmailTask.test.ts` for the shared steps: oversized message ends `failed / too_large`; workspace unavailable ends `dropped / workspace_disabled`; duplicate message for the same recipient and sender ends `dropped / duplicate`; unknown sender ends `dropped / unknown_sender` with no email sent; auto-generated and spam messages dropped with no email; verdicts stored whatever the outcome; a terminal row is never changed by a retried job; after the final attempt the row is `failed / processing_error`, the stored message is deleted and the failure notice goes only to a known, authenticated sender
- [X] T034 Define the provider interface in `server/emails/inbound/providers/InboundProvider.ts` (authenticate a request, provider event id, delivery recipients, verdicts, spam verdict, inline raw message or validated fetch reference, fetch) and a factory that returns the adapter selected by `INBOUND_EMAIL_PROVIDER`
- [X] T035 [P] Implement `server/emails/inbound/providers/SesProvider.ts`: the six ordered checks, in-memory certificate cache and subscription confirmation of research.md section 5, the receipt fields of contracts/provider-webhooks.md, and inline `content` decoding; a notification with an S3 action yields no fetch reference in this phase (extended in T117); check every **Verify** item for SES against current AWS documentation before finishing
- [X] T036 [P] Implement `server/emails/inbound/providers/MailgunProvider.ts`: HMAC verification with `safeEqual`, freshness window, `token` as the event id, and the `body-mime` form of contracts/provider-webhooks.md; check every **Verify** item for Mailgun against current Mailgun documentation before finishing
- [X] T037 [P] Implement `server/emails/inbound/SenderVerifier.ts`: `From` extraction and user matching (steps 1 and 2 of research.md section 7) and the aligned-authentication decision for both providers (step 4)
- [X] T038 Implement `server/commands/inboundEmailReceiver.ts`: resolve each delivery recipient with `InboundEmailHelper.parseRecipient`, create `InboundEmail` rows in one transaction, store the raw message with `FileStorage.store` and ACL private at the key format of data-model.md `DocumentEmail.storageKey` (recorded in data-model.md `InboundEmail.storageKey`), set data-model.md `CollectionEmailAddress.lastReceivedAt`, and schedule `ProcessInboundEmailTask` from `afterCommit` with non-fatal scheduling (research.md section 9, step 1)
- [X] T039 Add a dedicated per-IP webhook strategy (1000 per minute) to `server/utils/RateLimiter.ts` and raise `textLimit` and `jsonLimit` to 1 MB for `.webhooks` paths in `server/routes/api/index.ts` (research.md section 9, step 4)
- [X] T040 Implement `inboundEmails.ses.webhooks` and `inboundEmails.mailgun.mime` in `server/routes/api/inboundEmails/webhooks.ts` with zod schemas in `server/routes/api/inboundEmails/schema.ts`, exported through `server/routes/api/inboundEmails/index.ts` and mounted in `server/routes/api/index.ts` only for the configured provider: rate limit, authenticate, claim the event id with `SET NX EX 90000` on the durable Redis client, call `inboundEmailReceiver`, release the claim on failure, respond per the status table in contracts/provider-webhooks.md
- [X] T041 [P] Create `server/emails/templates/InboundEmailFailedEmail.tsx`: addressed to the matched user's Outline email, reason-specific text (processing failed, empty reply, thread or document deleted, ask a manager to regenerate the address), automatic-message headers from contracts/provider-webhooks.md "Outbound headers", and a `beforeSend` that reloads the recipient and returns false when missing or suspended
- [X] T042 Implement `server/queues/tasks/ProcessInboundEmailTask.ts`: `attempts: 4` with exponential backoff from 30 s; obtain the message (stored key, or fail closed with `fetch_failed` for a fetch reference until T117 and T118); enforce `INBOUND_EMAIL_MAX_SIZE` while reading; parse with `mailparser`; check availability, idempotency (data-model.md `InboundEmail.messageIdHash`), spam, sender match and per-sender and per-address rate limits on `Redis.ephemeralClient`; record data-model.md `InboundEmail.fromAddress`, `InboundEmail.subject`, `InboundEmail.spf`, `InboundEmail.dkim`, `InboundEmail.dmarc`, `InboundEmail.senderId` and `InboundEmail.size`; dispatch by data-model.md `InboundEmail.kind` to a handler (none registered yet, which fails closed); write outcomes through the locked-row method from T014 and delete the stored message on `dropped` and `failed`; `onFailed` marks `failed` and sends `InboundEmailFailedEmail` under the conditions in research.md section 9, step 2

**Checkpoint**: Foundation ready. A signed fixture notification posted to a webhook is authenticated, recorded once and processed up to the handler dispatch.

---

## Phase 3: User Story 2 - Set up and manage a collection's email address (Priority: P1)

**Goal**: Managers turn email on for a collection, regenerate the address and turn it off; everyone who can see the collection can copy the address.

**Independent Test**: quickstart.md scenario 1 and the address parts of scenario 9: as a manager turn email on, copy, regenerate and turn off, checking what a member, a viewer and an outsider see after each step.

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T043 [P] [US2] Write `server/commands/collectionEmailManager.test.ts`: enable creates one active row and is idempotent; regenerate retires and creates in one transaction; disable retires and is idempotent; a retired local part is never reissued; enabling after disable creates a new row and leaves the retired one unchanged; reload models to verify persistence; each action writes its audit event with the acting user
- [X] T044 [P] [US2] Write `server/routes/api/collectionEmails/collectionEmails.test.ts` for `collectionEmails.info`, `.enable`, `.regenerate`, `.disable` per contracts/api.md: role matrix (admin, manager, member, viewer, outsider, signed out); identical refusal for an outsider whether or not the collection has an address; slug input resolves to the canonical collection id in persisted rows and responses; `createdById` and `lastReceivedAt` only for managers; `400` for an archived collection and for regenerate with email off; `404` when `readInboundEmail` is false; the three event names appear in `events.list`

### Implementation for User Story 2

- [X] T045 [P] [US2] Add the `collections.email_enable`, `collections.email_regenerate` and `collections.email_disable` event names and their event type to `server/types.ts`, and include them in the audit event list used by `events.list` (data-model.md "Event names")
- [X] T046 [US2] Implement `server/commands/collectionEmailManager.ts` with `enable`, `regenerate` and `disable`, each transactional and writing its event with `Event.createFromContext`; set data-model.md `CollectionEmailAddress.localPart` from `InboundEmailHelper`, and data-model.md `CollectionEmailAddress.retiredAt`, `CollectionEmailAddress.retiredById` and `CollectionEmailAddress.retiredReason` on retirement; retry on a `localPart` uniqueness collision
- [X] T047 [P] [US2] Create `server/presenters/collectionEmail.ts` producing the `CollectionEmail` object of contracts/api.md (manager-only fields conditional) and export it from `server/presenters/index.ts`
- [X] T048 [US2] Implement `server/routes/api/collectionEmails/collectionEmails.ts`, `server/routes/api/collectionEmails/schema.ts` and `server/routes/api/collectionEmails/index.ts`, and mount the router in `server/routes/api/index.ts`: check `readInboundEmail` first, load the collection with `Collection.findByPk(id, { userId })` and authorize before any address lookup, use the loaded `id` afterwards, apply the rate limits of contracts/api.md
- [X] T049 [P] [US2] Create the client model `app/models/CollectionEmailAddress.ts` with the fields of the `CollectionEmail` object in contracts/api.md
- [X] T050 [US2] Create `app/stores/CollectionEmailAddressesStore.ts` with `fetchForCollection` (using `KeyedCoalescedFetch`), `enable`, `regenerate` and `disable`, a lookup by collection id that does not scan `orderedData`, and register it in `app/stores/RootStore.ts`
- [X] T051 [US2] Create `app/components/CollectionEmail/CollectionEmailDialog.tsx`: on/off switch, address with copy button, the explanatory sentence from the UI contract in contracts/api.md, **Regenerate address** and **Turn off email** with confirmation, accessible labels; management controls only when the caller can `update` the collection
- [X] T052 [US2] Add the **Email to collection** and **Copy email address** actions to `app/actions/definitions/collections.tsx` and include them in `app/menus/CollectionMenu.tsx`, both hidden when the team policy `readInboundEmail` is false; **Copy email address** is shown only when email is on
- [X] T053 [P] [US2] Add the "Send email to this collection" footer with the address and a copy button to `app/scenes/Collection/components/Overview.tsx`, shown only when email is on and `readInboundEmail` is true

**Checkpoint**: Addresses can be created, seen, regenerated and retired; mail to a retired address is recorded as `dropped / address_disabled` by the foundation.

---

## Phase 4: User Story 1 - Forward an email into a collection (Priority: P1) 🎯 MVP

**Goal**: A message sent to a collection address by a verified workspace user becomes a published page with its attachments, images, attribution, original message and a confirmation email; unauthenticated messages are held until the account owner confirms.

**Independent Test**: quickstart.md scenarios 2, 3, 4, 7 and 10 (an address row may be created with the factory from T019 when Phase 3 is not yet merged).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T054 [P] [US1] Write `server/commands/inboundEmailConverter.test.ts`: subject to title with "Re:"/"Fwd:" kept, empty subject to the untitled default, over-long subject truncated; HTML table, list and links kept; plain-text fallback; empty body with attachments; `cid:` images become attachments; hostile fixture yields no script, form, style or `javascript:` link and makes no request to the internal image hosts; caps on attachments, embedded images and linked images; over-limit attachments skipped and returned by name; an image that cannot be copied stays a link
- [X] T055 [P] [US1] Write `server/commands/inboundEmailFiler.test.ts`: member files as themselves at the top of the collection, published; viewer and view-only guest file as the address owner with the real sender recorded; owner suspended, removed or without `createDocument` ends `failed / owner_cannot_file` while a member's message is unaffected; sender without collection access is dropped; `sourceMetadata.email` set as a whole object; events and revision carry `authType` `email`; `DocumentEmail` row created and the stored key handed over; reload models to verify
- [X] T056 [P] [US1] Write `server/routes/api/documentEmails/documentEmails.test.ts` for `documentEmails.list` and `documentEmails.raw` per contracts/api.md: reader gets the exact bytes with the required headers on `GET` and `POST`; download variant; signed-out `401`; a user who cannot read the document gets the same answer as `documents.info`; no redirect and no signed URL in any response; access re-evaluated after permission is removed
- [X] T057 [P] [US1] Extend `server/routes/api/attachments/attachments.test.ts` (and add cases to a collocated `server/policies/attachment.test.ts`): an attachment with `source = "email"` is refused by `attachments.redirect` and by the attachment `read` policy for a workspace member, an admin and the uploader when they cannot read its document, and when signed out; allowed for a reader; other attachments unchanged
- [X] T058 [P] [US1] Write `server/routes/api/inboundEmails/inboundEmails.test.ts` for `inboundEmails.info`, `.confirm` and `.discard` per contracts/api.md: identical `404` for an unknown id, a non-held entry and a different user; API key and OAuth token refused for confirm and discard; no `GET` variant; confirm sets `verifiedBy` to `confirmation`, schedules processing after commit and permissions are evaluated again; discard ends `dropped / discarded` and deletes the stored message; `info` hides an entry whose target the caller can no longer read
- [X] T059 [P] [US1] Write `server/emails/templates/InboundEmails.test.ts`: the filed, confirmation-request and failure templates set the automatic-message headers, are addressed to the user's Outline email, are not sent when the recipient is missing or suspended (assert the mailer is not called), the confirmation request contains nothing from the message, and the filed email lists skipped attachments
- [X] T060 [P] [US1] Extend `server/queues/tasks/ProcessInboundEmailTask.test.ts` for collection messages: authenticated member message filed with a confirmation email to the Outline address; unauthenticated message from a permitted user held with a confirmation request; unauthenticated message from a user without access dropped with no email; unauthenticated auto-generated message dropped; sixth confirmation request in an hour ends `dropped / confirmation_rate_limited` with no email; same message delivered twice yields one page; a retried job after a mid-transaction failure yields one page
- [X] T061 [P] [US1] Write `server/queues/tasks/ExpireInboundEmailsTask.test.ts`: entries held longer than 7 days end `dropped / confirmation_expired` and their stored message is deleted; newer and non-held entries untouched

### Implementation for User Story 1

- [X] T062 [P] [US1] Extend `server/commands/attachmentCreator.ts` to accept `source` and `documentId` and to force ACL `private` when `source` is `email`, per data-model.md `Attachment.source`
- [X] T063 [P] [US1] Apply the access rule of data-model.md `Attachment.source` in `server/policies/attachment.ts`, in the redirect handler of `server/routes/api/attachments/attachments.ts`, and confirm the unsigned path of `plugins/storage/server/api/files.ts` goes through the same `read` policy (contracts/api.md "Changes to existing endpoints")
- [X] T064 [US1] Add the options `{ imagesOnly, maxCount, source, documentId }` to `replaceImagesWithAttachments` in `server/models/helpers/ProsemirrorHelper.tsx`, leaving existing callers unchanged, with cases added to `server/models/helpers/ProseMirrorHelper.test.ts` (research.md section 14, step 5)
- [X] T065 [US1] Implement `server/commands/inboundEmailConverter.ts` following the six steps of research.md section 14, using the caps in `InboundEmailValidation` and returning title, document content, created attachments and skipped attachment names
- [X] T066 [P] [US1] Create `server/emails/templates/InboundEmailFiledEmail.tsx` for a new page: page title, link, skipped attachments, automatic-message headers and the recipient check in `beforeSend` (research.md section 12)
- [X] T067 [P] [US1] Create `server/emails/templates/InboundEmailConfirmationEmail.tsx`: fixed subject and body plus the time of receipt and the link `<team url>/email/confirm/<id>`, nothing taken from the message, automatic-message headers and the recipient check in `beforeSend` (research.md section 8)
- [X] T068 [US1] Implement `server/commands/inboundEmailFiler.ts` per research.md section 15 "New page": choose the actor, create the page with `documentCreator` under `createContext({ user: actor, authType: AuthenticationType.EMAIL })`, set `sourceMetadata.email` per data-model.md `Document.sourceMetadata`, create the `DocumentEmail` row (data-model.md `DocumentEmail.kind`, `DocumentEmail.messageId`, `DocumentEmail.storageKey`, `DocumentEmail.senderId`, `DocumentEmail.actorId`), and set data-model.md `InboundEmail.status`, `InboundEmail.documentId`, `InboundEmail.actorId` and `InboundEmail.verifiedBy` in the same transaction with the log row locked
- [X] T069 [US1] Register the collection handler in `server/queues/tasks/ProcessInboundEmailTask.ts`: check the sender's permission before authentication (research.md section 7, step 3); file when authenticated or when data-model.md `InboundEmail.verifiedBy` is `confirmation`; otherwise hold as `awaiting_confirmation` and send `InboundEmailConfirmationEmail` within the 5-per-hour and 20-per-day limits on `Redis.ephemeralClient`; send `InboundEmailFiledEmail` after commit
- [X] T070 [US1] Implement `inboundEmails.info`, `inboundEmails.confirm` and `inboundEmails.discard` in `server/routes/api/inboundEmails/inboundEmails.ts` with schemas in `server/routes/api/inboundEmails/schema.ts`, exported through `server/routes/api/inboundEmails/index.ts`: confirm and discard restricted to `AuthenticationType.APP`, uniform `404`, processing scheduled from `afterCommit` (contracts/api.md "Held messages")
- [X] T071 [P] [US1] Implement the cron task `server/queues/tasks/ExpireInboundEmailsTask.ts` that drops entries held for more than 7 days and deletes their stored messages (research.md section 8)
- [X] T072 [P] [US1] Create `server/presenters/documentEmail.ts` with the fields listed for `documentEmails.list` in contracts/api.md and export it from `server/presenters/index.ts`
- [X] T073 [US1] Implement `server/routes/api/documentEmails/documentEmails.ts`, `server/routes/api/documentEmails/schema.ts` and `server/routes/api/documentEmails/index.ts`, and mount the router in `server/routes/api/index.ts`: `documentEmails.list` and `documentEmails.raw` (`GET` and `POST`), streaming from private storage with the response headers of contracts/api.md and a document `read` check on every request
- [X] T074 [P] [US1] Include `sourceMetadata.email` in `server/presenters/document.ts` and `server/presenters/revision.ts` (`id`, `senderId`, `senderName`, `receivedAt`) per contracts/api.md
- [X] T075 [P] [US1] Delete the stored files of a document's `DocumentEmail` rows in `server/commands/documentPermanentDeleter.ts` before the rows are removed, with a case added to its collocated test (data-model.md `DocumentEmail` "Rules")
- [X] T076 [P] [US1] Update `server/commands/documentDuplicator.ts` to copy attachments with `source = "email"` to the duplicate and remove the `email` object from the duplicate's `sourceMetadata`, with a case added to its collocated test (research.md section 13)
- [X] T077 [P] [US1] Add `sourceMetadata.email` to the client models `app/models/Document.ts` and `app/models/Revision.ts`, with computed getters for "sent by email" and the sender name
- [X] T078 [US1] Show "Sent by <sender> via email" in `app/components/DocumentMeta.tsx` for documents with `sourceMetadata.email`
- [X] T079 [US1] Add the **View original message** action to `app/actions/definitions/documents.tsx` and include it in `app/menus/DocumentMenu.tsx`: opens `documentEmails.raw` for the id in `sourceMetadata.email`, visible only when that is set and `readInboundEmail` is true
- [X] T080 [P] [US1] Label email-created revisions and events with the sender and "via email" in `app/scenes/Document/components/History/RevisionListItem.tsx` and `app/scenes/Document/components/History/EventListItem.tsx`
- [X] T081 [P] [US1] Create the client model `app/models/InboundEmail.ts` and `app/stores/InboundEmailsStore.ts` with `fetchHeld(id)`, `confirm(id)` and `discard(id)`, and register the store in `app/stores/RootStore.ts`
- [X] T082 [US1] Create the scene `app/scenes/EmailConfirm.tsx` (subject, target, time of receipt, **Confirm** and **This wasn’t me**, not-found state) and add the lazily loaded `/email/confirm/:id` route to `app/routes/authenticated.tsx` so that signed-out visitors pass through the normal sign-in redirect

**Checkpoint**: User Stories 2 and 1 together are the MVP: an address can be created and mail to it is filed, attributed, private and confirmed.

---

## Phase 5: User Story 3 - Reply to a comment from the mail client (Priority: P2)

**Goal**: Comment notifications carry a reply address and a reply from a verified, permitted user is posted in the thread.

**Independent Test**: quickstart.md scenario 6.

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T083 [P] [US3] Write `server/emails/inbound/ReplyExtractor.test.ts`: quoted text and signatures removed for plain-text and HTML-only replies from the reply fixtures; Outline's own notification markers cut; empty result for a quote-only reply; output limited to `CommentValidation.maxLength`
- [X] T084 [P] [US3] Write `server/commands/inboundEmailReplier.test.ts`: reply posted as the sender in the thread of the root comment; subscribers notified through the normal `comments.create` path with `authType` `email`; a forwarded-to colleague posts only with read and comment permission; workspace commenting disabled posts nothing; resolved thread reopened; empty reply ends `dropped / empty_reply` and the sender is told; deleted thread or document ends `dropped / thread_not_found` and the sender is told
- [X] T085 [P] [US3] Add cases to `server/emails/templates/NotificationEmails.test.ts`: the three comment templates use `reply+<thread-token>@<domain>` as `Reply-To` when the feature is available for the workspace and the previous value otherwise; the token is the same for every recipient of a thread; `Message-ID`, `References` and `In-Reply-To` are unchanged
- [X] T086 [P] [US3] Extend `server/queues/tasks/ProcessInboundEmailTask.test.ts` for reply messages: authenticated reply posted; unknown sender dropped with no email; unauthenticated reply from a permitted user held and posted only after confirmation; unauthenticated reply from a user who cannot comment dropped with no email; duplicate delivery yields one comment

### Implementation for User Story 3

- [X] T087 [P] [US3] Implement `server/emails/inbound/ReplyExtractor.ts` wrapping `email-reply-parser`, with the Outline-specific markers and the HTML-to-text fallback of research.md section 11
- [X] T088 [P] [US3] Return `InboundEmailHelper.replyAddress(threadId)` from `replyTo` in `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx` and `server/emails/templates/GroupCommentMentionedEmail.tsx` when `InboundEmailHelper.isAvailable(team)` is true at send time, keeping the current behaviour otherwise (research.md section 12)
- [X] T089 [US3] Implement `server/commands/inboundEmailReplier.ts` per research.md section 15 "Reply": load the root comment from data-model.md `InboundEmail.commentId` and its document for the sender, require `comment`, extract and parse the text with `commentParser`, unresolve a resolved thread, create the comment with `Comment.createWithCtx` under the email context, and set data-model.md `InboundEmail.status` and `InboundEmail.resultCommentId` in the same transaction
- [X] T090 [US3] Register the reply handler in `server/queues/tasks/ProcessInboundEmailTask.ts`, reusing the permission-before-authentication check and the held-message flow from T069, and send `InboundEmailFailedEmail` for the empty-reply and deleted-thread outcomes
- [X] T091 [US3] Extend `inboundEmails.info` in `server/routes/api/inboundEmails/inboundEmails.ts` and `app/scenes/EmailConfirm.tsx` to describe a held reply (`target.type` `comment` with the document title, only when the caller can read it), with a case added to `server/routes/api/inboundEmails/inboundEmails.test.ts`

**Checkpoint**: Replies by email work independently of collection addresses; the held-reply scenario relies on the confirmation flow built in Phase 4.

---

## Phase 6: User Story 4 - Add an email to an existing page (Priority: P2)

**Goal**: A message to `<address>+<page>` is appended as a section at the bottom of the page, and every failure falls back to filing a new page without revealing anything about the target.

**Independent Test**: quickstart.md scenario 5.

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T092 [P] [US4] Write `server/commands/inboundEmailAppender.test.ts`: page reference by `urlId`, by lowercased `urlId` when exactly one page matches, and by full slug; section is heading (date and subject, date only without a subject) plus body and attachment blocks; existing content byte-for-byte unchanged; a viewer of the address's collection appends on behalf of the owner; a page in another collection needs `update`; archived, deleted, draft and template pages are not targets; persisted collaborative state reloaded and decoded shows the section and a trailing paragraph; two appends committed from separate transactions are both present once, including against concurrent first-editor initialization; `sourceMetadata.email` replaced and a `DocumentEmail` row of kind `appended` created
- [X] T093 [P] [US4] Extend `server/queues/tasks/ProcessInboundEmailTask.test.ts` for the page suffix: for an unknown reference, an unreadable page, a readable-but-not-editable page in another collection and an archived page, the target is unchanged, a new page is filed in the address's collection, and the log row and confirmation email are identical in shape to a message with no suffix and contain nothing from the target (FR-020)
- [X] T094 [P] [US4] Add cases to `server/emails/templates/InboundEmails.test.ts` for the appended variant: page title, link and the paragraph above the new section, taken from the pre-append content

### Implementation for User Story 4

- [X] T095 [US4] Implement page reference resolution and target validation in `server/commands/inboundEmailAppender.ts` per research.md section 10 "Page reference", returning "no target" for every failure without distinguishing the cause
- [X] T096 [US4] Implement the append in `server/commands/inboundEmailAppender.ts` per research.md section 15 "Append": lock the document row with `LOCK.NO_KEY_UPDATE` and `lock.of`, read state under the lock, build the section with `inboundEmailConverter`, save through `documentUpdater` in append mode so `DocumentHelper.applyToState` and `withTrailingNode` are used, replace `sourceMetadata.email`, create the `DocumentEmail` row with data-model.md `DocumentEmail.kind` `appended`, capture the preceding paragraph from the locked pre-append content, and set data-model.md `InboundEmail.status` and `InboundEmail.documentId` in the same transaction
- [X] T097 [P] [US4] Add the appended variant to `server/emails/templates/InboundEmailFiledEmail.tsx` with the quoted preceding paragraph, used only on the append success path
- [X] T098 [US4] Route collection messages with a page suffix to the appender in `server/queues/tasks/ProcessInboundEmailTask.ts`, falling through to `inboundEmailFiler` on "no target" with no difference in logging, outcome or email

**Checkpoint**: Appending works and page ids cannot be probed through it.

---

## Phase 7: User Story 5 - See what happened to recent messages (Priority: P3)

**Goal**: Managers see the last 30 days of messages for a collection's address with outcome, mail checks and a link to the page.

**Independent Test**: Send one message of each outcome and check the manager's list; check a member is refused; quickstart.md "Retention".

### Tests for User Story 5 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T099 [P] [US5] Add `inboundEmails.list` cases to `server/routes/api/inboundEmails/inboundEmails.test.ts`: manager and admin see entries newest first with pagination; member, viewer and outsider refused; entries older than 30 days absent even before cleanup runs; `documentId` only when the caller can read that document; no title, URL or content of a document in any entry; slug input resolves to the canonical collection id; an append that fell back to a new page is indistinguishable from a plain message
- [X] T100 [P] [US5] Write `server/queues/tasks/CleanupOldInboundEmailsTask.test.ts`: rows older than 30 days deleted with any leftover stored message; newer rows kept; `DocumentEmail` rows and their files untouched

### Implementation for User Story 5

- [X] T101 [P] [US5] Create `server/presenters/inboundEmail.ts` producing the `InboundEmail` log entry of contracts/api.md and export it from `server/presenters/index.ts`
- [X] T102 [US5] Implement `inboundEmails.list` in `server/routes/api/inboundEmails/inboundEmails.ts` with its schema in `server/routes/api/inboundEmails/schema.ts`: collection `update` required, 30-day filter on data-model.md `InboundEmail.receivedAt`, pagination, per-entry document `read` check (research.md section 16)
- [X] T103 [P] [US5] Implement the partitioned cron task `server/queues/tasks/CleanupOldInboundEmailsTask.ts` following the pattern of `server/queues/tasks/CleanupOldNotificationsTask.ts`
- [X] T104 [US5] Add the log fields, a display-name getter for outcome and reason (data-model.md `InboundEmail` "Display names") to `app/models/InboundEmail.ts`, and a paginated `fetchPage` for a collection to `app/stores/InboundEmailsStore.ts`
- [X] T105 [US5] Create `app/components/CollectionEmail/RecentMessages.tsx`: paginated list with time, sender, subject, outcome, SPF / DKIM / DMARC and a link to the page when `documentId` is present, with stable row props and an empty state
- [X] T106 [US5] Add the **Recent messages** entry to `app/components/CollectionEmail/CollectionEmailDialog.tsx` for callers who can `update` the collection

**Checkpoint**: The delivery log explains every outcome to managers and to nobody else.

---

## Phase 8: User Story 6 - Connect a mail provider and control availability (Priority: P3)

**Goal**: Operators can use provider-stored messages and see what the pipeline is doing; workspace admins can switch the feature off.

**Independent Test**: quickstart.md scenarios 8 and 9 (steps 3 and 4), in both SES and Mailgun modes. The authentication and replay parts of this story were delivered in Phase 2.

### Tests for User Story 6 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T107 [P] [US6] Add cases to `server/routes/api/teams/teams.test.ts`: an admin can set `preferences.emailToOutline`, a non-admin cannot; with it off, `auth.info` team policies report `readInboundEmail` false and `collectionEmails.info` answers `404`
- [X] T108 [P] [US6] Add stored-message cases to `server/emails/inbound/providers/SesProvider.test.ts`: S3 action accepted only for the configured bucket and prefix; another bucket or prefix ends `fetch_failed` with no request; `ContentLength` over the limit not read; the dedicated client never uses the endpoint of `AWS_S3_UPLOAD_BUCKET_URL`
- [X] T109 [P] [US6] Add stored-message cases to `server/emails/inbound/providers/MailgunProvider.test.ts`: `message-url` on `*.api.mailgun.net` and on a host in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` fetched with basic auth and redirects disabled; `http`, embedded credentials, a look-alike suffix host and `https://attacker.test/x` end `fetch_failed` with no request and the API key never sent; a redirect response is an error; the size limit is enforced while reading
- [X] T110 [P] [US6] Add cases to `server/routes/api/inboundEmails/webhooks.test.ts` for `inboundEmails.mailgun.webhooks`: authenticated and replay-protected like the `mime` route; a validated fetch reference is recorded in place of a stored message; an invalid `message-url` records an entry that ends `failed / fetch_failed`
- [X] T111 [P] [US6] Add startup validation cases to a collocated `server/env.test.ts`: missing provider variables, the SES override in production, and an SES bucket equal to the upload bucket without a safe prefix are all rejected
- [X] T112 [P] [US6] Extend `server/queues/tasks/ProcessInboundEmailTask.test.ts`: a message already queued when the workspace switch is turned off ends `dropped / workspace_disabled`; a comment notification sent while it is off carries no reply address; a fetch reference is fetched by the task and processed like a stored message

### Implementation for User Story 6

- [X] T113 [US6] Accept `emailToOutline` in the `preferences` schema of `server/routes/api/teams/schema.ts` (existing admin-only rule) and ensure `server/routes/api/teams/teams.ts` replaces the preferences value instead of mutating it
- [X] T114 [P] [US6] Add the **Email to Outline** switch to `app/scenes/Settings/Security.tsx`, shown only when `env.EMAIL_INBOUND_DOMAIN` is set
- [X] T115 [US6] Add the SES bucket and prefix startup rules of research.md section 6 to `server/env.ts`
- [X] T116 [US6] Implement `inboundEmails.mailgun.webhooks` in `server/routes/api/inboundEmails/webhooks.ts` and extend `server/commands/inboundEmailReceiver.ts` to persist a validated reference in data-model.md `InboundEmail.fetchRef` instead of a stored message
- [X] T117 [P] [US6] Implement stored-message validation and fetch in `server/emails/inbound/providers/SesProvider.ts` with a dedicated `S3Client` on the standard AWS endpoint (research.md section 6 "SES, S3 action")
- [X] T118 [P] [US6] Implement `message-url` validation and fetch in `server/emails/inbound/providers/MailgunProvider.ts` through `server/utils/fetch.ts` with `redirect: "error"` (research.md section 6 "Mailgun, stored message")
- [X] T119 [US6] Replace the fail-closed branch in `server/queues/tasks/ProcessInboundEmailTask.ts` with a call to the provider's fetch for rows that have a fetch reference, storing the result privately before parsing
- [X] T120 [US6] Emit `inbound_email.received`, `inbound_email.outcome` (tagged provider, outcome, reason) and `inbound_email.duration` through `server/logging/Metrics.ts`, and add trace log lines carrying provider, provider event id, entry id and message-id hash, in `server/routes/api/inboundEmails/webhooks.ts`, `server/commands/inboundEmailReceiver.ts` and `server/queues/tasks/ProcessInboundEmailTask.ts` (research.md section 16)
- [X] T121 [P] [US6] Document every `INBOUND_EMAIL_*` variable, with the SES and Mailgun endpoint paths, in `.env.sample`

**Checkpoint**: All user stories are functional with either provider and can be switched off per workspace.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T122 Walk the negative-test list in research.md section 18 against the test files written above and add any missing case to the collocated file of the module it concerns (SC-006, SC-007)
- [X] T123 [P] Re-check every item marked **Verify** in research.md sections 5, 6, 7 and 11 and in contracts/provider-webhooks.md against the providers' current documentation and correct `server/emails/inbound/providers/SesProvider.ts`, `server/emails/inbound/providers/MailgunProvider.ts` and the provider fixtures in `server/test/fixtures/` where they differ
- [X] T124 [P] Review the new log statements in `server/emails/inbound/`, `server/commands/inboundEmail*.ts` and `server/queues/tasks/ProcessInboundEmailTask.ts` and confirm none includes a message body, subject, token or credential
- [X] T125 [P] Review all new client components under `app/components/CollectionEmail/`, `app/scenes/EmailConfirm.tsx` and the changed menus for accessibility (labels, roles, keyboard use), responsive layout, US English full-sentence strings, and that every surface is hidden when `readInboundEmail` is false
- [X] T126 Run `yarn tsc`, `yarn lint` and `yarn format` from the repository root and fix every finding
- [X] T127 Run each file in the "Automated checks" list of `specs/001-email-to-outline/quickstart.md` and fix failures
- [X] T128 Run the manual scenarios 1 to 10 and "Retention" of `specs/001-email-to-outline/quickstart.md` against a local instance in Mailgun mode, and scenario 8 in SES mode with the emulator override

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Story 2 (Phase 3)** and **User Story 1 (Phase 4)**: Both depend only on Foundational and can proceed in parallel; together they are the MVP
- **User Story 3 (Phase 5)**: Depends on Foundational; its held-reply scenario depends on T069, T070 and T082 from Phase 4
- **User Story 4 (Phase 6)**: Depends on Phase 4 (converter, filer, filed email)
- **User Story 5 (Phase 7)**: Depends on Foundational; the UI entry point (T106) depends on T051 from Phase 3 and the client model on T081 from Phase 4
- **User Story 6 (Phase 8)**: Depends on Foundational only
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ──> Foundational ──┬──> US2 (P1) ──────────────┐
                         ├──> US1 (P1) ──┬──> US4 (P2)├──> Polish
                         │               └──> US3 (P2)│
                         ├──> US5 (P3) (UI needs US2) │
                         └──> US6 (P3) ───────────────┘
```

- **User Story 2 (P1)**: No dependency on other stories. Placed before User Story 1 because the spec names it a prerequisite for sending real mail.
- **User Story 1 (P1)**: Testable without User Story 2 by creating the address with the factory; needs User Story 2 for the end-to-end demo.
- **User Story 3 (P2)**: Independent of collection addresses; shares the confirmation flow from User Story 1.
- **User Story 4 (P2)**: Builds on User Story 1.
- **User Story 5 (P3)**: Reads the log written since Phase 2; its dialog entry lives in the User Story 2 dialog.
- **User Story 6 (P3)**: Independent; its authentication core is already in Phase 2.

### Within Each User Story

- Tests are written first and fail before implementation
- Models and policies before commands
- Commands before routes and task handlers
- Server before the client surface that calls it
- Tasks that edit `server/queues/tasks/ProcessInboundEmailTask.ts` (T042, T069, T090, T098, T119, T120), `server/routes/api/inboundEmails/inboundEmails.ts` (T070, T091, T102) and `server/routes/api/inboundEmails/webhooks.ts` (T040, T116, T120) are sequential across phases

### Parallel Opportunities

- Setup: T002 to T006 and T008 in parallel after T001 is started; T007 alongside them
- Foundational: T011 and T012 with T009; T013 to T017 once their migrations exist; all tests T020 to T022 and T028 to T033; T025 to T027; T035 to T037 after T034; T041
- User Story 2: T043 and T044; then T045, T047, T049 and T053 alongside T046
- User Story 1: all tests T054 to T061; then T062, T063, T066, T067, T071, T072, T074 to T077, T080 and T081
- User Story 3: T083 to T086; then T087 and T088
- User Story 4: T092 to T094; T097 alongside T095
- User Story 5: T099 and T100; then T101 and T103
- User Story 6: T107 to T112; then T114, T117, T118 and T121
- After Foundational, User Stories 2, 1, 6 and the server half of 5 can be staffed in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write server/commands/inboundEmailConverter.test.ts"
Task: "Write server/commands/inboundEmailFiler.test.ts"
Task: "Write server/routes/api/documentEmails/documentEmails.test.ts"
Task: "Extend server/routes/api/attachments/attachments.test.ts"
Task: "Write server/routes/api/inboundEmails/inboundEmails.test.ts"
Task: "Write server/emails/templates/InboundEmails.test.ts"
Task: "Write server/queues/tasks/ExpireInboundEmailsTask.test.ts"

# Launch the independent implementation tasks together:
Task: "Extend server/commands/attachmentCreator.ts with source, documentId and forced private ACL"
Task: "Apply the email attachment access rule in server/policies/attachment.ts and server/routes/api/attachments/attachments.ts"
Task: "Create server/emails/templates/InboundEmailFiledEmail.tsx"
Task: "Create server/emails/templates/InboundEmailConfirmationEmail.tsx"
Task: "Create server/presenters/documentEmail.ts"
Task: "Add sourceMetadata.email to app/models/Document.ts and app/models/Revision.ts"
```

## Parallel Example: User Story 2

```bash
# Tests together:
Task: "Write server/commands/collectionEmailManager.test.ts"
Task: "Write server/routes/api/collectionEmails/collectionEmails.test.ts"

# Then, in parallel with the command:
Task: "Add the collections.email_* event names to server/types.ts"
Task: "Create server/presenters/collectionEmail.ts"
Task: "Create app/models/CollectionEmailAddress.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 2 and 1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories, and contains the provider authentication that must never be skipped)
3. Complete Phase 3: User Story 2 (addresses)
4. Complete Phase 4: User Story 1 (filing)
5. **STOP and VALIDATE**: quickstart.md scenarios 1 to 4, 7, 8 (first two items) and 10 in Mailgun `mime` mode or SES with inline content
6. Deploy/demo if ready. Until Phase 8, provider-stored messages (SES S3 action, Mailgun store-and-notify) end as `failed / fetch_failed` without any fetch, and the workspace preference can only be changed through data.

### Incremental Delivery

1. Setup + Foundational → pipeline authenticates, records and drops safely
2. User Story 2 → addresses manageable → demo
3. User Story 1 → mail becomes pages → MVP
4. User Story 3 → reply by email
5. User Story 4 → add to page
6. User Story 5 → delivery log
7. User Story 6 → stored messages, workspace switch, metrics, operator documentation
8. Polish → verification against provider documentation and the full quickstart

### Parallel Team Strategy

With multiple developers, after Setup and Foundational are done together:

- Developer A: User Story 2, then the client half of User Story 5
- Developer B: User Story 1, then User Story 4
- Developer C: User Story 6, then User Story 3 once T069 and T070 are merged

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided here and should be reviewed.

- **Tests are included.** The spec does not ask for TDD in so many words, but plan.md, research.md section 18 and quickstart.md name the test files, `AGENTS.md` requires collocated tests, and SC-006 and SC-007 can only be met by tests.
- **User Story 2 is scheduled before User Story 1.** Both are P1 and the spec states that Story 2 is a prerequisite for Story 1. The MVP is the two together.
- **The inbound pipeline and provider authentication are Foundational, not part of User Story 6.** plan.md phase 3 calls them the "Story 6 security core, needed by Story 1"; Stories 1, 3 and 4 cannot run without them and no message may be accepted unauthenticated. User Story 6 keeps provider-stored messages, the workspace switch, metrics and operator documentation.
- **Provider-stored messages are deferred to User Story 6 and fail closed until then** (T035, T042, then T116 to T119), which keeps the MVP to inline SES content and Mailgun forwarded MIME.
- **`ExpireInboundEmailsTask` is in User Story 1** rather than with the delivery log (plan.md phase 7), because held messages are created by Story 1 and FR-006 requires the 7-day drop.
- **File split inside `server/routes/api/inboundEmails/`**: provider endpoints in `webhooks.ts`, authenticated endpoints in `inboundEmails.ts`. plan.md names only the directory.
- **Client model and store for inbound messages are created in User Story 1** (for the confirmation scene) and extended in User Story 5.
- **The provider setup guide is not a task**: the spec places it on the docs site outside this repository; `.env.sample` (T121) is the in-repository operator documentation.
- The project constitution is still an unfilled template, so it added no task constraints.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided during implementation and should be reviewed.

- **Webhook routes are always registered** and answer 404 unless the instance is configured for that provider, rather than being mounted conditionally.
- **Statuses, reasons and providers are `STRING` columns** validated in the model, not PostgreSQL enums, so later values need no enum migration. `inbound_emails` has one extra `envelope` JSONB column for the provider's envelope data.
- **Derived ids**: the document, comment and attachments of a message get ids derived from the inbound email id (SHA-256 shaped as a version 4 UUID), which makes retries idempotent. Conversion runs outside the transaction; the write runs inside it with the inbound email row locked.
- **Appends work on ProseMirror nodes** and are saved through `documentUpdater`, so collaborative state is updated the same way as any other server-side edit.
- **Permission is checked before sender authentication**; unknown senders are dropped silently. Failure emails go only to verified senders of messages that are not auto-generated. `thread_not_found` is reported only to authenticated senders.
- **Auto-generated mail**: to a collection address it is filed when authenticated but never answered; as a comment reply it is always dropped (`auto_generated`) to avoid notification loops.
- **Terminal rows are written at receipt** for a retired address, a workspace with the feature off, a rejected fetch location and an oversize message, so they show in the delivery log without running the task.
- **`ExpireInboundEmailsTask` also recovers stuck rows**: `received` rows older than one hour are requeued and failed after 24 hours.
- **Pipeline rate limits**: 100 per hour per sender, 500 per hour per address or thread, confirmation emails 5 per hour and 20 per day per sender.
- **Body limits**: 1 MB for the SNS text body, 10 MB form limit for `inboundEmails.mailgun.mime`; the existing 5 MB JSON limit is unchanged. A successful webhook returns the standard `{ ok: true, status: 200 }` envelope.
- **Recipients are stored lowercased**, so a page reference in the `+` suffix matches case-insensitively when that still identifies exactly one page.
- **`INBOUND_EMAIL_MAILGUN_SPAM_HEADERS` was added (default `false`)**. Mailgun only adds its SPF and DKIM results when the domain's spam filter is set to deliver spam with headers; with any other setting a sender could forge them. Unless the operator sets this to `true`, no Mailgun message is treated as authenticated and every sender is asked to confirm. It is documented in `.env.sample`. `contracts/provider-webhooks.md` still describes these values as form fields and was not edited; the provider reads them from the form field, then `message-headers`, then the MIME headers.
- **Hostile content**: images and videos whose source is not an absolute http(s) URL, points at this instance or at a private, loopback or link-local address or an internal host name are removed during conversion and never fetched.
- **Email attachments**: reading one requires read access to its document, with no admin or owner bypass, and responses are `Cache-Control: private, no-store`. Duplicating a document copies them and drops the `email` source metadata.
- **`CollectionEmailEvent` is a separate event type** from `CollectionEvent`; the three events are in the audit log and ignored by webhook delivery.
- **Archived collections** return 400 on enable and regenerate.
- **T078**: "Sent by … via email" is shown while the document has not been updated more than one hour after the email was received; after that the normal "updated" line returns.
- **T080**: revisions show the sender's name with "via email"; history events show the acting user's name with "via email", which differs from the sender only when a viewer's message was filed on behalf of the collection owner.
- **T124**: the Mailgun `token` is used as the provider event id and so appears in info logs. It is a single-use nonce that is useless without the signature, which is never logged. No body, subject, signature, key or confirmation token is logged by the new code.
- **Not cleaned up**: attachments stored for an append that later fails are left in place; only those of a failed new page are removed.
- **T128 was run only in part.** A production build of this tree was started against an empty database in Mailgun mode and driven over the HTTP API with signed requests: enable, file an HTML message with an attachment and an embedded image, duplicate delivery, bad signature, append with `+<page>`, unknown sender, unauthenticated member (held), hostile message, regenerate, workspace switch off and on, disable, audit events, and download of the original message. Not run: every step that needs a browser (no browser is installed in this environment, so the new client screens were type-checked and built but never rendered), outgoing emails and the confirm and discard links (no SMTP), comment replies by email, the SES scenario with the emulator, and "Retention". Those are covered by automated tests only.
