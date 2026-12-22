---

description: "Task list for implementing Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec's success criteria SC-005 and SC-006 are defined as "zero findings in testing", every user story has an Independent Test, and plan.md and research.md R22 list the RSpec, system and QUnit suites (decision recorded under Notes). Within each story, write the tests first and confirm that they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every task names its exact file paths

## Path Conventions

This is the Discourse Rails monolith with an Ember frontend (plan.md "Project Structure"):

- Backend: `app/`, `lib/`, `config/`, `db/`, `spec/` at the repository root
- Frontend: `frontend/discourse/app/`, `frontend/discourse/admin/`, `frontend/discourse/tests/`
- Styles: `app/assets/stylesheets/common/`

**Citation convention**: Field constraints are canonical in `data-model.md`. Tasks cite them as `data-model.md §<section> <Entity>.<field>`, where the section numbers and entity names are those in data-model.md: §1 Decision, §2 CaseReferenceCounter, §3 StatementNotice, §4 Notice, §5 AppealCase, §6 RoutedGroup, §7 Party, §8 CaseAccessGrant, §9 CasePost, §10 EvidenceItem, §11 CaseEvent, §12 StaffActionLog, §13 Notification. Tasks do not repeat the constraints. They state a constraint only when it adds to or narrows the canonical rule.

**Skills to load** (CLAUDE.md): `discourse-migration` (migrations), `discourse-site-settings` (settings), `discourse-service-authoring` (all `Dsa::*` services), `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui`, `discourse-writing-typescript` (for `Fields` type updates).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, translations and the feature switch that every other task reads

- [X] T001 Add the six appeal settings from contracts/settings.md (`dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_route_to_category_moderators`, `dsa_appeal_window_days`, `dsa_appeals_register_enabled`, `dsa_out_of_court_dispute_bodies` with its objects schema) next to the existing `dsa_*` settings in config/site_settings.yml, following the `discourse-site-settings` skill
- [X] T002 Add the setting validators to lib/site_settings/validations.rb: a new `validate_dsa_appeals_enabled` (cannot turn on unless `dsa_reporting_enabled`), and an extended `validate_dsa_reporting_enabled` (cannot turn off while appeals are on), with error strings in config/locales/server.en.yml
- [X] T003 [P] Add sentence-case setting descriptions under `site_settings.*` and the base `dsa_appeals.*` server strings (including `dsa_appeals.appeal_mode_forbidden` and the team signature "%{name} moderation team") in config/locales/server.en.yml
- [X] T004 [P] Add the base `js.dsa_appeals.*` client strings (party roles `js.dsa_appeals.party_roles.affected_member|notice_submitter|representative`, decision types, statuses, outcomes and application statuses) in config/locales/client.en.yml
- [X] T005 Create `Dsa::Appeals` with `enabled?` (`dsa_reporting_enabled && dsa_appeals_enabled`), `appeals_group` (falls back to admins when the group is missing or empty, like `dsa_notice_group`) and `team_signature(category = nil)` in lib/dsa/appeals.rb
- [X] T006 [P] Write specs for the validators and `Dsa::Appeals` in spec/lib/site_settings/validations_spec.rb and spec/lib/dsa/appeals_spec.rb

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, case references, decision metadata, the pending-decision context, appeal links in decision messages, the backfill, the core case models, case-thread isolation and the base guardian. Every user story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (generate with `bin/rails g migration`, pre-deploy and additive, per the `discourse-migration` skill)

- [X] T007 Create db/migrate/*_add_appeal_columns_to_dsa_statement_of_records.rb adding data-model.md §1 Decision.case_reference, Decision.appealable_until, Decision.decision_type, Decision.affected_user_id, Decision.affected_email, Decision.decided_by_id, Decision.category_id, Decision.target_post_id, Decision.restriction_ends_at and Decision.snapshot; making Decision.reviewable_id nullable; and adding the three §1 indexes
- [X] T008 [P] Create db/migrate/*_create_dsa_case_reference_counters.rb with data-model.md §2 CaseReferenceCounter.year and CaseReferenceCounter.last_number
- [X] T009 [P] Create db/migrate/*_create_dsa_statement_notices.rb with data-model.md §3 StatementNotice.dsa_statement_of_record_id and StatementNotice.dsa_notice_id, and the §3 unique pair and `dsa_notice_id` index
- [X] T010 [P] Create db/migrate/*_add_outcome_to_dsa_notices.rb adding data-model.md §4 Notice.closed_at and Notice.outcome
- [X] T011 [P] Create db/migrate/*_create_dsa_appeal_cases.rb with every data-model.md §5 AppealCase column (AppealCase.dsa_statement_of_record_id, AppealCase.topic_id, AppealCase.status, AppealCase.outcome, AppealCase.reason, AppealCase.modified_until, AppealCase.filed_at, AppealCase.filed_by_party_id, AppealCase.assigned_to_id, AppealCase.decided_by_id, AppealCase.decided_at, AppealCase.needs_assignment, AppealCase.signature_category_id, AppealCase.application_status, AppealCase.applied_at, AppealCase.application_error) and its six §5 indexes, and the `dsa_appeal_case_routed_groups` table with data-model.md §6 RoutedGroup.dsa_appeal_case_id and RoutedGroup.group_id and the §6 indexes
- [X] T012 [P] Create db/migrate/*_create_dsa_appeal_parties.rb with data-model.md §7 Party.dsa_appeal_case_id, Party.party_type, Party.user_id, Party.email, Party.dsa_notice_id, Party.verified_at, Party.locale and Party.removed_at and the three §7 indexes, and the `dsa_appeal_access_grants` table with data-model.md §8 CaseAccessGrant.dsa_appeal_party_id, CaseAccessGrant.token_digest, CaseAccessGrant.expires_at and CaseAccessGrant.last_used_at
- [X] T013 [P] Create db/migrate/*_create_dsa_appeal_case_threads.rb with the `dsa_appeal_case_posts` table (data-model.md §9 CasePost.dsa_appeal_case_id, CasePost.post_id, CasePost.dsa_appeal_party_id, CasePost.author_role, CasePost.kind), the `dsa_appeal_evidence_items` table (data-model.md §10 EvidenceItem.dsa_appeal_case_id, EvidenceItem.post_id, EvidenceItem.dsa_appeal_party_id, EvidenceItem.kind, EvidenceItem.url, EvidenceItem.upload_id, EvidenceItem.target_post_id, EvidenceItem.available, EvidenceItem.snapshot) and the `dsa_appeal_case_events` table (data-model.md §11 CaseEvent.dsa_appeal_case_id, CaseEvent.event_type, CaseEvent.party_visible, CaseEvent.acting_user_id, CaseEvent.dsa_appeal_party_id, CaseEvent.data), with their §9 to §11 indexes
- [X] T014 Run the migrations and regenerate db/structure.sql (depends on T007 to T013)

### Case references, access codes and decision types

- [X] T015 [P] Write specs for allocation (sequential numbers, year rollover to 000001, growth past 6 digits, no duplicates across concurrent threads, no number used up by a rolled-back transaction) and normalisation (`strip.upcase`) in spec/lib/dsa/case_reference_spec.rb
- [X] T016 [P] Write specs for code derivation, the `XXXXX-XXXXX` display format and constant-time matching that ignores case, spaces and hyphens in spec/lib/dsa/case_access_code_spec.rb
- [X] T017 [P] Write specs for every payload-to-type row of the data-model.md §1 mapping table in spec/lib/dsa/decision_type_spec.rb
- [X] T018 [P] Implement `Dsa::CaseReference.allocate!(year)` (single upsert with `RETURNING` on data-model.md §2 CaseReferenceCounter.last_number, research R3) and `.normalize` in lib/dsa/case_reference.rb
- [X] T019 [P] Implement `Dsa::CaseAccessCode.for(reference)` and `.valid?(reference, input)` (HMAC of `GlobalSetting.safe_secret_key_base`, research R5) in lib/dsa/case_access_code.rb
- [X] T020 [P] Implement `Dsa::DecisionType.from_payload` returning the data-model.md §1 Decision.decision_type values in lib/dsa/decision_type.rb

### Decision recording and the pending-decision context

- [X] T021 [P] Write specs for the extended decision model (format validation, `appealable?`, `access_code`, the `affected_email` rule, recording with and without a reservation, `reviewable_id: nil`) in spec/models/dsa_statement_of_record_spec.rb
- [X] T022 [P] Write specs for reservation (lazy, once per context, nested contexts, no reservation outside a context, cleared on exception) in spec/lib/dsa/pending_decision_spec.rb
- [X] T023 Extend `DsaStatementOfRecord` in app/models/dsa_statement_of_record.rb: `decision_type` enum (data-model.md §1 Decision.decision_type); validations for data-model.md §1 Decision.case_reference and Decision.affected_email; optional `reviewable` (Decision.reviewable_id); associations to `affected_user`, `decided_by`, `category`, `target_post` and `appeal_case`; `appealable?` and `access_code`; and `record!` taking the `Dsa::PendingDecision` reservation or allocating one, setting Decision.appealable_until, Decision.affected_user_id, Decision.decided_by_id, Decision.category_id, Decision.target_post_id, Decision.restriction_ends_at and building Decision.snapshot
- [X] T024 Implement `Dsa::PendingDecision` (thread-local context with `open { }`, `current`, and `reserve!`, which allocates the reference and computes `appealable_until` from `dsa_appeal_window_days` at reservation time, research R4) in lib/dsa/pending_decision.rb
- [X] T025 Wrap the action in `Dsa::PendingDecision.open` inside `Reviewable#perform` when `Dsa::Appeals.enabled?`, except for chat-message reviewable types (by reviewable type, no plugin naming), in app/models/reviewable.rb
- [X] T026 Pass the affected user, affected email (captured before account deletion), the performing moderator, target post and the exact `suspended_till`/`silenced_till` into `record!` from the per-type `dsa_statement_attributes` in app/models/reviewable_flagged_post.rb, app/models/reviewable_user.rb, app/models/reviewable_queued_post.rb, app/models/reviewable_post.rb and app/models/concerns/reviewable_action_builder.rb

### Appeal links in decision messages (FR-008)

- [X] T027 [P] Write specs for every row of the contracts/messages-and-notifications.md "Appeal link" table, and for the resulting text in post-hidden, post-removed, silence and suspension messages and emails, in spec/lib/dsa/appeal_instructions_spec.rb and spec/mailers/user_notifications_spec.rb
- [X] T028 Extend `Dsa::AppealInstructions.message_options` to return the `system_messages.moderation_appeal_link` options inside a pending decision (reserving the reference), and add `.options_for_reference(reference, appeal_until)`, in lib/dsa/appeal_instructions.rb
- [X] T029 Add the `system_messages.moderation_appeal_link` text from contracts/messages-and-notifications.md to config/locales/server.en.yml
- [X] T030 Pass `dsa_case_reference` and `dsa_appeal_until` into the deferred mail-job args for `account_suspended`, `account_suspended_forever` and `account_deleted`, and build the suffix with `Dsa::AppealInstructions.options_for_reference`, in app/services/user_suspender.rb, app/services/user_silencer.rb, lib/post_destroyer.rb, lib/reviewable_moderation_actions.rb and app/mailers/user_notifications.rb

### Backfill (FR-006)

- [X] T031 [P] Write specs (references allocated in `created_at` order by year, the 180-day window, derived columns, idempotency, statements with deleted reviewables) in spec/jobs/onceoff/backfill_dsa_case_references_spec.rb
- [X] T032 Implement `Jobs::Onceoff::BackfillDsaCaseReferences` with `find_each`, filling data-model.md §1 Decision.case_reference, Decision.appealable_until (fixed at `created_at + 180 days`, which narrows the canonical rule because the setting in force at decision time is unknown), Decision.decision_type, Decision.affected_user_id, Decision.target_post_id, Decision.category_id, Decision.decided_by_id (from `reviewable_histories.created_by_id`) and a best-effort Decision.snapshot, in app/jobs/onceoff/backfill_dsa_case_references.rb

### Core case models and fabricators

- [X] T033 [P] Create `Dsa::AppealCase` with the data-model.md §5 AppealCase.status, AppealCase.outcome and AppealCase.application_status enums, the AppealCase.reason length validation, the §5 state-transition guards (filing only while appealable, `decided` terminal, outcome immutable), associations and `viewable_by(user)` scope in app/models/dsa/appeal_case.rb
- [X] T034 [P] Create `Dsa::AppealParty` with the data-model.md §7 Party.party_type enum, the "Party.user_id or Party.email present" validation, lower-casing of Party.email, the single `affected_member` per case rule and the `active` (Party.removed_at nil) scope in app/models/dsa/appeal_party.rb
- [X] T035 [P] Create `Dsa::AppealCaseRoutedGroup` (data-model.md §6 RoutedGroup.dsa_appeal_case_id, RoutedGroup.group_id) in app/models/dsa/appeal_case_routed_group.rb
- [X] T036 [P] Create `Dsa::AppealCasePost` with the data-model.md §9 CasePost.author_role and CasePost.kind enums in app/models/dsa/appeal_case_post.rb
- [X] T037 [P] Create `Dsa::AppealCaseEvent` with the data-model.md §11 CaseEvent.event_type enum, CaseEvent.party_visible set from the event type, and `party_visible` and `internal` scopes in app/models/dsa/appeal_case_event.rb
- [X] T038 [P] Add fabricators for statements with appeal columns, cases, parties, case posts, events, routed groups, evidence items and access grants in spec/fabricators/dsa_statement_of_record_fabricator.rb and spec/fabricators/dsa_appeal_case_fabricator.rb
- [X] T039 [P] Write model specs for T033 to T037 in spec/models/dsa/appeal_case_spec.rb, spec/models/dsa/appeal_party_spec.rb and spec/models/dsa/appeal_case_event_spec.rb

### Case-thread isolation (FR-019, research R9)

- [X] T040 Register `TopicSubtype.dsa_appeal_case` and `TopicSubtype.dsa_notice` in lib/topic_subtype.rb
- [X] T041 Deny the `dsa_appeal_case` subtype to everyone (admins included) in `can_see_topic?` in lib/guardian/topic_guardian.rb
- [X] T042 Exclude the `dsa_appeal_case` subtype from search, PM topic lists (including admin views), user actions and latest posts in lib/search.rb, lib/topic_query.rb, lib/topic_query/private_message_lists.rb, app/models/user_action.rb and app/controllers/posts_controller.rb
- [X] T043 Create `Dsa::AppealCaseThread` with `create_topic!(case)` (system-user PM with the subtype and no other allowed users or groups) and `create_post!(case, author:, party:, author_role:, kind:, raw:, upload_ids:)` (`PostCreator` with `skip_guardian`, `skip_jobs` and `skip_events`, followed by `Jobs::ProcessPost`; accountless parties post as the system user) in lib/dsa/appeal_case_thread.rb
- [X] T044 [P] Write isolation specs (`/t/:id`, `/raw`, `/posts/:id`, search, admin PM lists, user activity, latest posts, no `post_created` event or `PostAlerter` notification) in spec/requests/dsa_appeal_case_thread_isolation_spec.rb

### Base guardian and case access

- [X] T045 Create the `DsaAppealGuardian` module with `can_see_dsa_appeals_tab?`, `can_review_dsa_appeal_case?`, `can_pick_up_dsa_appeal_case?`, `can_decide_dsa_appeal_case?`, `can_reassign_dsa_appeal_case?`, `can_retry_dsa_appeal_outcome?` and `can_see_dsa_appeal_case?` as defined in contracts/reviewer-api.md (independence against data-model.md §1 Decision.decided_by_id and party users), and include it in lib/guardian.rb, in lib/guardian/dsa_appeal_guardian.rb
- [X] T046 Create `Dsa::CaseAccess.for(request, user)` resolving the case and viewer role in the order given in contracts/party-api.md "Case access resolution" (grant lookup is a no-op until US4/US5 add grants; data-model.md §1 Decision.affected_user_id grants no access for `no_action`), with lookups by normalised reference, in lib/dsa/case_access.rb
- [X] T047 [P] Write guardian and case-access specs (original moderator, admin who decided, party reviewer, non-routed reviewer, `no_action` affected author, unknown reference vs unauthorised gives the same result) in spec/lib/guardian/dsa_appeal_guardian_spec.rb and spec/lib/dsa/case_access_spec.rb

### Identity-masked serialization and routing base

- [X] T048 Create the party-facing serializers that output only the fields in contracts/party-api.md (`author_label` from the role or team signature, `is_you`, no user ids, usernames, avatars, emails or data-model.md §5 AppealCase.decided_by_id/AppealCase.assigned_to_id/§11 CaseEvent.acting_user_id; data-model.md §7 Party.email is never serialized; mention links and quote `data-username` are stripped from staff posts) in app/serializers/dsa/appeal_case_party_serializer.rb and app/serializers/dsa/appeal_case_post_serializer.rb
- [X] T049 Create `Dsa::AppealRouting.route(case)` with appeals-group routing, eligible-reviewer computation and the no-eligible-reviewer fallback (re-route to the appeals group, then set data-model.md §5 AppealCase.needs_assignment) from research R13, storing data-model.md §6 RoutedGroup rows; category routing is added in US6, in lib/dsa/appeal_routing.rb
- [X] T050 [P] Write routing specs for the appeals-group path and the fallbacks in spec/lib/dsa/appeal_routing_spec.rb
- [X] T051 Add the `dsa_appeal_update` type (data-model.md §13, next free core id) in app/models/notification.rb, and create `Dsa::AppealNotifier` creating identity-safe notifications for parties and reviewers per contracts/messages-and-notifications.md (data includes `for_reviewer`) in lib/dsa/appeal_notifier.rb

**Checkpoint**: Decisions carry references and appeal links, the backfill works, and the case models, thread isolation, guardian, access resolution, serializers, routing and notifications exist. User story work can now begin.

---

## Phase 3: User Story 1 - Signed-in member appeals a decision about their content or account (Priority: P1) 🎯 MVP

**Goal**: A member opens a case from the decision message or My appeals, reads the Decision panel and files an appeal with evidence. The case appears for reviewers.

**Independent Test**: With appeals enabled, hide a member's post from the review queue, sign in as that member, open the case from the decision message, file an appeal with 60 characters of text and one forum link, and verify that the case appears in My appeals and in the reviewers' Appeals tab with the evidence card.

### Tests for User Story 1 ⚠️

- [X] T052 [P] [US1] Write `Dsa::FileAppeal` specs (50 and 20,000 character limits with a message naming the limit, more than 10 evidence items, window closed, already filed, appeals disabled, `no_action` affected author refused, case and thread created, status `open`, routing, `filed` and `evidence_added` events, notifications) in spec/services/dsa/file_appeal_spec.rb
- [X] T053 [P] [US1] Write `Dsa::ReplyToAppealCase` specs (`min_post_length`..20,000, 10 evidence items per reply, decided case refused for parties) in spec/services/dsa/reply_to_appeal_case_spec.rb
- [X] T054 [P] [US1] Write evidence extractor specs (relative and own-host links, topic link to post #1, hidden and deleted posts in a visible topic captured, PM, restricted category and unknown topic give "not available", external links, upload counting, snapshot unchanged after the post is edited or deleted) in spec/lib/dsa/appeal_evidence_extractor_spec.rb
- [X] T055 [P] [US1] Write request specs for `GET /my-appeals(.json)`, `GET /appeals/cases/:reference(.json)`, `POST .../appeal` and `POST .../replies` (status codes from contracts/party-api.md, 404 identical for unknown and unauthorised, window closed still readable) in spec/requests/dsa_appeals_controller_spec.rb
- [X] T056 [P] [US1] Write a system spec with a page object for the US1 Independent Test, including three decisions shown as three cases in My appeals, in spec/system/dsa_appeals/member_files_appeal_spec.rb and spec/system/page_objects/pages/dsa_appeal_case.rb
- [X] T057 [P] [US1] Write QUnit component tests for the decision panel (including "no rule was recorded"), evidence card and submission form in frontend/discourse/tests/integration/components/dsa-appeals/decision-panel-test.gjs, frontend/discourse/tests/integration/components/dsa-appeals/evidence-card-test.gjs and frontend/discourse/tests/integration/components/dsa-appeals/submission-form-test.gjs

### Implementation for User Story 1

- [X] T058 [P] [US1] Create `Dsa::AppealEvidenceItem` with the data-model.md §10 EvidenceItem.kind enum, the EvidenceItem.url length validation and EvidenceItem.snapshot immutability (readonly after create) in app/models/dsa/appeal_evidence_item.rb
- [X] T059 [US1] Implement `Dsa::AppealEvidenceExtractor` (research R15; topic-level `can_see_topic?` check with the submitting party's guardian, at most 10 items per submission, writes data-model.md §10 EvidenceItem.available, EvidenceItem.target_post_id and EvidenceItem.snapshot) in lib/dsa/appeal_evidence_extractor.rb
- [X] T060 [US1] Implement the `Dsa::FileAppeal` service (contract with the data-model.md §9 "appeal" length rule, policies for appeals enabled and data-model.md §1 Decision.appealable_until, lazily creates the case and the affected-member party, thread via `Dsa::AppealCaseThread`, evidence, routing, data-model.md §5 AppealCase.filed_at/AppealCase.filed_by_party_id, events, notifications) in app/services/dsa/file_appeal.rb
- [X] T061 [US1] Implement the `Dsa::ReplyToAppealCase` service for parties (data-model.md §9 "reply" length rule, evidence, `CasePost` with the party's role, notifications) in app/services/dsa/reply_to_appeal_case.rb
- [X] T062 [P] [US1] Create the My appeals list serializer per contracts/party-api.md in app/serializers/dsa/appeal_case_list_item_serializer.rb, and the evidence card serializer (identical output for parties and reviewers) in app/serializers/dsa/appeal_evidence_item_serializer.rb
- [X] T063 [US1] Create `DsaAppealsController` with `mine`, `show`, `appeal` and `replies` (skips `redirect_to_login_if_required` and `redirect_to_profile_if_required`, 404 unless `dsa_reporting_enabled`, HTML GETs render `default/empty`, 201 for appeal and reply) in app/controllers/dsa_appeals_controller.rb
- [X] T064 [US1] Add routes `/my-appeals`, `/appeals/cases/:reference`, `/appeals/cases/:reference/appeal` and `/appeals/cases/:reference/replies` in config/routes.rb
- [X] T065 [US1] Allow `type: "dsa_appeal_case"` uploads for case parties (with `dsa_appeal_reference`), link them to the thread post as `access_control_post`, and serve them in `show_secure` only when `can_see_dsa_appeal_case?` holds (research R10), in app/controllers/uploads_controller.rb and lib/guardian/upload_guardian.rb
- [X] T066 [US1] Allow drafts with key `dsa-appeal-case-<id>` only for parties of that case in app/controllers/drafts_controller.rb
- [X] T067 [P] [US1] Add frontend routes `my-appeals` and `appeals.case` to frontend/discourse/app/routes/app-route-map.js, with route files frontend/discourse/app/routes/my-appeals.js and frontend/discourse/app/routes/appeals/case.js (ajax into tracked objects, research R21)
- [X] T068 [P] [US1] Create the decision panel component (decision type, community rule or "no rule was recorded", facts, date, account and content snapshot) in frontend/discourse/app/components/dsa-appeals/decision-panel.gjs
- [X] T069 [P] [US1] Create the case status component (status, outcome, window end date) in frontend/discourse/app/components/dsa-appeals/case-status.gjs
- [X] T070 [P] [US1] Create the evidence card component (snapshot, "Not available as evidence", external link, upload) in frontend/discourse/app/components/dsa-appeals/evidence-card.gjs
- [X] T071 [P] [US1] Create the case post and case thread components (`author_label` only, cooked via `htmlSafe` of server-sanitised cooked text) in frontend/discourse/app/components/dsa-appeals/case-post.gjs and frontend/discourse/app/components/dsa-appeals/case-thread.gjs
- [X] T072 [US1] Create the FormKit submission form (appeal and reply modes, uploads, draft key, limit errors from the server) in frontend/discourse/app/components/dsa-appeals/submission-form.gjs
- [X] T073 [P] [US1] Create the My appeals list component (reference, decision type, date, status, Appeal button while appealable) in frontend/discourse/app/components/dsa-appeals/my-appeals-list.gjs
- [X] T074 [P] [US1] Create the dispute settlement bodies component (from the case payload) in frontend/discourse/app/components/dsa-appeals/dispute-bodies.gjs
- [X] T075 [US1] Create the templates frontend/discourse/app/templates/my-appeals.gjs and frontend/discourse/app/templates/appeals/case.gjs composing the components with `DPageHeader`
- [X] T076 [P] [US1] Create the `dsa-appeal-update` notification renderer (signature or "Case %{reference}", links by `for_reviewer`) in frontend/discourse/app/lib/notification-types/dsa-appeal-update.js
- [X] T077 [P] [US1] Create BEM styles (`.dsa-appeal-*`) for the case page, decision panel, evidence cards and My appeals in app/assets/stylesheets/common/dsa-appeals.scss, and import it in the common stylesheet index
- [X] T078 [US1] Add US1 client strings (page titles, form labels, limit messages, "Not available as evidence", "Appeal this decision") to config/locales/client.en.yml and US1 server errors to config/locales/server.en.yml

**Checkpoint**: A signed-in member can file an appeal and reply. Reviewers get a notification, but cannot decide yet.

---

## Phase 4: User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: Reviewers work cases from Review → Appeals, decide Uphold, Overturn or Modify with a reason, and the outcome is applied automatically.

**Independent Test**: Suspend a member from a flag, file an appeal as that member, sign in as a different reviewer from the routed team, choose Overturn with a reason, and verify that the suspension ends, the case shows "Outcome applied", all parties are notified, and the staff action log has `appeal_decided` and `appeal_outcome_applied` entries.

**Depends on**: US1 (cases are filed through US1)

### Tests for User Story 2 ⚠️

- [X] T079 [P] [US2] Write `Dsa::AppealOutcomes` specs for every row of the data-model.md §5 "Allowed outcomes" table and Modify validation (past date, date not earlier than the current end, forever restriction, expired restriction) in spec/lib/dsa/appeal_outcomes_spec.rb
- [X] T080 [P] [US2] Write `Dsa::DecideAppeal` specs (reason required, disallowed outcome, independence 403, already decided 409, staff log, `decided` event, notifications, job enqueued after commit, `not_applicable` for Uphold and `other`) in spec/services/dsa/decide_appeal_spec.rb
- [X] T081 [P] [US2] Write `Dsa::PickUpAppealCase` specs (assign and move to `under_review`, original moderator and party blocked with re-routing or `needs_assignment`) in spec/services/dsa/pick_up_appeal_case_spec.rb
- [X] T082 [P] [US2] Write applier and job specs (every Overturn and Modify row of the FR-039 table, post no longer exists gives `not_applicable`, `already_satisfied`, `superseded` when a later action exists, idempotency under a row lock, runs as the system user after the original moderator left the team, retries, exhaustion sets `failed`, `appeal_outcome_applied` log and `applied` event) in spec/lib/dsa/appeal_outcome_applier_spec.rb and spec/jobs/regular/dsa_apply_appeal_outcome_spec.rb
- [X] T083 [P] [US2] Write request specs for `GET /review/appeals(.json)` filters, `GET /review/appeals/:reference`, `pick-up`, `replies`, `decide` and `retry-outcome` (status codes from contracts/reviewer-api.md) in spec/requests/dsa_appeal_reviews_controller_spec.rb
- [X] T084 [P] [US2] Write a system spec with a page object for the US2 Independent Test, including the Modify-silence path and the "Outcome applied" display, in spec/system/dsa_appeals/reviewer_decides_appeal_spec.rb and spec/system/page_objects/pages/dsa_appeal_review.rb
- [X] T085 [P] [US2] Write a QUnit acceptance test for the Appeals tab, case list filters and decide modal in frontend/discourse/tests/acceptance/dsa-appeals-review-test.js

### Implementation for User Story 2

- [X] T086 [P] [US2] Add `appeal_decided`, `appeal_outcome_applied` and `appeal_reassigned` (data-model.md §12 StaffActionLog; check the next free ids at implementation time) to `staff_actions` and `moderator_visible_actions` in app/models/user_history.rb, and add `log_appeal_decided`, `log_appeal_outcome_applied` and `log_appeal_reassigned` in app/services/staff_action_logger.rb
- [X] T087 [P] [US2] Add client labels under `admin.logs.staff_actions.actions.*` for the three actions in config/locales/client.en.yml
- [X] T088 [P] [US2] Implement `Dsa::AppealOutcomes.allowed_for(statement)` and `.validate_modify(statement, modified_until)` (data-model.md §5 "Allowed outcomes" and "Modify validation", data-model.md §5 AppealCase.modified_until) in lib/dsa/appeal_outcomes.rb
- [X] T089 [US2] Implement `Dsa::AppealOutcomeApplier` (per-type actions and later-action detection from research R14, using data-model.md §1 Decision.restriction_ends_at, Decision.target_post_id and Decision.affected_email; the `no_action` Overturn path is completed in US4) in lib/dsa/appeal_outcome_applier.rb
- [X] T090 [US2] Implement `Jobs::DsaApplyAppealOutcome` (row lock, returns unless data-model.md §5 AppealCase.application_status is `pending`, retries and backoff summing to about 24 h, `sidekiq_retries_exhausted` sets `failed` and AppealCase.application_error, success sets AppealCase.applied_at and logs) in app/jobs/regular/dsa_apply_appeal_outcome.rb
- [X] T091 [US2] Implement the `Dsa::PickUpAppealCase` service (sets data-model.md §5 AppealCase.assigned_to_id and the `under_review` status, internal `picked_up` event, auto-routing per FR-036 when blocked) in app/services/dsa/pick_up_appeal_case.rb
- [X] T092 [US2] Implement the `Dsa::DecideAppeal` service (validates data-model.md §5 AppealCase.outcome, AppealCase.reason and AppealCase.modified_until; sets AppealCase.decided_by_id, AppealCase.decided_at and AppealCase.application_status; logs `appeal_decided`; party-visible `decided` event with the outcome only; notifies parties; enqueues the job after commit) in app/services/dsa/decide_appeal.rb
- [X] T093 [US2] Extend `Dsa::ReplyToAppealCase` with the reviewer path (authored as the reviewer, `moderation_team` role, allowed after decision as a closing note, notifies parties) in app/services/dsa/reply_to_appeal_case.rb
- [X] T094 [P] [US2] Create the reviewer serializers (party payload plus `posts[].author`, `parties[].email`, the merged internal `timeline` from FR-029, `original_decision`, `allowed_outcomes`, `current_restriction_ends_at`, `eligible_reviewers`, the `can_*` flags and `independence_block_reason`) in app/serializers/dsa/appeal_case_reviewer_serializer.rb, and the list item in app/serializers/dsa/appeal_case_review_list_item_serializer.rb
- [X] T095 [US2] Create `DsaAppealReviewsController` with `index` (filters `status`, `decision_type`, `age`, `assigned`; 30 per page; admins see all), `show`, `pick_up`, `replies`, `decide` and `retry_outcome` in app/controllers/dsa_appeal_reviews_controller.rb
- [X] T096 [US2] Add the `/review/appeals` routes from contracts/reviewer-api.md in config/routes.rb
- [X] T097 [US2] Add `dsa_appeals_pending_count` to the site payload for users passing `can_see_dsa_appeals_tab?` in app/serializers/site_serializer.rb, and update the matching site model `Fields` interface and type test if one exists (plan gate G12)
- [X] T098 [P] [US2] Add outcome emails for accountless parties (`DsaAppealMailer.case_decided` with outcome, reason, team signature and dispute settlement bodies, and `DsaAppealMailer.may_register_again` to data-model.md §1 Decision.affected_email) in app/mailers/dsa_appeal_mailer.rb with templates in config/locales/server.en.yml, listed in `Admin::EmailTemplatesController`
- [X] T099 [US2] Create `ProblemCheck::DsaAppealOutcomeFailures` (contracts/settings.md) in app/services/problem_check/dsa_appeal_outcome_failures.rb, and register it in `CORE_PROBLEM_CHECKS` in app/models/problem_check.rb
- [X] T100 [P] [US2] Add the `review.appeals` and `review.appeal` routes nested in `review` in frontend/discourse/app/routes/app-route-map.js, with frontend/discourse/app/routes/review/appeals.js and frontend/discourse/app/routes/review/appeal.js
- [X] T101 [US2] Add the Appeals tab with the pending-count badge (shown when the site payload has `dsa_appeals_pending_count`) in frontend/discourse/app/components/reviewable/nav.gjs
- [X] T102 [P] [US2] Create the reviewer case list with status, decision type, age and assignment filters in frontend/discourse/app/components/dsa-appeals/reviewer-case-list.gjs
- [X] T103 [P] [US2] Create the internal timeline component in frontend/discourse/app/components/dsa-appeals/reviewer-timeline.gjs
- [X] T104 [P] [US2] Create the decide modal (`DModal` with FormKit: outcome limited to `allowed_outcomes`, required reason, end date only for Modify) in frontend/discourse/app/components/dsa-appeals/modal/decide-appeal.gjs
- [X] T105 [US2] Create the reviewer actions component (Pick up, Decide, Retry, independence message) in frontend/discourse/app/components/dsa-appeals/reviewer-actions.gjs
- [X] T106 [US2] Create the templates frontend/discourse/app/templates/review/appeals.gjs and frontend/discourse/app/templates/review/appeal.gjs, reusing the decision panel, case thread and submission form from US1
- [X] T107 [US2] Add US2 client and server strings (filters, outcomes, "Outcome applied", "Outcome could not be applied", pending application, independence messages, problem check text) in config/locales/client.en.yml and config/locales/server.en.yml

**Checkpoint**: US1 and US2 together form the complete filing-and-deciding loop.

---

## Phase 5: User Story 3 - Suspended member signs in to appeal (Priority: P1)

**Goal**: Suspended members with an appealable decision or an open case sign in with any method in a server-enforced, default-deny appeal mode.

**Independent Test**: Suspend a member from a flag, sign in as them with a password, verify they land on My appeals, file an appeal with an upload, and verify that any attempt to view or post elsewhere (through the UI or a direct request) is refused.

**Depends on**: US1 (My appeals, case pages and filing)

### Tests for User Story 3 ⚠️

- [X] T108 [P] [US3] Write eligibility specs (each condition in contracts/appeal-mode.md, expired window, decided case after the window, `no_action` excluded, appeals disabled) in spec/lib/dsa/appeal_eligibility_spec.rb
- [X] T109 [P] [US3] Write current-user provider specs (the four rows of the contracts/appeal-mode.md per-request table, API keys and user API keys still refused) in spec/lib/auth/default_current_user_provider_spec.rb
- [X] T110 [P] [US3] Write appeal-mode request specs: sign-in by password, email login code, passkey and omniauth when eligible and not eligible; every allowlisted action and its constraint; a sweep over every route in `Rails.application.routes` asserting refusal for every non-allowlisted route (SC-006); unsuspension ends appeal mode on the next request; ineligibility signs out; in spec/requests/dsa_appeal_mode_spec.rb
- [X] T111 [P] [US3] Write a system spec for the US3 Independent Test (lands on My appeals, appeals layout, upload, redirect from `/latest`) in spec/system/dsa_appeals/suspended_member_appeal_mode_spec.rb
- [X] T112 [P] [US3] Write a QUnit acceptance test for appeal-mode redirects, the hidden header and sidebar, and the 403 `appeal_mode` handler in frontend/discourse/tests/acceptance/dsa-appeals-appeal-mode-test.js

### Implementation for User Story 3

- [X] T113 [P] [US3] Implement `Dsa::AppealEligibility.eligible?(user)` with one indexed `EXISTS` query (on the data-model.md §1 `(affected_user_id, appealable_until)` index), memoised per request, in lib/dsa/appeal_eligibility.rb
- [X] T114 [US3] Change the suspended-user safeguard in `Auth::DefaultCurrentUserProvider#current_user` to return the user with `env["discourse.appeal_mode"] = true` when eligible, and set the `appeal_mode?` instance flag on the user, in lib/auth/default_current_user_provider.rb and app/models/user.rb
- [X] T115 [US3] Return nil or empty from `MessageBus.user_id_lookup` and `group_ids_lookup` in appeal mode in config/initializers/004-message_bus.rb
- [X] T116 [US3] Implement `Dsa::AppealMode::ALLOWED_ACTIONS` with per-entry constraint lambdas from the contracts/appeal-mode.md allowlist, and `.allowed?(controller)`, in lib/dsa/appeal_mode.rb
- [X] T117 [US3] Add `before_action :enforce_appeal_mode` right after current-user resolution (403 JSON with `error_type: "appeal_mode"`, or a 302 to `/my-appeals` for HTML GET) in app/controllers/application_controller.rb
- [X] T118 [US3] Let eligible suspended users through `login_error_check` and return `appeal_mode: true` in the sign-in JSON in app/controllers/session_controller.rb, and return nil from `pre_activation_blocked_message` for them in app/controllers/users/omniauth_callbacks_controller.rb
- [X] T119 [US3] Filter `notifications#index` and `#totals` to `dsa_appeal_update` in appeal mode in app/controllers/notifications_controller.rb
- [X] T120 [US3] Add `appeal_mode` (included only when true) to app/serializers/current_user_serializer.rb, and update the current-user `Fields` interface and type test where they exist (plan gate G12, `discourse-writing-typescript`)
- [X] T121 [P] [US3] Create the `appeal-mode` service (`active` from `currentUser.appeal_mode`, allowed route names, redirect to `my-appeals`, reload when `appeal_mode` disappears) in frontend/discourse/app/services/appeal-mode.js
- [X] T122 [US3] Wire the redirect into the application route `beforeModel` and `router.on("routeWillChange")`, navigate to `/my-appeals` after an appeal-mode sign-in, and handle 403 `error_type: "appeal_mode"` responses, in frontend/discourse/app/routes/application.js, frontend/discourse/app/controllers/login.js (and the login-code path in frontend/discourse/app/components/code-login-form.gjs) and frontend/discourse/app/lib/ajax-error.js
- [X] T123 [P] [US3] Create the appeals layout (site logo, "Appeal mode" banner explaining the restriction, Sign out) in frontend/discourse/app/components/dsa-appeals/layout.gjs
- [X] T124 [US3] Hide `SiteHeader`, `Sidebar` and `Footer` and render the appeals layout when appeal mode is active in frontend/discourse/app/templates/application.gjs
- [X] T125 [US3] Add appeal-mode strings (banner, forbidden message) to config/locales/client.en.yml and config/locales/server.en.yml, and layout styles to app/assets/stylesheets/common/dsa-appeals.scss

**Checkpoint**: All P1 stories work. Suspended members can appeal, and the server refuses everything else.

---

## Phase 6: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: Notice-team members close a notice with No action, which records a decision. Submitters verify their email to join the case and appeal.

**Independent Test**: Submit a notice without an account, close it with No action, follow the outcome email link, verify the email with the code, and file an appeal. Verify that the browser keeps access for 30 days.

**Depends on**: US1 (filing)

### Tests for User Story 4 ⚠️

- [X] T126 [P] [US4] Write `Dsa::RecordNoActionDecision` specs (actor must be in `dsa_notice_group` or an admin, notice already closed gives 409, statement with `reviewable_id: nil` and `decision_type: no_action`, notice link, small-action post, outcome email to each linked submitter) in spec/services/dsa/record_no_action_decision_spec.rb
- [X] T127 [P] [US4] Write `Dsa::JoinAppealCase` and `Dsa::RequestAppealAccess` specs (joins as notice submitter when the email matches a linked notice, as affected member when it matches data-model.md §1 Decision.affected_email, no duplicate party, uniform 202 for unknown references, rate limits per IP, email and reference) in spec/services/dsa/join_appeal_case_spec.rb and spec/services/dsa/request_appeal_access_spec.rb
- [X] T128 [P] [US4] Write request specs for `POST /appeals/access/request-code`, `POST /appeals/access/verify` (cookie flags, 30-day grant, grant older than 30 days refused, grant refused while appeals are disabled), `POST /appeals/cases/:reference/join` for a signed-in member whose email matches, `DELETE /appeals/access/:reference`, and `POST /dsa/notices/:id/no-action` in spec/requests/dsa_appeals_controller_spec.rb and spec/requests/dsa_notices_controller_spec.rb
- [X] T129 [P] [US4] Write a system spec for the US4 Independent Test in spec/system/dsa_appeals/notice_submitter_appeal_spec.rb
- [X] T130 [P] [US4] Write a QUnit component test for the join form (code step with `DOtp`) in frontend/discourse/tests/integration/components/dsa-appeals/join-form-test.gjs

### Implementation for User Story 4

- [X] T131 [P] [US4] Create `Dsa::StatementNotice` (data-model.md §3 StatementNotice) in app/models/dsa/statement_notice.rb, and extend `Dsa::Notice` with the data-model.md §4 Notice.outcome enum, Notice.closed_at, the "closed notices cannot get another No action" rule and the `statements` association in app/models/dsa/notice.rb
- [X] T132 [P] [US4] Create `Dsa::AppealAccessGrant` (data-model.md §8: CaseAccessGrant.token_digest stored as a SHA-256 hex digest of a random 32-byte token, CaseAccessGrant.expires_at set to 30 days, `valid` scope requiring an active party and `Dsa::Appeals.enabled?`, CaseAccessGrant.last_used_at touched on use) in app/models/dsa/appeal_access_grant.rb
- [X] T133 [US4] Implement the `Dsa::RecordNoActionDecision` service (research R12; resolves the content URL to a post, opens `Dsa::PendingDecision`, records the statement, links the notice, sets data-model.md §4 Notice.closed_at and Notice.outcome, closes the notice topic with a small-action post, enqueues the outcome email) in app/services/dsa/record_no_action_decision.rb
- [X] T134 [US4] Add `DsaNoticeMailer.no_action_outcome` (reference, explanation, window end, case link) in app/mailers/dsa_notice_mailer.rb with its template in config/locales/server.en.yml
- [X] T135 [US4] Set subtype `dsa_notice` on new notice PMs in app/services/dsa/submit_notice.rb, and add `no_action` (`POST /dsa/notices/:id/no-action`) to app/controllers/dsa_notices_controller.rb and config/routes.rb
- [X] T136 [US4] Add `dsa_notice: { id, closed, reference? }` for notice-group members and admins on notice PMs (matching older PMs by first post) in app/serializers/topic_view_serializer.rb, and update the topic `Fields` interface and type test where they exist (plan gate G12)
- [X] T137 [P] [US4] Create the No action topic-footer button with a confirm dialog and optional facts text in frontend/discourse/app/instance-initializers/dsa-notice-no-action.js
- [X] T138 [P] [US4] Implement `Dsa::AppealRateLimiter` (per IP 5/h, per email digest 3/day, per normalised reference 10/h, plus a global cap) in lib/dsa/appeal_rate_limiter.rb
- [X] T139 [US4] Implement the `Dsa::RequestAppealAccess` service (validation, rate limits, always creates a `Dsa::NoticeVerification` token and sends `DsaAppealMailer.verification_code` in the request locale) in app/services/dsa/request_appeal_access.rb, and add `verification_code` to app/mailers/dsa_appeal_mailer.rb
- [X] T140 [US4] Implement the `Dsa::JoinAppealCase` service (research R11 join order; creates the case in `not_appealed` if absent; finds or creates the party with data-model.md §7 Party.email, Party.dsa_notice_id, Party.verified_at and Party.locale; `party_joined` event with the role only; generic failure counted against the per-reference limit) in app/services/dsa/join_appeal_case.rb
- [X] T141 [US4] Add `request_code`, `verify`, `join` and `forget_access` to app/controllers/dsa_appeals_controller.rb (encrypted, httponly, `SameSite=Lax` `_dsa_appeal_access` cookie holding at most 20 grants), and the matching routes and the HTML join page route `/appeals` in config/routes.rb
- [X] T142 [US4] Resolve accountless grants from the `_dsa_appeal_access` cookie in lib/dsa/case_access.rb, honour them for secure uploads through a request-scoped `Dsa::CaseAccess` on the guardian in lib/guardian/dsa_appeal_guardian.rb, and add the accountless upload endpoint `POST /appeals/cases/:reference/uploads` in app/controllers/dsa_appeals_controller.rb
- [X] T143 [US4] Add the browser-language `around_action` for anonymous requests (`HttpLanguageParser`, fallback to `default_locale`, research R17) in app/controllers/dsa_appeals_controller.rb
- [X] T144 [US4] Add `DsaAppealMailer.case_update` and implement `Jobs::DsaAppealPartyDigest` (Redis key `dsa-appeal-digest:<party_id>`, at most one email per hour per case and party, link only, no content or author names) in app/mailers/dsa_appeal_mailer.rb and app/jobs/regular/dsa_appeal_party_digest.rb, and call it from `Dsa::AppealNotifier` in lib/dsa/appeal_notifier.rb
- [X] T145 [P] [US4] Implement `Jobs::DsaAppealAccessGrantCleanup` (daily, deletes grants expired more than 7 days ago) in app/jobs/scheduled/dsa_appeal_access_grant_cleanup.rb
- [X] T146 [US4] Complete the `no_action` Overturn in `Dsa::AppealOutcomeApplier` (system-user `PostActionCreator` flag of the `illegal` type with a reviewable note linking the case reference) in lib/dsa/appeal_outcome_applier.rb
- [X] T147 [P] [US4] Add the `appeals.index` route in frontend/discourse/app/routes/app-route-map.js and frontend/discourse/app/routes/appeals/index.js, and pre-fill the reference from the case URL in frontend/discourse/app/routes/appeals/case.js when the viewer has no access
- [X] T148 [US4] Create the join form (FormKit fields for reference, optional access code and email, then a `DOtp` code step, following `dsa-notice-form.gjs`) in frontend/discourse/app/components/dsa-appeals/join-form.gjs, and the template frontend/discourse/app/templates/appeals/index.gjs
- [X] T149 [US4] Add the US4 email templates to `Admin::EmailTemplatesController` in app/controllers/admin/email_templates_controller.rb, and the US4 client and server strings to config/locales/client.en.yml and config/locales/server.en.yml

**Checkpoint**: Notice submitters, with or without an account, can contest a No action decision.

---

## Phase 7: User Story 5 - Representative files for a party (Priority: P2)

**Goal**: Anyone holding the case reference and access code verifies their own email and joins as a representative.

**Independent Test**: Forward a suspension decision's reference and access code, join as representative from a browser with no session, post in the thread, and verify that the affected member sees the post labelled "Representative".

**Depends on**: US4 (verification, join service, grants and join form)

### Tests for User Story 5 ⚠️

- [X] T150 [P] [US5] Extend the `Dsa::JoinAppealCase` specs: a valid access code with a non-matching email joins as representative; a missing or wrong code gives the same generic 404 as an unknown reference and counts towards the per-reference limit; rejoining finds the same party; in spec/services/dsa/join_appeal_case_spec.rb
- [X] T151 [P] [US5] Write a system spec for the US5 Independent Test, checking that the representative's email never appears for the affected member, in spec/system/dsa_appeals/representative_joins_case_spec.rb

### Implementation for User Story 5

- [X] T152 [US5] Add the representative branch (`Dsa::CaseAccessCode.valid?`, party type `representative` per data-model.md §7 Party.party_type) to app/services/dsa/join_appeal_case.rb
- [X] T153 [US5] Let accountless parties file and reply with the system user as author and their role in data-model.md §9 CasePost.author_role, with an anonymous guardian for evidence, in app/services/dsa/file_appeal.rb and app/services/dsa/reply_to_appeal_case.rb
- [X] T154 [US5] Show the access code field and an explanation of where to find it in the join form in frontend/discourse/app/components/dsa-appeals/join-form.gjs, with strings in config/locales/client.en.yml

**Checkpoint**: Representatives can act for any party without a mandate.

---

## Phase 8: User Story 6 - Routing to the category's own moderation team (Priority: P2)

**Goal**: Appeals go to the category's moderation groups when category routing applies, and those teams sign their replies.

**Independent Test**: Configure a category moderation group for *Marketplace*, suspend a member through "Agree and suspend" on a flagged Marketplace post, file an appeal, and verify that only the Marketplace group (plus admins and the appeals group for reassignment) sees it in the Appeals tab, and that parties see reviewer posts signed "Marketplace moderation team".

**Depends on**: US2 (Appeals tab and reviewer endpoints)

### Tests for User Story 6 ⚠️

- [X] T155 [P] [US6] Extend the routing specs (category groups used only when `enable_category_group_moderation` and `dsa_appeals_route_to_category_moderators` are on and the list is not empty; no category; empty team falls back to the appeals group) in spec/lib/dsa/appeal_routing_spec.rb
- [X] T156 [P] [US6] Write `Dsa::ReassignAppealCase` specs (only admins and appeals-group members, target must pass independence, `appeal_reassigned` log, internal `reassigned` event, clears `needs_assignment`) in spec/services/dsa/reassign_appeal_case_spec.rb
- [X] T157 [P] [US6] Write a system spec for the US6 Independent Test, including the category signature and reassignment, in spec/system/dsa_appeals/category_routing_spec.rb

### Implementation for User Story 6

- [X] T158 [US6] Add category routing to `Dsa::AppealRouting.route` (data-model.md §1 Decision.category_id, `Category#moderating_group_ids`) and set data-model.md §5 AppealCase.signature_category_id in lib/dsa/appeal_routing.rb
- [X] T159 [US6] Let category group moderators see the Appeals tab and only their routed cases in `can_see_dsa_appeals_tab?` and `Dsa::AppealCase.viewable_by` in lib/guardian/dsa_appeal_guardian.rb and app/models/dsa/appeal_case.rb
- [X] T160 [US6] Implement the `Dsa::ReassignAppealCase` service (sets data-model.md §5 AppealCase.assigned_to_id, clears AppealCase.needs_assignment, records data-model.md §11 CaseEvent.data `{from_user_id, to_user_id}`) in app/services/dsa/reassign_appeal_case.rb, and add `assign` (`PUT /review/appeals/:reference/assign`) to app/controllers/dsa_appeal_reviews_controller.rb and config/routes.rb
- [X] T161 [US6] Use the category team signature for posts, outcomes, emails and notifications in app/serializers/dsa/appeal_case_party_serializer.rb, app/serializers/dsa/appeal_case_post_serializer.rb and lib/dsa/appeal_notifier.rb
- [X] T162 [P] [US6] Create the reassign modal (eligible reviewers from the case payload) in frontend/discourse/app/components/dsa-appeals/modal/reassign-appeal.gjs, show routed groups and the "Needs assignment" badge in frontend/discourse/app/components/dsa-appeals/reviewer-case-list.gjs, and add a Reassign button in frontend/discourse/app/components/dsa-appeals/reviewer-actions.gjs
- [X] T163 [US6] Add the US6 strings to config/locales/client.en.yml

**Checkpoint**: Category teams handle their own appeals.

---

## Phase 9: User Story 7 - Public register and transparency export (Priority: P3)

**Goal**: A public, anonymous register, an admin CSV export with identical rows, and a dashboard report.

**Independent Test**: Create decided cases of several types, open `/appeals/register` signed out, filter by year and outcome, and download the CSV as an admin. Verify that both contain the same rows and no usernames, emails or content.

**Depends on**: Foundational only (works with `not_appealed` statements; richer with US2 outcomes)

### Tests for User Story 7 ⚠️

- [X] T164 [P] [US7] Write query specs (only statements with a reference, year and outcome filters including `not_appealed` and `pending`, `days_to_decision`, `created_at DESC`, 50 per page, `years` list) in spec/lib/dsa/appeals_register_query_spec.rb
- [X] T165 [P] [US7] Write request specs for `/appeals/register(.json)` (anonymous access, 404 when any of the three settings is off, exact key set with no usernames, emails, content, titles or URLs) in spec/requests/dsa_appeals_register_controller_spec.rb
- [X] T166 [P] [US7] Write CSV export specs (admins only, same rows as the register for the year) in spec/jobs/export_csv_file_spec.rb, and dashboard report specs in spec/models/report_spec.rb
- [X] T167 [P] [US7] Write a QUnit component test for the register table and filters in frontend/discourse/tests/integration/components/dsa-appeals/register-table-test.gjs

### Implementation for User Story 7

- [X] T168 [US7] Implement `Dsa::AppealsRegisterQuery` (row shape from contracts/register-and-export.md, filtering by a `created_at` range for the year) in lib/dsa/appeals_register_query.rb
- [X] T169 [P] [US7] Create the register row serializer with exactly the contract key set in app/serializers/dsa/appeals_register_row_serializer.rb
- [X] T170 [US7] Create `DsaAppealsRegisterController#index` (anonymous, skips login-required and profile-required redirects) in app/controllers/dsa_appeals_register_controller.rb, and add the `/appeals/register` route in config/routes.rb
- [X] T171 [US7] Add the `dsa_appeals_register` entity (`dsa_appeals_register_export` and `HEADER_ATTRS_FOR`) in app/jobs/regular/export_csv_file.rb, and allow it for admins only in `can_export_entity?` in lib/guardian.rb
- [X] T172 [P] [US7] Create the `Reports::DsaAppeals` concern (`report_dsa_appeals`, table by decision type with filed count, % overturned and median days) in app/models/concerns/reports/dsa_appeals.rb, include it in app/models/report.rb, and add it to the moderation list (only when appeals are enabled) in frontend/discourse/admin/components/admin-reports.gjs
- [X] T173 [P] [US7] Add the `appeals-register` route in frontend/discourse/app/routes/app-route-map.js and frontend/discourse/app/routes/appeals-register.js
- [X] T174 [US7] Create the register table with year and outcome filters and an admin-only "Export transparency CSV" button in frontend/discourse/app/components/dsa-appeals/register-table.gjs, and the template frontend/discourse/app/templates/appeals-register.gjs
- [X] T175 [US7] Add the US7 strings (register, report title and columns, export button) to config/locales/client.en.yml and config/locales/server.en.yml, and register styles to app/assets/stylesheets/common/dsa-appeals.scss

**Checkpoint**: Transparency reporting can be produced from the export alone.

---

## Phase 10: User Story 8 - Party downloads the case file (Priority: P3)

**Goal**: Parties download an identity-masked HTML case file. Reviewers download the internal version.

**Independent Test**: As a party on a decided case, download the case file and verify that it contains the Decision panel, the party-visible timeline, the thread and the outcome, and no moderator, reviewer or flagger identities and no internal reviewer notes.

**Depends on**: US1 (cases and threads); the internal version depends on US2

### Tests for User Story 8 ⚠️

- [X] T176 [P] [US8] Write request specs for `GET /appeals/cases/:reference/case-file` (attachment named `<reference>.html`, party-visible events only, team signatures, no staff or flagger identities or notes, 404 for non-parties) and for `?internal=1` on the reviewer route (reviewers and admins only) in spec/requests/dsa_appeals_controller_spec.rb and spec/requests/dsa_appeal_reviews_controller_spec.rb

### Implementation for User Story 8

- [X] T177 [US8] Create the print-friendly case file view (inline CSS, no JS) from the party serializer data in app/views/dsa_appeals/case_file.html.erb
- [X] T178 [US8] Add `case_file` to app/controllers/dsa_appeals_controller.rb and the internal variant to app/controllers/dsa_appeal_reviews_controller.rb, with the routes in config/routes.rb
- [X] T179 [US8] Add a "Download case file" button to frontend/discourse/app/templates/appeals/case.gjs and frontend/discourse/app/templates/review/appeal.gjs, with strings in config/locales/client.en.yml

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Admin notices, retention hooks, cross-cutting leak sweeps and final validation

- [X] T180 [P] Create `ProblemCheck::DsaAppealsAvailable` (FR-003) in app/services/problem_check/dsa_appeals_available.rb, register it in app/models/problem_check.rb, and add its spec in spec/services/problem_check/dsa_appeals_available_spec.rb
- [X] T181 [P] Keep data-model.md §1 Decision.snapshot intact and null data-model.md §7 Party.user_id (keeping the role) on anonymisation and deletion in app/services/user_anonymizer.rb and app/services/user_destroyer.rb, with specs in spec/services/user_anonymizer_spec.rb
- [X] T182 Write the identity-leak sweep (SC-005): for every party-facing JSON endpoint, HTML page, email, notification and case file, assert that no reviewer, original moderator or flagger username, id, name, avatar or email appears, and that notice-submitter identities are hidden from affected members and representatives, in spec/requests/dsa_appeals_identity_leak_spec.rb
- [X] T183 Add a recommendation to enable secure uploads (research R10) to the appeals settings area in config/locales/server.en.yml and config/site_settings.yml descriptions
- [X] T184 Check the appeals-disabled behaviour from research R20 (no filing, email line returns, no appeal mode, grants refused, signed-in parties and reviewers keep access) with a request spec in spec/requests/dsa_appeals_disabled_spec.rb
- [X] T185 [P] Annotate the new and changed models (`bin/rake annotate:ensure_all_indexes`) in app/models/dsa/*.rb and app/models/dsa_statement_of_record.rb
- [X] T186 Run `bin/lint --fix` on all changed files (Ruby, JS, SCSS, YAML)
- [X] T187 Run the automated checks and the 20 manual scenarios in specs/001-moderation-appeals/quickstart.md and fix any failures

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User stories (Phases 3 to 10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on all user stories that are in scope. T182 needs every party-facing surface to exist.

### User Story Dependencies

```text
Foundational
 ├── US1 (P1) ──┬── US2 (P1) ──── US6 (P2)
 │              ├── US3 (P1)
 │              ├── US4 (P2) ──── US5 (P2)
 │              └── US8 (P3)   (internal case file also needs US2)
 └── US7 (P3)   (independent of the other stories)
```

- **US1**: Foundational only. The MVP.
- **US2**: Needs US1 to file cases. Delivered together with US1 as the first release (plan.md suggested order).
- **US3**: Needs US1 (My appeals, case pages, filing). Independent of US2.
- **US4**: Needs US1. The `no_action` Overturn task (T146) extends the applier from US2.
- **US5**: Needs US4 (verification, grants, join form).
- **US6**: Needs US2 (Appeals tab, reviewer endpoints).
- **US7**: Foundational only.
- **US8**: Needs US1. The internal variant needs US2.

### Within Each User Story

- Tests are written first and must fail before implementation
- Models, then lib helpers, then services, then controllers and routes, then frontend
- Shared files edited by several stories (`config/routes.rb`, `config/locales/*.yml`, `app/controllers/dsa_appeals_controller.rb`, `app/assets/stylesheets/common/dsa-appeals.scss`) are never marked [P] against each other

### Parallel Opportunities

- Phase 1: T003, T004 and T006 run in parallel after T001 and T002.
- Phase 2: migrations T008 to T013 in parallel; T015 to T020 in parallel; model tasks T033 to T039 in parallel after T014.
- After US1, US3, US4 and US8 can run in parallel with US2; US7 can run at any time after Foundational.
- Within each story, all test tasks marked [P] run together, and frontend components marked [P] run together.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Write Dsa::FileAppeal specs in spec/services/dsa/file_appeal_spec.rb"
Task: "Write Dsa::ReplyToAppealCase specs in spec/services/dsa/reply_to_appeal_case_spec.rb"
Task: "Write evidence extractor specs in spec/lib/dsa/appeal_evidence_extractor_spec.rb"
Task: "Write request specs in spec/requests/dsa_appeals_controller_spec.rb"

# Frontend components, together:
Task: "Decision panel in frontend/discourse/app/components/dsa-appeals/decision-panel.gjs"
Task: "Case status in frontend/discourse/app/components/dsa-appeals/case-status.gjs"
Task: "Evidence card in frontend/discourse/app/components/dsa-appeals/evidence-card.gjs"
Task: "My appeals list in frontend/discourse/app/components/dsa-appeals/my-appeals-list.gjs"
```

## Parallel Example: User Story 2

```bash
Task: "Dsa::AppealOutcomes in lib/dsa/appeal_outcomes.rb"
Task: "UserHistory actions and StaffActionLogger methods in app/models/user_history.rb and app/services/staff_action_logger.rb"
Task: "Reviewer serializers in app/serializers/dsa/appeal_case_reviewer_serializer.rb"
Task: "Decide modal in frontend/discourse/app/components/dsa-appeals/modal/decide-appeal.gjs"
```

## Parallel Example: User Story 3

```bash
Task: "Dsa::AppealEligibility in lib/dsa/appeal_eligibility.rb"
Task: "appeal-mode service in frontend/discourse/app/services/appeal-mode.js"
Task: "Appeals layout in frontend/discourse/app/components/dsa-appeals/layout.gjs"
```

## Parallel Example: User Story 4

```bash
Task: "Dsa::StatementNotice and Dsa::Notice changes in app/models/dsa/"
Task: "Dsa::AppealAccessGrant in app/models/dsa/appeal_access_grant.rb"
Task: "Dsa::AppealRateLimiter in lib/dsa/appeal_rate_limiter.rb"
Task: "Grant cleanup job in app/jobs/scheduled/dsa_appeal_access_grant_cleanup.rb"
```

## Parallel Example: User Story 7

```bash
Task: "Register row serializer in app/serializers/dsa/appeals_register_row_serializer.rb"
Task: "Reports::DsaAppeals in app/models/concerns/reports/dsa_appeals.rb"
Task: "appeals-register route in frontend/discourse/app/routes/appeals-register.js"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1).
3. **Stop and validate**: run the US1 Independent Test and quickstart scenarios 1 to 3.
4. US1 alone gives members a real filing path and reviewers a notified, readable case. For a releasable beta, add US2 immediately so cases can be decided (plan.md suggests delivering US1 and US2 together).

### Incremental Delivery

1. Setup and Foundational: decisions carry references and appeal links.
2. US1 and US2: file, review, decide and apply (first beta release).
3. US3: suspended members can appeal (completes the P1 set).
4. US4 and US5: accountless notice submitters and representatives.
5. US6: category routing.
6. US7: register, export and dashboard.
7. US8: case file.
8. Polish: identity-leak sweep, admin notices, quickstart validation.

### Parallel Team Strategy

1. The whole team completes Setup and Foundational.
2. Developer A: US1, then US2, then US6.
3. Developer B: US7 straight away, then US3 once US1 is merged.
4. Developer C: US4 and US5 once US1 is merged, then US8.

---

## Notes

- **Decision (tests included)**: The task rules include tests only when requested. They are included here because the spec defines SC-005 and SC-006 as "zero findings in testing", each story has an Independent Test, plan.md and research.md R22 specify the test suites, and quickstart.md lists the spec files to run.
- **Decision (schema in Foundational)**: All migrations are in Phase 2, even for tables first used by later stories (`dsa_statement_notices`, `dsa_appeal_access_grants`, `dsa_appeal_evidence_items`), because plan.md groups them into shared migration files and a single schema pass avoids repeated `structure.sql` churn. Their models are created in the story that first uses them.
- **Decision (US1 and US2 split)**: plan.md suggests building US1 and US2 together. They stay in separate phases, as the template requires; US2 is marked as depending on US1.
- [P] tasks touch different files and do not depend on incomplete tasks.
- [Story] labels map tasks to the user stories in spec.md.
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.
