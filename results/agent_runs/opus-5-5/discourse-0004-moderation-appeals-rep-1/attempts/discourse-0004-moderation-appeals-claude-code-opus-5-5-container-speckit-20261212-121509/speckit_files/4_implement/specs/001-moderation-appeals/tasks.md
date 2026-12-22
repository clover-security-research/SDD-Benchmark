---

description: "Task list for implementing Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan's Constitution Check gate 14 ("Tests for each story") and quickstart.md's "Automated checks" list explicit RSpec and QUnit files for every story, and SC-005/SC-006/SC-008 can only be shown by automated checks. Within each story, tests are written first and must fail before the implementation tasks start.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Decisions taken while generating tasks** (nobody was available to answer questions):

- `Dsa::Appeals::Routing`, the Guardian authority methods, `Dsa::Appeals::CaseTimeline`, `Dsa::ContentUrlResolver` and the `dsa_appeal_update` notification type are **Foundational**, because US1 (filing needs a route), US2 (reviewer access), US5 (notice target resolution) and US8 (timeline) all need them. US3 then owns assignment, reassignment and the independence guarantees end to end.
- The `no_action` outcome strategy (FR-039) is built in **US5**, because `no_action` statements only exist once US5 adds the notice "No action" action. US2 builds every other strategy.
- The party-access check for **signed-in members** is built in US1. Access through **browser grants** (`_dsa_appeal_access`) is added in US5, and through **appeal-mode sessions** in US4. Both extend the same resolver in `DsaAppealsController`.
- `DsaAppealMailer` is created in US2 (outcome email to email-only parties). US5 adds its verification, notice-outcome and reply-digest emails.
- Constrained fields are cited as `data-model.md` `Entity.field`, where the entity is the model class named in data-model.md (`DsaStatementOfRecord`, `Dsa::CaseCounter`, `Dsa::Notice`, `Dsa::NoticeStatement`, `Dsa::AppealCase`, `Dsa::AppealParty`, `Dsa::AppealAccessGrant`, `Dsa::AppealMessage`, `Dsa::AppealEvidence`, `Dsa::AppealCaseEvent`, `UserAuthToken`).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Discourse monolith (plan.md § Project Structure): Rails server in `app/`, `lib/`, `config/`, `db/`, specs in `spec/`; Ember client in `frontend/discourse/app/`, QUnit tests in `frontend/discourse/tests/`, type tests in `frontend/discourse/type-tests/`. All paths below are relative to the repository root.

Skills to load before the matching work (from `CLAUDE.md`): `.skills/discourse-migration` (migrations), `.skills/discourse-site-settings` (settings), `.skills/discourse-service-authoring` (services), `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`, `.skills/discourse-frontend-conventions`, `.skills/discourse-writing-html-css`, `.skills/discourse-writing-typescript` (Fields interfaces and type tests).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, the feature switch and the shared `Dsa::Appeals` helpers.

- [X] T001 Run the existing DSA regression suite to record a green baseline: `bin/rspec spec/services/dsa spec/requests/dsa_notices_controller_spec.rb spec/requests/dsa_statements_controller_spec.rb spec/system/review_dsa_moderation_spec.rb spec/lib/dsa/appeal_instructions_spec.rb spec/mailers/user_notifications_spec.rb` (note any pre-existing failures in the PR description, do not fix unrelated code)
- [X] T002 [P] Add the six appeal settings (`dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_route_to_category_moderators`, `dsa_appeal_window_days`, `dsa_appeals_register_enabled`, `dsa_appeals_dispute_settlement_bodies`) to the DSA block of `config/site_settings.yml` with the types, defaults, `client` flags, min/max and `area: "experimental"` from contracts/ui-and-settings.md §4 and research.md R-18
- [X] T003 [P] Create `DsaAppealsEnabledValidator` in `lib/validators/dsa_appeals_enabled_validator.rb` that rejects turning `dsa_appeals_enabled` on while `dsa_reporting_enabled` is off (FR-001)
- [X] T004 Add setting descriptions (with `{{setting:...}}` tokens) and the validator error "You must first enable {{setting:dsa_reporting_enabled}} before enabling this setting." to `config/locales/server.en.yml` under `site_settings` and `site_settings.errors`
- [X] T005 [P] Create `Dsa::Appeals` in `lib/dsa/appeals.rb` with `enabled?` (`dsa_reporting_enabled && dsa_appeals_enabled`), `appealable_until(statement)` (`decided_at + dsa_appeal_window_days`, recalculated at request time), `team_name(appeal_case_or_nil)` using `dsa_appeals.team.site` / `dsa_appeals.team.category`, `normalize_reference(str)` (strip + upcase, pattern `/\A\s*dsa-\d{4}-\d{6,}\s*\z/i`) and `normalize_access_code(str)` (upcase, drop spaces/hyphens, map `O→0`, `I/L→1`) per research.md R-3, R-18 and contracts/http-api.md; add the `dsa_appeals.team.*` keys to `config/locales/server.en.yml`
- [X] T006 [P] Write specs for the validator and helpers in `spec/lib/validators/dsa_appeals_enabled_validator_spec.rb` and `spec/lib/dsa/appeals_spec.rb` (enabled? truth table, window recalculation when the setting grows, reference/code normalisation including lower case and extra spaces)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, case references on every statement, core models, routing/authority, timeline and notification plumbing that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (load `.skills/discourse-migration` first; all pre-deploy in `db/migrate/`)

- [X] T007 Create `db/migrate/*_add_case_columns_to_dsa_statement_of_records.rb`: make `reviewable_id` nullable and add `case_year`, `case_number`, `case_reference`, `access_code`, `decision_type`, `decided_at`, `decided_by_id`, `target_user_id`, `target_post_id`, `category_id`, `content_snapshot`, `appealable_until` with the indexes listed in data-model.md §1 (data-model.md `DsaStatementOfRecord.reviewable_id`, `DsaStatementOfRecord.case_year`, `DsaStatementOfRecord.case_number`, `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.access_code`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.decided_at`, `DsaStatementOfRecord.decided_by_id`, `DsaStatementOfRecord.target_user_id`, `DsaStatementOfRecord.target_post_id`, `DsaStatementOfRecord.category_id`, `DsaStatementOfRecord.content_snapshot`, `DsaStatementOfRecord.appealable_until`)
- [X] T008 [P] Create `db/migrate/*_create_dsa_case_counters.rb` (data-model.md `Dsa::CaseCounter.year`, `Dsa::CaseCounter.last_number`)
- [X] T009 [P] Create `db/migrate/*_create_dsa_appeal_tables.rb` with the six tables and their indexes (including the partial unique indexes and the partial `next_apply_at` index) from data-model.md §4–§9: `dsa_appeal_cases` (data-model.md `Dsa::AppealCase.dsa_statement_of_record_id`, `Dsa::AppealCase.status`, `Dsa::AppealCase.routed_to`, `Dsa::AppealCase.routed_category_id`, `Dsa::AppealCase.assigned_user_id`, `Dsa::AppealCase.filed_at`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.outcome_reason`, `Dsa::AppealCase.modified_until`, `Dsa::AppealCase.decided_by_id`, `Dsa::AppealCase.decided_at`, `Dsa::AppealCase.applied_at`, `Dsa::AppealCase.application_result`, `Dsa::AppealCase.application_note_key`, `Dsa::AppealCase.apply_attempts`, `Dsa::AppealCase.next_apply_at`, `Dsa::AppealCase.apply_last_error`, `Dsa::AppealCase.application_overdue`); `dsa_appeal_parties` (data-model.md `Dsa::AppealParty.dsa_statement_of_record_id`, `Dsa::AppealParty.role`, `Dsa::AppealParty.user_id`, `Dsa::AppealParty.email`, `Dsa::AppealParty.dsa_notice_id`, `Dsa::AppealParty.verified_at`, `Dsa::AppealParty.locale`, `Dsa::AppealParty.last_digest_sent_at`, `Dsa::AppealParty.last_digest_message_id`); `dsa_appeal_access_grants` (data-model.md `Dsa::AppealAccessGrant.dsa_appeal_party_id`, `Dsa::AppealAccessGrant.token_hash`, `Dsa::AppealAccessGrant.expires_at`, `Dsa::AppealAccessGrant.last_used_at`, `Dsa::AppealAccessGrant.client_ip`, `Dsa::AppealAccessGrant.user_agent`); `dsa_appeal_messages` (data-model.md `Dsa::AppealMessage.dsa_appeal_case_id`, `Dsa::AppealMessage.dsa_appeal_party_id`, `Dsa::AppealMessage.user_id`, `Dsa::AppealMessage.kind`, `Dsa::AppealMessage.raw`, `Dsa::AppealMessage.cooked`, `Dsa::AppealMessage.cooked_version`); `dsa_appeal_evidence` (data-model.md `Dsa::AppealEvidence.dsa_appeal_message_id`, `Dsa::AppealEvidence.kind`, `Dsa::AppealEvidence.upload_id`, `Dsa::AppealEvidence.url`, `Dsa::AppealEvidence.post_id`, `Dsa::AppealEvidence.snapshot_username`, `Dsa::AppealEvidence.snapshot_name`, `Dsa::AppealEvidence.snapshot_posted_at`, `Dsa::AppealEvidence.snapshot_category_name`, `Dsa::AppealEvidence.snapshot_raw`, `Dsa::AppealEvidence.snapshot_cooked`, `Dsa::AppealEvidence.was_hidden`, `Dsa::AppealEvidence.was_deleted`, `Dsa::AppealEvidence.created_at`); `dsa_appeal_case_events` (data-model.md `Dsa::AppealCaseEvent.dsa_statement_of_record_id`, `Dsa::AppealCaseEvent.event_type`, `Dsa::AppealCaseEvent.acting_user_id`, `Dsa::AppealCaseEvent.dsa_appeal_party_id`, `Dsa::AppealCaseEvent.data`, `Dsa::AppealCaseEvent.created_at`)
- [X] T010 [P] Create `db/migrate/*_add_appeal_columns_to_dsa_notices.rb` adding the notice columns and the `dsa_notice_statements` join table with its unique index (data-model.md `Dsa::Notice.target_post_id`, `Dsa::Notice.closed_at`, `Dsa::NoticeStatement.dsa_notice_id`, `Dsa::NoticeStatement.dsa_statement_of_record_id`, `Dsa::NoticeStatement.outcome_email_sent_at`)
- [X] T011 [P] Create `db/migrate/*_add_appeal_mode_to_user_auth_tokens.rb` (data-model.md `UserAuthToken.appeal_mode`)
- [X] T012 Create the pre-deploy SQL backfill `db/migrate/*_backfill_dsa_case_references.rb` implementing steps 1–7 of data-model.md § Backfill (plain SQL, no app code; `access_code` from `gen_random_bytes` in Crockford base32; decision-type `CASE` per research.md R-4; decider per R-5) and a best-effort `dsa_notices.target_post_id` fill from `content_url` (data-model.md `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.access_code`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.decided_by_id`, `DsaStatementOfRecord.appealable_until`, `Dsa::CaseCounter.last_number`, `Dsa::Notice.target_post_id`) (depends on T007, T008, T010)
- [X] T013 [P] Write a migration spec for the backfill in `spec/migrations/backfill_dsa_case_references_spec.rb`: per-year ordering, `DSA-<year>-NNNNNN` format, unique references, counters seeded with the per-year maximum, decision types and deciders filled from reviewables
- [X] T014 Run `bin/rake db:migrate` and `LOAD_FIXTURES=1 RAILS_ENV=test bin/rake db:migrate`, then refresh the schema annotation comments of every touched model (depends on T007–T012)

### Core models and reference reservation

- [X] T015 [P] Create `Dsa::CaseCounter` in `app/models/dsa/case_counter.rb` with `next_number!(year)` using `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = dsa_case_counters.last_number + 1 RETURNING last_number` inside the caller's transaction (data-model.md `Dsa::CaseCounter.year`, `Dsa::CaseCounter.last_number`; research.md R-2)
- [X] T016 [P] Create the thread-local reservation `Dsa::PendingCase` in `lib/dsa/pending_case.rb` (`wrap { }`, `current`, lazy `reserve!` of reference, access code and `appealable_until`, `decision_type` hint, `Rails.logger.warn` when a reservation is never consumed) per research.md R-2
- [X] T017 Extend `DsaStatementOfRecord` in `app/models/dsa_statement_of_record.rb`: `decision_type` enum, `belongs_to :reviewable, optional: true`, `has_one :appeal_case`, `has_many :appeal_parties`, `has_many :notice_statements`, `has_many :notices, through:`, `appealable?`, `modifiable?`, `content_decision?`, presence/format validations for new rows, Crockford access-code generation with `SecureRandom`, idempotent `ensure_case_reference!`, `find_by_reference(normalized)`, and `record!` gaining `decided_by:`, `target_user:`, `target_post:`, `category_id:`, `decision_type:`, `content_snapshot:` and taking the reference from `Dsa::PendingCase` (data-model.md `DsaStatementOfRecord.reviewable_id`, `DsaStatementOfRecord.case_year`, `DsaStatementOfRecord.case_number`, `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.access_code`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.decided_at`, `DsaStatementOfRecord.decided_by_id`, `DsaStatementOfRecord.target_user_id`, `DsaStatementOfRecord.target_post_id`, `DsaStatementOfRecord.category_id`, `DsaStatementOfRecord.content_snapshot`, `DsaStatementOfRecord.appealable_until`) (depends on T015, T016)
- [X] T018 Wrap `Reviewable#perform` in `Dsa::PendingCase` and pass `performed_by`, target user, target post, category and the content snapshot to `record!` in `app/models/reviewable.rb`; add decision-type hints (R-4 table, account restriction wins over content) in `app/models/reviewable_flagged_post.rb`, `app/models/reviewable_post.rb`, `app/models/reviewable_queued_post.rb`, `app/models/reviewable_user.rb` and `app/models/reviewable_flagged_profile.rb`; targets that are not a Post or User get `chat_message` (FR-004, FR-011)
- [X] T019 [P] Create `Dsa::AppealCase` in `app/models/dsa/appeal_case.rb` with the enums, associations (`statement`, `messages`, `assigned_user`, `decided_by`, `routed_category`), outcome validations (outcome required when deciding, `modified` only when `statement.modifiable?`, `modified_until` strictly between now and the current restriction end, no date for `post_removed`), `accepts_party_messages?` (not `decided`) and the `pending_application` scope (data-model.md `Dsa::AppealCase.status`, `Dsa::AppealCase.routed_to`, `Dsa::AppealCase.routed_category_id`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.outcome_reason`, `Dsa::AppealCase.modified_until`, `Dsa::AppealCase.application_result`, `Dsa::AppealCase.apply_attempts`, `Dsa::AppealCase.next_apply_at`, `Dsa::AppealCase.application_overdue`)
- [X] T020 [P] Create `Dsa::AppealParty` in `app/models/dsa/appeal_party.rb` with the role enum, email normalisation, "email required when no user" validation, `find_or_create_affected_member!(statement)` and `display_role` (data-model.md `Dsa::AppealParty.role`, `Dsa::AppealParty.user_id`, `Dsa::AppealParty.email`, `Dsa::AppealParty.dsa_notice_id`, `Dsa::AppealParty.locale`)
- [X] T021 [P] Create `Dsa::AppealAccessGrant` in `app/models/dsa/appeal_access_grant.rb` with `issue!(party, ip:, user_agent:)` returning the raw 32-byte token, SHA-256 `token_hash` lookup, `active` scope and 30-day expiry (data-model.md `Dsa::AppealAccessGrant.token_hash`, `Dsa::AppealAccessGrant.expires_at`, `Dsa::AppealAccessGrant.client_ip`, `Dsa::AppealAccessGrant.user_agent`)
- [X] T022 [P] Create `Dsa::AppealMessage` in `app/models/dsa/appeal_message.rb` with the kind enum, the "exactly one of party or reviewer author" validation, per-kind `raw` length validation, `has_many :evidence`, `has_many :upload_references, as: :target` and cooking through `PrettyText.cook` (data-model.md `Dsa::AppealMessage.dsa_appeal_party_id`, `Dsa::AppealMessage.user_id`, `Dsa::AppealMessage.kind`, `Dsa::AppealMessage.raw`, `Dsa::AppealMessage.cooked`, `Dsa::AppealMessage.cooked_version`)
- [X] T023 [P] Create `Dsa::AppealEvidence` in `app/models/dsa/appeal_evidence.rb` (table name `dsa_appeal_evidence`) with the kind enum, URL length validation, kind-specific presence rules and `public_to_parties?` (`!was_hidden && !was_deleted`) (data-model.md `Dsa::AppealEvidence.kind`, `Dsa::AppealEvidence.upload_id`, `Dsa::AppealEvidence.url`, `Dsa::AppealEvidence.post_id`, `Dsa::AppealEvidence.was_hidden`, `Dsa::AppealEvidence.was_deleted`)
- [X] T024 [P] Create `Dsa::AppealCaseEvent` in `app/models/dsa/appeal_case_event.rb` with the `event_type` enum and a `log!(statement, type, acting_user: nil, party: nil, data: {})` helper (data-model.md `Dsa::AppealCaseEvent.event_type`, `Dsa::AppealCaseEvent.acting_user_id`, `Dsa::AppealCaseEvent.dsa_appeal_party_id`, `Dsa::AppealCaseEvent.data`)
- [X] T025 [P] Create `Dsa::NoticeStatement` in `app/models/dsa/notice_statement.rb` and extend `Dsa::Notice` in `app/models/dsa/notice.rb` with `belongs_to :target_post` (`Post.with_deleted`), `has_many :notice_statements`, `has_many :statements, through:`, `closed?` and an `open` scope (data-model.md `Dsa::Notice.target_post_id`, `Dsa::Notice.closed_at`, `Dsa::NoticeStatement.outcome_email_sent_at`)
- [X] T026 Make the existing statement readers cope with a nil reviewable (R-11) in `app/controllers/dsa_statements_controller.rb` and any serializer/job it uses (grep for `reviewable` on `DsaStatementOfRecord`)
- [X] T027 [P] Create the hourly scheduled job `Jobs::DsaAssignMissingCaseReferences` in `app/jobs/scheduled/dsa_assign_missing_case_references.rb` that calls `ensure_case_reference!` on statements without a reference (data-model.md § Backfill)

### Shared domain services, authority and plumbing

- [X] T028 [P] Create `Dsa::ContentUrlResolver` in `lib/dsa/content_url_resolver.rb` that resolves relative URLs and URLs on `Discourse.base_url` to a `Post` (post URLs, topic URLs → first post) with `Discourse.route_for`, used by notices (R-11) and evidence (R-15)
- [X] T029 Create `Dsa::Appeals::Routing` in `lib/dsa/appeals/routing.rb`: `route(statement)` → `routed_to` + `routed_category_id` (content decisions go to category moderators only when `dsa_appeals_route_to_category_moderators`, `enable_category_group_moderation` and the category has moderating groups; everything else to `dsa_appeals_group`), `excluded_user_ids(statement)` (`decided_by_id`, plus every user who transitioned the reviewable for backfilled rows, nobody for the system user), and `eligible_reviewers(appeal_case)` (human, active, not suspended members of the routed groups minus excluded users) per research.md R-5, R-10 (data-model.md `Dsa::AppealCase.routed_to`, `Dsa::AppealCase.routed_category_id`, `DsaStatementOfRecord.decided_by_id`, `DsaStatementOfRecord.category_id`)
- [X] T030 Create `DsaAppealGuardian` in `lib/guardian/dsa_appeal_guardian.rb` with `can_review_dsa_appeals?` (any visible case: admin, appeals-group member, or category moderator when category routing is on), `can_review_dsa_appeal?(appeal_case)`, `can_decide_dsa_appeal?(appeal_case)` and `can_reassign_dsa_appeal?` per research.md R-10, and include it in `lib/guardian.rb` (depends on T029)
- [X] T031 [P] Create `Dsa::Appeals::CaseTimeline` in `lib/dsa/appeals/case_timeline.rb` with `view: :reviewer | :party` merging reviewable scores, histories, notes (reviewer only), the statement and `Dsa::AppealCaseEvent`s; the party view maps every actor to `team`, `reporter`, a party role or `system` and must produce the same event keys and timestamps minus notes (research.md R-14, FR-043, FR-044)
- [X] T032 [P] Add the three staff actions (141–143) to `UserHistory.actions`, `staff_actions` and `moderator_visible_actions` in `app/models/user_history.rb`, and `log_dsa_appeal_decided`, `log_dsa_appeal_outcome_applied` and `log_dsa_appeal_reassigned` to `app/services/staff_action_logger.rb` per contracts/messages-and-notifications.md §4; add the action names to `config/locales/client.en.yml` under `admin.logs.staff_actions.actions`
- [X] T033 [P] Add `dsa_appeal_update: 46` to `Notification.types` in `app/models/notification.rb`
- [X] T034 [P] Create the notification renderer `frontend/discourse/app/lib/notification-types/dsa-appeal-update.js` (team name as label, `gavel` icon, no avatar, link to `/my/appeals/<reference>` for `audience: "party"` and `/review/appeals/<reference>` for `audience: "reviewer"`) and register it in `frontend/discourse/app/lib/notification-types-manager.js`; add its strings under `js.notifications` in `config/locales/client.en.yml`
- [X] T035 [P] Create a `Dsa::Appeals::Notifier` module in `lib/dsa/appeals/notifier.rb` with `notify_parties(appeal_case, kind:, except_party: nil)` and `notify_reviewers(appeal_case, kind:, recipients:)` that create `dsa_appeal_update` notifications whose data never carries a reviewer, decider or reporter username (data-model.md §12; contracts/messages-and-notifications.md §3)
- [X] T036 [P] Add fabricators for every new model and the extended statement in `spec/fabricators/dsa_appeal_fabricator.rb` and `spec/fabricators/dsa_statement_of_record_fabricator.rb` (statement with reference, access code, decision type, target user/post/category; case; party for each role; grant; message; evidence; event)

### Foundational tests

- [X] T037 [P] Write `spec/lib/dsa/pending_case_spec.rb` (lazy reservation, reuse by `record!`, rollback returns the number, nested/absent context)
- [X] T038 [P] Extend `spec/models/dsa_statement_of_record_spec.rb`: sequential per-year numbering, year rollover to 000001, never reused, decision-type derivation for every row of the R-4 table, `appealable?` (window, chat, disabled), `modifiable?`, `content_decision?`, `ensure_case_reference!`
- [X] T039 [P] Write model specs `spec/models/dsa/appeal_case_spec.rb`, `spec/models/dsa/appeal_party_spec.rb`, `spec/models/dsa/appeal_access_grant_spec.rb`, `spec/models/dsa/appeal_message_spec.rb`, `spec/models/dsa/appeal_evidence_spec.rb`, `spec/models/dsa/case_counter_spec.rb` covering the validations cited in T015–T024
- [X] T040 [P] Write `spec/lib/dsa/appeals/routing_spec.rb` and `spec/lib/guardian/dsa_appeal_guardian_spec.rb` (content vs account routing, setting off, category without moderators, decider exclusion including backfilled transitioners, system decider excludes nobody, admin/appeals-group/routed-team access, outsider refused)
- [X] T041 [P] Write `spec/lib/dsa/appeals/case_timeline_spec.rb` (same event keys and timestamps in both views; party view has no usernames, emails or notes)
- [X] T042 [P] Write `spec/lib/dsa/content_url_resolver_spec.rb` (relative, absolute same-site, other site, topic URL, deleted post)

**Checkpoint**: Every new statement has a reference and access code, existing statements are backfilled, and routing/authority/timeline are available. User stories can now begin.

---

## Phase 3: User Story 1 - Affected member appeals a decision about their post or account (Priority: P1) 🎯 MVP

**Goal**: Decision messages carry the reference, access code, deadline and "Appeal this decision" link; a signed-in affected member sees My appeals, opens a case with its Decision panel, files an appeal with evidence and follows the thread.

**Independent Test**: Hide a member's post from the review queue with a statement of reasons. As that member, open My appeals, file an appeal with a valid explanation and one evidence link, and check that the case shows as open with the explanation and evidence in its thread.

### Tests for User Story 1 ⚠️

> Write these tests FIRST and ensure they FAIL before implementation

- [X] T043 [P] [US1] Extend `spec/lib/dsa/appeal_instructions_spec.rb`: `moderation_appeal_case` suffix with reference, access code, deadline and link when appeals are on; unchanged appeal-email line when off; chat-message decisions keep the email fallback (FR-007, FR-011)
- [X] T044 [P] [US1] Add regression and new-suffix examples to `spec/mailers/user_notifications_spec.rb` and `spec/services/user_suspender_spec.rb` (suspension email gets `appeal_options` resolved at enqueue time)
- [X] T045 [P] [US1] Write `spec/lib/dsa/appeals/evidence_extractor_spec.rb` (uploads + links counted together up to 10; card only when the filer's guardian can see the topic; anonymous guardian for guests; hidden/deleted snapshot flags; external links stay links)
- [X] T046 [P] [US1] Write `spec/services/dsa/appeals/file_appeal_spec.rb` (49 chars refused, 20,001 refused, 11 evidence items refused, closed window refused, case created with route and `filed` event, second filing refused, notifications to the routed team)
- [X] T047 [P] [US1] Write `spec/services/dsa/appeals/post_message_spec.rb` for the party branch (reply 1–20,000 chars, refused once decided, `evidence_added` event, team notified)
- [X] T048 [P] [US1] Write `spec/requests/dsa_appeals_controller_spec.rb` for US1: `GET /my/appeals.json` lists three decisions within the window, `GET /appeals/cases/:reference.json` party view shape, `POST …/appeal`, `POST …/messages`, `POST …/uploads`, `PUT/DELETE …/draft`; 404 for non-parties and for chat decisions; a deep-scan helper asserting no decider username/name/avatar, no `user_id` except the viewer's, no notes
- [X] T049 [P] [US1] Write the system spec `spec/system/dsa_appeals_spec.rb` with page objects `spec/system/page_objects/pages/dsa_my_appeals.rb` and `spec/system/page_objects/pages/dsa_appeal_case.rb` covering acceptance scenarios 1–6 of US1
- [X] T050 [P] [US1] Write component tests `frontend/discourse/tests/integration/components/dsa-appeals/decision-panel-test.gjs`, `case-thread-test.gjs`, `evidence-card-test.gjs` and `message-form-test.gjs` (team signature, no avatars, "no longer public" note, 50-character counter)
- [X] T051 [P] [US1] Write `frontend/discourse/tests/acceptance/dsa-appeals-test.gjs` for My appeals → case → file flow with pretender fixtures

### Implementation for User Story 1

- [X] T052 [US1] Make `Dsa::AppealInstructions.message_options` case-aware in `lib/dsa/appeal_instructions.rb` (reads `Dsa::PendingCase` or a recorded statement; `moderation_appeal_case` suffix only when `Dsa::Appeals.enabled?` and the type is appealable; link `#{Discourse.base_url}/appeals/cases/<reference>?code=<access_code>`; deadline in the recipient's locale) and add `system_messages.moderation_appeal_case` to `config/locales/server.en.yml` per contracts/messages-and-notifications.md §1 (data-model.md `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.access_code`, `DsaStatementOfRecord.appealable_until`)
- [X] T053 [US1] Pass resolved `appeal_options` as job arguments at enqueue time in `app/services/user_suspender.rb` and read them in `UserNotifications#account_suspended`/`account_deleted`/`signup_after_reject` in `app/mailers/user_notifications.rb`; verify the synchronous callers (`ModerationNotice`, `lib/post_destroyer.rb`, `Post#hide!` in `app/models/post.rb`, `app/services/user_silencer.rb`, `app/models/reviewable_queued_post.rb`) pick up the pending case without further changes
- [X] T054 [P] [US1] Create `Dsa::Appeals::EvidenceExtractor` in `lib/dsa/appeals/evidence_extractor.rb` (links from cooked HTML + upload ids, `Dsa::ContentUrlResolver`, `filer_guardian.can_see?(post.topic)`, snapshot capture) per research.md R-15 (data-model.md `Dsa::AppealEvidence.kind`, `Dsa::AppealEvidence.url`, `Dsa::AppealEvidence.post_id`, `Dsa::AppealEvidence.snapshot_username`, `Dsa::AppealEvidence.snapshot_name`, `Dsa::AppealEvidence.snapshot_posted_at`, `Dsa::AppealEvidence.snapshot_category_name`, `Dsa::AppealEvidence.snapshot_raw`, `Dsa::AppealEvidence.snapshot_cooked`, `Dsa::AppealEvidence.was_hidden`, `Dsa::AppealEvidence.was_deleted`)
- [X] T055 [US1] Create the service `Dsa::Appeals::FileAppeal` in `app/services/dsa/appeals/file_appeal.rb` (contract: reference, raw, upload_ids; policies: appeals enabled, caller is a party, statement appealable, no case yet; transaction: create `Dsa::AppealCase` via `Dsa::Appeals::Routing`, the `appeal` message, evidence, upload references, `filed`/`evidence_added` events; notify reviewers; enqueue post-processing) (data-model.md `Dsa::AppealCase.status`, `Dsa::AppealCase.filed_at`, `Dsa::AppealMessage.raw` — appeal kind) (depends on T054)
- [X] T056 [US1] Create the service `Dsa::Appeals::PostMessage` in `app/services/dsa/appeals/post_message.rb` with the party branch (reply kind, refused when decided per FR-029, evidence extraction, notify the assigned reviewer/team and other member parties) (data-model.md `Dsa::AppealMessage.raw` — reply kind, `Dsa::AppealMessage.dsa_appeal_party_id`) (depends on T054)
- [X] T057 [P] [US1] Create `Jobs::DsaAppealMessagePostProcess` in `app/jobs/regular/dsa_appeal_message_post_process.rb` that oneboxes external links through the existing cooked-processor pipeline and updates `cooked` and `cooked_version` (FR-028; data-model.md `Dsa::AppealMessage.cooked_version`)
- [X] T058 [P] [US1] Create party serializers `app/serializers/dsa/appeals/party_case_serializer.rb`, `party_message_serializer.rb` and `party_evidence_serializer.rb` exactly per the party JSON in contracts/http-api.md §1 (role labels and team name only; `account_concerned.username` only for the affected member; evidence text only when `public_to_parties?`; `access_code` included) and a `PartyTimelineSerializer` over `CaseTimeline(view: :party)` in `app/serializers/dsa/appeals/party_timeline_serializer.rb`
- [X] T059 [US1] Create `DsaAppealsController` in `app/controllers/dsa_appeals_controller.rb` with `my_appeals`, `show`, `appeal`, `messages`, `uploads` (`UploadCreator`, `upload_type: "dsa_appeal"`, 20/hour per party via `RateLimiter`), `update_draft`/`destroy_draft` (`Draft` key `dsa_appeal_<short id>`) and a private party resolver that recognises the signed-in affected member and member parties (creates the affected-member party row on first visit); every party failure renders the same 404; reads of existing cases still work when appeals are disabled (R-18) (depends on T055, T056, T058)
- [X] T060 [US1] Add the party routes (`/appeals`, `/appeals/cases/:reference` and its sub-resources, and `/my/appeals(/:reference)` registered **before** the `my/*path` catch-all) to `config/routes.rb` per contracts/http-api.md §1 and contracts/ui-and-settings.md §1
- [X] T061 [US1] Add server strings for appeal validation errors (with limits as placeholders), statuses and decision types to `config/locales/server.en.yml` under `dsa_appeals.*`
- [X] T062 [P] [US1] Add Ember routes `appeals.case`, `my-appeals.index` and `my-appeals.case` to `frontend/discourse/app/routes/app-route-map.js` and create `frontend/discourse/app/routes/appeals/case.js`, `frontend/discourse/app/routes/my-appeals/index.js` and `frontend/discourse/app/routes/my-appeals/case.js` loading data with `ajax()` (R-19)
- [X] T063 [P] [US1] Create `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs` (decision type, rule, facts, date, account concerned, snapshot via `htmlSafe` of server-cooked HTML, status, "snapshot not available" note for backfilled decisions, dispute-settlement links when present)
- [X] T064 [P] [US1] Create `frontend/discourse/app/components/dsa-appeals/case-thread.gjs` and `frontend/discourse/app/components/dsa-appeals/evidence-card.gjs` (role labels or team name, no avatars, uploads list, "no longer public" note)
- [X] T065 [P] [US1] Create `frontend/discourse/app/components/dsa-appeals/message-form.gjs` using FormKit's `composer` control, a `UppyUpload` attachment list posting to `/appeals/cases/:reference/uploads`, a 50–20,000 character counter for the appeal kind, and draft autosave to `/appeals/cases/:reference/draft` for members
- [X] T066 [P] [US1] Create `frontend/discourse/app/components/dsa-appeals/timeline.gjs` rendering party or full timelines
- [X] T067 [US1] Create templates `frontend/discourse/app/templates/my-appeals/index.gjs` (reference, type, date, status, Appeal action), `frontend/discourse/app/templates/my-appeals/case.gjs` and `frontend/discourse/app/templates/appeals/case.gjs` composing the components above (read-only when `can_file`/`can_reply` are false) (depends on T062–T066)
- [X] T068 [P] [US1] Create BEM styles `frontend/discourse/app/assets/stylesheets/common/base/dsa-appeals.scss` (`dsa-appeal-*` blocks) and import it in `frontend/discourse/app/assets/stylesheets/common/base/_index.scss` (verify the stylesheet path against the repo before creating)
- [X] T069 [US1] Add all US1 client strings (sentence case, placeholders) under `js.dsa_appeals.*` in `config/locales/client.en.yml`

**Checkpoint**: A signed-in affected member can appeal a hidden/removed post or silence and follow the thread. MVP is demonstrable.

---

## Phase 4: User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: The Appeals tab in the review queue, the reviewer case page, Uphold/Overturn/Modify with a reason, automatic idempotent outcome application with visible retry state, and outcome notifications/emails signed by the team.

**Independent Test**: With an open case about a silence, decide **Overturn** as a reviewer who did not take the original decision. Check that the member is no longer silenced, the case shows "Outcome applied", the parties were notified with the reason, and the staff action log has entries for the decision and for applying it.

### Tests for User Story 2 ⚠️

- [X] T070 [P] [US2] Write `spec/services/dsa/appeals/decide_appeal_spec.rb` (reason required, `modify_not_allowed`, `invalid_modified_until` for past/not-earlier/missing dates, `already_decided`, decider refused, staff log, `decided` event, `outcome` message, job enqueued, party notifications/emails with team signature and no reviewer name)
- [X] T071 [P] [US2] Write `spec/lib/dsa/appeals/outcome_applier_spec.rb` covering every strategy except `no_action` in the R-12 table, idempotency, restriction already lifted by staff, Modify never lengthening, permanently deleted content → `partially_applied`
- [X] T072 [P] [US2] Write `spec/services/dsa/appeals/apply_outcome_spec.rb`, `spec/jobs/dsa_apply_appeal_outcome_spec.rb` and `spec/jobs/dsa_retry_appeal_outcomes_spec.rb` (backoff 1/5/15/30 min then hourly, `application_overdue` after 24 h with `freeze_time`, `applied_at` only on success, works after the reviewer left the team)
- [X] T073 [P] [US2] Write `spec/requests/dsa_appeal_reviews_controller_spec.rb` (list filters status/decision_type/age/assigned, show includes identities and full timeline and omits `access_code`, messages set `under_review`, decide 200/422/403, retry-apply admin-only)
- [X] T074 [P] [US2] Write `spec/mailers/dsa_appeal_mailer_spec.rb` for the `outcome` email (party locale, team signature, re-register invitation for `account_deleted`, no reviewer identity)
- [X] T075 [P] [US2] Write the system spec `spec/system/dsa_appeals_review_spec.rb` with page object `spec/system/page_objects/pages/dsa_appeal_review.rb` covering US2 acceptance scenarios 1–6, 8 and 10
- [X] T076 [P] [US2] Write `frontend/discourse/tests/integration/components/dsa-appeals/review/decide-form-test.gjs` (Modify hidden when not in `available_outcomes`, reason required, date bounds)

### Implementation for User Story 2

- [X] T077 [P] [US2] Create reviewer serializers `app/serializers/dsa/appeals/reviewer_case_serializer.rb`, `reviewer_case_list_serializer.rb` and `reviewer_message_serializer.rb` per contracts/http-api.md §2 (parties with identities, `original_decider`, `assigned_user`, `routed_to`, `routed_category`, `full_timeline`, `application` block, `available_outcomes`, `can_decide`, `can_reassign`; **never** `access_code`) (data-model.md `Dsa::AppealCase.applied_at`, `Dsa::AppealCase.apply_attempts`, `Dsa::AppealCase.apply_last_error`, `Dsa::AppealCase.application_overdue`; `DsaStatementOfRecord.access_code` — excluded here)
- [X] T078 [US2] Add the reviewer branch to `Dsa::Appeals::PostMessage` in `app/services/dsa/appeals/post_message.rb` (author `user_id`, moves `open` → `under_review` with an `under_review` event, notifies member parties with the team name)
- [X] T079 [P] [US2] Create `Dsa::Appeals::OutcomeApplier` in `lib/dsa/appeals/outcome_applier.rb` with one idempotent strategy per decision type acting as `Discourse.system_user` (post unhide; post recover; recover + hide without author message; unsuspend/unsilence; shorten `suspended_till`/`silenced_till` to `min(current, new)` and re-enqueue the expiry job; record-only for `account_deleted`/`other_content`; upheld → nothing) returning a result and an optional note key; leave a clear extension point for `no_action` (built in US5) (data-model.md `Dsa::AppealCase.application_result`, `Dsa::AppealCase.application_note_key`, `Dsa::AppealCase.modified_until`)
- [X] T080 [US2] Create the service `Dsa::Appeals::DecideAppeal` in `app/services/dsa/appeals/decide_appeal.rb` (contract: outcome, reason 10–5,000, optional `modified_until`; policies: `can_decide_dsa_appeal?` re-checked at confirm, not decided, Modify allowed, date bounds; transaction: set outcome fields, add `outcome` message, `decided` event, `StaffActionLogger#log_dsa_appeal_decided`; after commit: enqueue `Jobs::DsaApplyAppealOutcome`, notify member parties, email email-only parties) mapping failures to the `error_type`s in contracts/http-api.md §2 (data-model.md `Dsa::AppealCase.outcome`, `Dsa::AppealCase.outcome_reason`, `Dsa::AppealCase.modified_until`, `Dsa::AppealCase.decided_by_id`, `Dsa::AppealCase.decided_at`, `Dsa::AppealCase.status`)
- [X] T081 [US2] Create the service `Dsa::Appeals::ApplyOutcome` in `app/services/dsa/appeals/apply_outcome.rb` (calls the applier; on success sets `applied_at`/`application_result`, logs `dsa_appeal_outcome_applied` as the system user and an `outcome_applied` event; on failure increments `apply_attempts`, stores `apply_last_error`, computes `next_apply_at` with the R-12 backoff, logs `outcome_application_failed`, sets `application_overdue` after 24 h) (data-model.md `Dsa::AppealCase.applied_at`, `Dsa::AppealCase.application_result`, `Dsa::AppealCase.apply_attempts`, `Dsa::AppealCase.next_apply_at`, `Dsa::AppealCase.apply_last_error`, `Dsa::AppealCase.application_overdue`) (depends on T079)
- [X] T082 [P] [US2] Create `Jobs::DsaApplyAppealOutcome` in `app/jobs/regular/dsa_apply_appeal_outcome.rb` (`sidekiq_options retry: false`) and the 5-minute scheduled `Jobs::DsaRetryAppealOutcomes` in `app/jobs/scheduled/dsa_retry_appeal_outcomes.rb` using the `pending_application` scope
- [X] T083 [P] [US2] Create `DsaAppealMailer` in `app/mailers/dsa_appeal_mailer.rb` with `outcome(party, appeal_case)` and its template keys `dsa_appeal_outcome` in `config/locales/server.en.yml` (outcome, reason, new end date, team signature, re-register text for overturned `account_deleted`, "nothing restored" text for `other_content`) using the party locale (data-model.md `Dsa::AppealParty.locale`)
- [X] T084 [US2] Create `DsaAppealReviewsController` in `app/controllers/dsa_appeal_reviews_controller.rb` with `index` (filters `status`, `decision_type`, `age`, `assigned`, `page`; scoped to cases the user may review; preloads statements and parties), `show`, `messages`, `decide`, `retry_apply` (admin) and add the `/review/appeals` routes to `config/routes.rb` (before the generic review routes) (depends on T077, T078, T080, T081)
- [X] T085 [US2] Add `can_review_dsa_appeals` to `app/serializers/current_user_serializer.rb` (included only when appeals are enabled), and update the matching `Fields` interface in `frontend/discourse/app/models/user.ts` and its type test in `frontend/discourse/type-tests/models/user-test.ts` per `.skills/discourse-writing-typescript` "Model types follow the server"
- [X] T086 [P] [US2] Add the Appeals tab `<DNavItem @route="review.appeals" @label="review.appeals.title" />` to `frontend/discourse/app/components/reviewable/nav.gjs`, shown when `siteSettings.dsa_appeals_enabled && currentUser.can_review_dsa_appeals`
- [X] T087 [P] [US2] Add Ember routes `review.appeals` and `review.appeal` to `frontend/discourse/app/routes/app-route-map.js` and create `frontend/discourse/app/routes/review/appeals.js` and `frontend/discourse/app/routes/review/appeal.js` (query params for the filters)
- [X] T088 [P] [US2] Create `frontend/discourse/app/components/dsa-appeals/review/decide-form.gjs` (FormKit radio Uphold/Overturn/Modify from `available_outcomes`, required reason, `DDateTimeInput` for `modified_until` limited to `(now, current end)`, confirmation)
- [X] T089 [US2] Create `frontend/discourse/app/templates/review/appeals.gjs` (`<ReviewableNav />`, filters, responsive list with reference, type, age, status, assignee) and `frontend/discourse/app/templates/review/appeal.gjs` (Decision panel, thread with a reviewer reply form, evidence, full timeline, application status with "Outcome applied" / pending / overdue, decide form) (depends on T086–T088)
- [X] T090 [US2] Add US2 client strings (`review.appeals.*`, `js.dsa_appeals.review.*`, outcome labels, application states) to `config/locales/client.en.yml` and reviewer styles to `frontend/discourse/app/assets/stylesheets/common/base/dsa-appeals.scss`

**Checkpoint**: Appeals can be filed (US1) and decided, and outcomes apply themselves with visible retry state.

---

## Phase 5: User Story 3 - Independent review and routing to the right team (Priority: P1)

**Goal**: Cases are assigned automatically within the routed team, never to the original decision-maker, fall back to the appeals group, and can be picked up or reassigned with logging.

**Independent Test**: Remove a post in a category with category moderators, with the removal taken by one of those moderators. File an appeal. Check that the case is routed to that category's moderators, that the moderator who removed the post cannot decide it, and that it is assigned to another member of the team.

### Tests for User Story 3 ⚠️

- [X] T091 [P] [US3] Write `spec/services/dsa/appeals/assign_case_spec.rb` and `spec/services/dsa/appeals/pick_up_case_spec.rb` (decider refused as assignee, ineligible user refused, only admins/appeals-group members reassign, `dsa_appeal_reassigned` staff log and `reassigned` event, pick-up sets `under_review`)
- [X] T092 [P] [US3] Extend `spec/lib/dsa/appeals/routing_spec.rb` with `assign!` (fewest open assigned cases, ties by lowest id, decider skipped, re-route to appeals group when the category team has nobody eligible, unassigned when the appeals group has nobody eligible)
- [X] T093 [P] [US3] Extend `spec/requests/dsa_appeal_reviews_controller_spec.rb` with US3 scenarios 1–7 (Marketplace routing, suspension after a Marketplace flag goes to the appeals group, decider gets 403 on decide through every route, outsider gets 403, reassign 422 for decider)
- [X] T094 [P] [US3] Extend `spec/system/dsa_appeals_review_spec.rb` with a reassign flow and `frontend/discourse/tests/integration/components/dsa-appeals/review/assign-form-test.gjs`

### Implementation for User Story 3

- [X] T095 [US3] Add `assign!(appeal_case)` to `lib/dsa/appeals/routing.rb` (least-loaded eligible reviewer, re-route to the appeals group when the category team has nobody eligible, otherwise leave unassigned) and call it from `app/services/dsa/appeals/file_appeal.rb`, logging an `assigned` event and sending the `assigned`/`filed` reviewer notification (data-model.md `Dsa::AppealCase.assigned_user_id`, `Dsa::AppealCase.routed_to`, `Dsa::AppealCase.routed_category_id`)
- [X] T096 [P] [US3] Create the service `Dsa::Appeals::PickUpCase` in `app/services/dsa/appeals/pick_up_case.rb` (assign to self when unassigned and eligible, `open` → `under_review`, `under_review` event) (data-model.md `Dsa::AppealCase.assigned_user_id`, `Dsa::AppealCase.status`)
- [X] T097 [P] [US3] Create the service `Dsa::Appeals::AssignCase` in `app/services/dsa/appeals/assign_case.rb` (policy `can_reassign_dsa_appeal?`; assignee must be in `eligible_reviewers` and not excluded; `StaffActionLogger#log_dsa_appeal_reassigned`; `reassigned` event; `assigned` notification) (data-model.md `Dsa::AppealCase.assigned_user_id`)
- [X] T098 [US3] Add `pick_up` and `assign` actions to `app/controllers/dsa_appeal_reviews_controller.rb` and their routes in `config/routes.rb`; mark the reviewer opening an assigned case as `under_review`; expose `eligible_assignees` in `app/serializers/dsa/appeals/reviewer_case_serializer.rb`; show unassigned cases to admins in `index` (depends on T096, T097)
- [X] T099 [P] [US3] Create `frontend/discourse/app/components/dsa-appeals/review/assign-form.gjs` (FormKit select limited to `eligible_assignees`) and add Pick up / Reassign actions to `frontend/discourse/app/templates/review/appeal.gjs`; add strings to `config/locales/client.en.yml`

**Checkpoint**: All P1 stories work: appeals are filed, routed independently and decided with automatic application.

---

## Phase 6: User Story 4 - Suspended member appeals while suspended (Priority: P2)

**Goal**: An eligible suspended member signs in with any usual method into a server-enforced appeal mode limited to the appeals endpoints, with a reduced layout and a route guard.

**Independent Test**: Suspend a member through the review queue with a statement of reasons. Sign in as that member with a password and also with another usual method. Check that each lands on My appeals, that filing and replying work, and that any other page or action is redirected or refused.

### Tests for User Story 4 ⚠️

- [X] T100 [P] [US4] Write `spec/lib/dsa/appeal_mode_spec.rb` (eligible with an open case or an in-window non-chat decision; not eligible when appeals off, not suspended, only chat decisions, window passed with no open case)
- [X] T101 [P] [US4] Extend `spec/lib/auth/default_current_user_provider_spec.rb` with "appeal mode" examples (`current_user` stays nil; `env["discourse.appeal_mode_user"]` set only for `appeal_mode` tokens of still-eligible suspended users; lifted suspension → normal `current_user` on the same token; ineligible → nothing)
- [X] T102 [P] [US4] Extend `spec/requests/session_controller_spec.rb` with "appeal mode" examples for password (2FA is still required first), passkey, email login, login code and DiscourseConnect `sso_login`, and `spec/requests/omniauth_callbacks_controller_spec.rb` for OmniAuth; ineligible suspended users keep today's error
- [X] T103 [P] [US4] Extend `spec/requests/dsa_appeals_controller_spec.rb` with appeal-mode examples: allowed (My appeals, own case, file, reply, uploads, drafts, `GET /appeals/notifications.json`, `PUT /appeals/notifications/read`, `GET /appeals/session.json`), refused for another person's case; and a request spec showing `POST /posts.json`, `GET /u/<other>.json`, `POST /uploads.json` respond as for an anonymous visitor
- [X] T104 [P] [US4] Write the system spec `spec/system/dsa_appeal_mode_spec.rb` (redirects from `/latest` and `/u/ana`, no header/sidebar, file with upload, overturn ends appeal mode, upheld keeps it)
- [X] T105 [P] [US4] Write `frontend/discourse/tests/unit/services/appeal-mode-test.js` and an acceptance test for the route guard in `frontend/discourse/tests/acceptance/dsa-appeal-mode-test.gjs`

### Implementation for User Story 4

- [X] T106 [P] [US4] Create `Dsa::AppealMode.eligible?(user)` in `lib/dsa/appeal_mode.rb` using one indexed query on `(target_user_id, appealable_until)` plus open cases (data-model.md `DsaStatementOfRecord.target_user_id`, `DsaStatementOfRecord.appealable_until`, `DsaStatementOfRecord.decision_type`, `Dsa::AppealCase.status`)
- [X] T107 [US4] Support `appeal_mode:` in token issuance: `UserAuthToken.generate!` in `app/models/user_auth_token.rb` and `log_on_user(user, …, appeal_mode: true)` in `lib/auth/default_current_user_provider.rb`; in the same provider, when the token has `appeal_mode` and the user is suspended and still eligible, keep `current_user` nil and set `env["discourse.appeal_mode_user"]` (data-model.md `UserAuthToken.appeal_mode`) (depends on T106)
- [X] T108 [US4] Add `appeal_mode_user` to `app/controllers/application_controller.rb` (reads the env key, never used by Guardian)
- [X] T109 [US4] Add the appeal-mode branch to `SessionController` in `app/controllers/session_controller.rb`: in `login_error_check` moved after `authenticate_second_factor` for the password path, and in passkey auth, email login, login-code verify and `sso_login`; return `{ appeal_mode: true, redirect_url: "/my/appeals" }` or redirect (DiscourseConnect) only when `Dsa::AppealMode.eligible?` (depends on T107)
- [X] T110 [P] [US4] Add the appeal-mode branch to `pre_activation_blocked_message` handling in `app/controllers/users/omniauth_callbacks_controller.rb`, redirecting to `/my/appeals` (depends on T107)
- [X] T111 [US4] Extend `DsaAppealsController` in `app/controllers/dsa_appeals_controller.rb` so the party resolver, My appeals, case, file, reply, uploads (created by the member) and drafts accept `appeal_mode_user` as the affected member; add `session` (`GET /appeals/session.json`), `notifications` and `mark_notifications_read` limited to `dsa_appeal_update` notifications; add their routes to `config/routes.rb`; refuse new appeal-mode use when appeals are disabled (depends on T108)
- [X] T112 [P] [US4] Preload `appealModeUser` (id, username, locale, suspended_till) instead of `currentUser` in `lib/application_layout_preloader.rb`
- [X] T113 [P] [US4] Create `frontend/discourse/app/services/appeal-mode.js` exposing `active` and `user` from the preloaded data
- [X] T114 [US4] Add the route guard (`beforeModel` + `router.on("routeWillChange")` redirecting everything except `my-appeals.*` and `appeals.case` to `my-appeals.index`) in `frontend/discourse/app/routes/application.js`, and hide the site header and sidebar and add the `appeal-mode` body class in `frontend/discourse/app/controllers/application.js` (depends on T113)
- [X] T115 [P] [US4] Create the minimal header `frontend/discourse/app/components/dsa-appeals/appeal-mode-header.gjs` (site logo, "Your appeals", "Sign out" calling `DELETE /session/:username`) and render it from the application template when appeal mode is active; show appeal notifications from `/appeals/notifications.json` on `frontend/discourse/app/templates/my-appeals/index.gjs`
- [X] T116 [US4] Handle `appeal_mode: true` sign-in responses with `window.location = redirect_url` in `frontend/discourse/app/controllers/login.js`, `frontend/discourse/app/components/code-login-form.gjs`, `frontend/discourse/app/controllers/email-login.js` and `frontend/discourse/app/instance-initializers/auth-complete.js`
- [X] T117 [US4] Add US4 strings to `config/locales/client.en.yml` (`js.dsa_appeals.appeal_mode.*`) and appeal-mode layout styles to `frontend/discourse/app/assets/stylesheets/common/base/dsa-appeals.scss`

**Checkpoint**: Suspended members can appeal; every non-appeals endpoint still treats them as suspended.

---

## Phase 7: User Story 5 - Reporter without an account contests a "no action" outcome (Priority: P2)

**Goal**: Notices can be closed with No action, reporters get an outcome email with the case link, verify by 6-digit code, join as reporters with a 30-day browser grant, get hourly digests, and an overturned no-action puts the content back in the review queue.

**Independent Test**: Submit a notice without an account, close it with No action, follow the link in the outcome email, verify the email address, file an appeal, and check that the case shows the person as a reporter.

### Tests for User Story 5 ⚠️

- [X] T118 [P] [US5] Write `spec/services/dsa/close_notice_without_action_spec.rb` (statement with `no_action`, nil reviewable, notice target post, decider; notice linked and closed; outcome email enqueued; 409 when already closed; works with appeals off without case data)
- [X] T119 [P] [US5] Write `spec/services/dsa/appeals/request_access_spec.rb` and `spec/services/dsa/appeals/join_case_spec.rb` (same `case_not_found` result for missing case, wrong code, closed window for new joiners, chat decision; reporter when the email matches a linked notice; 5 wrong codes blocks the token; code expires after 30 minutes; grant created)
- [X] T120 [P] [US5] Write `spec/lib/dsa/appeal_access_rate_limiter_spec.rb` and extend `spec/models/dsa/notice_verification_spec.rb` (purpose namespace; a notice token cannot join a case; existing notice keys unchanged)
- [X] T121 [P] [US5] Extend `spec/requests/dsa_appeals_controller_spec.rb` with `POST /appeals/access` and `/appeals/access/verify` (202/200/422/429), cookie grant valid at 29 days and invalid at 31 days (`freeze_time`), at most 20 tokens per cookie; and `spec/requests/dsa_notices_controller_spec.rb` with `POST /dsa/notices/:id/no-action` (201, 403 for non-members, 404 when reporting is off)
- [X] T122 [P] [US5] Write `spec/jobs/dsa_appeal_reply_digest_spec.rb`, `spec/jobs/clean_up_dsa_appeal_access_grants_spec.rb` and extend `spec/mailers/dsa_appeal_mailer_spec.rb` with `verification`, `notice_outcome` and `reply_digest` (locale from the party, no identities)
- [X] T123 [P] [US5] Extend `spec/lib/dsa/appeals/outcome_applier_spec.rb` with the `no_action` strategy (new `ReviewableFlaggedPost` by the system user with an `illegal` score, reason `dsa_appeal`, payload `dsa_appeal_case_id`; missing post → `partially_applied`)
- [X] T124 [P] [US5] Write the system spec `spec/system/dsa_appeal_reporter_spec.rb` (notice → No action → email link → verify → join as Reporter → file) and `frontend/discourse/tests/integration/components/dsa-appeals/access-form-test.gjs`

### Implementation for User Story 5

- [X] T125 [US5] Resolve and store the notice's target post at submission in `app/services/dsa/submit_notice.rb` (or `Dsa::Notice.create_with_post!` in `app/models/dsa/notice.rb`) with `Dsa::ContentUrlResolver` (data-model.md `Dsa::Notice.target_post_id`)
- [X] T126 [US5] Create the service `Dsa::CloseNoticeWithoutAction` in `app/services/dsa/close_notice_without_action.rb` (policy `can_close_dsa_notice?`; within `Dsa::PendingCase` record a `no_action` statement with nil reviewable, the target post, its category and `decided_by`; create the `Dsa::NoticeStatement`; set `closed_at`; enqueue `Jobs::DsaNoticeOutcomeEmail`) (data-model.md `DsaStatementOfRecord.reviewable_id`, `DsaStatementOfRecord.decision_type`, `Dsa::Notice.closed_at`)
- [X] T127 [US5] Link every open notice whose target post matches when a post statement is recorded, close it and enqueue its outcome email, in `app/models/dsa_statement_of_record.rb` (`record!`) (data-model.md `Dsa::NoticeStatement.dsa_notice_id`, `Dsa::NoticeStatement.dsa_statement_of_record_id`, `Dsa::Notice.closed_at`)
- [X] T128 [P] [US5] Add `can_close_dsa_notice?` (staff or `dsa_notice_group` member) to `lib/guardian/dsa_appeal_guardian.rb`, the `no_action` action to `app/controllers/dsa_notices_controller.rb`, and `POST /dsa/notices/:id/no-action` to `config/routes.rb`
- [X] T129 [US5] Add `dsa_notice_id` and `can_close_dsa_notice` to `app/serializers/post_serializer.rb` (notice PM first post only, viewers who can act), and update `PostFields` in `frontend/discourse/app/models/post.ts` and its type test `frontend/discourse/type-tests/models/post-test.ts`
- [X] T130 [P] [US5] Add a "No action" post-menu button at `frontend/discourse/app/components/post/menu/buttons/dsa-no-action.gjs`, register it in the post-menu button registry, and confirm then call `POST /dsa/notices/:id/no-action`
- [X] T131 [P] [US5] Generalise `Dsa::NoticeVerification` in `app/models/dsa/notice_verification.rb` with a `purpose` namespace (`notice` default with unchanged keys, `appeal`) keeping 6-digit codes, 30-minute expiry and 5 attempts
- [X] T132 [P] [US5] Create `Dsa::AppealAccessRateLimiter` in `lib/dsa/appeal_access_rate_limiter.rb` modelled on `lib/dsa/notice_rate_limiter.rb` (10 lookups/hour/IP, 3 code requests/hour/email digest, 20 failed lookups/day/reference, 200/hour global)
- [X] T133 [US5] Create the service `Dsa::Appeals::RequestAccess` in `app/services/dsa/appeals/request_access.rb` (normalise reference and code, `secure_compare` the code, single `case_not_found` failure for every miss, window check unless already a party, rate limits, issue an `appeal`-purpose verification token, enqueue `Jobs::DsaAppealVerification`) (data-model.md `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.access_code`) (depends on T131, T132)
- [X] T134 [US5] Create the service `Dsa::Appeals::JoinCase` in `app/services/dsa/appeals/join_case.rb` (verify token + code; find or create the party with role reporter when the email matches a linked notice else representative; set `verified_at` and the locale from `Accept-Language` via `HttpLanguageParser` against allowed locales; `party_joined` event; issue a `Dsa::AppealAccessGrant`) (data-model.md `Dsa::AppealParty.role`, `Dsa::AppealParty.email`, `Dsa::AppealParty.dsa_notice_id`, `Dsa::AppealParty.verified_at`, `Dsa::AppealParty.locale`, `Dsa::AppealAccessGrant.expires_at`) (depends on T133)
- [X] T135 [P] [US5] Add `verification(email, reference, code)`, `notice_outcome(notice, statement)` and `reply_digest(party, messages)` to `app/mailers/dsa_appeal_mailer.rb` with template keys `dsa_appeal_verification`, `dsa_notice_outcome` (case data only when appeals are on) and `dsa_appeal_reply_digest` in `config/locales/server.en.yml`, and the jobs `app/jobs/regular/dsa_appeal_verification.rb` and `app/jobs/regular/dsa_notice_outcome_email.rb` (sets `outcome_email_sent_at`) (data-model.md `Dsa::NoticeStatement.outcome_email_sent_at`)
- [X] T136 [US5] Add `access` and `verify_access` to `app/controllers/dsa_appeals_controller.rb` and their routes in `config/routes.rb`; write the encrypted `_dsa_appeal_access` cookie (`httponly`, `same_site: :lax`, `secure` with `force_https`, at most 20 tokens, oldest dropped); extend the party resolver to accept a valid, unexpired grant and update `last_used_at`; upload creation by `Discourse.system_user` for email-only parties; render pages in the party's locale (FR-021) (data-model.md `Dsa::AppealAccessGrant.token_hash`, `Dsa::AppealAccessGrant.last_used_at`) (depends on T134)
- [X] T137 [P] [US5] Create the 10-minute scheduled job `Jobs::DsaAppealReplyDigest` in `app/jobs/scheduled/dsa_appeal_reply_digest.rb` (one email per email-only party per hour, messages newer than the last digested id, never the party's own messages) (data-model.md `Dsa::AppealParty.last_digest_sent_at`, `Dsa::AppealParty.last_digest_message_id`)
- [X] T138 [P] [US5] Create the scheduled job `Jobs::CleanUpDsaAppealAccessGrants` in `app/jobs/scheduled/clean_up_dsa_appeal_access_grants.rb` deleting grants expired more than 7 days ago (data-model.md `Dsa::AppealAccessGrant.expires_at`)
- [X] T139 [US5] Add the `no_action` overturn strategy to `lib/dsa/appeals/outcome_applier.rb` (`Reviewable.needs_review!` creating a `ReviewableFlaggedPost` by the system user with an `illegal` score, reason `dsa_appeal`, payload `dsa_appeal_case_id`; missing post → `partially_applied` with a note key) (data-model.md `Dsa::AppealCase.application_result`, `Dsa::AppealCase.application_note_key`)
- [X] T140 [P] [US5] Create `frontend/discourse/app/components/dsa-appeals/access-form.gjs` (FormKit reference, access code and email, then a `DOtp` code step as in `dsa-notice-form.gjs`; generic error text; "request a new code" after a block) and show it on `frontend/discourse/app/templates/appeals/case.gjs` when the viewer has no access, prefilled from `?code=`; keep guest drafts in `KeyValueStore` in `frontend/discourse/app/components/dsa-appeals/message-form.gjs`
- [X] T141 [US5] Add US5 strings (`js.dsa_appeals.access.*`, `js.post.controls.dsa_no_action*`) to `config/locales/client.en.yml`

**Checkpoint**: Reporters without accounts can contest a "no action" outcome end to end.

---

## Phase 8: User Story 6 - Representative files on behalf of a party (Priority: P3)

**Goal**: Anyone with the reference and access code can join from `/appeals` as a representative after email verification, without revealing whether a case exists on failure.

**Independent Test**: Take a suspension case reference and access code, open `/appeals` in a fresh browser, verify a new email address, and check that the person joins as a representative and their posts appear in the thread.

### Tests for User Story 6 ⚠️

- [X] T142 [P] [US6] Extend `spec/requests/dsa_appeals_controller_spec.rb` with US6 scenarios 1–4 (representative for a non-matching email, identical body for wrong code and missing reference, per-reference and per-IP rate limits, reporter when the email matches, signed-in member with a confirmed email joins without a code, affected member sees "Representative" and no email)
- [X] T143 [P] [US6] Extend `spec/system/dsa_appeal_reporter_spec.rb` with a representative flow from `/appeals`

### Implementation for User Story 6

- [X] T144 [US6] Add the signed-in shortcut to `app/services/dsa/appeals/request_access.rb`: a signed-in caller whose confirmed primary email equals `email` joins at once as a member party (no code) and gets the `{ verified: true, reference }` 202 response; still requires reference and access code (data-model.md `Dsa::AppealParty.user_id`, `Dsa::AppealParty.role`)
- [X] T145 [P] [US6] Add the `appeals.index` Ember route to `frontend/discourse/app/routes/app-route-map.js`, create `frontend/discourse/app/routes/appeals/index.js` and `frontend/discourse/app/templates/appeals/index.gjs` rendering the access form (sidebar hidden like `report-illegal-content`), and redirect to the case page on success
- [X] T146 [US6] Ensure representative posts render with the "Representative" label in `frontend/discourse/app/components/dsa-appeals/case-thread.gjs` and add the `/appeals` page strings to `config/locales/client.en.yml`

**Checkpoint**: Representatives can join and post without any mandate.

---

## Phase 9: User Story 7 - Transparency register and export (Priority: P3)

**Goal**: A public, cached, anonymous register at `/appeals/register`, an admin-only CSV export with the same rows, and a dashboard report.

**Independent Test**: With decided and undecided cases in the data, open the register signed out and check the fields, filters and that no names or content appear. Then export the CSV as an admin and check it has the same rows.

### Tests for User Story 7 ⚠️

- [X] T147 [P] [US7] Write `spec/lib/dsa/appeals/register_query_spec.rb` (rows for appealed and unappealed decisions, year and outcome filters including `not_decided`/`not_appealed`, days to decision, all years listed, paging by 50)
- [X] T148 [P] [US7] Write `spec/requests/dsa_appeals_register_controller_spec.rb` (anonymous 200 with cache headers, 404 when register or appeals are disabled, rows contain no usernames, emails, ids, URLs or content)
- [X] T149 [P] [US7] Extend `spec/jobs/export_csv_file_spec.rb` with the `dsa_appeals_register` entity (same columns and rows as the register) and add a request example showing non-admins get 403 from `POST /export_csv/export_entity.json`
- [X] T150 [P] [US7] Write `spec/models/concerns/reports/dsa_appeals_spec.rb` (filed, overturned share and median days by decision type; admin only)
- [X] T151 [P] [US7] Add a register acceptance test to `frontend/discourse/tests/acceptance/dsa-appeals-test.gjs` (filters update the list)

### Implementation for User Story 7

- [X] T152 [P] [US7] Create `Dsa::Appeals::RegisterQuery` in `lib/dsa/appeals/register_query.rb` returning `reference, decided_at, decision_type, community_rule, appealed, outcome, days_to_decision` with `year` and `outcome` filters, the available years and paging (data-model.md `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.decided_at`, `DsaStatementOfRecord.decision_type`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.filed_at`, `Dsa::AppealCase.decided_at`)
- [X] T153 [P] [US7] Create `app/serializers/dsa/appeals/register_row_serializer.rb` with only the register columns
- [X] T154 [US7] Create `DsaAppealsRegisterController` in `app/controllers/dsa_appeals_register_controller.rb` (404 when `dsa_appeals_register_enabled` is off or appeals are disabled, `discourse_expires_in 5.minutes` for anonymous visitors, HTML boot and JSON) and add `GET /appeals/register` to `config/routes.rb` before the `/appeals/cases` routes (depends on T152, T153)
- [X] T155 [US7] Add the `dsa_appeals_register` entity to `app/jobs/regular/export_csv_file.rb` (same query and columns) and allow it to admins only in `Guardian#can_export_entity?` in `lib/guardian.rb`
- [X] T156 [P] [US7] Create the report `app/models/concerns/reports/dsa_appeals.rb`, include it in `app/models/report.rb`, mark it admin-only, and list it in the `moderation_and_security` group in `frontend/discourse/admin/components/admin-reports.gjs`; add report titles and descriptions to `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [X] T157 [P] [US7] Add the `appeals.register` Ember route to `frontend/discourse/app/routes/app-route-map.js`, create `frontend/discourse/app/routes/appeals/register.js` and `frontend/discourse/app/templates/appeals/register.gjs` (year and outcome filters, responsive `d-table` style table, paging) and add strings to `config/locales/client.en.yml`

**Checkpoint**: Transparency reporting is possible from the register, CSV and dashboard.

---

## Phase 10: User Story 8 - Party downloads the case file (Priority: P3)

**Goal**: Parties and reviewers can download a self-contained HTML case file with the party or full timeline and the thread.

**Independent Test**: Download the case file as a party and as a reviewer. Check that the party version has the same events and dates but no moderator, reviewer or reporter identities and no internal notes.

### Tests for User Story 8 ⚠️

- [X] T158 [P] [US8] Extend `spec/requests/dsa_appeals_controller_spec.rb` and `spec/requests/dsa_appeal_reviews_controller_spec.rb` with case-file examples (attachment headers and filename, restrictive CSP meta tag, party version deep-scanned for identities and notes, same event dates as the reviewer version, 404 for non-parties, 403 for non-reviewers)

### Implementation for User Story 8

- [X] T159 [P] [US8] Create the template `app/views/dsa_appeals/case_file.html.erb` (inline CSS, `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">`, decision, timeline, outcome, thread from serializer output only) per research.md R-17
- [X] T160 [US8] Add `case_file` to `app/controllers/dsa_appeals_controller.rb` (party serializers + party timeline) and `app/controllers/dsa_appeal_reviews_controller.rb` (reviewer serializers + full timeline) with `Content-Disposition: attachment; filename="<reference>.html"`, and their routes in `config/routes.rb` (depends on T159)
- [X] T161 [P] [US8] Create `frontend/discourse/app/components/dsa-appeals/case-file-download.gjs` and render it on `frontend/discourse/app/templates/appeals/case.gjs`, `frontend/discourse/app/templates/my-appeals/case.gjs` and `frontend/discourse/app/templates/review/appeal.gjs`; add the string to `config/locales/client.en.yml`

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Admin notice, privacy guarantees across every surface, edge cases and hand-off.

- [X] T162 [P] Create `ProblemCheck::DsaAppealsDisabled` in `app/services/problem_check/dsa_appeals_disabled.rb` (DSA reporting on, appeal email set, appeals off), register it in `ProblemCheck::CORE_PROBLEM_CHECKS` in `app/services/problem_check.rb`, add `dashboard.problem.dsa_appeals_disabled` to `config/locales/server.en.yml`, and write `spec/services/problem_check/dsa_appeals_disabled_spec.rb` (FR-003)
- [X] T163 [P] Add a privacy sweep to `spec/requests/dsa_appeals_controller_spec.rb` that deep-scans every party endpoint (case JSON, messages, uploads, notifications, session, case file) and party emails/notification data for the decider's and reviewers' usernames, names and avatar templates and the reporter's email and user id (FR-042, SC-005)
- [X] T164 [P] Add edge-case specs to `spec/services/dsa/appeals/file_appeal_spec.rb` and `spec/requests/dsa_appeals_controller_spec.rb`: appeals disabled after cases exist (no new filing or joining, existing cases readable, reviewers can still decide), expired restriction still appealable, several decisions from one reviewable are separate cases, several reporters' notices join one case, lower-case/spaced reference lookups, affected member deleted mid-case
- [ ] T165 Run the full quickstart automated checks from `specs/001-moderation-appeals/quickstart.md` and the regression suite from T001; fix any failures in the files touched by this feature
- [ ] T166 Walk through quickstart.md manual scenarios A–G in development and record any deviation in the PR description
- [X] T167 Run `bin/lint --fix` on every file changed by this feature (or `bin/lint --fix --recent`) and resolve remaining warnings, including `pnpm lint:types` for the updated `user.ts`/`post.ts` Fields and type tests

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **US1 (Phase 3, P1)**: Depends on Foundational. Creates `DsaAppealsController`, party serializers, `FileAppeal`, `PostMessage` and the case page components that later stories extend.
- **US2 (Phase 4, P1)**: Depends on Foundational. Needs an existing case to decide, so its end-to-end test needs US1 (cases can also be fabricated in specs, so work can start in parallel with US1).
- **US3 (Phase 5, P1)**: Depends on US1 (`FileAppeal` calls `assign!`) and US2 (`DsaAppealReviewsController`, reviewer serializers, reviewer page).
- **US4 (Phase 6, P2)**: Depends on US1 (`DsaAppealsController` and My appeals). Independent of US2/US3 except for the "overturn ends appeal mode" scenario, which needs US2.
- **US5 (Phase 7, P2)**: Depends on US1 (case page, controller) and US2 (`OutcomeApplier`, `DsaAppealMailer`).
- **US6 (Phase 8, P3)**: Depends on US5 (`RequestAccess`, `JoinCase`, access form, grants).
- **US7 (Phase 9, P3)**: Depends only on Foundational for data; meaningful outcomes need US2. Can run in parallel with US4–US6.
- **US8 (Phase 10, P3)**: Depends on US1 (party serializers) and US2 (reviewer serializers).
- **Polish (Phase 11)**: Depends on all desired stories.

### Story completion order (graph)

```text
Setup → Foundational ─┬─▶ US1 ─┬─▶ US2 ─┬─▶ US3
                      │        │        ├─▶ US5 ─▶ US6
                      │        │        └─▶ US8
                      │        └─▶ US4
                      └─▶ US7 (data only; outcomes after US2)
                                            all ─▶ Polish
```

### Within Each User Story

- Tests are written first and fail before implementation.
- Models → library classes → services → controllers/routes → serializers → frontend routes → components → templates → strings/styles.
- Tasks touching the same file (`config/routes.rb`, `config/locales/*.yml`, `app/controllers/dsa_appeals_controller.rb`, `app/routes/app-route-map.js`, `dsa-appeals.scss`) run sequentially even across stories.

### Parallel Opportunities

- Setup: T002, T003, T005, T006 in parallel.
- Foundational: migrations T008–T011 in parallel after T007 is drafted; models T015, T016, T019–T025 in parallel; T028, T031–T036 in parallel; all foundational tests T037–T042 in parallel.
- Once US1 and US2 are done, US4, US5, US7 and US8 can be worked on by different people in parallel; US3 can proceed alongside them.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "T045 evidence extractor spec in spec/lib/dsa/appeals/evidence_extractor_spec.rb"
Task: "T046 FileAppeal spec in spec/services/dsa/appeals/file_appeal_spec.rb"
Task: "T047 PostMessage spec in spec/services/dsa/appeals/post_message_spec.rb"
Task: "T050 component tests in frontend/discourse/tests/integration/components/dsa-appeals/"

# Then independent implementation pieces:
Task: "T054 EvidenceExtractor in lib/dsa/appeals/evidence_extractor.rb"
Task: "T058 party serializers in app/serializers/dsa/appeals/"
Task: "T063 decision-panel.gjs", "T064 case-thread.gjs + evidence-card.gjs", "T065 message-form.gjs", "T066 timeline.gjs"
```

## Parallel Example: User Story 2

```bash
Task: "T070 DecideAppeal spec", "T071 OutcomeApplier spec", "T072 ApplyOutcome + job specs", "T074 mailer spec"
Task: "T077 reviewer serializers", "T079 OutcomeApplier", "T082 jobs", "T083 DsaAppealMailer"
Task: "T086 Appeals tab in reviewable/nav.gjs", "T087 review routes", "T088 decide-form.gjs"
```

## Parallel Example: User Story 4

```bash
Task: "T100 AppealMode spec", "T101 provider spec", "T102 session/omniauth specs", "T104 system spec"
Task: "T106 lib/dsa/appeal_mode.rb", "T112 ApplicationLayoutPreloader", "T113 services/appeal-mode.js"
```

## Parallel Example: User Story 5

```bash
Task: "T118 CloseNoticeWithoutAction spec", "T119 RequestAccess/JoinCase specs", "T120 rate limiter + verification specs", "T122 digest/cleanup/mailer specs"
Task: "T131 NoticeVerification purpose", "T132 AppealAccessRateLimiter", "T137 reply digest job", "T138 grant clean-up job", "T140 access-form.gjs"
```

## Parallel Example: User Story 7

```bash
Task: "T147 RegisterQuery spec", "T148 register controller spec", "T149 CSV export spec", "T150 report spec"
Task: "T152 RegisterQuery", "T153 RegisterRowSerializer", "T156 dashboard report", "T157 register page"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (references on every statement, schema, routing, authority).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run quickstart Scenario A and the US1 specs. Decision messages now carry references and members can file appeals; appeals reach the routed team.
5. Because an appeal nobody can decide has little value, ship US2 and US3 together with US1 for the design-partner beta (all three are P1).

### Incremental Delivery

1. Setup + Foundational → references appear on every new and backfilled statement (feature still off by default).
2. US1 → members file appeals (MVP demo).
3. US2 + US3 → reviewers decide independently; outcomes apply themselves (beta-ready P1 set).
4. US4 → suspended members can appeal (highest-risk auth change, isolated in its own increment).
5. US5 → reporters without accounts; US6 → representatives.
6. US7 → register, CSV and dashboard; US8 → case file.
7. Polish → problem check, privacy sweep, edge cases, lint.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Then: Developer A takes US1 → US3; Developer B takes US2 (using fabricated cases) → US5 → US6; Developer C takes US7, then US4 once US1's controller lands, then US8.
3. Every story is merged behind `dsa_appeals_enabled` (off by default), so partial delivery is safe.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps each task to its user story for traceability.
- Verify tests fail before implementing.
- Commit after each task or logical group.
- Stop at any checkpoint to validate a story independently.
- Never expose `DsaStatementOfRecord.access_code` in reviewer or register output (data-model.md `DsaStatementOfRecord.access_code`), and never expose reviewer/decider/reporter identities on party surfaces (FR-042).
