# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (acknowledgements-api.md, acknowledgement-links.md), quickstart.md

**Tests**: The spec does not ask for TDD, but plan.md names the colocated test files as deliverables and quickstart.md lists the commands that run them. Test tasks are therefore included, placed after the implementation they cover within each story.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1 and US2 are P1, US3 to US5 are P2, US6 to US8 are P3) so each story can be implemented and tested independently.

**Citation convention**: Constrained fields are cited as `data-model.md` `Entity.field`. Only task-specific additions or narrowings are restated.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Each description names the exact file path to create or change

## Path Conventions

Monorepo with `server/` (Koa API, Sequelize), `app/` (React and MobX client), `shared/` (shared types) and `plugins/` (unused by this feature). Paths follow plan.md, Source Code.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the existing extension points named in research.md "To verify" items, and add the shared types every later phase imports.

- [X] T001 Verify the PDF rendering entry point by reading the `application/pdf` handling in `server/routes/api/documents/documents.ts` and `server/queues/tasks/ExportDocumentTreeTask.ts`, then record the entry point under Decision 9 in `specs/001-policy-acknowledgements/research.md`
- [X] T002 [P] Verify the entry-count and aggregate read-byte options of `ZipHelper` in `server/utils/ZipHelper.ts`, then record the limits to use for the evidence export under Decision 9 in `specs/001-policy-acknowledgements/research.md`
- [X] T003 [P] Verify the plan-to-feature mapping in `server/models/Team.ts` and `shared/types/plans.ts`, and the command behind `documents.add_user` in `server/routes/api/documents/documents.ts` and `server/commands/`, then record both under Decisions 10 and 13 in `specs/001-policy-acknowledgements/research.md`
- [X] T004 [P] Create the shared enums in `shared/types/acknowledgements.ts` with JSDoc: request status (`open`, `closed`, `withdrawn`), response method (`app`, `email`, `in_person`), audience source (`direct`, `group`, `everyone`), and presented status (`confirmed`, `outstanding`, `overdue`, `left`). Map to `data-model.md` `AcknowledgementRequest.status`, `AcknowledgementResponse.method` and `AcknowledgementAudienceMember.source`.
- [X] T005 [P] Add `PlanFeature.Acknowledgements` with a JSDoc comment in `shared/types/plans.ts`. The Business and Enterprise mapping is wired in T003's verified location, and self-hosted installs receive all features.
- [X] T006 [P] Add `TeamPreference.AcknowledgementsEnabled` with a JSDoc comment in `shared/types/team.ts`, defaulting to enabled, per plan.md Decision 10.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, authorization, presenters, token signing, gating and route scaffolding that every user story uses. No user story work starts until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T007 Run `yarn sequelize migration:create --name=create-acknowledgement-requests-and-audience` to create a migration file under `server/migrations/` with a timestamp after `20261128153744`. Create `acknowledgement_requests` per `data-model.md` `AcknowledgementRequest`: `teamId` indexed and required, `documentId` foreign key to `documents` (`ON DELETE RESTRICT`), `createdById` foreign key to `users`, `status` defaulting to `open`, `round` defaulting to 1, `dueAt`, `requireTypedName` defaulting to `false`, `coverNested` defaulting to `false`, `message` nullable, `audienceCount`, `closedAt` and `withdrawnAt` nullable. Add the partial unique index on `documentId` where `status = 'open'` (`AcknowledgementRequest.documentId`), plus indexes on `(teamId, status)` and `(status, dueAt)`. Create `acknowledgement_audience_members` per `data-model.md` `AcknowledgementAudienceMember`: `requestId` foreign key with cascade delete, `userId` foreign key to `users`, `source`, nullable `groupId`, nullable `lastReminderAt`, a unique index on `(requestId, userId)`, and an index on `userId`. Include the `down` function.
- [X] T008 Run `yarn sequelize migration:create --name=create-acknowledgement-responses` to create a migration under `server/migrations/` with a timestamp after the T007 file. Create `acknowledgement_responses` per `data-model.md` `AcknowledgementResponse`: `requestId` and `documentId` and `userId` foreign keys with `ON DELETE RESTRICT`, `round`, `method`, `acknowledgedAt`, nullable `revisionId` foreign key to `revisions` with `ON DELETE SET NULL`, nullable `typedName`, nullable `recordedById`, nullable `briefingDate`, nullable `ip` and `userAgent`. Add the unique index on `(requestId, documentId, userId, round)`, plus indexes on `(requestId, round)` and `(userId, requestId)`. Include the `down` function. Run this after T007 because the foreign keys depend on the requests table.
- [X] T009 [P] Create the `AcknowledgementRequest` model in `server/models/AcknowledgementRequest.ts` as an `IdModel` subclass (`server/models/base/IdModel.ts`), with the fields and defaults in `data-model.md` `AcknowledgementRequest`. Type `status` with the enum from `shared/types/acknowledgements.ts` (`AcknowledgementRequest.status`). Do not expose any path that can set `status` to a state other than the transitions in data-model.md. Do not add a model validator that rejects a past `dueAt`, because auto-close and later saves on past-due requests would then fail. The future-date rule is enforced in the route schema and command (`data-model.md` `AcknowledgementRequest.dueAt`, validation rules). Record this deviation in the file's JSDoc.
- [X] T010 [P] Create the `AcknowledgementAudienceMember` model in `server/models/AcknowledgementAudienceMember.ts` per `data-model.md` `AcknowledgementAudienceMember`: `source` (`AcknowledgementAudienceMember.source`), `groupId` set only when `source` is `group` (`AcknowledgementAudienceMember.groupId`), `lastReminderAt` (`AcknowledgementAudienceMember.lastReminderAt`), and `userId`. The unique `(requestId, userId)` index is enforced at the database level (`AcknowledgementAudienceMember.userId`).
- [X] T011 [P] Create the `AcknowledgementResponse` model in `server/models/AcknowledgementResponse.ts` per `data-model.md` `AcknowledgementResponse`. Expose no `update` or `destroy` method. Trim `typedName` before it is stored (`AcknowledgementResponse.typedName`). Enforce `recordedById` set when `method` is `in_person` and null otherwise (`AcknowledgementResponse.recordedById`). Carry `briefingDate` (`AcknowledgementResponse.briefingDate`), `revisionId` (`AcknowledgementResponse.revisionId`) and `round` (`AcknowledgementResponse.round`). Mark `ip` and `userAgent` as personal data in the JSDoc (`AcknowledgementResponse.ip`, `AcknowledgementResponse.userAgent`).
- [X] T012 [P] Add model tests in `server/models/AcknowledgementRequest.test.ts`: defaults (`round` 1, `status` open, `requireTypedName` and `coverNested` false), that the partial unique index rejects a second open request on the same document (reload from the database to verify), and that a closed or withdrawn request does not block a new open request.
- [X] T013 [P] Add model tests in `server/models/AcknowledgementResponse.test.ts`: the model exposes no `update` or `destroy` path, the unique key on `(requestId, documentId, userId, round)` rejects duplicates, `recordedById` is required for `in_person` and null otherwise, and `typedName` is stored trimmed. Reload the row from the database to verify each case. Depends on T009 to T011.
- [X] T014 Add the acknowledgement event names to the `Event` name union in `server/types.ts`: `acknowledgement_requests.create`, `.update`, `.ask_again`, `.close`, `.withdraw`, `.export`, and `acknowledgement_responses.create`, `.record_in_person`.
- [X] T015 [P] Create the gating helper `server/models/helpers/AcknowledgementHelper.ts` with `isAcknowledgementEnabled(team)`. It returns true only when the team has `PlanFeature.Acknowledgements` and `TeamPreference.AcknowledgementsEnabled` is on. Add its JSDoc. Add `server/models/helpers/AcknowledgementHelper.test.ts` covering a plan without the feature, a workspace that has turned the feature off, and the default case.
- [X] T016 [P] Create `server/utils/acknowledgementToken.ts` with `signAcknowledgementToken` and `verifyAcknowledgementToken`. The token is `base64url(payload).base64url(hmac)` per `contracts/acknowledgement-links.md`, with payload keys `r` (request ID), `u` (user ID) and `n` (round). The HMAC-SHA256 key is derived from `env.SECRET_KEY` with a purpose label that is used only for this feature. Compare signatures with `safeEqual` from `server/utils/crypto.ts`. Malformed input returns no payload and never throws. Add `server/utils/acknowledgementToken.test.ts` covering a valid token, a changed character, a token signed with another key, and malformed input.
- [X] T017 [P] Create the cancan policies `server/policies/acknowledgementRequest.ts` and `server/policies/acknowledgementResponse.ts` with `allow`, `and`, `or`, `isTeamAdmin` and `isOwner` from `server/policies/utils.ts`. Start, change, ask again, close, withdraw, export and nudge use `can(user, "update", document)` or team admin. Report uses document owner or team admin. Record in person uses `isGroupAdmin` on the audience groups, or any workspace group for "Everyone" (see the Notes section). Register both in `server/policies/index.ts`.
- [X] T018 [P] Add `server/policies/acknowledgementRequest.test.ts` covering: a viewer or guest is refused `update`, an owner or team admin is allowed `report`, and a regular member is refused `report`. Depends on T017 for the rules.
- [X] T019 [P] Create the base presenters `server/presenters/acknowledgementRequest.ts` (id, documentId, status, round, dueAt, message, requireTypedName, coverNested, audienceCount, closedAt, withdrawnAt, presented as `AcknowledgementRequest` fields) and `server/presenters/acknowledgementResponse.ts` (method, acknowledgedAt, typedName, round). Leave `ip`, `userAgent` and `recordedBy` out unless the caller is an owner or team admin, as the presenter's policy argument allows. Export both from `server/presenters/index.ts`.
- [X] T020 [P] Create the route folders `server/routes/api/acknowledgementRequests/index.ts`, `server/routes/api/acknowledgementResponses/index.ts` and `server/routes/api/acknowledgementLinks/index.ts`, each with an empty `schema.ts`. Follow the pattern of `server/routes/api/accessRequests/index.ts`. Register all three routers in `server/routes/api/index.ts`.
- [X] T021 [P] Create the MobX models `app/models/AcknowledgementRequest.ts` and `app/models/AcknowledgementResponse.ts` that mirror the presenter fields. Keep them plain, with `observable` and `computed` only where the store needs them.

**Checkpoint**: Schema, models, policies, presenters, token signing, gating and route folders are in place. User story work can now begin.

---

## Phase 3: User Story 1 - Owner requests confirmation and staff confirm in the app (Priority: P1) 🎯 MVP

**Goal**: An owner with edit access starts a request on a published document for a team, and audience members confirm from the banner in the app.

**Independent Test**: Start a request for one team on a published policy, sign in as a member of that team, confirm, and verify that the confirmation is recorded with the time, method `app` and the current revision (spec US1, quickstart scenarios 1 and 2).

### Implementation for User Story 1

- [X] T022 [P] [US1] Create the first-email template `server/emails/templates/AcknowledgementRequestEmail.tsx`. It shows the owner's message (when set), the due date, the first 600 characters of plain text from the document (Decision 15), an **Open policy** action to `/open/:token` and an **Acknowledge** action to `/acknowledge/:token`, both built with `signAcknowledgementToken` from T016. Send through `BaseEmail`, export it from `server/emails/templates/index.ts`, and do not gate it on notification settings (FR-041). The template names no other audience members and gives no count.
- [X] T023 [US1] Create `server/commands/acknowledgementRequestCreator.ts`. Require a published, non-archived, non-template, non-draft document (FR-001). Resolve the slug to the canonical document `id` and use that id for every later query and write. Resolve the audience from `userIds`, `groupIds` or `everyone` (active members, viewers and guests). De-duplicate into one row per person with `source` set to `direct`, `group` or `everyone` (`AcknowledgementAudienceMember.source`, `AcknowledgementAudienceMember.groupId`). Refuse above 10,000 before any write (FR-009). Create the request with `audienceCount` set in the same transaction (`AcknowledgementRequest.audienceCount`), write the `acknowledgement_requests.create` event, and map a unique violation on the open request to a 409 (`AcknowledgementRequest.documentId`, FR-005). Default `dueAt` to 14 days ahead.
- [X] T024 [US1] In `server/commands/acknowledgementRequestCreator.ts`, schedule the first email to each outstanding member from `afterCommit` through `AcknowledgementRequestEmail` (T022). Scheduling is non-fatal, so a queue failure does not fail the committed request (AGENTS scheduling rule).
- [X] T025 [US1] Implement the `acknowledgementRequests.create` and `acknowledgementRequests.info` handlers in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, and the Zod schemas in `server/routes/api/acknowledgementRequests/schema.ts`. Routes stay thin and call T023. The schema enforces `dueAt` in the future (`AcknowledgementRequest.dueAt`), `requireTypedName` (`AcknowledgementRequest.requireTypedName`), `message` (`AcknowledgementRequest.message`), and that `everyone` is not combined with other audience fields. `coverNested` is accepted but its behaviour is added in US7. Use `auth()`, `validate(schema)`, the presenter from T019 and `isAcknowledgementEnabled` from T015. `info` returns the open request (or null), the caller's own status and the aggregate progress, never other people's names or statuses (FR-030).
- [X] T026 [US1] Add tests to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: create returns `round` 1 and `status` open with `audienceCount`; a slug input persists the canonical UUID in the row and in the response; a second open request on the same document returns 409; a past `dueAt` and an audience over 10,000 each return 400 with nothing written; a viewer is refused with 403.
- [X] T027 [US1] Create `server/commands/acknowledgementRequestUpdater.ts` with the update command. It changes the audience, `dueAt` (must be in the future) and `message` on an open request only (FR-007). The command emails only newly added members (FR-008) and writes `acknowledgement_requests.update` with the changed fields. It refuses any change to a closed or withdrawn request. The `coverNested` rule is added in US7. Use `LOCK.NO_KEY_UPDATE` with `lock.of` set to the request model when the update is a non-key update (AGENTS row-lock rule).
- [X] T028 [US1] Add the `acknowledgementRequests.update` handler and its Zod schema to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `server/routes/api/acknowledgementRequests/schema.ts`, delegating to T027.
- [X] T029 [US1] Add update tests to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: changing the due date, message and audience persists (reload from the database); updating a closed request is refused; only newly added members receive an email.
- [X] T030 [P] [US1] Create `server/commands/acknowledgementAudienceSyncer.ts` with the group and user event handling. A member added to a group in the audience joins the audience with `source` `group` and gets the first email (FR-008). A member removed from a group is deleted from the audience only when the request is open and they have no response in the current round (A10, FR-008). A new user joins "Everyone" audiences. Suspended and deleted users stay in the audience and are shown as "Left the workspace" (FR-032). Enforce the 10,000 cap on additions (FR-009).
- [X] T031 [US1] Create `server/queues/processors/AcknowledgementAudienceProcessor.ts` for `groups.add_user`, `groups.remove_user`, `users.create`, `users.suspend` and `users.delete`, delegating to T030. Register it in `server/queues/processors/index.ts`.
- [X] T032 [P] [US1] Create `server/commands/acknowledgementResponseCreator.ts` for the in-app method. Require the caller to be in the audience for the current round and the request to be open. Lock the audience member row with `LOCK.NO_KEY_UPDATE` and `lock.of` set to the audience member model (AGENTS row-lock rule). Insert with `ON CONFLICT DO NOTHING` on `(requestId, documentId, userId, round)` and return the existing row on conflict (FR-012, `AcknowledgementResponse.round`). Set `method` to `app` (`AcknowledgementResponse.method`), `revisionId` to the document's latest revision at confirmation time (FR-010, `AcknowledgementResponse.revisionId`), `acknowledgedAt` to now, and `ip` and `userAgent` from the request context (`AcknowledgementResponse.ip`, `AcknowledgementResponse.userAgent`). Require a non-empty trimmed `typedName` when `requireTypedName` is set (`AcknowledgementResponse.typedName`). Write the `acknowledgement_responses.create` event.
- [X] T033 [US1] Add the `acknowledgementResponses.create` handler and Zod schema in `server/routes/api/acknowledgementResponses/acknowledgementResponses.ts` and `server/routes/api/acknowledgementResponses/schema.ts`, delegating to T032 with `auth()` and `validate(schema)`.
- [X] T034 [US1] Create `server/routes/api/acknowledgementResponses/acknowledgementResponses.test.ts` with tests for: an audience member confirms and the row carries `method` `app` and the current `revisionId`; a repeat confirmation returns the existing row and creates no second row; a non-audience caller is refused with 403; a required typed name is stored trimmed (reload the row to verify).
- [X] T035 [P] [US1] Add `WebsocketsProcessor` cases in `server/queues/processors/WebsocketsProcessor.ts` for the create, update and response create events. Emit them to the document room so open Reports and banners update within 5 seconds (SC-005, Decision 11).
- [X] T036 [P] [US1] Create `app/stores/AcknowledgementRequestsStore.ts`, a MobX store with `KeyedCoalescedFetch` per document (from `app/models/base/CoalescedFetch.ts`) for info, create, update and confirm. Do not use an `isFetching` early return (AGENTS). The store applies live updates from the websocket events, without polling.
- [X] T037 [P] [US1] Add `app/stores/AcknowledgementRequestsStore.test.ts`: concurrent `info` calls for one document share one request, and a forced call during an in-flight request awaits a follow-up request after it settles, even if that request fails.
- [X] T038 [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx`. It shows the message, the due date, the progress "X of Y confirmed" (FR-031), and the **I've read and understood** button (`handleConfirm`). It shows a typed-name field when `requireTypedName` is set. After confirming, it shows the confirmation date. It is hidden when the request is not open. Use `useComputed` for `isActive` and the audience check (AGENTS MobX rule), memoize with `React.memo`, and use semantic markup and ARIA where needed.
- [X] T039 [US1] Render the banner above the title in `app/scenes/Document/components/Notices.tsx`.
- [X] T040 [P] [US1] Add `app/scenes/Document/components/AcknowledgementBanner.test.tsx`: the button calls confirm once, the typed name is required when the request needs it, the progress text updates when the store changes, and the banner is hidden for a closed request.
- [X] T041 [US1] Create `app/components/AcknowledgementRequestDialog.tsx` for starting a request. It holds the audience picker for people, groups and everyone with a live audience count before sending (FR-002), the due date (default 14 days, `AcknowledgementRequest.dueAt`), the optional message (`AcknowledgementRequest.message`), and the typed-name toggle (`AcknowledgementRequest.requireTypedName`). Submit calls the store's create (`handleSubmit`).
- [X] T042 [US1] Add a **Request acknowledgement** entry to `app/menus/DocumentMenu.tsx`. It appears only for documents the user can edit, and only when the document is published and the feature is enabled for the workspace.
- [X] T043 [US1] Add a `acknowledgementRequests.pending` route. This is a contract addition that `contracts/acknowledgements-api.md` does not yet list, so add its entry to that file. It returns the caller's open requests in the workspace where the caller is outstanding, excluding withdrawn and closed requests (FR-011). Place the handler in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with its schema in `schema.ts`.
- [X] T044 [US1] Add a "To confirm" entry on Home in `app/scenes/Home/` that lists the results of `acknowledgementRequests.pending`. Read the location with `useLocationSelector`, not `useLocation`, because Home sits in a layout (AGENTS React rule).

**Checkpoint**: User Story 1 is complete. A team can be asked to confirm, staff confirm in the app, and the request appears in the banner and the "To confirm" list.

---

## Phase 4: User Story 2 - Frontline staff acknowledge from the email on a phone (Priority: P1)

**Goal**: A signed-out audience member taps **Acknowledge** in the email, presses the explicit confirm button on a phone-sized page, and sees their confirmation with the policy text.

**Independent Test**: Send a request to a signed-out viewer, open the email link on a phone-sized browser, press the confirm button, and verify the row has method `email` and that the confirmation page shows the policy text (quickstart scenario 3).

### Implementation for User Story 2

- [X] T045 [US2] Extend `server/commands/acknowledgementResponseCreator.ts` with the email path. Verify the token payload (request `r`, user `u`, round `n`) through `verifyAcknowledgementToken` from T016. Refuse without recording when the request is closed or withdrawn (FR-018), when the round is stale (FR-018, A4), when the token is invalid, or when the person is no longer in the audience. Set `method` to `email` (`AcknowledgementResponse.method`). Record `ip` and `userAgent` from the request context and the latest `revisionId` (FR-017). A repeated call returns the existing confirmation (FR-012).
- [X] T046 [P] [US2] Create the signed-out endpoints `acknowledgementLinks.info` and `acknowledgementLinks.confirm` in `server/routes/api/acknowledgementLinks/acknowledgementLinks.ts`, with the Zod schema in `server/routes/api/acknowledgementLinks/schema.ts`. Do not use `auth()`. Apply `rateLimiter` per IP and per token, backed by `Redis.ephemeralClient` (AGENTS). `info` returns the state (`outstanding`, `confirmed`, `closed`, `stale`, `invalid`), and the first name only for `outstanding` and `confirmed`. `invalid` returns the same status code and shape as the other states (contract, Rate limits). `info` never writes. `confirm` runs T045. Set `X-Robots-Tag: noindex` and a `Referrer-Policy` that does not leak the token. Use `sanitizeUrl()` for any link rendered from user data.
- [X] T047 [US2] Add `server/routes/api/acknowledgementLinks/acknowledgementLinks.test.ts`: an altered token returns `invalid` with nothing written (FR-019); `info` (including a HEAD or repeated GET) writes nothing (A5); `confirm` records once and a repeat POST records nothing new; closed and withdrawn requests refuse to record; a stale round refuses to record (A4); the rate limiter returns 429 after the limit. Depends on T046.
- [X] T048 [P] [US2] Register `/acknowledge/:token` and `/open/:token` in `server/routes/app.ts` through the SPA catch-all, with the `noindex` header. Do not mount them on a share domain, and do not load the workspace shell for signed-out visitors (contract, Pages).
- [X] T049 [P] [US2] Create the confirmation page `app/scenes/Acknowledge/index.tsx`. It renders each state from `acknowledgementLinks.info` (`outstanding`, `confirmed`, `closed`, `stale`, `invalid`) with the policy text read-only, using the same rendering as the public share view. The **I've read and understood** button calls `acknowledgementLinks.confirm` (`handleConfirm`) and shows the confirmation date and policy text after success. It shows a typed-name field when required. It is responsive for phones and uses no workspace shell.
- [X] T050 [P] [US2] Create the read-only page `app/scenes/Acknowledge/Open.tsx` that shows the policy text and records nothing.
- [X] T051 [US2] Add lazy routes for `/acknowledge/:token` and `/open/:token` in `app/routes/index.tsx`.

**Checkpoint**: User Stories 1 and 2 both work. The email path records a confirmation without sign-in, and invalid, closed or stale links record nothing.

---

## Phase 5: User Story 3 - Owner tracks progress and reviews the report (Priority: P2)

**Goal**: Owners and admins see a Report with one row per audience member, filters, a nudge to the outstanding people, and live updates. Other readers see only their own status and the aggregate count.

**Independent Test**: Create a request with five audience members, have two confirm (one in app, one by email), then check the Report statuses, filters and privacy, and that a nudge reaches only the three outstanding people (quickstart scenario 4).

### Implementation for User Story 3

- [X] T052 [US3] In `server/presenters/acknowledgementRequest.ts`, add the status details (per-person rows and statuses) only for owners and team admins. Other readers receive only their own status and the aggregate progress (FR-030, A7, SC-006). In `server/models/AcknowledgementRequest.ts`, add the derived-status method: Outstanding, Overdue (outstanding with `dueAt` in the past), Left the workspace when `suspendedAt` or `deletedAt` is set, and Confirmed (`data-model.md` State and read model).
- [X] T053 [US3] Add the report query in `server/models/AcknowledgementRequest.ts`. It returns one row per audience member for the requested round, filtered by status, group and method, paginated with `limit` and `offset`, and it returns the list of available rounds for "Earlier rounds" (FR-028, FR-029). Keep the query out of the route. Use `Op.and` for combined filters so that each condition is preserved (AGENTS rule). Depends on T052 because it shares the same model file.
- [X] T054 [US3] Add the `acknowledgementRequests.report` handler and its Zod schema in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`. Owners and team admins only; any other caller receives 403 (FR-038). The route delegates to T053 and uses the presenter from T052.
- [X] T055 [P] [US3] Create `server/emails/templates/AcknowledgementReminderEmail.tsx`. Its `beforeSend` reloads the audience member, the response and the request, and returns `false` when the person has confirmed, the request is not open, or the round has changed (SC-004, AGENTS email rule). Export it from `server/emails/templates/index.ts`.
- [X] T056 [US3] Create `server/commands/acknowledgementReminderSender.ts` with the function that sends a reminder to outstanding members. It skips confirmed members, skips any member whose `lastReminderAt` is today (`AcknowledgementAudienceMember.lastReminderAt`), sends through `AcknowledgementReminderEmail`, and updates `lastReminderAt`. Schedule the sends non-fatally. The nudge (this story) and the daily task (US6) both call it.
- [X] T057 [US3] Add the `acknowledgementRequests.nudge` handler and its Zod schema in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, delegating to T056 and returning `{ "sent": n }` (FR-027). Apply `rateLimiter`.
- [X] T058 [US3] Create the Report view in `app/scenes/Document/components/AcknowledgementReport/index.tsx`. It has a table with one row per audience member showing status, acknowledged at, method, recorded by, typed name, IP address and browser. It also has the status, group and method filters, a collapsed "Earlier rounds" section, a **Nudge** button (`handleNudge`), and the progress "X of Y". Use semantic table markup.
- [X] T059 [P] [US3] Create `app/scenes/Document/components/AcknowledgementReport/AcknowledgementReportRow.tsx`. Memoize it with `React.memo`. Pass stable props only: the member ID and a shared empty-array constant. Look each row up in the store by ID and do not scan a computed list (AGENTS MobX and React rules).
- [X] T060 [US3] Add an entry from the banner to the Report for owners and team admins in `app/scenes/Document/components/AcknowledgementBanner.tsx`.
- [X] T061 [US3] Add the report fetch and the live refresh from the websocket events to `app/stores/AcknowledgementRequestsStore.ts`, so that the Report and the progress count update within 5 seconds (SC-005).
- [X] T062 [US3] Add tests to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: a regular member is refused the report (403); the `info` response for a regular member includes no names, no other statuses and no device details (SC-006); the nudge reaches only outstanding members and never a confirmed member; a second nudge on the same day sends nothing new to the same person.

**Checkpoint**: The owner sees and filters the Report, the nudge reaches only outstanding people, and regular members see only their own status.

---

## Phase 6: User Story 4 - Group manager records briefings in person (Priority: P2)

**Goal**: A group manager records outstanding members as briefed in person, one by one or by uploading a CSV sign-in sheet.

**Independent Test**: As a group manager of a group in the audience, record two people in person and upload a sign-in sheet with one matching and one unknown email. Verify two in-person records with the recorder and briefing date, and one unmatched row reported back (quickstart scenario 5).

### Implementation for User Story 4

- [X] T063 [US4] Create `server/commands/acknowledgementInPersonRecorder.ts` with `recordInPerson`. The caller must be a group admin of a group in the audience (`isGroupAdmin`, FR-021). For an "Everyone" audience, any group admin in the workspace qualifies, following the spec's permissions table (see the Notes section). Insert with method `in_person` (`AcknowledgementResponse.method`), `recordedById` set to the caller (`AcknowledgementResponse.recordedById`), and `briefingDate` set to the given date or today (`AcknowledgementResponse.briefingDate`). Use `ON CONFLICT DO NOTHING`, so an existing confirmation is kept (User Story 4, scenario 5). Run in one transaction and write `acknowledgement_responses.record_in_person`. Refuse with 403 and write nothing when the caller manages no group in the audience.
- [X] T064 [US4] Create `server/commands/acknowledgementSignInSheetImporter.ts`. Parse the CSV with `@fast-csv/parse`, which is already in `package.json`, so no new dependency is needed. Enforce the 2,000-row cap while reading, before writing any row, and stop reading oversized uploads without buffering the whole file (FR-022, AGENTS untrusted-input rule). Match emails case-insensitively with exact equality within the workspace (AGENTS account rule). Use the `date` column for `briefingDate` when present, and today when it is empty. Report unmatched lines back to the uploader and skip them. Reuse the T063 insert.
- [X] T065 [US4] Add the `acknowledgementResponses.recordInPerson` and `acknowledgementResponses.importSignInSheet` handlers and their Zod schemas in `server/routes/api/acknowledgementResponses/acknowledgementResponses.ts` and `schema.ts`. Use the multipart upload middleware that existing file routes use (verify which one), `rateLimiter` on the import, and delegate to T063 and T064.
- [X] T066 [P] [US4] Create `app/components/AcknowledgementSignInUpload.tsx`, a CSV file input that shows the recorded count and the list of unmatched lines returned by the import.
- [X] T067 [US4] Add the tick list to `app/scenes/Document/components/AcknowledgementReport/index.tsx`. Owners select outstanding members and press **Record in person** (`handleRecordInPerson`). Include the upload component from T066.
- [X] T068 [US4] Add tests to `server/routes/api/acknowledgementResponses/acknowledgementResponses.test.ts`: in-person records set `method` `in_person`, `recordedById` and the default briefing date (reload the rows to verify); a non-manager is refused with 403 and nothing is recorded; a sheet with 2,001 rows is refused with the limit message and nothing is recorded; matching rows are recorded and unmatched rows are reported; an existing confirmation is unchanged.

**Checkpoint**: In-person and sign-in sheet records work with the manager check and the 2,000-row limit.

---

## Phase 7: User Story 5 - Owner exports evidence for auditors (Priority: P2)

**Goal**: The owner starts a background export and receives a ZIP with a CSV of the current round and a PDF of the policy as it reads at export time.

**Independent Test**: Export a request with a mix of methods, open the ZIP, and verify one row per audience member, the CSV header with the title and last-updated date, and that the PDF matches the policy text at export time (quickstart scenario 6).

### Implementation for User Story 5

- [X] T069 [US5] Create `server/queues/tasks/ExportAcknowledgementTask.ts` extending `BaseTask` (`server/queues/tasks/base/BaseTask.ts`). It builds the CSV for the current round with the document title and last-updated date in the header, and columns for name, email, status, acknowledged at, method, recorded by and typed name (FR-036). It renders the PDF at export time using the entry point from T001. When the document is archived or deleted, it renders each person's confirmed copy from `AcknowledgementResponse.revisionId` (FR-037, A11). When `revisionId` is null, the CSV states that the revision could not be recovered. It zips with the limits from T002 and uploads through `FileStorage`, then emails the owner with `ExportSuccessEmail` (Decision 9).
- [X] T070 [US5] Add `server/queues/tasks/ExportAcknowledgementTask.test.ts`: the CSV has one row per audience member of the current round; an archived document uses the stored revision; the CSV says when a revision is unavailable; an archive over the aggregate byte limit stops reading. Depends on T069.
- [X] T071 [P] [US5] Create `server/commands/acknowledgementRequestExporter.ts`, which creates a `FileOperation` of type `FileOperationType.Export` (`shared/types/fileOperations.ts`) and queues `ExportAcknowledgementTask`. Write `acknowledgement_requests.export`. Authorization is checked before the command runs.
- [X] T072 [US5] Add the `acknowledgementRequests.export` handler and Zod schema in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, delegating to T071 and returning the presented file operation in the `creating` state (FR-035).
- [X] T073 [P] [US5] Register `ExportAcknowledgementTask` in `server/queues/tasks/index.ts`.
- [X] T074 [US5] Add an **Export evidence** button (`handleExport`) and its progress state to `app/scenes/Document/components/AcknowledgementReport/index.tsx`.
- [X] T075 [US5] Add export tests to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: a caller who cannot edit the document and is not an admin is refused (403); a closed request can still be exported (User Story 5, scenario 4).

**Checkpoint**: The export is queued in the background, and the ZIP is delivered by download link.

---

## Phase 8: User Story 6 - Policy edits, rounds and reminders (Priority: P3)

**Goal**: Document edits never start a round or send email. "Ask everyone again" starts a new round. A daily task sends reminders to outstanding people only, at most one per person per day.

**Independent Test**: Edit a policy while a request is open and confirm nothing changes. Then ask everyone again and confirm that all members are outstanding, earlier responses are kept, and each member has one new email (quickstart scenario 7).

### Implementation for User Story 6

- [X] T076 [US6] Add the `askAgain` command to `server/commands/acknowledgementRequestUpdater.ts`. In one transaction, lock the request row (`LOCK.NO_KEY_UPDATE`, `lock.of` the request model), require it to be open, and increment `round` (`AcknowledgementRequest.round`). Every audience member becomes outstanding for the new round. Earlier-round responses are kept (FR-025). Write `acknowledgement_requests.ask_again`. Send the first email to every member from `afterCommit`, non-fatally.
- [X] T077 [US6] Add the `acknowledgementRequests.askAgain` handler and Zod schema in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, delegating to T076.
- [X] T078 [US6] Add an **Ask everyone again** action with a confirmation step (`handleAskAgain`) to `app/scenes/Document/components/AcknowledgementReport/index.tsx`.
- [X] T079 [P] [US6] Add `server/commands/acknowledgementRequestUpdater.test.ts`. A document edit while a request is open starts no round, changes no response, and sends no email (FR-024, User Story 6, scenario 1). `askAgain` increments the round, keeps earlier responses, emails every member once, and leaves old-round links unable to record (A4).
- [X] T080 [US6] Create the daily `CronTask` `server/queues/tasks/AcknowledgementRemindersTask.ts` with `TaskInterval.Day` and a 30-minute `partitionWindow`. It selects open requests that are due for a reminder: 3 days before `dueAt`, on `dueAt`, and weekly after it, until the request closes or the person confirms (FR-026, A12). It sends through `acknowledgementReminderSender` (T056) to outstanding members only, and skips anyone with `lastReminderAt` set today (`AcknowledgementAudienceMember.lastReminderAt`). It does nothing when the feature is disabled for the workspace (`isAcknowledgementEnabled`, T015).
- [X] T081 [US6] Register the reminders task in `server/queues/tasks/index.ts`. Check that `server/services/cron.ts` picks it up without changes, as plan.md expects.
- [X] T082 [US6] Create `server/queues/tasks/AcknowledgementRemindersTask.test.ts`: an outstanding member gets one reminder when the due date is 3 days away; a confirmed member gets none; running the task twice on the same day sends no second reminder (SC-004); the `beforeSend` of `AcknowledgementReminderEmail` returns false for a confirmed person, so the mailer is not called. Depends on T055 and T080.

**Checkpoint**: Edits are inert, rounds restart the audience, and reminders follow the once-per-day rule.

---

## Phase 9: User Story 7 - Policy packs with nested documents (Priority: P3)

**Goal**: A request can cover nested documents. Each audience member confirms each one, and the banner shows pack progress. People who cannot open a covered document are granted read access.

**Independent Test**: Start a pack request on a handbook with three chapters for two people, where one person cannot see one chapter. Verify the read grant, that confirming all four documents makes the person Confirmed, and the banner count (quickstart and spec US7).

### Implementation for User Story 7

- [X] T083 [US7] Extend `server/commands/acknowledgementRequestCreator.ts` and the schema in `server/routes/api/acknowledgementRequests/schema.ts` for `coverNested`. When `true` (`AcknowledgementRequest.coverNested`, default `false`), resolve the nested child documents of the request document and cover each one. Each confirmation later stores the covered document in `AcknowledgementResponse.documentId`, which is the request document or a nested document. FR-004.
- [X] T084 [US7] Grant read access in `server/commands/acknowledgementRequestCreator.ts` and `server/commands/acknowledgementAudienceSyncer.ts`. When a person is added to a request and cannot read a covered document, create a read-only `UserMembership` through the add-user command verified in T003. Use the same events and notifications. These grants are not revoked on close or withdrawal (A8, FR-006).
- [X] T085 [US7] In `server/commands/acknowledgementResponseCreator.ts`, make confirmation cover every covered document for the round. A person is Confirmed for the pack only when every covered document has a response (FR-014, A2). Write one response per covered document in one transaction. Depends on T032 and T045 because it shares the same file.
- [X] T086 [US7] Show the pack progress ("N of M documents confirmed") and a link to the next outstanding covered document for the caller in `app/scenes/Document/components/AcknowledgementBanner.tsx` (User Story 7, scenario 3).
- [X] T087 [P] [US7] Add the "Cover nested documents" option (`AcknowledgementRequest.coverNested`) to `app/components/AcknowledgementRequestDialog.tsx`.
- [X] T088 [US7] Refuse a change to `coverNested` on an open request in `server/commands/acknowledgementRequestUpdater.ts` and in its schema. The owner must close the request and start a new one (contract, `acknowledgementRequests.update`).
- [X] T089 [US7] Add pack tests to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: a pack request covers each child document; a person without read access to one chapter is granted it (verify the grant row); confirming every covered document makes the person Confirmed, and confirming only some does not; a `coverNested` change on an open request is refused.

**Checkpoint**: Pack requests work end to end, with read grants and per-pack status.

---

## Phase 10: User Story 8 - Owner closes or withdraws a request (Priority: P3)

**Goal**: Owners close or withdraw a request. Closing stops banners and reminders but keeps the report and export. Withdrawing hides the request everywhere and stops its links, and it keeps every response.

**Independent Test**: Close a request and confirm that banners and reminders stop while the report and export remain. Withdraw a request and confirm that it disappears from banners, the "To confirm" list and the report, its links stop recording, and an audit entry exists (quickstart scenario 7).

### Implementation for User Story 8

- [X] T090 [US8] Add the `close` command to `server/commands/acknowledgementRequestUpdater.ts`. It moves an open request to `closed`, sets `closedAt` (`AcknowledgementRequest.closedAt`), locks the row (`LOCK.NO_KEY_UPDATE`, `lock.of` the request model), and writes `acknowledgement_requests.close` (FR-033).
- [X] T091 [US8] Add the `withdraw` command to `server/commands/acknowledgementRequestUpdater.ts`. It moves an open request to `withdrawn`, sets `withdrawnAt` (`AcknowledgementRequest.withdrawnAt`) and the optional reason, and writes `acknowledgement_requests.withdraw`. It keeps every response and never deletes one (A6, FR-034).
- [X] T092 [US8] Add the `acknowledgementRequests.close` and `acknowledgementRequests.withdraw` handlers and Zod schemas in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, delegating to T090 and T091.
- [X] T093 [US8] Exclude withdrawn requests from the banner query in `acknowledgementRequests.info`, from `acknowledgementRequests.pending`, from the report query and from the export. Combine the status filter with each caller filter using `Op.and` (AGENTS rule). Confirmation links in the email path reject withdrawn requests (T045).
- [X] T094 [P] [US8] Create the daily `CronTask` `server/queues/tasks/AcknowledgementCloseTask.ts` that closes open requests whose `dueAt` is more than 30 days in the past (FR-033, A13). Lock each request row (`LOCK.NO_KEY_UPDATE`, `lock.of` the request model), write `acknowledgement_requests.close` per request, and handle each request non-fatally. Register it in `server/queues/tasks/index.ts`.
- [X] T095 [US8] Add **Close request** and **Withdraw request** actions with confirmation steps (`handleClose`, `handleWithdraw`) to `app/scenes/Document/components/AcknowledgementReport/index.tsx`.
- [X] T096 [US8] Add tests: `server/queues/tasks/AcknowledgementCloseTask.test.ts` for a request 31 days past due, which closes, and one within 30 days, which stays open; route tests in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for close and withdraw (a non-editor is refused with 403, withdrawn and closed links record nothing, responses are retained and read back from the database, and the audit event exists).

**Checkpoint**: Close and withdraw follow the spec's rules, and records are never deleted.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Workspace controls, notification rules, audit coverage and the repository checks.

- [X] T097 [P] Add the workspace toggle for `TeamPreference.AcknowledgementsEnabled` to `app/scenes/Settings/Preferences.tsx`. When it is off, banners are hidden and reminders stop, but no data is deleted (FR-039). Confirm `app/scenes/Document/components/AcknowledgementBanner.tsx` checks the preference through the same gating as the server.
- [X] T098 [P] Route acknowledgement in-app and chat notifications through each user's notification settings (FR-041). Find the notification path in `server/models/Notification.ts` and the chat notification tasks in `server/queues/tasks/`, and add a test that an opted-out user receives no in-app or chat notification. Leave the request email always sent, as T022 already does.
- [X] T099 Audit check: confirm each write listed in the Events table of `contracts/acknowledgements-api.md` writes exactly one `Event` (FR-040), and fix any gap in the command files from US1 to US8.
- [X] T100 [P] Run `yarn lint`, `yarn format` and `yarn tsc` over the changed files, and fix every issue they report.
- [X] T101 Check that every new exported class and function in the feature has JSDoc with a description, `@param` and `@return` entries (lowercase start, period end), a blank line before the `@` block, and `@throws` where applicable (AGENTS documentation rule).
- [X] T102 Run the unit tests named in quickstart.md, one file at a time with `yarn test <file>`.
- [ ] T103 Run quickstart.md scenarios 1 to 7 end to end with the `verify-outline` skill, attaching screenshots and traces for scenarios 1 to 3.
- [X] T104 Run `yarn db:migrate` on a clean database and confirm the partial unique index rejects a second open request, and that the response table has no update or delete path (quickstart Pass criteria).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T003 are verification tasks and can run in any order.
- **Foundational (Phase 2)**: Depends on Setup. T007 then T008 (foreign keys). T009 to T011 depend on T004. Blocks all user stories.
- **User Stories (Phases 3 to 10)**: Each depends on Foundational.
  - US1 (P1) is the MVP and is the base for US2 (email confirmation), US3 (report), US7 (packs) and US8 (close and withdraw).
  - US2 (P1) depends on US1's response creator (T032) and token signing (T016).
  - US3 (P2) depends on US1's requests and responses. The report and nudge rely on the reminder sender (T056).
  - US4 (P2) and US5 (P2) depend on US3's report view (T058).
  - US6 (P3) depends on T056 (reminder sender) and the US1 email template.
  - US7 (P3) depends on US1's creator and response creator, and on the add-user command verified in T003.
  - US8 (P3) depends on US1's updater and US3's report.
- **Polish (Phase 11)**: Depends on all stories that the polish task checks.

### Within Each User Story

- Email and tokens before the commands that send them
- Commands before routes; routes before the UI that calls them
- Implementation before the tests that cover it, which then verify by reloading from the database
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003, T004, T005 and T006 can run in parallel.
- Foundational: T009, T010, T011, T015, T016, T017, T019, T020 and T021 touch different files and can run in parallel once T004 is done.
- US1: T022, T030, T032, T035, T036 and T037 can run in parallel with each other.
- US2: T046, T048, T049 and T050 can run in parallel.
- US3: T055 and T059 can run in parallel with T052 to T054.
- Across stories: after Foundational, US1 must come first. US2 and US3 can then run in parallel with different teams. US4 and US5 can start after US3's report view. US6, US7 and US8 can start after US1 and US3.

---

## Parallel Example: User Story 1

```bash
# Launch these independent files together:
Task: "Create first-email template in server/emails/templates/AcknowledgementRequestEmail.tsx (T022)"
Task: "Create audience syncer in server/commands/acknowledgementAudienceSyncer.ts (T030)"
Task: "Create response creator in server/commands/acknowledgementResponseCreator.ts (T032)"
Task: "Add websocket cases in server/queues/processors/WebsocketsProcessor.ts (T035)"
Task: "Create store in app/stores/AcknowledgementRequestsStore.ts (T036)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: start a request for one team, confirm in the app, and check the row and the report-free progress count
5. Demo or deploy if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: MVP, the in-app loop
3. US2: signed-out email confirmation (the P1 path for frontline staff)
4. US3: report, nudge and privacy (P2)
5. US4 and US5: in-person records and evidence export (P2)
6. US6, US7 and US8: rounds and reminders, packs, close and withdraw (P3)
7. Polish: settings, notifications, audit coverage and repository checks

---

## Notes

- Tasks marked [P] touch different files and have no unfinished dependency. Tasks that share a file are sequential.
- Each story's **Independent Test** names the quickstart scenario it covers.
- Commit after each task or logical group.
- Stop at any checkpoint to validate the story on its own.
- Avoid vague tasks, same-file conflicts, and cross-story dependencies that break independence.

### Decisions recorded while generating these tasks (no interactive clarification)

1. **Everyone-audience managers**: The spec's permissions table says "managers of a group in the audience (all groups for 'Everyone')". Contract `acknowledgements-api.md` says "or any group member when the audience is Everyone". T063 follows the spec table and requires group admin (`GroupPermission.Admin`) of any workspace group, which matches plan Decision 8. This resolves the conflict in the contract text. Product should confirm.
2. **Model validators for `dueAt`**: `data-model.md` says future `dueAt` is enforced in model validators and route schemas. T009 enforces it in the route schema and command only, so that auto-close and later saves on past-due requests cannot fail.
3. **Audience changes placed in US1**: FR-007 and FR-008 (changing the audience, due date and message, and syncing groups) are part of setting up a request, so T027 to T031 sit in US1 rather than in a separate story.
4. **Reminder sender placed in US3**: The nudge (FR-027) needs the reminder template and sender before the daily task exists, so T055 and T056 sit in US3 and US6 reuses them.
5. **Gating helper location**: T015 creates `server/models/helpers/AcknowledgementHelper.ts`, which plan.md does not name. It keeps the plan-and-preference check in one place, as Decision 10 asks.
6. **"To confirm" route**: The contract has no list endpoint for the Home entry, so T043 adds `acknowledgementRequests.pending` and records it in the contract.
7. **Test tasks**: Included because plan.md names the test files and quickstart.md runs them. The spec does not require TDD.

### Decisions recorded during Phase 3 (User Story 1)

8. **Email template export**: `server/emails/templates/index.ts` registers every file in the directory, so `AcknowledgementRequestEmail` needs no manual export (T022).
9. **First-email scheduling**: `scheduleFirstEmails` lives in `server/commands/acknowledgementAudienceSyncer.ts` rather than the creator, because the update command and group and user events send the same first email (T024). It queues from `afterCommit` and logs queue failures instead of throwing.
10. **In-app confirmation without ON CONFLICT**: T032 locks the caller's audience row with `NO_KEY_UPDATE` and then finds or inserts the response. The lock serialises repeats from the same person, and the unique key on `(requestId, documentId, userId, round)` stays as the backstop. Closed or withdrawn requests return 409.
11. **Read access for the audience (FR-006)**: `grantAudienceReadAccess` adds a direct Read membership for audience members who are not already covered by a document or collection membership. Collections with team-wide permission still receive direct memberships, which over-grants for now. Nested-document grants belong to US7.
12. **Owner removals keep confirmed rows**: when an owner removes someone from the audience through `acknowledgementRequests.update`, their row is kept if they have responded in the current round, the same rule as FR-008.
13. **Removal from a group**: a person who is still covered by another group in the audience keeps their row, and the row moves to that group. Otherwise the row is deleted only when they have no response in the current round.
14. **Suspended and deleted people**: `users.suspend` and `users.delete` are listed in the processor, as T031 asks, but perform no change, because such people stay in the audience (FR-032).
15. **Conflict error**: `ConflictError` (HTTP 409, id `conflict`) is added to `server/errors.ts` for the open-request and closed-request refusals.
16. **Info payload**: `acknowledgementRequests.info` adds `confirmedCount` and a `viewer` object (`inAudience`, `status`, `acknowledgedAt`) to the request. It never returns names or other people's statuses (FR-030).
17. **Pending contract**: `acknowledgementRequests.pending` is added to `contracts/acknowledgements-api.md` (T043).
18. **To confirm location**: the folder `app/scenes/Home/` does not exist, so the list is `app/components/AcknowledgementsToConfirm.tsx`, rendered from `app/scenes/Home.tsx` (T044).
19. **Audience count in the dialog**: the live figure in `AcknowledgementRequestDialog` is an estimate ("Up to N people") from the loaded group member counts, because groups can overlap. The server computes the exact count on create.
20. **Feature gate in tests**: the plan gate returns Community for every team, so tests stub `Team.prototype.entitlements` only, and `Team.plan` and `PlanHelper` are unchanged.
21. **Banner loading**: `AcknowledgementBanner` loads the document's info on mount for non-draft documents and ignores load failures, so a failed load only hides the banner.
22. **Signed-out link states**: `loadAcknowledgementLink` (`server/commands/acknowledgementLinkLoader.ts`) resolves in this order: invalid token, missing or disabled request, person or workspace not applicable (invalid), stale round, existing response for the round (confirmed), closed or withdrawn (closed), otherwise outstanding. A person who has confirmed keeps seeing their confirmation after the request closes.
23. **Suspended people on email links**: a suspended user gets `invalid` and cannot confirm by email, although they stay in the audience (FR-032). The contract does not cover this, so product should confirm.
24. **Refusals are not HTTP errors**: `info` and `confirm` return 200 with a `state`, so a bad token and a closed or stale link look the same from the status code. Only a missing typed name returns 400, because the token is already known to be valid there.
25. **Info is POST only**: the signed-out endpoints follow the RPC style. A page load is a GET on `/acknowledge/:token` (or `/open/:token`), which records nothing.
26. **Policy text source**: the policy is rendered from the document's current content, including deleted documents (`paranoid: false`). The contract's "latest confirmed revision" rule is not implemented.
27. **Rate limits**: `info` and `confirm` share a per-token limit of 30 requests per minute, keyed by the credential hash, and each endpoint also uses `RateLimiterStrategy.TwentyFivePerMinute` per IP.
28. **Share domains**: `/acknowledge/:token` and `/open/:token` return 404 on a share domain (`ctx.state.rootShare`) and are not registered in the signed-in client routes there.
29. **Policy rendering**: the pages show the server-rendered document HTML with `dangerouslySetInnerHTML`, as the public share SSR does. No link is built from user data on these pages, so `sanitizeUrl` is not called here.

### Decisions recorded during Phase 5 (User Story 3)

30. **Nudge permission**: `acknowledgementRequests.nudge` follows the contract's "anyone who can edit the document, workspace admins" rule. It loads the document with the caller's membership and checks `update` on the document, as the updater does, rather than the request-level policy. The report and its privacy rules still use the `report` policy.
31. **Reminder sender skips suspended people**: `acknowledgementReminderSender` leaves out suspended accounts, as FR-032 and Decision 23 do. The reminder `beforeSend` also returns false for them, so the mailer is not called.
32. **Earlier rounds use the current due date**: the report derives statuses for an earlier round with the request's current `dueAt`, so overdue or outstanding labels on past rounds describe the current due date. The spec does not give a per-round due date.
33. **Withdrawn requests have no report**: `AcknowledgementRequest.report` returns no rows for a withdrawn request and keeps the progress and earlier rounds. The status filter is applied in SQL and uses the same order as `presentedStatusFor`.
34. **Presenter gating**: `presentAcknowledgementReport` omits the per-person rows unless `canViewDetails` is true. The route passes true only after the `report` policy check, so a regular member gets 403 before any audience row is read.
35. **Nudge response shape**: the nudge returns `{ "sent": n }` at the top level, as the contract shows, not inside `data`.
36. **Reminder email tests**: `AcknowledgementReminderEmail.test.ts` sits next to the other email template tests and covers the `beforeSend` cases for a confirmed person, a closed or withdrawn request and a changed round.
37. **Live report refresh**: the existing `acknowledgement_responses.create` and request update events reload a loaded report, so no server change was needed. The response event now carries `requestId`, which the client uses to match the open report.

### Decisions recorded during Phase 6 (User Story 4)

38. **Shared in-person insert**: `recordInPersonResponses` (`server/commands/acknowledgementInPersonRecorder.ts`) is used by both the manual pick and the sign-in sheet. It locks the audience rows with `NO_KEY_UPDATE`, as the in-app path does, then filters out people who already confirmed in the round, and inserts with `ON CONFLICT DO NOTHING` as the backstop. It writes one `acknowledgement_responses.record_in_person` event per call that records at least one row.
39. **Manager rule**: the in-person and sign-in sheet checks use the existing `recordInPerson` policy with the audience groups. A group admin of a group in the audience passes, any workspace group admin passes for "Everyone" (Decision 1), and workspace admins pass as the contract's permissions table says. The policy is checked before the sheet is read.
40. **Recorder fields**: in-person rows store `ip` and `userAgent` as null, because the request comes from the manager and not from the person. `briefingDate` defaults to today's date in UTC.
41. **Response shapes**: `recordInPerson` returns `{ recorded, skipped }`, where `skipped` counts entries that were not written, because the person is not in the audience or already confirmed. `importSignInSheet` returns `{ recorded, unmatched }`, and already-confirmed rows are kept silently.
42. **Sign-in sheet limits**: the sheet is refused with 400 when it has more than 2,000 data rows (blank lines do not count) or more than 1 MiB, checked while the file is read. A missing `email` column or a date that is not YYYY-MM-DD is refused the same way, before any row is written. Line numbers count the header as line 1.
43. **Audience syncer fix**: the group member query in `acknowledgementAudienceSyncer.ts` now names its user include with `association: "user"`. `GroupUser` has two `User` relations, so the unaliased include failed, and group audiences could not be created. Phase 1 tests did not cover this path.
44. **Live refresh**: the report reloads after a manual record or upload, but other open views do not update live. The websocket processor has no case for `record_in_person`, so this is a known gap.
45. **Tick list scope**: the tick list sits in the report, which only the owner and workspace admins can open (the `report` policy). A group manager who is not an owner can record through the API, but the UI for that role is not built.
46. **Multipart parsing**: the sheet upload uses the `multipart` middleware with the 1 MiB limit, and the body parser writes the upload to a temporary file before the streamed read starts. The size check therefore limits reading, but does not stop the parser from receiving the upload first.


### Decisions recorded during Phase 7 (User Story 5)

47. **PDF seam, not a renderer**: `ExportAcknowledgementTask` (`server/queues/tasks/ExportAcknowledgementTask.ts`) takes an injectable `PolicyPdfRenderer`. The default returns null, because this build has no PDF renderer (Decision 9). The CSV header then says the PDF is not available in this build, and the ZIP still contains the CSV and the revision copies. A licensed build can pass its own renderer through the constructor. The renderer is called only for a document that is still available, and the result is written as `policy.pdf`.
48. **Stored copies for archived or deleted documents**: each distinct stored revision that a confirmed response points to is written as Markdown to `policy-revisions/<revisionId>.md`. This is used instead of a PDF, so FR-037 is met only in Markdown until a renderer exists. A response with no revision, or whose revision row has been purged, is marked "Could not be recovered" in the CSV.
49. **Extra CSV columns**: FR-036 lists seven columns. The CSV adds a "Policy revision" column, and header rows for round, exported time, document status and the PDF note. The header carries the document title and last-updated date, as FR-036 asks.
50. **Aggregate limit on stored copies**: ZipHelper read limits do not apply to this write path (Decision 9, T002). The task instead caps the bytes of stored copies it reads at 256 MiB per export. It stops reading at the first copy that takes the total over the cap, and the export fails with a validation error that the owner sees in the failure email. The cap is a constructor option so tests can lower it.
51. **Export queued through the existing file operation pattern**: the file operation uses the new `FileOperationFormat.AcknowledgementZip` (`outline-acknowledgements`), and its options name the request and round. The task extends `BaseTask` directly, because `ExportTask` assumes a document or collection source. The owner is notified through the existing `ExportCompleted` notification, which sends `ExportSuccessEmail` or `ExportFailureEmail`. The task is queued after commit, and a queue failure is logged, as with the other non-fatal scheduling in this feature.
52. **Round and authorization**: `acknowledgementRequests.export` takes an optional `round` (default: the current round). A round outside 1 to the current round returns 400. The route checks the plan gate, the request's workspace, and `update` on the document or workspace admin before the command writes anything. A closed request is exportable (FR-033).
53. **Registration (T073)**: `server/queues/tasks/index.ts` registers every file in its directory by name, so the task needs no edit. This is not covered by a separate test.
54. **Export button progress**: "Export evidence" is disabled while the request is in flight, then a toast says the owner will receive an email. Progress of the build itself is not shown in the report. The file's state appears in the file operations list through the existing events. Live progress in the report is not built.
55. **Test seams**: the tests spy on `FileStorage.store` instead of mocking the module. The task's copy of the storage module was already loaded, so a module mock did not reach it. No mail is sent on this path (the notification processor queues the email), so the mailer is not mocked.
56. **Open item**: the PDF part of FR-035 and FR-036 stays open until product confirms a renderer (Decision 9). Until then the evidence export is a CSV with copies of the stored revisions, and the CSV says the PDF is not included.

### Decisions recorded during Phase 8 (User Story 6)

57. **Shared locking prelude**: the plan gate, the request lock, the workspace check, the document `update` check and the open-status check are one helper (`lockOpenRequest`) in `acknowledgementRequestUpdater.ts`. `askAgain` and the audience update both use it, so they refuse the same cases in the same order.
58. **Round start is explicit**: only `askAgain` changes `round`. Document updates have no hook into the acknowledgements code, so an edit starts no round and sends no email (FR-024). The test covers this.
59. **Ask-again event name**: the event is written as `ask_again` and the model adds the `acknowledgement_requests.` namespace, because `insertEvent` rejects names that contain a period. The websocket processor and the client handle the namespaced name, and the report reloads on it.
60. **First email counts as today's message**: `askAgain` sets `lastReminderAt` to now for every audience row, so the daily task does not send a reminder to the same person on the day the round starts. This also means a manual nudge the same day skips those people. Product should confirm.
61. **Reminder selection**: the task loads open requests due before the start of today plus four days, then keeps those whose calendar-day gap to `dueAt` is 3, 0, or a negative multiple of 7. The SQL filter is coarse, so overdue requests still count against the run's `limit`. Each request is re-checked under a `NO_KEY_UPDATE` lock in its own transaction, and a failure on one request is logged and does not stop the rest.
62. **Registration (T081)**: `server/queues/tasks/index.ts` registers every file in its directory by name, and `server/services/cron.ts` runs every `CronTask` whose interval matches, so neither file needed an edit. This matches Decision 53.
63. **Test isolation**: the reminder test stubs the entitlement only for the workspace it creates, because rows from other tests stay in the shared test database and the task reminds every enabled workspace.

### Decisions recorded during Phase 9 (User Story 7)

64. **Covered documents are resolved live**: the schema has no table of covered documents, so `coveredDocuments` (`server/commands/acknowledgementCoveredDocuments.ts`) walks the request document's descendants each time it is read. Archived and deleted descendants, and anything below an archived one, are left out. A child added after a request starts is therefore covered from its next read, with no grant and no email for that round. Product should confirm, or a snapshot table should be added.
65. **Drafts are not excluded**: FR-004 and the task name only archived and deleted children, so a draft child is covered. Product should confirm.
66. **Add-user path not refactored**: the read grant is in `grantReadMembership` (`server/commands/documentMembershipGranter.ts`), which repeats the `documents.add_user` sequence (locked lookup, "Shared with me" index, hook-context create) with read permission. `documents.add_user` is unchanged and does not call the helper, so its behaviour cannot change. Routing it through the helper is a follow-up once a test proves the behaviour is identical. This is the duplication T084 allowed (see Decision 13 in research.md).
67. **Sourced grants**: the membership model copies a membership on a document to its descendants as sourced rows, as sharing does. A grant on the request document therefore also gives chapter access through sourced rows, and the member's own direct rows are kept.
68. **Pack confirmation**: the in-app and email paths write one response per covered document that the person has not confirmed, in one transaction, each with its own event. The returned response is the one for the request document. A pack is complete only when every covered document has a response. The info endpoint, the "To confirm" list and the email link loader apply this rule.
69. **Pack rule not applied to the report, nudge or reminders**: `AcknowledgementRequest.report`, the nudge and the daily reminder still judge confirmation by the request document's response. The two agree because writes cover every document at once, but they can differ after a covered document is added to a request that people have already confirmed. Follow-up.
70. **Banner on nested documents**: `acknowledgementRequests.info` returns the nearest open request that covers the viewed document, so each chapter shows the pack. `viewer` adds `documentsConfirmed`, `documentsTotal` and `nextDocument` (id, title, url). `confirmedCount` counts people who have confirmed the whole pack. The banner shows the pack line only to people in the audience and checks the link with `sanitizeUrl`.
71. **Refusing a coverNested change**: the update schema validates an optional boolean, so the value is not silently dropped. The command refuses a value that differs from the stored one with `ConflictError` (409). Sending the current value is accepted, and the open-request check needs the stored value, so the refusal lives in the command.
72. **Grants for new audience members**: `joinAudience` (group and everyone joins) and `replaceAudience` (owner edits) also grant read on every covered document through `grantAudienceReadAccess`, which now takes a list of documents.
73. **Tests beyond T089**: the email confirmation path has a pack test in `acknowledgementLinks.test.ts`, and the banner has a pack progress test. The route tests cover the required cases.

### Decisions recorded during Phase 10 (User Story 8)

74. **Withdrawal reason**: the schema has no column for the reason, and no migration was added for it. The optional reason is trimmed, capped at 1,000 characters, and stored in the `acknowledgement_requests.withdraw` event data only. Product may want a column later.
75. **Shared close and withdraw checks**: `close` and `withdraw` use `lockOpenRequest`, so they refuse the same cases in the same order as the other writes. The auto-close task reuses the write through `closeLockedRequest` with `automatic: true` in the event data.
76. **Auto-close ignores the workspace gate**: `AcknowledgementCloseTask` does not check the plan gate or the workspace preference, unlike the reminder task. A request in a workspace where the feature is off still closes after 30 days, and nothing is deleted. Product should confirm.
77. **Export refuses withdrawn requests**: `acknowledgementRequests.export` returns 409 for a withdrawn request, so it cannot produce evidence for a request that disappears from the report.
78. **Filters already in place**: `info`, `pending` and the covering lookup already require `open` status, and the report conditions are combined with `Op.and`. The report of a withdrawn request keeps its progress and returns no rows (Decision 33).
79. **Withdraw dialog has no reason field**: the route and store accept the optional reason, but the confirmation dialog does not ask for one.
80. **Registration (T094)**: `server/queues/tasks/index.ts` registers the task by filename (Decision 62), so no edit was needed.

### Decisions recorded during Phase 11 (Polish)

81. **Workspace toggle location (T097)**: the `TeamPreference.AcknowledgementsEnabled` switch is in `app/scenes/Settings/Details.tsx` (workspace settings, with the other team preferences), not `Preferences.tsx`. That page holds per-person preferences, and writing a team preference needs workspace admin rights. The switch shows only when the plan includes the feature, the same as the menu entry. The gate moved to `shared/utils/acknowledgements.ts`, so the banner, the document menu and the server use one check. `server/models/helpers/AcknowledgementHelper.ts` re-exports it.
82. **Banner gate (T097)**: `AcknowledgementBanner` now checks the same plan and preference gate before it loads or shows anything. Tests cover a workspace with the preference off and a plan without the feature.
83. **Notifications (T098)**: the feature creates no in-app or chat notification for requests, confirmations or reminders. Requests and reminders are email only (FR-041 keeps them always sent). The only in-app notification is the export-complete notification, which `ExportAcknowledgementTask` already gates on `subscribedToEventType(ExportCompleted)`. That gate also governs its email. A test confirms an opted-out owner gets no notification. No chat processor handles acknowledgement events. Any future in-app or chat notification must use the same gate.
84. **Audit coverage (T099)**: each write in the Events table writes exactly one `Event`, through the model hooks (`updateWithCtx` and `createWithCtx`) or `Event.createFromContext` (in-person recorder and exporter). `ask_again`, `close` (and auto-close), `withdraw`, `export`, `record_in_person` and `import sign-in sheet` each write one event per call, and each in-app and email confirmation writes one event per response row. A pack confirmation therefore writes one event per covered document (Decision 68). Extra events that the table does not list are existing patterns: the export also writes `file_operations.create` and the task writes `fileOperations.update`, and audience count changes from group events write `acknowledgement_requests.update`. No gap was found, so no command changed.
85. **Lint and format (T100)**: `corepack yarn lint` has no errors in the changed files. One error was fixed, a restricted `@shared/types` import in the new shared helper. `oxfmt --check` flags only `server/migrations/20261224021108-create-acknowledgement-requests-and-audience.js` in the changed set. It is the Phase 2 migration, which the Phase 11 instructions say to note and not rewrite. The repo-wide format check also flags `server/models/Integration.ts` and `shared/editor/commands/table.test.ts`, both untouched by this feature. The lint warnings in the repo are pre-existing.
86. **JSDoc (T101)**: the React wrappers (`AcknowledgementBanner`, `AcknowledgementRequestDialog`, `AcknowledgementsToConfirm`, `AcknowledgementReport`, `AcknowledgementReportRow`) gained `@param` and `@returns`. Classes need only a description. Public getters `cron` and `options` on the reminder and close tasks follow the `BaseTask` pattern and were left as they are.
87. **Unit tests (T102)**: all eight quickstart files pass, run one at a time, along with `AcknowledgementHelper.test.ts`. The banner test was extended with two gating cases, and the export test with two notification cases (T098).
88. **End-to-end (T103)**: not done. The plan gate returns Community for every team (`Team.entitlements` and `PlanHelper`), and Community includes only `DocumentOwners`. The request menu entry, the banner, the "To confirm" list and the report are therefore hidden in a running instance, so scenarios 1 to 7 cannot be driven through the UI. Making them visible would need a gate override, which this phase forbids. The verify-outline run is still needed once the gate is resolved, and then the scenarios can be covered with screenshots and traces.
89. **Clean migration (T104)**: a fresh database `outline_ack_clean` was created in `ack-pg-p1`, and `DATABASE_URL` was set for the `db:migrate` run only. All migrations applied with no error. The partial unique index `acknowledgement_requests_document_id_open` rejects a second open request for the same document, and a closed request does not conflict. `acknowledgement_responses` has no update or destroy method in the model and no route that changes or removes a response (the only routes are the three create routes). Its foreign keys are `RESTRICT`, except `revisionId`, which is `ON DELETE SET NULL`. Purging a revision therefore updates response rows at the database level. This is the only database-level change, and it is not an application path.

---

## Completion Summary

- **Total tasks**: 104 (Setup 6, Foundational 15, US1 23, US2 7, US3 11, US4 6, US5 7, US6 7, US7 7, US8 7, Polish 8)
- **Tasks per user story**: US1 23, US2 7, US3 11, US4 6, US5 7, US6 7, US7 7, US8 7
- **Suggested MVP scope**: Phases 1 to 3 (Setup, Foundational, US1), which gives the in-app request and confirmation loop
- **Independent test criteria**: given in the **Independent Test** line of each story phase above
