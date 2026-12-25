---

description: "Task list for implementing Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Technical Context and Risks table, `quickstart.md` ("Automated checks") and `contracts/authorization.md` ("Negative cases that must have a request or system spec") all require specs, so each story has test tasks. Write them with `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single repository, Discourse core: Rails backend at the repository root (`app/`, `lib/`, `config/`, `db/`, `spec/`), Ember frontend under `frontend/discourse/`.
- Migration files are created with `bin/rails g migration <Name>`; the timestamp prefix is written as `*` below.
- `data-model.md` is the canonical source for column types, nullability, enum values, length limits and indexes. Tasks cite fields as `table.column` and do not repeat the constraints.
- Document shorthand used in tasks: `D<n>` = decision in `research.md`; `P<n>` = party rule and `N<n>` = numbered negative case in `contracts/authorization.md`; `FR-…`, `SC-…` = `spec.md`.

## Decisions made while generating these tasks

Nobody was available for clarification; these calls were made here and should be reviewed with the open points listed in `plan.md` ("Open points for human confirmation").

- **Tests are generated** (see **Tests** above), placed before implementation in each story.
- **Tables shared by several stories** (`dsa_cases`, `dsa_case_counters`, `dsa_case_parties`, `dsa_appeals`, `dsa_case_events`) are created in Phase 2 because decision capture writes them before any story runs. Tables used first by one story are created in that story.
- **US2 builds on US1** (an appeal must be filed before it can be reviewed); `plan.md` treats A + B + C as the minimum viable slice, so the MVP is Phases 1–4. US3 depends on US1 and US2; US5 depends on US4 (email-code access); US4, US6 and US7 need only US1 and US2.
- **Split of work that touches two stories**: the `account_deleted` and `no_action` outcome appliers are in US4, because only parties without an account can reach those cases; basic evidence (uploads and stored links) is in US1 and forum-link cards and external previews are in US6, as in the plan's phases B and G; the notification renderer is in US2 with the team reply that first produces it.
- **JSON:API Kit**: no task uses or changes it (D14). If a task appears to need a change under the JSON:API Kit paths in `CODEOWNERS`, stop and raise it with the engineer instead of editing the Kit.
- **Unconfirmed product and security calls** (D5 login side effects, D7 files without secure uploads, D11 automatic notice linking, D17 no reply emails to suspended members, and the nine PRD departures in the spec's Assumptions) are implemented as planned; no task depends on their confirmation.

## Decisions made while implementing

Nobody was available for clarification; these calls were made during implementation and should be reviewed together with the list above.

- **Case references are allocated on first use**, not when a decision starts, so decisions that never quote a reference leave no gap in the numbering. A case is also recorded without a statement when its reference was already quoted in a message.
- **Measures of a decision that changed nothing** (for example "keep hidden") are inferred from the statement payload and the current state, by the same code as the backfill.
- **Decision messages**: `Dsa::AppealInstructions.message_options` takes the decision type and, where known, the case and the recipient. Authors of replies removed with a post, other accounts silenced with the member, queued-post revisions and sign-up rejections keep the email line, because they are not parties to a case.
- **One appeal per case.** A second root party contests the same decision by adding its own appeal message to the open appeal; the window limits the first filing only (P5).
- **Party JSON shows the outcome and its reason only once application is no longer pending**, so a party is never told an outcome that has not been attempted.
- **Additions to the contracts**: message `from` can be `party` (a representative reading the represented party's message); `draft` carries `evidence_items` so the form can show pending files; the reviewer record carries `can_retry_application`; the current-user payload carries `can_see_dsa_appeals` and the notice message's topic payload carries `dsa_notice` (both `Fields` interfaces and type tests were updated, which the last note below did not foresee).
- **Appeal mode**: public asset actions the page shell needs are listed in `ApplicationController::APPEAL_MODE_ASSET_ACTIONS`; `GET /session/current` (404, no user) and `GET /session/csrf` (token only) are reachable, because the client cannot make any state-changing call without a CSRF token; message bus polls are refused. Password reset, account activation and invite acceptance sign a member in as they do today, so for an eligible suspended member they also open appeal mode; they do not add the screened-IP check of the sign-in endpoints. **Needs human confirmation.**
- **DiscourseConnect and invite-code sign-in in appeal mode** do not redeem invites, and the anonymous action is not replayed.
- **Per-case verification limit** answers with the same generic 422 as a wrong code rather than 429, because only a token bound to a party knows its case (N2).
- **Evidence cards for parties without an account** are withheld on sign-in-required sites, since an anonymous reader could not see the post either. A party's own deleted post is shown to them only when it is the content the case is about (D7, P7); FR-024 could be read more broadly.
- **The register follows the site's sign-in requirement** (`contracts/public-and-admin.md`), although `contracts/party-api.md` lists it with the pages that skip the login redirect.
- **A reviewer assigned to an appeal who then leaves the routed team gets 403**, not 404, on its actions (N10).
- **"Nobody eligible" alerts** are raised by the daily `Jobs::DsaAppealsMaintenance`, not at filing time.
- **Two open notices from the same address about the same target** become one party of the case.
- **Uploads** are created for the party's account, or the system user for parties without one, and are subject to the site's normal file rules.
- **Reply-email unsubscribe keys** are derived (HMAC of the party id) so every email to a party carries the same working link; only the digest is stored.
- **Unique party addresses** use an expression index on `COALESCE(represented_party_id, 0)` rather than `NULLS NOT DISTINCT`, to keep PostgreSQL 13–14 working.
- **No validator in the other direction**: `dsa_reporting_enabled` can be turned off while `dsa_appeals_enabled` is on; `Dsa::Appeals.active?` then reports the feature as off.
- **Admin export** has a button on the register page, shown to admins only, in addition to the existing export endpoint (FR-062).
- **T187**: the section index `docs/developer-guides/docs/03-code-internals/index.md` holds only front matter and lists no page by hand, so the new page is not linked from it; it is picked up like its siblings.
- **T191**: there is no development site in the environment this was implemented in. The quickstart scenarios were exercised in a real browser through the system specs in `spec/system/dsa_appeals/` instead of by hand. Not driven in the browser: scenario 3 (limited reversal; covered by `spec/lib/dsa/appeal/outcome_applier_spec.rb`), the past-date case of scenario 4 (covered by the `Decide` service spec) and the export download of scenario 9 (covered by request and job specs). A manual pass on a development site is still worth doing before release.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, activation switch and enum values that every later phase reads

- [X] T001 Add the six site settings listed in data-model.md → "Enums and settings" (defaults, `client` flags and minimum per D12) to `config/site_settings.yml`, with their names and descriptions in `config/locales/server.en.yml`; follow `.skills/discourse-site-settings`
- [X] T002 Add the validator that refuses `dsa_appeals_enabled` while `dsa_reporting_enabled` is off (D12) in `lib/site_settings/validations.rb`, its error string in `config/locales/server.en.yml`, and cases in `spec/lib/site_settings/validations_spec.rb`
- [X] T003 [P] Create `Dsa::Appeals` with `active?` (contracts/authorization.md → "Feature gate") in `lib/dsa/appeals.rb`, with `spec/lib/dsa/appeals_spec.rb`
- [X] T004 [P] Add `dsa_appeal_update` to `Notification.types` (data-model.md → "Enums and settings") in `app/models/notification.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Every decision gets a case, a reference and a last appeal date; decision messages carry them (plan phase A; FR-001 to FR-007, FR-064, FR-065)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T005 Generate and write the migration creating `dsa_case_counters` and `dsa_cases` with their indexes in `db/migrate/*_create_dsa_cases.rb`, following `.skills/discourse-migration`. Columns as defined in data-model.md: `dsa_case_counters.year`, `dsa_case_counters.last_number`, `dsa_cases.reference`, `dsa_cases.year`, `dsa_cases.number`, `dsa_cases.dsa_statement_of_record_id`, `dsa_cases.reviewable_id`, `dsa_cases.decision_type`, `dsa_cases.decided_at`, `dsa_cases.appealable_until`, `dsa_cases.decided_by_id`, `dsa_cases.target_user_id`, `dsa_cases.target_post_id`, `dsa_cases.target_topic_id`, `dsa_cases.category_id`, `dsa_cases.content_url`, `dsa_cases.facts`, `dsa_cases.measures`, `dsa_cases.content_snapshot`, `dsa_cases.created_at`, `dsa_cases.updated_at`
- [X] T006 [P] Generate and write the migration creating `dsa_case_parties` with its partial unique indexes in `db/migrate/*_create_dsa_case_parties.rb`. Columns as defined in data-model.md: `dsa_case_parties.dsa_case_id`, `dsa_case_parties.role`, `dsa_case_parties.user_id`, `dsa_case_parties.email`, `dsa_case_parties.email_digest`, `dsa_case_parties.represented_party_id`, `dsa_case_parties.dsa_notice_id`, `dsa_case_parties.joined_at`, `dsa_case_parties.removed_at`, `dsa_case_parties.locale`, `dsa_case_parties.reply_emails_disabled_at`, `dsa_case_parties.last_reply_email_at`, `dsa_case_parties.unsubscribe_key_digest`, `dsa_case_parties.created_at`, `dsa_case_parties.updated_at`
- [X] T007 [P] Generate and write the migration creating `dsa_appeals` with its indexes and the "decided ⇒ outcome fields present" check constraint in `db/migrate/*_create_dsa_appeals.rb`. Columns as defined in data-model.md: `dsa_appeals.dsa_case_id`, `dsa_appeals.status`, `dsa_appeals.filed_at`, `dsa_appeals.filed_by_party_id`, `dsa_appeals.routed_category_id`, `dsa_appeals.assigned_to_id`, `dsa_appeals.decided_by_id`, `dsa_appeals.decided_at`, `dsa_appeals.outcome`, `dsa_appeals.outcome_reason`, `dsa_appeals.modified_until`, `dsa_appeals.application_status`, `dsa_appeals.outcome_applied_at`, `dsa_appeals.application_attempts`, `dsa_appeals.application_result`, `dsa_appeals.application_error`, `dsa_appeals.created_at`, `dsa_appeals.updated_at`
- [X] T008 [P] Generate and write the migration creating `dsa_case_events` with its index in `db/migrate/*_create_dsa_case_events.rb`. Columns as defined in data-model.md: `dsa_case_events.dsa_case_id`, `dsa_case_events.event_type`, `dsa_case_events.actor_user_id`, `dsa_case_events.actor_party_id`, `dsa_case_events.data`, `dsa_case_events.created_at`
- [X] T009 [P] Create `Dsa::CaseCounter` with the upsert allocation of D2 (`dsa_case_counters.year`, `dsa_case_counters.last_number` per data-model.md) in `app/models/dsa/case_counter.rb`
- [X] T010 [P] Create `Dsa::Case` in `app/models/dsa/case.rb`: `decision_type` enum (data-model.md `dsa_cases.decision_type`), reference formatting (data-model.md `dsa_cases.reference`), associations, typed readers for the entries of data-model.md `dsa_cases.measures`, and `appealable_in_product?` implementing the "Rules" under `dsa_cases` in data-model.md
- [X] T011 [P] Create `Dsa::CaseParty` in `app/models/dsa/case_party.rb`: `role` enum (data-model.md `dsa_case_parties.role`), `active` scope on data-model.md `dsa_case_parties.removed_at`, `conversation_party_id`, the email normalisation and HMAC digest helper for data-model.md `dsa_case_parties.email` / `dsa_case_parties.email_digest`, and the validation of data-model.md `dsa_case_parties.represented_party_id`
- [X] T012 [P] Create `Dsa::Appeal` in `app/models/dsa/appeal.rb`: enums for data-model.md `dsa_appeals.status`, `dsa_appeals.outcome` and `dsa_appeals.application_status`, the state transitions drawn under `dsa_appeals` in data-model.md, and the `outcome_applied?` reader on data-model.md `dsa_appeals.outcome_applied_at`
- [X] T013 [P] Create `Dsa::CaseEvent` with the `event_type` enum (data-model.md `dsa_case_events.event_type`) and a `record!` helper in `app/models/dsa/case_event.rb`
- [X] T014 [P] Create fabricators for cases (one per decision type, with matching measures), parties, appeals and events in `spec/fabricators/dsa_case_fabricator.rb`

### Decision capture and messages

- [X] T015 [P] Create `Dsa::DecisionContext` (`ActiveSupport::CurrentAttributes` holding the allocated reference and last appeal date, D4) in `lib/dsa/decision_context.rb`
- [X] T016 Create `Dsa::Case::Recorder` in `lib/dsa/case/recorder.rb`: snapshot the target post and user before the action, diff after it into data-model.md `dsa_cases.measures`, fill data-model.md `dsa_cases.content_snapshot`, choose data-model.md `dsa_cases.decision_type` as the most severe measure (else `other`), compute data-model.md `dsa_cases.appealable_until` once, set data-model.md `dsa_cases.decided_by_id` and `dsa_cases.category_id`, and create the `affected_member` party (D1, D3; FR-002, FR-006)
- [X] T017 Change `Reviewable#perform` in `app/models/reviewable.rb` to open the decision context and allocate the reference before the action, and to call the recorder in the same transaction as the statement (plan → "Integration points"; D2, D4; FR-001). Cases are recorded whenever statements are, regardless of `dsa_appeals_enabled` (D12)
- [X] T018 Record the screened email and IP entry ids created by a deletion decision into the `account_deleted` entry of data-model.md `dsa_cases.measures`, in `app/services/user_destroyer.rb`
- [X] T019 Change `Dsa::AppealInstructions.message_options` in `lib/dsa/appeal_instructions.rb` to return the case paragraph of contracts/public-and-admin.md → "Decision messages" when a context or explicit case of an appealable type is present and `Dsa::Appeals.active?`, otherwise today's email line; add the paragraph string to `config/locales/server.en.yml` (FR-004)
- [X] T020 Look up the case explicitly (D4) and pass it to the appeal instructions in `account_suspended` and `account_deleted` in `app/mailers/user_notifications.rb`
- [X] T021 [P] Create `Dsa::TeamName` (site team or category team name, category name only when the reading party can see the category, D8; FR-054) in `lib/dsa/team_name.rb`, with its strings in `config/locales/server.en.yml`

### Backfill

- [X] T022 Generate and write the SQL-only migration that gives every existing statement a reference in `created_at` order per year and a last appeal date (D13; FR-007) in `db/migrate/*_backfill_dsa_case_references.rb`, following `.skills/discourse-migration` (no application code)
- [X] T023 Create `Jobs::BackfillDsaCases` in `app/jobs/onceoff/backfill_dsa_cases.rb`: best-effort decision-maker, target, type, measures and affected-member party from reviewable history, plus statements written by old code during the deploy (D13)

### Tests for the foundation

- [X] T024 [P] Model specs: reference format and uniqueness, no duplicate numbers under concurrent allocation, appealability rules, appeal state transitions and the decided check constraint, party conversation identity, in `spec/models/dsa/case_spec.rb`, `spec/models/dsa/case_counter_spec.rb`, `spec/models/dsa/appeal_spec.rb` and `spec/models/dsa/case_party_spec.rb`
- [X] T025 [P] Recorder spec: measures and decision type for each core action (hide, delete, silence, suspend, delete user, combined post removal plus suspension), `other` for non-listed effects, window never below 180 days and not recomputed when the setting changes, in `spec/lib/dsa/case/recorder_spec.rb`
- [X] T026 [P] Extend `spec/models/reviewable_spec.rb`: a case and affected-member party are created with the statement, rolled back with a failed action, and created with `dsa_appeals_enabled` off
- [X] T027 [P] Appeal-instructions spec covering each of the nine call sites in research.md §1 (case paragraph when a case is known and appeals are active; email line for decisions without a statement, for type `other`, and when appeals are off) in `spec/lib/dsa/appeal_instructions_spec.rb`, plus the two mailer cases in `spec/mailers/user_notifications_spec.rb`
- [X] T028 [P] Backfill job spec (known and unknown decision-maker, idempotent re-run) in `spec/jobs/backfill_dsa_cases_spec.rb`

**Checkpoint**: Every review-queue decision has a case and reference; decision messages show it when appeals are enabled

---

## Phase 3: User Story 1 - Affected member appeals a decision with full context (Priority: P1) 🎯 MVP

**Goal**: A signed-in member finds their decisions under My appeals, reads the Decision panel, files an appeal with evidence and follows their conversation with the team (plan phase B)

**Independent Test**: Take a moderation decision from the review queue against a test member's post, sign in as that member, open the case from My appeals, file an appeal and confirm it is stored linked to the decision (quickstart scenarios 1 and 2.1)

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T029 [P] [US1] Guardian spec for party rules P1, P4, P5, P6 and P8 in `spec/lib/guardian/dsa_appeal_guardian_spec.rb`
- [X] T030 [P] [US1] Service specs for `Dsa::Appeal::File` (length and evidence limits, closed window, type `other`, second filing, already decided, rate limit), `Dsa::Appeal::Reply`, `Dsa::Appeal::SaveDraft` and `Dsa::Evidence::Upload` in `spec/services/dsa/appeal/file_spec.rb`, `spec/services/dsa/appeal/reply_spec.rb`, `spec/services/dsa/appeal/save_draft_spec.rb` and `spec/services/dsa/evidence/upload_spec.rb`
- [X] T031 [P] [US1] Serializer specs asserting the exact attribute set of each party serializer and the absence of any staff or other-party attribute in `spec/serializers/dsa/party_case_serializer_spec.rb` and `spec/serializers/dsa/party_case_list_serializer_spec.rb`
- [X] T032 [P] [US1] Request specs for contracts/party-api.md → "My appeals", "Case", messages, draft, uploads, evidence file and case file, including the uniform `404` (N1, N13), the feature gate, and that writing mentions or quotes notifies nobody (FR-027), in `spec/requests/dsa/appeals/cases_controller_spec.rb`, `spec/requests/dsa/appeals/messages_controller_spec.rb` and `spec/requests/dsa/appeals/evidence_controller_spec.rb`
- [X] T033 [P] [US1] Model specs for messages (Markdown-only cooking, immutability, author check constraint) and evidence items (ownership, per-message limit) in `spec/models/dsa/appeal_message_spec.rb` and `spec/models/dsa/appeal_evidence_item_spec.rb`
- [X] T034 [P] [US1] Page objects for My appeals and the case page in `spec/system/page_objects/pages/dsa_appeals.rb` and `spec/system/page_objects/pages/dsa_appeal_case.rb`
- [X] T035 [US1] System spec for acceptance scenarios 1–4, 6 and 7 of US1 (reference in the message, My appeals list, Decision panel contents, validation messages, closed window, non-party refusal) in `spec/system/dsa_appeals/member_appeal_spec.rb`
- [X] T036 [P] [US1] QUnit component tests for the case list, decision panel, appeal form and conversation in `frontend/discourse/tests/integration/components/dsa-appeals/case-list-test.gjs`, `decision-panel-test.gjs`, `appeal-form-test.gjs` and `conversation-test.gjs` (same directory)

### Implementation for User Story 1

- [X] T037 [P] [US1] Generate and write the migration creating `dsa_appeal_messages` with its index and the "exactly one author" check constraint in `db/migrate/*_create_dsa_appeal_messages.rb`. Columns as defined in data-model.md: `dsa_appeal_messages.dsa_case_id`, `dsa_appeal_messages.conversation_party_id`, `dsa_appeal_messages.kind`, `dsa_appeal_messages.author_party_id`, `dsa_appeal_messages.author_user_id`, `dsa_appeal_messages.raw`, `dsa_appeal_messages.cooked`, `dsa_appeal_messages.created_at`
- [X] T038 [P] [US1] Generate and write the migration creating `dsa_appeal_evidence_items` with its indexes in `db/migrate/*_create_dsa_appeal_evidence_items.rb`. Columns as defined in data-model.md: `dsa_appeal_evidence_items.dsa_case_id`, `dsa_appeal_evidence_items.party_id`, `dsa_appeal_evidence_items.dsa_appeal_message_id`, `dsa_appeal_evidence_items.kind`, `dsa_appeal_evidence_items.upload_id`, `dsa_appeal_evidence_items.original_filename`, `dsa_appeal_evidence_items.url`, `dsa_appeal_evidence_items.linked_post_id`, `dsa_appeal_evidence_items.party_could_view`, `dsa_appeal_evidence_items.snapshot`, `dsa_appeal_evidence_items.preview`, `dsa_appeal_evidence_items.captured_at`, `dsa_appeal_evidence_items.created_at`
- [X] T039 [P] [US1] Generate and write the migration creating `dsa_appeal_drafts` in `db/migrate/*_create_dsa_appeal_drafts.rb`. Columns as defined in data-model.md: `dsa_appeal_drafts.party_id`, `dsa_appeal_drafts.raw`, `dsa_appeal_drafts.evidence_item_ids`, `dsa_appeal_drafts.updated_at`
- [X] T040 [P] [US1] Create `Dsa::AppealMessage` in `app/models/dsa/appeal_message.rb`: `kind` enum (data-model.md `dsa_appeal_messages.kind`), length validation by kind (data-model.md `dsa_appeal_messages.raw`), cooking that satisfies data-model.md `dsa_appeal_messages.cooked` (D7; FR-027), read-only after create
- [X] T041 [P] [US1] Create `Dsa::AppealEvidenceItem` in `app/models/dsa/appeal_evidence_item.rb`: `kind` enum (data-model.md `dsa_appeal_evidence_items.kind`), URL validation (data-model.md `dsa_appeal_evidence_items.url`), pending scope on data-model.md `dsa_appeal_evidence_items.dsa_appeal_message_id`, the "Rules" under `dsa_appeal_evidence_items` in data-model.md, and the `UploadReference` association
- [X] T042 [P] [US1] Create `Dsa::AppealDraft` (validation per data-model.md `dsa_appeal_drafts.raw`; ids restricted to the party's pending items per data-model.md `dsa_appeal_drafts.evidence_item_ids`) in `app/models/dsa/appeal_draft.rb`
- [X] T043 [P] [US1] Add fabricators for messages, evidence items and drafts in `spec/fabricators/dsa_appeal_message_fabricator.rb`
- [X] T044 [P] [US1] Create `Dsa::AppealRateLimiter` with the File, Reply, Upload and Case-file limits of research.md §3 in `lib/dsa/appeal_rate_limiter.rb` (FR-028)
- [X] T045 [US1] Create `DsaAppealGuardian` with party rules P1, P4, P5, P6 and P8 (no site posting permission consulted; FR-037) in `lib/guardian/dsa_appeal_guardian.rb` and include it in `lib/guardian.rb`
- [X] T046 [US1] Implement `Dsa::Appeal::File` in `app/services/dsa/appeal/file.rb` with `.skills/discourse-service-authoring`: contract for the explanation (data-model.md `dsa_appeal_messages.raw`, `appeal` kind) and for `evidence_item_ids` plus `links` (item limit under `dsa_appeal_evidence_items` in data-model.md); policies for window, type and "already filed / decided" (P5); creates the appeal (data-model.md `dsa_appeals.status`, `dsa_appeals.filed_at`, `dsa_appeals.filed_by_party_id`), the `appeal` message, link evidence items classified as `external_link` or `forum_link` by host, attaches pending uploads, clears the draft and records `filed` and `evidence_added` events (FR-021, FR-067)
- [X] T047 [P] [US1] Implement `Dsa::Appeal::Reply` (reply length per data-model.md `dsa_appeal_messages.raw`; refused once the appeal is decided, FR-053; records `party_replied`) in `app/services/dsa/appeal/reply.rb`
- [X] T048 [P] [US1] Implement `Dsa::Appeal::SaveDraft` (upsert and delete of the party's draft per data-model.md `dsa_appeal_drafts.party_id`) in `app/services/dsa/appeal/save_draft.rb`
- [X] T049 [P] [US1] Implement `Dsa::Evidence::Upload` in `app/services/dsa/evidence/upload.rb`: create the upload for the party with the site's type and size rules, mark it secure with no access-control post when secure uploads are on, reference rather than re-flag an existing identical upload, create the pending item with data-model.md `dsa_appeal_evidence_items.upload_id` and `dsa_appeal_evidence_items.original_filename` (D7; FR-026)
- [X] T050 [P] [US1] Create `Dsa::PartyMessageSerializer` and `Dsa::PartyEvidenceSerializer` with exactly the `messages[]` and `evidence[]` fields of contracts/party-api.md (team messages carry only `from: "team"`; no upload URL, short URL or hash; link items serialized as the URL with `card: null` until US6) in `app/serializers/dsa/party_message_serializer.rb` and `app/serializers/dsa/party_evidence_serializer.rb`
- [X] T051 [US1] Create `Dsa::PartyCaseSerializer` and `Dsa::PartyCaseListSerializer` with exactly the shapes of contracts/party-api.md → `GET /appeals/cases/:reference.json` and `GET /appeals/cases.json`, following the "Field visibility" table in data-model.md (rule not recorded yet when the statement is pending; `account` and `content` for the affected member's side only; `dispute_settlement_information`, FR-059; `outcome_applied` only from data-model.md `dsa_appeals.outcome_applied_at`), with no shared base carrying identities (D8), in `app/serializers/dsa/party_case_serializer.rb` and `app/serializers/dsa/party_case_list_serializer.rb`
- [X] T052 [US1] Create `Dsa::Appeals::BaseController` in `app/controllers/dsa/appeals/base_controller.rb`: `404` unless `Dsa::Appeals.active?`, acting-party resolution from `current_user` (step 1 of contracts/party-api.md → "Common rules"), the single uniform refusal for every `:reference` failure (FR-016), no login redirect for the HTML shells
- [X] T053 [US1] Create `Dsa::Appeals::CasesController` (HTML shells for `/appeals` and `/appeals/:reference`, `index`, `show`, `appeal`, case-file download) in `app/controllers/dsa/appeals/cases_controller.rb`, mapping service outcomes to the statuses in contracts/party-api.md
- [X] T054 [P] [US1] Create `Dsa::Appeals::MessagesController` (`create`, draft `update` and `destroy`) in `app/controllers/dsa/appeals/messages_controller.rb`
- [X] T055 [P] [US1] Create `Dsa::Appeals::EvidenceController` (`create` upload; `file` streaming with the headers in contracts/party-api.md, own conversation only, P6) in `app/controllers/dsa/appeals/evidence_controller.rb`
- [X] T056 [P] [US1] Create `Dsa::CaseFile` rendering the plain-text case file from the party serializers and name-free events (`dsa_case_events.event_type` and `dsa_case_events.created_at` only, per data-model.md; D17; FR-056) in `lib/dsa/case_file.rb`, with `spec/lib/dsa/case_file_spec.rb`
- [X] T057 [US1] Add the party routes of contracts/party-api.md for cases, appeal, messages, draft, uploads, evidence file and case file, with `:reference` constrained to `/DSA-\d{4}-\d{6}/`, to `config/routes.rb`
- [X] T058 [P] [US1] Create the scheduled `Jobs::DsaAppealsMaintenance` purging pending evidence items older than the limit in data-model.md `dsa_appeal_evidence_items.dsa_appeal_message_id` (and their unreferenced uploads) in `app/jobs/scheduled/dsa_appeals_maintenance.rb`, with `spec/jobs/dsa_appeals_maintenance_spec.rb`
- [X] T059 [US1] Add the `appeals` routes (index, `case`) to `frontend/discourse/app/routes/app-route-map.js` and create `frontend/discourse/app/routes/appeals/index.js` and `frontend/discourse/app/routes/appeals/case.js` loading the party endpoints with `ajax` into plain tracked state (D16)
- [X] T060 [P] [US1] Create the My appeals list component from ui-kit primitives in `frontend/discourse/app/components/dsa-appeals/case-list.gjs` and the template `frontend/discourse/app/templates/appeals/index.gjs`
- [X] T061 [P] [US1] Create the Decision panel (type, rule or "not recorded yet", facts, date, status, account and content for the affected member's side) in `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs`
- [X] T062 [P] [US1] Create the appeal and reply form with FormKit, including draft save and restore, in `frontend/discourse/app/components/dsa-appeals/appeal-form.gjs`
- [X] T063 [P] [US1] Create the evidence picker (file upload to the case endpoint, link entry, item count) in `frontend/discourse/app/components/dsa-appeals/evidence-picker.gjs` and the basic evidence item display (file name with download through the case endpoint, link) in `frontend/discourse/app/components/dsa-appeals/evidence-card.gjs`
- [X] T064 [P] [US1] Create the conversation component (messages attributed to "you" or the team name, evidence under each message) in `frontend/discourse/app/components/dsa-appeals/conversation.gjs`
- [X] T065 [US1] Create the case page (Decision panel, conversation, form, case-file download, dispute-settlement information, the identical not-found screen for every refusal) in `frontend/discourse/app/components/dsa-appeals/case-page.gjs` and `frontend/discourse/app/templates/appeals/case.gjs`
- [X] T066 [P] [US1] Add BEM styles for the party pages in `app/assets/stylesheets/common/components/dsa-appeals.scss` (and register the file where component stylesheets are imported)
- [X] T067 [US1] Add the party-facing strings (sentence case, placeholders not split strings) to `config/locales/client.en.yml` and the server error messages for filing, window closed and limits to `config/locales/server.en.yml`

**Checkpoint**: A member can list their cases, read the decision, file an appeal with files and links, save a draft and download the case file

---

## Phase 4: User Story 2 - Independent reviewer decides and the outcome applies itself (Priority: P1)

**Goal**: Reviewers see routed cases under Review → Appeals, reply, assign, and decide Uphold, Overturn or Modify; the system applies the outcome and tells the member (plan phase C)

**Independent Test**: File an appeal against a hidden post, decide it as a reviewer other than the decision-maker, and confirm the post is visible again, the member is informed and the case shows the outcome as applied (quickstart scenarios 2, 3 and 4)

### Tests for User Story 2 ⚠️

- [X] T068 [P] [US2] Extend `spec/lib/guardian/dsa_appeal_guardian_spec.rb` with every reviewer rule of contracts/authorization.md (`can_see_appeals_queue?`, `routed_team_member?`, `conflicted?` for each clause and for admins, `can_see_appeal?`, `can_handle_appeal?`, `can_reassign_appeal?`)
- [X] T069 [P] [US2] Router spec (content decision with a category team, account measures and `no_action` always to the appeals group, routing settings off, fallback when the team has no eligible member, nobody eligible) in `spec/lib/dsa/appeal/router_spec.rb`
- [X] T070 [P] [US2] Service specs for assign, reassign, team reply, decide (reason required, Modify bounds, already decided, two simultaneous decisions, eligibility re-checked at execution) and retry in `spec/services/dsa/appeal/assign_spec.rb`, `reassign_spec.rb`, `team_reply_spec.rb`, `decide_spec.rb` and `retry_application_spec.rb` (same directory)
- [X] T071 [P] [US2] Outcome applier specs per measure for the "still ours" conditions of D10, including the superseded silence of US2 scenario 7, a post deleted by its author since, and Modify re-validation, in `spec/lib/dsa/appeal/outcome_applier_spec.rb`
- [X] T072 [P] [US2] Job spec: applied at most once, retried, marked `failed` after 24 hours with alerts, parties not told "applied" before it is, in `spec/jobs/apply_dsa_appeal_outcome_spec.rb`
- [X] T073 [P] [US2] Request spec for contracts/reviewer-api.md including N9, N10 and N11, the `403` / `404` / `409` split and the unchanged appeal after each refusal, in `spec/requests/review/appeals_controller_spec.rb`
- [X] T074 [P] [US2] Reviewer serializer specs (exact attribute sets; `can_handle` and `cannot_handle_reason` values) in `spec/serializers/dsa/reviewer_appeal_serializer_spec.rb`, and staff-log cases for the three new actions in `spec/services/staff_action_logger_spec.rb`
- [X] T075 [US2] System spec for acceptance scenarios 1–8 of US2 with a page object in `spec/system/dsa_appeals/review_appeal_spec.rb` and `spec/system/page_objects/pages/dsa_appeal_review.rb`
- [X] T076 [P] [US2] QUnit component tests for the queue and the decide form (Modify offered only where defined, end-date bounds) in `frontend/discourse/tests/integration/components/dsa-appeals/review-queue-test.gjs` and `review-decide-form-test.gjs` (same directory)

### Implementation for User Story 2

- [X] T077 [P] [US2] Add the three staff actions of data-model.md → "Enums and settings" to `actions` and `staff_actions` in `app/models/user_history.rb`, logging methods recording the fields in contracts/public-and-admin.md → "Staff action log entries" in `app/services/staff_action_logger.rb`, and their labels in `config/locales/client.en.yml` (FR-066)
- [X] T078 [US2] Add the reviewer rules of contracts/authorization.md to `lib/guardian/dsa_appeal_guardian.rb`, evaluated from current group membership on every call (FR-040 to FR-045), with the backfilled "unknown decision-maker" rule of D9
- [X] T079 [P] [US2] Create `Dsa::Appeal::Router` (routing invariants of contracts/authorization.md; sets data-model.md `dsa_appeals.routed_category_id`; records `routed`; FR-039, FR-043) in `lib/dsa/appeal/router.rb`
- [X] T080 [US2] Call the router from `Dsa::Appeal::File` in `app/services/dsa/appeal/file.rb`
- [X] T081 [P] [US2] Implement `Dsa::Appeal::Assign` (self-assign, `open → under_review`, data-model.md `dsa_appeals.assigned_to_id`, `assigned` event) in `app/services/dsa/appeal/assign.rb`
- [X] T082 [P] [US2] Implement `Dsa::Appeal::Reassign` (`can_reassign_appeal?`, target must pass `can_handle_appeal?`, staff log, `reassigned` event; FR-045) in `app/services/dsa/appeal/reassign.rb`
- [X] T083 [P] [US2] Implement `Dsa::Appeal::TeamReply` in `app/services/dsa/appeal/team_reply.rb`: `team_reply` message in one conversation with data-model.md `dsa_appeal_messages.author_user_id`, first reply moves the appeal to `under_review`, `team_replied` event, a `dsa_appeal_update` notification to member parties of that conversation carrying only the reference and team name (FR-052, FR-054, FR-055)
- [X] T084 [US2] Implement `Dsa::Appeal::Decide` in `app/services/dsa/appeal/decide.rb`: row lock, eligibility and status re-check inside the lock, contract for the reason (data-model.md `dsa_appeals.outcome_reason`) and for Modify (data-model.md `dsa_appeals.modified_until`, validation rules of contracts/reviewer-api.md → "`decide` validation"), sets data-model.md `dsa_appeals.outcome`, `dsa_appeals.decided_by_id`, `dsa_appeals.decided_at` and `dsa_appeals.application_status`, writes the staff log and `decided` event, enqueues the apply job (D10; FR-006, FR-047, FR-050)
- [X] T085 [US2] Create `Dsa::Appeal::OutcomeApplier` in `lib/dsa/appeal/outcome_applier.rb` and the appliers `post_hidden.rb`, `post_removed.rb`, `silenced.rb` and `suspended.rb` in `lib/dsa/appeal/outcome_appliers/`: each compares current state with the markers in data-model.md `dsa_cases.measures`, applies the D10 table for Overturn and Modify, otherwise reports `not_changed_superseded`; results go to data-model.md `dsa_appeals.application_result` (FR-049, FR-051)
- [X] T086 [US2] Create `Jobs::ApplyDsaAppealOutcome` in `app/jobs/regular/apply_dsa_appeal_outcome.rb`: lock, return if applied, Uphold applied at once, set data-model.md `dsa_appeals.outcome_applied_at`, count data-model.md `dsa_appeals.application_attempts`, store data-model.md `dsa_appeals.application_error`, retry with backoff for 24 hours then `failed` with an alert to reviewers and admins, staff log `dsa_appeal_outcome_applied`, `applied` / `application_failed` events (FR-048)
- [X] T087 [US2] Send the outcome to parties from the apply job: an `outcome` message in each conversation and a `dsa_appeal_update` notification to member parties ("Your appeal was successful" for an overturn), with the "not yet applied" wording after final failure (D10; FR-052), in `app/jobs/regular/apply_dsa_appeal_outcome.rb` and `config/locales/server.en.yml`
- [X] T088 [P] [US2] Implement `Dsa::Appeal::RetryApplication` (only when data-model.md `dsa_appeals.application_status` is `failed`; `can_handle_appeal?`) in `app/services/dsa/appeal/retry_application.rb`
- [X] T089 [US2] Extend `app/jobs/scheduled/dsa_appeals_maintenance.rb` to alert admins daily about appeals nobody is eligible to handle and about failed applications (D9; FR-043)
- [X] T090 [P] [US2] Create `Dsa::ReviewerAppealListSerializer` with the row shape of contracts/reviewer-api.md → `GET /review/appeals.json` in `app/serializers/dsa/reviewer_appeal_list_serializer.rb`
- [X] T091 [P] [US2] Create `Dsa::ReviewerConversationSerializer` and `Dsa::ReviewerEvidenceSerializer` (all conversations of the case, authors, party emails, evidence) in `app/serializers/dsa/reviewer_conversation_serializer.rb` and `app/serializers/dsa/reviewer_evidence_serializer.rb`
- [X] T092 [US2] Create `Dsa::ReviewerAppealSerializer` with the shape of contracts/reviewer-api.md → `GET /review/appeals/:reference.json`, including `available_outcomes`, `modify` and the timeline assembled at read time from `ReviewableScore`, `ReviewableHistory`, `ReviewableNote` and case events (D9; FR-046), with preloading to avoid N+1, in `app/serializers/dsa/reviewer_appeal_serializer.rb`
- [X] T093 [US2] Create `Review::AppealsController` (index with the filters of contracts/reviewer-api.md, show, assign, reassign, messages, decide, retry-application, evidence file) in `app/controllers/review/appeals_controller.rb` and add its routes to `config/routes.rb`
- [X] T094 [US2] Add the Appeals tab (shown when `can_see_appeals_queue?`) to `frontend/discourse/app/components/reviewable/nav.gjs`, the `review.appeals` routes to `frontend/discourse/app/routes/app-route-map.js`, and create `frontend/discourse/app/routes/review/appeals/index.js` and `frontend/discourse/app/routes/review/appeals/show.js`
- [X] T095 [P] [US2] Create the queue component with status, decision type and age filters (FR-038) in `frontend/discourse/app/components/dsa-appeals/review/queue.gjs` and `frontend/discourse/app/templates/review/appeals/index.gjs`
- [X] T096 [P] [US2] Create the reviewer timeline component in `frontend/discourse/app/components/dsa-appeals/review/timeline.gjs`
- [X] T097 [P] [US2] Create the decide form with FormKit (Uphold, Overturn, Modify where available, reason, end date) in `frontend/discourse/app/components/dsa-appeals/review/decide-form.gjs`
- [X] T098 [P] [US2] Create the reassign modal in `frontend/discourse/app/components/dsa-appeals/review/reassign-modal.gjs`
- [X] T099 [US2] Create the reviewer case page (Decision panel, all conversations with reply per conversation, evidence, timeline, outcome and application status, retry) in `frontend/discourse/app/components/dsa-appeals/review/case.gjs` and `frontend/discourse/app/templates/review/appeals/show.gjs`
- [X] T100 [P] [US2] Create the notification renderer linking to the case page in `frontend/discourse/app/lib/notification-types/dsa-appeal-update.js`
- [X] T101 [US2] Add the reviewer strings to `config/locales/client.en.yml` and reviewer styles to `app/assets/stylesheets/common/components/dsa-appeals.scss`

**Checkpoint**: Appeals are filed, routed, decided by an independent reviewer and applied automatically (MVP complete)

---

## Phase 5: User Story 3 - Suspended member signs in to appeal only (Priority: P2)

**Goal**: A suspended member with something to appeal signs in and is confined, by the server, to their own appeals (plan phase D)

**Independent Test**: Suspend a test member from the review queue, sign in as them, confirm they reach My appeals and can file, then confirm every other part of the site and every other way of acting refuses them (quickstart scenario 5)

### Tests for User Story 3 ⚠️

- [X] T102 [P] [US3] Extend `spec/lib/auth/default_current_user_provider_spec.rb`: `appeal_mode_user` for each condition of D5.2 (N7 token older than `suspended_at`; N8 API key, user API key and shared-session header), `current_user` stays `nil`, eligibility re-read on every request (FR-032, FR-035)
- [X] T103 [P] [US3] Extend `spec/requests/session_controller_spec.rb` and `spec/requests/omniauth_callbacks_controller_spec.rb` with one case per sign-in method (password, passkey, email link, OTP, login code, invite code, DiscourseConnect, social; with and without 2FA) asserting check order, the appeal-mode response of contracts/public-and-admin.md → "Sign-in for suspended members", and today's response byte for byte for ineligible suspended members (FR-029, FR-036)
- [X] T104 [P] [US3] Request spec for the allow-list in `spec/requests/dsa/appeals/appeal_mode_spec.rb`: every route of N6 is redirected or refused, the party endpoints work, the notifications and sign-out endpoints work, appeal mode ends on the next request when the suspension ends, the window passes or appeals are turned off, and the spec fails if any controller outside `Dsa::Appeals::` declares `allow_in_appeal_mode`
- [X] T105 [US3] System spec for acceptance scenarios 1, 2, 5, 6 and 7 of US3 in `spec/system/dsa_appeals/appeal_mode_spec.rb`
- [X] T106 [P] [US3] QUnit unit test for the appeal-session service in `frontend/discourse/tests/unit/services/appeal-session-test.js`

### Implementation for User Story 3

- [X] T107 [US3] Add `Dsa::Appeals.appeal_mode_eligible?(user)` (contracts/authorization.md → "Appeal-mode eligibility"; one indexed query on `dsa_cases(target_user_id, appealable_until)`) to `lib/dsa/appeals.rb`
- [X] T108 [US3] Add `appeal_mode_user` to `lib/auth/default_current_user_provider.rb` (browser auth cookie only, token created after `suspended_at`, D5.2), a `nil` default in `lib/auth/current_user_provider.rb`, and the accessor in `lib/current_user.rb`; leave the existing suspended safeguard unchanged
- [X] T109 [US3] Add the `allow_in_appeal_mode` class declaration and a first `before_action` to `app/controllers/application_controller.rb`: with an `appeal_mode_user` and no declaration, HTML `GET` redirects to `/appeals` and everything else is `403` (D5.4; FR-031)
- [X] T110 [US3] Declare `allow_in_appeal_mode` and add acting-party resolution step 2 (`appeal_mode_user`) in `app/controllers/dsa/appeals/base_controller.rb`, and preload `appealSession: { active, username }` in the appeals HTML shell in `app/controllers/dsa/appeals/cases_controller.rb`
- [X] T111 [US3] Change the suspended branch of `login_error_check`, `failed_to_login` and `login` in `app/controllers/session_controller.rb` so an eligible suspended member continues only after every other check, and the response carries the appeal-mode redirect (D5.5)
- [X] T112 [P] [US3] Apply the same branch to social sign-in in `app/controllers/users/omniauth_callbacks_controller.rb` (`pre_activation_blocked_message`) and `lib/auth/result.rb` (`to_client_hash`)
- [X] T113 [P] [US3] Create `Dsa::Appeals::NotificationsController` (list and mark read, `dsa_appeal_update` only) in `app/controllers/dsa/appeals/notifications_controller.rb`
- [X] T114 [P] [US3] Create `Dsa::Appeals::SessionController` (`destroy`: destroy the auth token, clear cookies, `204`) in `app/controllers/dsa/appeals/session_controller.rb`
- [X] T115 [US3] Add the "Appeal mode only" routes of contracts/party-api.md to `config/routes.rb`
- [X] T116 [P] [US3] Create the `appeal-session` service (reads the preloaded data, polls notifications, sign-out) in `frontend/discourse/app/services/appeal-session.js`
- [X] T117 [P] [US3] Create the appeals layout (replaces header, sidebar and navigation; My appeals, notifications, sign out) in `frontend/discourse/app/components/dsa-appeals/appeal-layout.gjs`
- [X] T118 [US3] Render the appeals layout and send every other route to `appeals` while the appeal session is active, in `frontend/discourse/app/controllers/application.js` and `frontend/discourse/app/services/restricted-routing.js` (FR-034; convenience only, enforcement is T109)
- [X] T119 [US3] Follow `appeal_mode` / `redirect_to` after sign-in in the login components under `frontend/discourse/app/components/` that handle the session response (locate them from the existing suspended-error handling), and add the appeal-mode strings to `config/locales/client.en.yml`

**Checkpoint**: Suspended members can appeal and nothing else; ineligible suspended members see today's message

---

## Phase 6: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: Notices can be closed with No action, the submitter gets an outcome email with a reference, proves control of their address by code and appeals without an account (plan phase E)

**Independent Test**: Submit a notice from an address with no account, close it with No action, open the case from the outcome email, verify by code, file an appeal, then overturn it and confirm the content is back in the review queue (quickstart scenario 6)

### Tests for User Story 4 ⚠️

- [X] T120 [P] [US4] Service and model specs for `Dsa::CaseAccess::RequestCode`, `Dsa::CaseAccess::Verify` and `Dsa::CaseAccessCode` (single use, expiry, five wrong attempts, rate limits per address, case and IP, member parties never matched) in `spec/services/dsa/case_access/request_code_spec.rb`, `spec/services/dsa/case_access/verify_spec.rb` and `spec/models/dsa/case_access_code_spec.rb`
- [X] T121 [P] [US4] Request spec for contracts/party-api.md → "Email-code access" and the grant cookie in `spec/requests/dsa/appeals/access_controller_spec.rb`: identical status and body for unknown reference, unassociated address and valid pair, no email enqueued for the first two (N2), grant for case A refused on case B (N3), grant ignored when the feature is off, cookie attributes, token never in a body or URL
- [X] T122 [P] [US4] Specs for `Dsa::Notice::CloseWithNoAction`, the notice endpoint and target resolution in `spec/services/dsa/notice/close_with_no_action_spec.rb`, `spec/requests/dsa_notices_controller_spec.rb` and `spec/services/dsa/submit_notice_spec.rb`, plus automatic linking of open notices when a decision is recorded for the same target in `spec/lib/dsa/case/recorder_spec.rb`
- [X] T123 [P] [US4] Mailer and job specs (code only to an associated address, notice outcome email, reply email at most hourly with unsubscribe link, stored locale, no staff name or other party's text) in `spec/mailers/dsa_appeal_mailer_spec.rb`, `spec/jobs/dsa_case_access_code_spec.rb` and `spec/jobs/dsa_appeal_party_email_spec.rb`
- [X] T124 [P] [US4] Specs for the notice submitter's view (reported link only; no `account`, `content` or snapshot; N5 in both directions on raw JSON) in `spec/serializers/dsa/party_case_serializer_spec.rb`, and for the `account_deleted` and `no_action` appliers in `spec/lib/dsa/appeal/outcome_applier_spec.rb`
- [X] T125 [US4] System spec for acceptance scenarios 1–6 of US4 in `spec/system/dsa_appeals/notice_submitter_spec.rb`, with a page object for the entry form in `spec/system/page_objects/pages/dsa_appeal_entry.rb`

### Implementation for User Story 4

- [X] T126 [P] [US4] Generate and write the migration adding the notice columns and indexes in `db/migrate/*_add_case_fields_to_dsa_notices.rb`. Columns as defined in data-model.md: `dsa_notices.status`, `dsa_notices.closed_at`, `dsa_notices.closed_by_id`, `dsa_notices.dsa_case_id`, `dsa_notices.target_type`, `dsa_notices.target_id`, `dsa_notices.outcome_sent_at`
- [X] T127 [P] [US4] Generate and write the migration creating `dsa_case_accesses` in `db/migrate/*_create_dsa_case_accesses.rb`. Columns as defined in data-model.md: `dsa_case_accesses.party_id`, `dsa_case_accesses.token_digest`, `dsa_case_accesses.expires_at`, `dsa_case_accesses.last_used_at`, `dsa_case_accesses.revoked_at`, `dsa_case_accesses.created_at`
- [X] T128 [P] [US4] Extend `Dsa::Notice` with the `status` enum (data-model.md `dsa_notices.status`), the case association (data-model.md `dsa_notices.dsa_case_id`) and an open-notices-for-target scope on data-model.md `dsa_notices.target_type` / `dsa_notices.target_id` in `app/models/dsa/notice.rb`
- [X] T129 [P] [US4] Create `Dsa::CaseAccess` (token generation and digest per data-model.md `dsa_case_accesses.token_digest`, the "Valid when" rule under `dsa_case_accesses` in data-model.md, `revoke!`) in `app/models/dsa/case_access.rb`
- [X] T130 [P] [US4] Create the Redis-backed `Dsa::CaseAccessCode` per data-model.md → "Transient state (Redis)", modelled on `Dsa::NoticeVerification` with constant-time compare and an empty token for non-matching requests (D6; FR-013), in `app/models/dsa/case_access_code.rb`
- [X] T131 [US4] Resolve and store the notice target from `content_url` at submission (data-model.md `dsa_notices.target_type`, `dsa_notices.target_id`) in `app/services/dsa/submit_notice.rb`
- [X] T132 [US4] Implement `Dsa::Notice::CloseWithNoAction` in `app/services/dsa/notice/close_with_no_action.rb`: `can_close_dsa_notice?`, allocate a reference, create the `no_action` case (data-model.md `dsa_cases.content_url`, `dsa_cases.facts`, `dsa_cases.decided_by_id`), close and link the notice (data-model.md `dsa_notices.closed_at`, `dsa_notices.closed_by_id`), add the `notice_submitter` party (data-model.md `dsa_case_parties.dsa_notice_id`, `dsa_case_parties.email`, `dsa_case_parties.email_digest`), enqueue the outcome email and stamp data-model.md `dsa_notices.outcome_sent_at` (D11; FR-003)
- [X] T133 [US4] Add `can_close_dsa_notice?` and the `dsa_notices.closed_by_id` clause of `conflicted?` (contracts/authorization.md) to `lib/guardian/dsa_appeal_guardian.rb`
- [X] T134 [US4] Add the `no_action` action (contracts/reviewer-api.md → "Close a notice with no action") to `app/controllers/dsa_notices_controller.rb` and its route to `config/routes.rb`
- [X] T135 [US4] Extend `lib/dsa/case/recorder.rb` so a recorded decision closes and links open notices with the same target, adds their submitters as parties and enqueues their outcome emails (D11; FR-008)
- [X] T136 [US4] Create `DsaAppealMailer` with code, notice outcome, reply and outcome emails following the `DsaNoticeMailer` pattern (sender name from `Dsa::TeamName`, party locale from data-model.md `dsa_case_parties.locale` else site default, plain case link, unsubscribe link; FR-054, FR-057, FR-058) in `app/mailers/dsa_appeal_mailer.rb`, with templates in `config/locales/server.en.yml`
- [X] T137 [P] [US4] Create `Jobs::DsaCaseAccessCode` (looks up an active party with no account by data-model.md `dsa_case_parties.email_digest`; sends a code only on a match; does the same amount of work otherwise) in `app/jobs/regular/dsa_case_access_code.rb`
- [X] T138 [P] [US4] Create `Jobs::DsaAppealPartyEmail` (reply and outcome emails to parties without an account; hourly throttle on data-model.md `dsa_case_parties.last_reply_email_at`; skipped when data-model.md `dsa_case_parties.reply_emails_disabled_at` is set) in `app/jobs/regular/dsa_appeal_party_email.rb`
- [X] T139 [US4] Enqueue the party email job for parties without an account from `app/services/dsa/appeal/team_reply.rb` and `app/jobs/regular/apply_dsa_appeal_outcome.rb`
- [X] T140 [US4] Implement `Dsa::CaseAccess::RequestCode` (normalise, apply the Request-code limits of research.md §3 added to `lib/dsa/appeal_rate_limiter.rb`, always enqueue one job, always return a token; FR-012) in `app/services/dsa/case_access/request_code.rb`
- [X] T141 [US4] Implement `Dsa::CaseAccess::Verify` in `app/services/dsa/case_access/verify.rb`: check the code, create the grant (data-model.md `dsa_case_accesses.expires_at`), store the verified address and browser locale on the party (data-model.md `dsa_case_parties.email`, `dsa_case_parties.locale`), one generic failure for every cause (D6; FR-010, FR-011, FR-014)
- [X] T142 [US4] Create `Dsa::Appeals::AccessController` (`request_code`, `verify`, `destroy`) setting the `_dsa_case_access` cookie as specified in contracts/party-api.md → "Common rules" in `app/controllers/dsa/appeals/access_controller.rb`, and add its routes to `config/routes.rb`
- [X] T143 [US4] Add acting-party resolution step 3 (valid grant for this case; P2: never for a party with an account; updates data-model.md `dsa_case_accesses.last_used_at`) and the request locale for parties without an account to `app/controllers/dsa/appeals/base_controller.rb`
- [X] T144 [P] [US4] Create `Dsa::Appeals::EmailPreferencesController` (confirmation page and unsubscribe by key matched on data-model.md `dsa_case_parties.unsubscribe_key_digest`; same response for unknown keys; grants no access) in `app/controllers/dsa/appeals/email_preferences_controller.rb`, with its routes in `config/routes.rb`
- [X] T145 [US4] Serve the notice submitter's side in `app/serializers/dsa/party_case_serializer.rb`: `reported_link` from data-model.md `dsa_cases.content_url`, `account` and `content` always `null`, own conversation only (FR-018, FR-019)
- [X] T146 [US4] In `app/services/user_destroyer.rb`, before deleting a user with cases inside their window, clear data-model.md `dsa_case_parties.user_id` and keep data-model.md `dsa_case_parties.email_digest` from the primary email (D6 "Deleted accounts")
- [X] T147 [P] [US4] Create the `account_deleted` applier (remove the screened entries recorded in data-model.md `dsa_cases.measures`; send the invitation to register again) and the `no_action` applier (flag the resolved post or profile into the review queue as the system user with a note linking the appeal, else reopen the notice) in `lib/dsa/appeal/outcome_appliers/account_deleted.rb` and `lib/dsa/appeal/outcome_appliers/no_action.rb`, and register them in `lib/dsa/appeal/outcome_applier.rb` (D10)
- [X] T148 [US4] Extend `app/jobs/scheduled/dsa_appeals_maintenance.rb` to purge expired grants (data-model.md `dsa_case_accesses.expires_at`) and clear stale digests of deleted-account parties (data-model.md `dsa_case_parties.email_digest`)
- [X] T149 [P] [US4] Create the case entry form with FormKit (reference and address, then code; identical screen for every outcome of the request step) in `frontend/discourse/app/components/dsa-appeals/case-entry-form.gjs` and show it on `frontend/discourse/app/templates/appeals/index.gjs` and the case page when there is no acting party
- [X] T150 [P] [US4] Create the No action control on the notice message in `frontend/discourse/app/components/dsa-notice-no-action.gjs` and mount it where notice messages are rendered for the notice group
- [X] T151 [US4] Show the reported link in place of account and content for notice submitters in `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs`, and add the entry-form, email-preference and No action strings to `config/locales/client.en.yml`

**Checkpoint**: A person without an account can reach exactly one case by code, appeal a No action outcome, and an overturn returns the content to the review queue

---

## Phase 7: User Story 5 - Representative acts for a party (Priority: P3)

**Goal**: A party names a representative's address; that person joins by reference and code and writes in the party's conversation (plan phase F)

**Independent Test**: As a party, name a representative's address; as the representative, join with the reference and a code, post a submission, and confirm the party sees it. Confirm an address the party did not name cannot join (quickstart scenario 7)

### Tests for User Story 5 ⚠️

- [X] T152 [P] [US5] Service specs for adding (root parties only, active-representative limit, rate limit) and removing (grants revoked) in `spec/services/dsa/case_party/add_representative_spec.rb` and `spec/services/dsa/case_party/remove_representative_spec.rb`
- [X] T153 [P] [US5] Request spec for the representative endpoints, P3 scope, N4 (removed representative inside the 30 days) and an unnamed verified address gaining nothing, in `spec/requests/dsa/appeals/representatives_controller_spec.rb`
- [X] T154 [US5] System spec for acceptance scenarios 1–4 of US5 in `spec/system/dsa_appeals/representative_spec.rb`

### Implementation for User Story 5

- [X] T155 [P] [US5] Implement `Dsa::CaseParty::AddRepresentative` in `app/services/dsa/case_party/add_representative.rb`: creates the `representative` party (data-model.md `dsa_case_parties.represented_party_id`, `dsa_case_parties.email`, `dsa_case_parties.email_digest`) under the "Rules" of `dsa_case_parties` in data-model.md, applies the Add-representative limit of research.md §3, records `representative_added`, enqueues the invitation (FR-015)
- [X] T156 [P] [US5] Implement `Dsa::CaseParty::RemoveRepresentative` (sets data-model.md `dsa_case_parties.removed_at`, revokes grants via data-model.md `dsa_case_accesses.revoked_at`, records `representative_removed`) in `app/services/dsa/case_party/remove_representative.rb`
- [X] T157 [US5] Add rule P3 (representative has the root party's conversation scope and cannot manage representatives) to `lib/guardian/dsa_appeal_guardian.rb`
- [X] T158 [US5] Create `Dsa::Appeals::RepresentativesController` (`create`, `destroy`) in `app/controllers/dsa/appeals/representatives_controller.rb` and add its routes to `config/routes.rb`
- [X] T159 [US5] Add the invitation email (reference and instructions, no token) to `app/mailers/dsa_appeal_mailer.rb`, `app/jobs/regular/dsa_appeal_party_email.rb` and `config/locales/server.en.yml`
- [X] T160 [US5] On a representative's first verification set data-model.md `dsa_case_parties.joined_at` and record `party_joined` in `app/services/dsa/case_access/verify.rb`
- [X] T161 [US5] Add `viewer.acting_for`, `from: "representative"` and the `representatives` list (own root party's only; empty for a representative) to `app/serializers/dsa/party_case_serializer.rb` and `app/serializers/dsa/party_message_serializer.rb`, and the representative marking to `app/serializers/dsa/reviewer_conversation_serializer.rb`
- [X] T162 [US5] Create the representatives panel (add by address, remove, joined state) in `frontend/discourse/app/components/dsa-appeals/representatives.gjs`, mount it on `frontend/discourse/app/components/dsa-appeals/case-page.gjs`, mark representative messages in `frontend/discourse/app/components/dsa-appeals/conversation.gjs`, and add strings to `config/locales/client.en.yml`

**Checkpoint**: Named representatives can act for a party; nobody else can join with a reference

---

## Phase 8: User Story 6 - Evidence that reviewers can rely on (Priority: P3)

**Goal**: Forum links become captured cards governed by what the submitting party may view; external links get the site's preview (plan phase G)

**Independent Test**: File an appeal linking a public post, an upload and an external page; edit the public post afterwards and confirm the reviewer's card still shows the original (quickstart scenario 8)

### Tests for User Story 6 ⚠️

- [X] T163 [P] [US6] Capturer spec: public post, restricted category, personal message, staff-only post, deleted post (own and not own), own content concerned in the case, party without an account, non-existent post, in `spec/lib/dsa/evidence/capturer_spec.rb`, with the job in `spec/jobs/capture_dsa_evidence_spec.rb`
- [X] T164 [P] [US6] Serializer specs in `spec/serializers/dsa/party_evidence_serializer_spec.rb` and `spec/serializers/dsa/reviewer_evidence_serializer_spec.rb`: P7 (card only if viewable at capture and now, or own content), identical item shape for unviewable and non-existent posts, card withdrawn from the party after the post is hidden while the reviewer keeps it
- [X] T165 [US6] System spec for acceptance scenarios 1–4 of US6 in `spec/system/dsa_appeals/evidence_spec.rb`

### Implementation for User Story 6

- [X] T166 [US6] Create `Dsa::Evidence::Capturer` in `lib/dsa/evidence/capturer.rb`: resolve a forum link to data-model.md `dsa_appeal_evidence_items.linked_post_id`, evaluate data-model.md `dsa_appeal_evidence_items.party_could_view` with the submitting party's guardian (anonymous for parties without an account), store data-model.md `dsa_appeal_evidence_items.snapshot` and `dsa_appeal_evidence_items.captured_at`; for external links store the sanitised onebox preview in data-model.md `dsa_appeal_evidence_items.preview` only when the host is not this site (D7; FR-022, FR-026)
- [X] T167 [US6] Create `Jobs::CaptureDsaEvidence` in `app/jobs/regular/capture_dsa_evidence.rb` and enqueue it for link items from `app/services/dsa/appeal/file.rb` and `app/services/dsa/appeal/reply.rb`
- [X] T168 [US6] Return `card` and `preview` under rule P7 in `app/serializers/dsa/party_evidence_serializer.rb`, never exposing `linked_post_id` (FR-023, FR-024, FR-025)
- [X] T169 [P] [US6] Always return the captured `card` and `post_url` for forum links in `app/serializers/dsa/reviewer_evidence_serializer.rb`
- [X] T170 [US6] Render captured cards (author, date, category, full text), bare links and external previews in `frontend/discourse/app/components/dsa-appeals/evidence-card.gjs`, with the reviewer's link to the live post in `frontend/discourse/app/components/dsa-appeals/review/case.gjs`, a QUnit test in `frontend/discourse/tests/integration/components/dsa-appeals/evidence-card-test.gjs`, and strings in `config/locales/client.en.yml`

**Checkpoint**: Reviewers see durable evidence cards; parties never see content they could not otherwise view

---

## Phase 9: User Story 7 - Transparency register and export (Priority: P3)

**Goal**: A public, non-identifying register of decisions and appeals, an admin export of the same data, a dashboard report and an admin notice (plan phase H)

**Independent Test**: With several decided and undecided cases, open the register signed out, filter by year and outcome, and compare with the admin export (quickstart scenario 9)

### Tests for User Story 7 ⚠️

- [X] T171 [P] [US7] Specs for the register query and serializer (exactly seven fields; filters; all years; no id other than the reference) in `spec/lib/dsa/register_query_spec.rb` and `spec/serializers/dsa/register_entry_serializer_spec.rb`
- [X] T172 [P] [US7] Request spec for the register (public, follows `login_required`, `404` when the register or appeals are off, pagination) in `spec/requests/dsa/appeals/register_controller_spec.rb`
- [X] T173 [P] [US7] Export specs: admin only (N12), same rows as the register for a year (SC-011), cell escaping, logged, in `spec/requests/export_csv_controller_spec.rb`, `spec/jobs/export_csv_file_spec.rb` and `spec/lib/dsa/csv_cell_spec.rb`
- [X] T174 [P] [US7] Specs for the report and the problem check in `spec/models/report_spec.rb` and `spec/services/problem_check/dsa_appeals_not_enabled_spec.rb`
- [X] T175 [US7] System spec for acceptance scenarios 1–4 of US7 in `spec/system/dsa_appeals/register_spec.rb`

### Implementation for User Story 7

- [X] T176 [P] [US7] Create `Dsa::RegisterQuery` (cases left-joined to appeals, the seven columns and filters of contracts/public-and-admin.md → "Public register", index-backed and paginated) in `lib/dsa/register_query.rb`
- [X] T177 [P] [US7] Create `Dsa::RegisterEntrySerializer` with exactly the seven fields in `app/serializers/dsa/register_entry_serializer.rb` (FR-060, FR-061)
- [X] T178 [US7] Create `Dsa::Appeals::RegisterController` (HTML and JSON, gated on `Dsa::Appeals.active?` and `dsa_appeals_register_enabled`, follows the sign-in requirement, anonymous cache) in `app/controllers/dsa/appeals/register_controller.rb` and add its routes ahead of the `:reference` route in `config/routes.rb`
- [X] T179 [P] [US7] Create the cell-escaping helper (prefix rule in contracts/public-and-admin.md → "Admin export") in `lib/dsa/csv_cell.rb`
- [X] T180 [US7] Add the `dsa_appeals_register` entity built from `Dsa::RegisterQuery` with escaped cells to `app/jobs/regular/export_csv_file.rb`, and make it admin-only in `can_export_entity?` in `lib/guardian.rb` (FR-062)
- [X] T181 [P] [US7] Create the `dsa_appeals` report (filed, share overturned, median days to decision, by decision type) in `app/models/concerns/reports/dsa_appeals.rb`, register it in `app/models/report.rb` with the moderation reports, and add its strings to `config/locales/server.en.yml` (FR-063)
- [X] T182 [P] [US7] Create the `dsa_appeals_not_enabled` problem check (condition in contracts/public-and-admin.md → "Admin notice") in `app/services/problem_check/dsa_appeals_not_enabled.rb`, register it in `app/models/problem_check.rb`, and add its message to `config/locales/server.en.yml` (FR-068)
- [X] T183 [US7] Add the `appeals.register` route to `frontend/discourse/app/routes/app-route-map.js` and create `frontend/discourse/app/routes/appeals/register.js`, the table with year and outcome filters in `frontend/discourse/app/components/dsa-appeals/register-table.gjs`, the template `frontend/discourse/app/templates/appeals/register.gjs`, and strings in `config/locales/client.en.yml`

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Proof across stories, documentation and hand-off

- [X] T184 [P] Privacy sweep system spec over every party-facing surface (case JSON, My appeals JSON, notifications, each email, the case file) asserting on raw output that no staff username, flagger, other party's address or upload path appears (quickstart "Privacy sweep"; SC-007, SC-009) in `spec/system/dsa_appeals/privacy_sweep_spec.rb`
- [X] T185 [P] Request spec that every `/appeals` and `/review/appeals` endpoint returns `404` with the feature off and that cases and unexpired grants work again when it is turned back on (N14; FR-064) in `spec/requests/dsa/appeals/feature_gate_spec.rb`
- [X] T186 [P] Query-count specs: appeal-mode eligibility adds at most one query and only for suspended sessions, and the review queue, My appeals and register lists have no N+1, in `spec/requests/dsa/appeals/performance_spec.rb`
- [X] T187 [P] Write the developer guide page on the appeals architecture and the appeal-mode allow-list rule in `docs/developer-guides/docs/03-code-internals/34-moderation-appeals.md` and link it from `docs/developer-guides/docs/03-code-internals/index.md`
- [X] T188 Review all new strings in `config/locales/server.en.yml` and `config/locales/client.en.yml` for sentence case, placeholders instead of split strings, and team-name attribution (FR-054)
- [X] T189 Run the automated checks listed in `specs/001-moderation-appeals/quickstart.md` (`bin/rspec`, `bin/qunit --filter "/appeal/i"`) and fix failures
- [X] T190 Run `bin/lint --fix` once on the changed files and resolve what it reports
- [X] T191 Walk through manual scenarios 1–10 of `specs/001-moderation-appeals/quickstart.md` on a development site and record any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (an appeal must exist; T080 edits the file service from T046)
- **US3 (Phase 5)**: Depends on US1 and US2 (party endpoints to allow-list; overturn ends appeal mode)
- **US4 (Phase 6)**: Depends on US1 and US2
- **US5 (Phase 7)**: Depends on US4 (email-code access, mailer, grants)
- **US6 (Phase 8)**: Depends on US1 and US2 (evidence items and both serializer families)
- **US7 (Phase 9)**: Depends on Foundational only for the register, export and problem check; the report and "outcome" column need US2 data to be meaningful
- **Polish (Phase 10)**: Depends on every story that is being shipped

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─┬─▶ US3
                    │                ├─▶ US4 ─▶ US5
                    │                └─▶ US6
                    └────────────────────▶ US7
```

### Within Each User Story

- Tests are written first and fail before implementation
- Migrations before models, models before services, services before controllers, controllers before routes and frontend
- Tasks that edit shared files (`config/routes.rb`, `config/locales/*.yml`, `lib/guardian/dsa_appeal_guardian.rb`, `app/controllers/dsa/appeals/base_controller.rb`, `app/jobs/scheduled/dsa_appeals_maintenance.rb`, `app/serializers/dsa/party_case_serializer.rb`) are never marked [P] against each other and run in ID order

### Parallel Opportunities

- Phase 1: T003 and T004 alongside T001 → T002
- Phase 2: T006–T008 together after T005 is generated (distinct migration files); T009–T015 and T021 together; T024–T028 together
- US1: T029–T034 and T036 together; T037–T039 together; T040–T044 together; T047–T050 together; T060–T064 together
- US2: T068–T074 and T076 together; T081–T083 together; T090 and T091 together; T095–T098 and T100 together
- US3: T102–T104 and T106 together; T112–T114 together; T116 and T117 together
- US4: T120–T124 together; T126–T130 together; T137 and T138 together; T149 and T150 together
- After US2, US3, US4, US6 and US7 can be staffed in parallel; they overlap only in the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Guardian spec for party rules in spec/lib/guardian/dsa_appeal_guardian_spec.rb"
Task: "Service specs in spec/services/dsa/appeal/ and spec/services/dsa/evidence/"
Task: "Serializer specs in spec/serializers/dsa/"
Task: "Request specs in spec/requests/dsa/appeals/"

# Then the three migrations together:
Task: "Create dsa_appeal_messages in db/migrate/*_create_dsa_appeal_messages.rb"
Task: "Create dsa_appeal_evidence_items in db/migrate/*_create_dsa_appeal_evidence_items.rb"
Task: "Create dsa_appeal_drafts in db/migrate/*_create_dsa_appeal_drafts.rb"

# Then models and the frontend components, each in its own file:
Task: "Dsa::AppealMessage in app/models/dsa/appeal_message.rb"
Task: "Dsa::AppealEvidenceItem in app/models/dsa/appeal_evidence_item.rb"
Task: "Decision panel in frontend/discourse/app/components/dsa-appeals/decision-panel.gjs"
Task: "Appeal form in frontend/discourse/app/components/dsa-appeals/appeal-form.gjs"
```

## Parallel Example: User Story 2

```bash
Task: "Dsa::Appeal::Assign in app/services/dsa/appeal/assign.rb"
Task: "Dsa::Appeal::Reassign in app/services/dsa/appeal/reassign.rb"
Task: "Dsa::Appeal::TeamReply in app/services/dsa/appeal/team_reply.rb"
Task: "Dsa::Appeal::Router in lib/dsa/appeal/router.rb"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (every decision now has a case and reference)
3. Complete Phase 3: US1 and validate it alone: a member can file and read their case
4. Complete Phase 4: US2. US1 alone leaves appeals with nobody to decide them, so the first releasable increment is US1 + US2 (plan: "A and B+C are the minimum viable slice")
5. **STOP and VALIDATE**: quickstart scenarios 1–4, then enable on a design-partner site behind `dsa_appeals_enabled`

### Incremental Delivery

1. Setup + Foundational → references in the data, messages unchanged while the setting is off
2. US1 + US2 → member appeals decided and applied (MVP)
3. US3 → suspended members can appeal
4. US4 → reporters and deleted accounts can appeal; then US5 → representatives
5. US6 → evidence cards
6. US7 → register, export, report (can be delivered any time after Foundational)
7. Polish before general availability

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Two developers: US1 backend and US1 frontend; a third starts US7 (independent of US1)
3. After US2: one developer each on US3, US4 (then US5) and US6, coordinating edits to the shared files listed under "Within Each User Story"

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Skills to load while implementing: `.skills/discourse-migration` (every migration task), `.skills/discourse-service-authoring` (every `Service::Base` task), `.skills/discourse-site-settings` (T001, T002), `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` (frontend tasks), the two test-writing skills (test tasks)
- Constraints live in `data-model.md`; when a task cites `table.column`, implement the definition found there rather than a value remembered from another document
- No existing frontend model's server payload changes, so no `Fields` interface needs updating (plan → Constitution Check)
- Commit after each task or logical group; stop at any checkpoint to validate the story independently
- Run lint once at the end (T190), not after each task
