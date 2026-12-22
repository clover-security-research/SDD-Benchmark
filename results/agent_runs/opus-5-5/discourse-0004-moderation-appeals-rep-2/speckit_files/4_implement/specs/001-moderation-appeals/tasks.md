---

description: "Task list for Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but SC-006 and SC-007 require automated verification, plan.md ("Delivery order") requires each phase to end with RSpec/QUnit coverage, and quickstart.md lists the suites. Test tasks come first in each story, so write them before the implementation tasks and confirm they fail. *(Decision made by the task generator because no stakeholder was available.)*

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US8)
- Every task names its exact file paths

## Path conventions

Single Rails monolith with the Ember app in `frontend/discourse` (plan.md "Structure Decision"). Ruby: `app/`, `lib/`, `config/`, `db/`, `spec/`. Frontend: `frontend/discourse/app/`, tests in `frontend/discourse/tests/`, type tests in `frontend/discourse/type-tests/`.

## Data-model citations

Field constraints are defined in `data-model.md` and are not repeated here. Tasks cite them as `data-model.md Entity.field`. Entity names map to data-model.md sections as follows:

| Entity in citations | data-model.md section | Table |
|---|---|---|
| `Decision` | §1 Decision | `dsa_statement_of_records` |
| `ReferenceCounter` | §2 Reference counter | `dsa_reference_counters` |
| `DecisionSnapshot` | §3 Decision snapshot | `dsa_decision_snapshots` |
| `Notice` | §4 Notice | `dsa_notices` |
| `AppealCase` | §5 Appeal case | `dsa_appeal_cases` |
| `AppealParty` | §6 Party | `dsa_appeal_parties` |
| `AppealAccessGrant` | §7 Case access grant | `dsa_appeal_access_grants` |
| `AppealSession` | §8 Appeal session | `dsa_appeal_sessions` |
| `AppealMessage` | §9 Case message | `dsa_appeal_messages` |
| `AppealEvidence` | §10 Evidence | `dsa_appeal_evidence` |
| `AppealEvent` | §11 Case event | `dsa_appeal_events` |
| `AppealNote` | §12 Internal note | `dsa_appeal_notes` |

## Conventions that apply to every task

- Load the skills CLAUDE.md requires before touching the matching files: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-site-settings` (settings), `.skills/discourse-frontend-conventions` (JS/Glimmer), `.skills/discourse-writing-typescript` (`user.ts` / `topic.ts` field changes), `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests` (tests), `.skills/discourse-admin-ui` (admin pages).
- Every user-facing string is translatable, sentence case, with placeholders. Add server strings to `config/locales/server.en.yml` and client strings under `js.dsa_appeals.*` in `config/locales/client.en.yml` in the same task that introduces them. These locale additions are append-only under separate keys, so they do not stop a task from being marked [P].
- Party-facing output always goes through `Dsa::Appeals::AuthorPresenter` (T033). It never includes a moderator, reviewer or flagger identifier (FR-021, SC-006).
- The JSON:API Kit is neither used nor changed (plan.md G11).

---

## Phase 1: Setup (shared infrastructure)

**Purpose**: Settings, feature flag and registry values that everything else refers to.

- [X] T001 Add the six settings `dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_moderators`, `dsa_appeal_window_days` (min 180, max 3650), `dsa_appeals_register_enabled` and `dsa_out_of_court_dispute_bodies` (objects schema), with the types, defaults and client flags in contracts/messages-and-ui.md "Site settings", to `config/site_settings.yml` next to the existing `dsa_*` settings (area `experimental`). Add sentence-case descriptions to `config/locales/server.en.yml` (FR-001, FR-002, research R24).
- [X] T002 [P] Create `lib/dsa/appeals.rb` with `Dsa::Appeals.enabled?` (`SiteSetting.dsa_reporting_enabled && SiteSetting.dsa_appeals_enabled`), the `APPEALABLE_DECISION_TYPES` list from research R5 and `POST_LEVEL_TYPES` / `ACCOUNT_LEVEL_TYPES` constants (FR-001, FR-033).
- [X] T003 [P] Add `appeal_decided`, `appeal_outcome_applied` and `appeal_reassigned` to `UserHistory.actions` (next free values after 140) and to `UserHistory.staff_actions` in `app/models/user_history.rb`. Add the staff-log labels to `config/locales/client.en.yml` (`admin.logs.staff_actions.actions.*`) (FR-049).
- [X] T004 [P] Add `dsa_appeal` to `Notification.types` (next free value after 42) in `app/models/notification.rb` (contracts/messages-and-ui.md "Notifications").
- [X] T005 [P] Create `app/assets/stylesheets/common/components/dsa-appeals.scss` with the BEM block `.dsa-appeal` and import it from `app/assets/stylesheets/common/components/_index.scss` (plan.md G7).

---

## Phase 2: Foundational (blocking prerequisites)

**Purpose**: Schema, decision recording (reference, type, targets, snapshot), access code, eligibility, author presenter and authorization layers that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations

- [X] T006 Create `db/migrate/<ts>_add_appeal_columns_to_dsa_statement_of_records.rb`. Make `reviewable_id` nullable (data-model.md `Decision.reviewable_id`) and add `data-model.md Decision.reference`, `Decision.reference_year`, `Decision.reference_number`, `Decision.decision_type`, `Decision.target_user_id`, `Decision.target_post_id`, `Decision.target_topic_id`, `Decision.category_id`, `Decision.performed_by_id`, `Decision.appeal_window_days`, `Decision.access_code_digest`, `Decision.access_code_rotated_at`, `Decision.affected_email_hmac` and `Decision.restriction_snapshot`, with the indexes listed under data-model.md §1.
- [X] T007 [P] Create `db/migrate/<ts>_create_dsa_reference_counters.rb` with `data-model.md ReferenceCounter.year` (integer primary key) and `ReferenceCounter.last_number`.
- [X] T008 [P] Create `db/migrate/<ts>_create_dsa_decision_snapshots.rb` with `data-model.md DecisionSnapshot.id` (bigint), `DecisionSnapshot.statement_of_record_id` (unique), `DecisionSnapshot.post_id`, `DecisionSnapshot.topic_title`, `DecisionSnapshot.category_name`, `DecisionSnapshot.raw`, `DecisionSnapshot.cooked`, `DecisionSnapshot.post_created_at`, `DecisionSnapshot.content_url`, `DecisionSnapshot.source` and `DecisionSnapshot.created_at`.
- [X] T009 [P] Create `db/migrate/<ts>_add_outcome_columns_to_dsa_notices.rb` with `data-model.md Notice.statement_of_record_id` (indexed), `Notice.resolved_post_id`, `Notice.closed_at`, `Notice.closed_by_id`, `Notice.outcome` and `Notice.outcome_email_sent_at`.
- [X] T010 [P] Create `db/migrate/<ts>_create_dsa_appeal_cases.rb` with `data-model.md AppealCase.id` (bigint), `AppealCase.statement_of_record_id`, `AppealCase.status`, `AppealCase.filed_at`, `AppealCase.filed_by_party_id`, `AppealCase.routed_group_ids`, `AppealCase.routed_category_id`, `AppealCase.assigned_to_id`, `AppealCase.assigned_at`, `AppealCase.decided_by_id`, `AppealCase.decided_at`, `AppealCase.outcome`, `AppealCase.outcome_reason`, `AppealCase.modified_end_at`, `AppealCase.outcome_state`, `AppealCase.outcome_applied_at`, `AppealCase.outcome_attempts`, `AppealCase.outcome_report`, `AppealCase.outcome_last_error`, `AppealCase.manual_action_flagged_at` and timestamps, with the five indexes listed under data-model.md §5 (including the GIN index on `routed_group_ids` and the partial index on pending `outcome_state`).
- [X] T011 [P] Create `db/migrate/<ts>_create_dsa_appeal_parties_and_access_grants.rb` with `data-model.md AppealParty.id` (bigint), `AppealParty.statement_of_record_id`, `AppealParty.role`, `AppealParty.user_id`, `AppealParty.email`, `AppealParty.notice_id`, `AppealParty.verified_at`, `AppealParty.removed_at`, `AppealParty.removed_by_id`, `AppealParty.reply_emails_enabled`, `AppealParty.last_reply_email_at`, `AppealParty.last_notified_message_id`, `AppealParty.locale` and `AppealParty.unsubscribe_key` (with the partial unique indexes from data-model.md §6). In the same migration add `data-model.md AppealAccessGrant.id` (bigint), `AppealAccessGrant.party_id`, `AppealAccessGrant.token_digest`, `AppealAccessGrant.expires_at`, `AppealAccessGrant.revoked_at`, `AppealAccessGrant.client_ip`, `AppealAccessGrant.last_used_at` and `AppealAccessGrant.created_at`.
- [X] T012 [P] Create `db/migrate/<ts>_create_dsa_appeal_sessions.rb` with `data-model.md AppealSession.id` (bigint), `AppealSession.user_id`, `AppealSession.token_digest`, `AppealSession.expires_at`, `AppealSession.revoked_at`, `AppealSession.client_ip`, `AppealSession.user_agent`, `AppealSession.last_seen_at` and `AppealSession.created_at`.
- [X] T013 [P] Create `db/migrate/<ts>_create_dsa_appeal_messages_evidence_events_notes.rb` with `data-model.md AppealMessage.id` (bigint, an `UploadReference` target), `AppealMessage.appeal_case_id`, `AppealMessage.author_kind`, `AppealMessage.party_id`, `AppealMessage.user_id`, `AppealMessage.raw`, `AppealMessage.cooked`, `AppealMessage.is_appeal` and `AppealMessage.created_at` (index `appeal_case_id, id`); `data-model.md AppealEvidence.id` (bigint, so snapshots can hold `UploadReference`s), `AppealEvidence.message_id`, `AppealEvidence.kind`, `AppealEvidence.url`, `AppealEvidence.upload_id`, `AppealEvidence.post_id`, `AppealEvidence.available`, `AppealEvidence.snapshot` and `AppealEvidence.created_at`; `data-model.md AppealEvent.id` (bigint), `AppealEvent.statement_of_record_id`, `AppealEvent.appeal_case_id`, `AppealEvent.event_type`, `AppealEvent.party_visible`, `AppealEvent.acting_user_id`, `AppealEvent.party_id`, `AppealEvent.data` and `AppealEvent.created_at`; and `data-model.md AppealNote.appeal_case_id`, `AppealNote.user_id`, `AppealNote.content` and `AppealNote.created_at`.
- [X] T014 Create the post-deploy backfill `db/post_migrate/<ts>_backfill_dsa_statement_references.rb` as pure SQL per research R22. Number existing statements by `created_at, id` per UTC year into `data-model.md Decision.reference` / `Decision.reference_year` / `Decision.reference_number`. Derive `Decision.decision_type` from `payload` using the research R5 mapping. Fill `Decision.target_user_id`, `Decision.target_post_id`, `Decision.target_topic_id` and `Decision.category_id` from `reviewables`, and `Decision.performed_by_id` from the latest `reviewable_histories` transition. Set `Decision.appeal_window_days` to 180. Seed `data-model.md ReferenceCounter.last_number` with the highest number per year (FR-005).
- [X] T015 Run `bin/rake db:migrate` and `RAILS_ENV=test bin/rake db:migrate`, then refresh the schema annotations on `app/models/dsa_statement_of_record.rb` and `app/models/dsa/notice.rb`.

### Models

- [X] T016 [P] Create `app/models/dsa/reference_counter.rb` (`Dsa::ReferenceCounter.allocate!(year)` uses `INSERT … ON CONFLICT (year) DO UPDATE … RETURNING last_number`, and `release!(year, number)` decrements when no statement is recorded in the same transaction) per research R3 and `data-model.md ReferenceCounter.last_number`.
- [X] T017 [P] Create `app/models/dsa/decision_snapshot.rb` (`belongs_to :statement_of_record`, `source` enum per `data-model.md DecisionSnapshot.source`, `has_many :upload_references, as: :target`) and register it as an `UploadReference` target.
- [X] T018 Extend `app/models/dsa_statement_of_record.rb`: `belongs_to :reviewable, optional: true`; the `decision_type` enum (`data-model.md Decision.decision_type`); the format validation on `data-model.md Decision.reference`; the associations `has_one :appeal_case`, `has_one :snapshot`, `has_many :parties`, `has_many :events`, `has_many :notices`; and the derived methods `appealable?`, `appeal_deadline` (uses `data-model.md Decision.appeal_window_days` per research R19 so a deadline never moves earlier), `within_window?`, `post_level?` and `account_level?` (FR-004, FR-007, FR-008).
- [X] T019 [P] Create `app/models/dsa/appeal_case.rb` with the enums `data-model.md AppealCase.status`, `AppealCase.outcome` and `AppealCase.outcome_state`; the length validation on `data-model.md AppealCase.outcome_reason`; the associations (statement, filed-by party, messages, events, notes); and the scopes `undecided` and `routed_to(group_ids)`.
- [X] T020 [P] Create `app/models/dsa/appeal_party.rb` with the enum `data-model.md AppealParty.role`; generation of `data-model.md AppealParty.unsubscribe_key` on create; the `active` scope (`removed_at IS NULL`, `data-model.md AppealParty.removed_at`); case-insensitive email lookup; and `has_many :access_grants`. `data-model.md AppealParty.email` must never appear in `as_json` or any party serializer.
- [X] T021 [P] Create `app/models/dsa/appeal_message.rb` with the enum `data-model.md AppealMessage.author_kind`. On create, validate `data-model.md AppealMessage.raw` (50–20,000 characters when `data-model.md AppealMessage.is_appeal` is true, otherwise `SiteSetting.min_post_length`/`max_post_length`). Make records immutable after create, and add `has_many :upload_references, as: :target` and `has_many :evidence`. Register it as an `UploadReference` target.
- [X] T022 [P] Create `app/models/dsa/appeal_evidence.rb` with the enum `data-model.md AppealEvidence.kind`, presence of `data-model.md AppealEvidence.available`, `data-model.md AppealEvidence.snapshot` read-only after create, and a validation of at most 10 evidence rows per `data-model.md AppealEvidence.message_id`. Register it as an `UploadReference` target.
- [X] T023 [P] Create `app/models/dsa/appeal_event.rb` with the enum `data-model.md AppealEvent.event_type`, `data-model.md AppealEvent.party_visible` derived from the type (the reviewer-only types are listed in data-model.md §11), the scopes `party_visible` and `chronological`, and `Dsa::AppealEvent.record!(statement:, type:, case: nil, acting_user: nil, party: nil, data: {})`.
- [X] T024 [P] Add fabricators in `spec/fabricators/dsa_appeal_case_fabricator.rb`, `spec/fabricators/dsa_appeal_party_fabricator.rb`, `spec/fabricators/dsa_appeal_message_fabricator.rb`, `spec/fabricators/dsa_appeal_event_fabricator.rb`, `spec/fabricators/dsa_appeal_session_fabricator.rb` and `spec/fabricators/dsa_appeal_access_grant_fabricator.rb`. Extend `spec/fabricators/dsa_statement_of_record_fabricator.rb` with `decision_type`, targets and a reference.

### Decision recording

- [X] T025 [P] Create `lib/dsa/access_code.rb` per research R6: generate 10 Crockford base32 characters formatted `XXXXX-XXXXX`, digest with HMAC-SHA256 keyed from `secret_key_base` into `data-model.md Decision.access_code_digest`, normalise input (case, hyphen, ambiguous characters) and verify in constant time.
- [X] T026 Create `lib/dsa/decision_context.rb` per research R4: a block-scoped holder (`Dsa::DecisionContext.open(decision_type:) { … }`, `.current`) that allocates the reference (T016) and a fresh access code (T025) the first time something asks for them, and releases the counter if the block finishes without a statement being recorded.
- [X] T027 In `app/models/reviewable.rb#perform`, open `Dsa::DecisionContext` before `perform_*` when `Dsa::Appeals.enabled?` (or when reporting is enabled, so references are always allocated per FR-004). Add the default hook `dsa_decision_type(action_id:, attributes:)` that maps payload to type as in research R5, and a `dsa_decision_targets` hook. Pass the context to `DsaStatementOfRecord.record!`.
- [X] T028 Override `dsa_decision_type` / `dsa_decision_targets` in `app/models/reviewable_flagged_post.rb`, `app/models/reviewable_post.rb`, `app/models/reviewable_queued_post.rb`, `app/models/reviewable_user.rb` and `app/models/reviewable_flagged_profile.rb`. Each override fills `data-model.md Decision.target_user_id`, `Decision.target_post_id`, `Decision.target_topic_id`, `Decision.category_id` (category at decision time), `Decision.performed_by_id`, `Decision.affected_email_hmac` and `Decision.restriction_snapshot` (suspension/silence times and `user_history_id`; post `hidden_at`, `deleted_at`, `deleted_by_id`), read after the action has run (FR-033, FR-040).
- [X] T029 Extend `DsaStatementOfRecord.record!` in `app/models/dsa_statement_of_record.rb`. Take the reference, year, number and access-code digest from the open context, or allocate them when no context is open. Store `data-model.md Decision.appeal_window_days` from `SiteSetting.dsa_appeal_window_days`. For post-level types, capture a `Dsa::DecisionSnapshot` (`source: decision`) of the content concerned and link its uploads (FR-004, FR-018).
- [X] T030 Create `app/jobs/regular/dsa_backfill_decision_snapshots.rb`, which captures best-effort `source: backfill` snapshots for in-window post-level decisions that have none. Enqueue it once from `app/jobs/onceoff/dsa_backfill_decision_snapshots.rb` (research R22).

### Shared appeals libraries and authorization

- [X] T031 [P] Create `lib/dsa/appeals/eligibility.rb` with `Dsa::Appeals::Eligibility.ineligible_user_ids(decision)` and `ineligible_reason(decision, user)`. The ineligible set is the union of: `data-model.md Decision.performed_by_id`, `classified_by_id`, `reviewable_histories` actors, `user_histories.acting_user_id` for the reviewable, `reviewable_scores.user_id` (flaggers), `data-model.md Notice.closed_by_id`, users whose email matches a notice on the decision, and party `user_id`s (FR-035, research R13).
- [X] T032 [P] Create `lib/dsa/appeals/routing.rb` with `Dsa::Appeals::Routing.route(decision)`, which returns ordered candidate group ids for `data-model.md AppealCase.routed_group_ids`. At this stage the result is `dsa_appeals_group`, then the admins group, choosing the first group that has an eligible, non-suspended human member (T031). T094 adds category routing (FR-033, FR-035).
- [X] T033 [P] Create `lib/dsa/appeals/author_presenter.rb` per research R15. Team authors become "The %{site_name} moderation team", or "%{category} moderation team" when `data-model.md AppealCase.routed_category_id` is set. Parties who are not the affected member get role labels only (`data-model.md AppealParty.role`). The affected member gets username and avatar. The presenter never returns a user id or email (FR-021, FR-022).
- [X] T034 [P] Create `lib/dsa/appeal_actor.rb` (`Dsa::AppealActor.resolve(controller, decision)`, where only the signed-in, non-suspended user is a source at this stage; the affected member gets an implicit `affected_member` party row on first access) and `lib/dsa/appeal_guardian.rb` (`can_view_case?`, `can_file?`, `can_post?`, `can_rotate_code?`, `can_download_case_file?`, `can_see_content_concerned?` per contracts/party-endpoints.md and FR-019). T110 and T132 add the appeal-session and access-grant sources.
- [X] T035 Create `lib/guardian/dsa_appeal_guardian.rb` with `can_see_dsa_appeals_queue?`, `can_see_dsa_appeal_case?(case)` and `can_act_on_dsa_appeal?(case)` per contracts/reviewer-admin-endpoints.md "Access rules", and include it in `lib/guardian.rb` (FR-017, FR-034, FR-035, FR-036).
- [X] T036 [P] Create `lib/dsa/appeal_rate_limiter.rb`, mirroring `lib/dsa/notice_rate_limiter.rb`, with the join/verify, file, reply and upload limits in contracts/party-endpoints.md "Rate limits". A limit that is exceeded raises `RateLimiter::LimitExceeded` (FR-054).

### Foundational tests

- [X] T037 [P] Write `spec/models/dsa_statement_of_record_spec.rb` cases for: reference format and uniqueness, concurrent allocation, restarting at 000001 in a new UTC year, widening to 7 digits past 999,999, `appeal_deadline` never moving earlier when the setting is lowered and extending when it is raised, `appealable?` per type, and the nullable reviewable.
- [X] T038 [P] Write `spec/lib/dsa/decision_context_spec.rb` (allocation happens lazily, the counter is released when no statement is recorded, the context is block-scoped) and `spec/lib/dsa/access_code_spec.rb` (format, digest, normalisation, constant-time verify).
- [X] T039 [P] Write `spec/models/reviewable_dsa_decision_spec.rb` to check, for each reviewable type and action, the recorded `decision_type`, targets, category at decision time, `performed_by_id`, `restriction_snapshot` and snapshot row.
- [X] T040 [P] Write `spec/lib/dsa/appeals/eligibility_spec.rb` to check that decision-maker, classifier, flagger, notice closer, notice submitter and party are all ineligible, admins included.
- [X] T041 [P] Write `spec/lib/dsa/appeals/author_presenter_spec.rb` to check the team label, the category team label, role labels, the affected member's identity, and that no `user_id` or email is ever present.
- [X] T042 [P] Write `spec/migrations/backfill_dsa_statement_references_spec.rb` to check per-year ordering, unique references, the counter seed and `decision_type` derivation (FR-005).

**Checkpoint**: Every new statement gets a reference, type, targets and snapshot. The shared libraries and guardians are ready.

---

## Phase 3: User Story 1 - Signed-in member appeals a decision about their post or account (Priority: P1) 🎯 MVP

**Goal**: The decision message carries the reference, deadline, access code and an Appeal link. The member opens the case, sees the Decision panel, files an appeal with the composer and uploads, and follows the thread. My appeals lists in-window decisions, and the case appears in the reviewers' Appeals tab.

**Independent Test**: With appeals enabled, hide a member's post from the review queue. As that member, follow the link in the decision message, file an appeal of valid length with an evidence upload, and confirm the case appears as filed in My appeals and in Review → Appeals (quickstart.md scenarios 1–2).

### Tests for User Story 1 ⚠️

- [X] T043 [P] [US1] Write `spec/lib/dsa/appeal_instructions_spec.rb` to cover the three rows of the `message_options` contract in contracts/messages-and-ui.md "Decision messages": a chat decision keeps the email line, and so does a decision with appeals disabled.
- [X] T044 [P] [US1] Write `spec/services/dsa/appeals/file_appeal_spec.rb` to cover 49 characters refused with a message naming 50, 50 and 20,000 accepted, window closed, already filed, not appealable, appeals disabled, routing set, `filed` event, reviewer notifications and upload evidence rows.
- [X] T045 [P] [US1] Write `spec/services/dsa/appeals/post_message_spec.rb` to cover a party reply after filing, refusal once decided, normal post-length limits, mentions not processed, and notification of reviewers.
- [X] T046 [P] [US1] Write `spec/requests/dsa_appeals_controller_spec.rb` to cover `GET /appeals/mine.json` (in-window plus undecided only, three of the four decisions in Story 1 #2), `GET /appeals/:reference.json` (404 for non-parties and unknown references, Decision panel fields, no moderator identifiers) and `POST /appeals/:reference/file` (201/422).
- [X] T047 [P] [US1] Write `spec/requests/dsa_appeal_messages_controller_spec.rb` and `spec/requests/dsa_appeal_uploads_controller_spec.rb` to cover listing with `after_id`, create, draft endpoints, upload size and type refusals, upload streaming limited to case access, and trust-level limits not applying.
- [X] T048 [P] [US1] Create `spec/integration/dsa_appeals_identity_leak_spec.rb` (SC-006). For a decision taken by a named moderator and flagged by a named user, render every party-facing JSON response (case, messages, mine) and assert that the moderator's and flagger's username, name, id and avatar template are absent. Later stories add their outputs to this spec.
- [X] T049 [P] [US1] Write `spec/requests/review_appeals_controller_spec.rb` (index section) to check that the list is limited to cases routed to the reviewer's groups, that admins and appeals-group members see everything, and that other users get 404.
- [X] T050 [P] [US1] Create the page objects `spec/system/page_objects/pages/dsa_appeal_case.rb` and `spec/system/page_objects/pages/dsa_my_appeals.rb`, and the system spec `spec/system/dsa_appeals/file_appeal_spec.rb`, which runs the Independent Test end to end.
- [X] T051 [P] [US1] Write the QUnit component tests `frontend/discourse/tests/integration/components/dsa-appeals/decision-panel-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeals/thread-test.gjs` to check panel fields, the team signature, and the role label versus the affected member's identity.

### Implementation for User Story 1

- [X] T052 [US1] Extend `lib/dsa/appeal_instructions.rb` so `message_options` returns `{ body_suffix_key: "system_messages.moderation_appeal_link", reference:, appeal_deadline:, appeal_url:, access_code: }` when a `Dsa::DecisionContext` is open and the type is appealable, and today's options otherwise. Add the `system_messages.moderation_appeal_link` translation to `config/locales/server.en.yml` (FR-009).
- [X] T053 [US1] Use the new options in the decision-message callers: `app/models/post.rb#hide!`, `lib/post_destroyer.rb`, `app/services/user_silencer.rb`, `app/models/reviewable_queued_post.rb` and `lib/reviewable_moderation_actions.rb`. In `app/services/user_suspender.rb`, pass the captured options in the `Jobs::CriticalUserEmail` args, and have `app/mailers/user_notifications.rb` (`account_suspended`) use them instead of recomputing (FR-009, research R4).
- [X] T054 [US1] Create `app/services/dsa/appeals/file_appeal.rb` (`Service::Base`). The contract covers `raw` per `data-model.md AppealMessage.raw` and `upload_ids` (at most 10 evidence items per `data-model.md AppealEvidence.message_id`). It checks `appealable?`, `within_window?`, that no case exists and that the actor is an active party. It creates the case (`data-model.md AppealCase.status` = open, `AppealCase.filed_at`, `AppealCase.filed_by_party_id`, `AppealCase.routed_group_ids` from `Dsa::Appeals::Routing`), the first message (`is_appeal: true`, cooked with `PrettyText` and mentions and hashtags disabled), upload evidence rows and the `filed` event. It notifies routed eligible reviewers (`dsa_appeal`, kind `filed`) and publishes `/dsa-appeals/<statement_id>` with the minimal payload (FR-020, FR-023, research R14).
- [X] T055 [US1] Create `app/services/dsa/appeals/post_message.rb` (`Service::Base`) for party replies. The contract uses site post-length limits and at most 10 evidence items. The case must be undecided and the party active. The service creates the message and upload evidence, notifies the assignee or routed reviewers (kind `reply`), and publishes on MessageBus with `user_ids` limited to signed-in parties and reviewers with access (FR-020, FR-044).
- [X] T056 [P] [US1] Create the party serializers `app/serializers/dsa_appeal_case_serializer.rb` (party view per contracts/party-endpoints.md `GET /appeals/:reference`, with content gated by `can_see_content_concerned?` per FR-019), `app/serializers/dsa_appeal_message_serializer.rb` (authors through `Dsa::Appeals::AuthorPresenter`) and `app/serializers/dsa_appeal_decision_list_serializer.rb` (My appeals rows). None of them includes any reviewer identifier.
- [X] T057 [US1] Create `app/controllers/dsa_appeals_controller.rb` with `mine`, `show` (404 unless the actor can view) and `file`. It resolves the actor through `Dsa::AppealActor`, authorizes through `Dsa::AppealGuardian` and calls the `FileAppeal` service with `on_*` handlers. Writes return 404 when appeals are disabled, but reading existing cases stays allowed (edge case "Appeals disabled after cases exist").
- [X] T058 [US1] Create `app/controllers/dsa_appeal_messages_controller.rb` with `index` (`after_id`), `create` (the `PostMessage` service) and `draft` show/update/destroy, which uses the `Draft` key `dsa-appeal-<reference>` for signed-in members and returns 204 on save and delete.
- [X] T059 [US1] Create `app/controllers/dsa_appeal_uploads_controller.rb`. `create` uses `UploadCreator` with the site's size and extension limits and `for_private_message` semantics, skips trust-level limits and applies `Dsa::AppealRateLimiter`. `show` streams an upload only when this case's messages, evidence or snapshot reference it and the actor can view the case. Extend `Guardian#can_see_upload?` in `lib/guardian.rb` so secure uploads referenced only by appeal records are served only to people with case access (FR-024, research R11).
- [X] T060 [US1] Add the party routes (`/my-appeals`, `/appeals/mine`, `/appeals/:reference`, `/appeals/:reference/file`, `/appeals/:reference/messages`, `/appeals/:reference/uploads`, `/appeals/:reference/draft`) to `config/routes.rb`, with the reference constraint `/DSA-\d{4}-\d{6,}/`.
- [X] T061 [US1] Create `app/controllers/review_appeals_controller.rb#index` and `app/serializers/review_dsa_appeal_list_item_serializer.rb` (contracts/reviewer-admin-endpoints.md `GET /review/appeals.json`), with the list scoped to `can_see_dsa_appeal_case?`, `routed_group_ids` matched through the GIN index, and `includes` to avoid N+1. Add `/review/appeals` to `config/routes.rb`.
- [X] T062 [P] [US1] Add `can_see_dsa_appeals_queue` to `app/serializers/current_user_serializer.rb`, add the field to the `Fields` interface in `frontend/discourse/app/models/user.ts`, and update `frontend/discourse/type-tests/models/user-test.ts` (plan.md G9).
- [X] T063 [P] [US1] Add the Ember routes `appeals.mine` (`/my-appeals`), `appeals.case` (`/appeals/:reference`), `review.appeals` and `review.appeal` to `frontend/discourse/app/routes/app-route-map.js`. Create `frontend/discourse/app/routes/appeals/mine.js` and `frontend/discourse/app/routes/appeals/case.js`, which load JSON with `ajax` into tracked objects local to the feature (research R25).
- [X] T064 [P] [US1] Create the components `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs`, `frontend/discourse/app/components/dsa-appeals/case-status.gjs` (status and deadline), `frontend/discourse/app/components/dsa-appeals/message.gjs` and `frontend/discourse/app/components/dsa-appeals/thread.gjs` from ui-kit `d-*` primitives with BEM classes `.dsa-appeal__*` in `app/assets/stylesheets/common/components/dsa-appeals.scss`.
- [X] T065 [US1] Create `frontend/discourse/app/components/dsa-appeals/reply-form.gjs`, a FormKit form with the `composer` control (DEditor), upload support, 50–20,000 client validation for the appeal and normal limits for replies. Drafts go through the server draft endpoint for signed-in members and `localStorage` for other actors. Server errors are shown inline.
- [X] T066 [US1] Create `frontend/discourse/app/templates/appeals/mine.gjs` (list with reference, type, date, deadline, status and Appeal action) and `frontend/discourse/app/templates/appeals/case.gjs` (Decision panel, status, thread, reply form when `can_file`/`can_post`, read-only when the window has passed). Subscribe to MessageBus `/dsa-appeals/<statement_id>` for signed-in users and refetch on ping.
- [X] T067 [P] [US1] Add the Appeals `DNavItem` in `frontend/discourse/app/components/reviewable/nav.gjs` when `currentUser.can_see_dsa_appeals_queue`. Create `frontend/discourse/app/routes/review/appeals.js` and `frontend/discourse/app/templates/review/appeals.gjs`, which list cases with reference, type, status, age, routed team and assignee.
- [X] T068 [P] [US1] Create `frontend/discourse/app/lib/notification-types/dsa-appeal.js` (labels per kind, link to `/appeals/<ref>` for parties and `/review/appeals/<id>` for reviewers, `display_username` taken from data) and register it in `frontend/discourse/app/lib/notification-types-manager.js`.

**Checkpoint**: User Story 1 works on its own. Run T043–T051.

---

## Phase 4: User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: An eligible reviewer reads the case, timeline and evidence, posts as the moderation team, picks the case up and decides Uphold, Overturn or Modify with a reason. The outcome is applied by a retried job, scoped to the decision's own restriction. Parties are notified, signed by the team, and the staff log records the decision.

**Independent Test**: File an appeal against a hidden post. As an eligible reviewer, overturn it with a reason. Confirm the post is visible again, the case shows "Outcome applied", the party is notified with the reason, and no moderator is named (quickstart.md scenario 3).

### Tests for User Story 2 ⚠️

- [X] T069 [P] [US2] Write `spec/services/dsa/appeals/decide_spec.rb` to cover: missing reason refused; Modify refused for types without Modify; the Modify end date must be after now and before the current end; Modify is refused when the restriction is no longer the snapshotted one; ineligible or unauthorised reviewers refused; already decided (conflict); `appeal_decided` logged; job enqueued; Uphold sets the outcome state to applied.
- [X] T070 [P] [US2] Write `spec/services/dsa/appeals/apply_outcome_spec.rb` to cover each row of FR-039 (unhide, recover, recover and hide, unsilence, unsuspend, shorten, account deleted and post rejected record-only) and the edge cases where the restriction was replaced or lifted, or the post was deleted by its author or moved. Each case checks the `outcome_report` applied/skipped entries and the `appeal_outcome_applied` log with the deciding reviewer as authority.
- [X] T071 [P] [US2] Write `spec/jobs/dsa_apply_appeal_outcome_spec.rb` and `spec/jobs/dsa_retry_appeal_outcomes_spec.rb` to check that a pending outcome is retried, that it becomes failed after 24 hours (`freeze_time`) with `manual_action_flagged_at` set, and that the appeals group receives a system PM that contains only the reference.
- [X] T072 [P] [US2] Extend `spec/requests/review_appeals_controller_spec.rb` with show (timeline, ineligible reasons), messages (refused for ineligible reviewers), notes, pick-up and release, decide (200/403/409/422) and mark-handled.
- [X] T073 [P] [US2] Extend `spec/integration/dsa_appeals_identity_leak_spec.rb` with team messages, `dsa_appeal` notification data for parties, outcome notifications and the decided case view.
- [X] T074 [P] [US2] Create the page object `spec/system/page_objects/pages/dsa_review_appeal.rb` and the system spec `spec/system/dsa_appeals/decide_appeal_spec.rb` (overturn a hidden post; Modify a 30-day suspension with a past date and then a valid date).
- [X] T075 [P] [US2] Write the QUnit test `frontend/discourse/tests/integration/components/dsa-appeals/case-timeline-test.gjs`.

### Implementation for User Story 2

- [X] T076 [P] [US2] Create `app/models/dsa/appeal_note.rb` with the length validation on `data-model.md AppealNote.content`. It is reviewer-only.
- [X] T077 [US2] Add `can_decide_dsa_appeal?(case, outcome)` to `lib/guardian/dsa_appeal_guardian.rb`. It requires `can_act_on_dsa_appeal?`, and for overturn or modify, authority as in research R17: staff for post-level types, `can_suspend?`/`can_silence_user?` for account-level types. T095 adds category moderators (FR-038).
- [X] T078 [P] [US2] Create `app/services/dsa/appeals/pick_up.rb` (`Service::Base`), which assigns or releases the current reviewer, moves the case between open and under review per data-model.md §5 "State transitions" (`data-model.md AppealCase.assigned_to_id`, `AppealCase.assigned_at`), and records `assigned`/`unassigned` events.
- [X] T079 [P] [US2] Create `app/services/dsa/appeals/add_note.rb` (`Service::Base`) for reviewer-only internal notes.
- [X] T080 [US2] Extend `app/services/dsa/appeals/post_message.rb` with the team path (`author_kind: team`, `user_id` of the reviewer, requires `can_act_on_dsa_appeal?` per FR-036), which notifies account-holding parties (kind `reply`, `display_username` = team label).
- [X] T081 [P] [US2] Create `lib/dsa/appeals/outcome_scope.rb`, which compares current state with `data-model.md Decision.restriction_snapshot` and returns what can be applied and what must be skipped, with a reason key (`restriction_replaced`, `restriction_lifted`, `post_deleted_by_author`, …) (FR-040).
- [X] T082 [US2] Create `app/services/dsa/appeals/decide.rb` (`Service::Base`). The contract covers `outcome` (`data-model.md AppealCase.outcome`), `reason` (`data-model.md AppealCase.outcome_reason`) and `new_end_date` (`data-model.md AppealCase.modified_end_at`, which must be after now and before the current `suspended_till`/`silenced_till`). The policy is `can_decide_dsa_appeal?`, with an optimistic lock on `data-model.md AppealCase.status`. The service sets `data-model.md AppealCase.decided_by_id`, `AppealCase.decided_at` and `AppealCase.outcome_state` (applied for Uphold, pending otherwise), records the `decided` event, logs `appeal_decided` through a new `StaffActionLogger#log_dsa_appeal_decided` in `lib/staff_action_logger.rb`, enqueues `Jobs::DsaApplyAppealOutcome` and notifies account-holding parties (`outcome`, or `outcome_successful` for an affected member whose appeal succeeds) (FR-037, FR-042).
- [X] T083 [US2] Create `app/services/dsa/appeals/apply_outcome.rb`, which acts as `Discourse.system_user` within `outcome_scope` and covers each FR-039 row as described in research R17. It updates `data-model.md AppealCase.outcome_state`, `AppealCase.outcome_applied_at`, `AppealCase.outcome_attempts`, `AppealCase.outcome_report` and `AppealCase.outcome_last_error`, records the `outcome_applied`/`outcome_partially_applied` events, and logs `appeal_outcome_applied` through `StaffActionLogger#log_dsa_appeal_outcome_applied` with the deciding reviewer as the acting user and `context: automatic`. The no-action branch is added in T136.
- [X] T084 [US2] Create `app/jobs/regular/dsa_apply_appeal_outcome.rb` (runs `ApplyOutcome` and raises on failure so Sidekiq retries) and `app/jobs/scheduled/dsa_retry_appeal_outcomes.rb` (every 15 min). The scheduled job re-enqueues pending outcomes; 24 hours after `decided_at` it sets `outcome_state = failed` and `data-model.md AppealCase.manual_action_flagged_at`, records `outcome_failed`/`manual_action_flagged`, and sends the appeals group a system PM with only the reference and the reviewer link (FR-041).
- [X] T085 [P] [US2] Create `app/serializers/review_dsa_appeal_serializer.rb` per contracts/reviewer-admin-endpoints.md `GET /review/appeals/:id.json`. It includes the timeline (FR-047), which merges `reviewable_histories`, `reviewable_scores`, reviewable notes, the statement payload and classification, all `dsa_appeal_events` with acting users, the internal notes, `ineligible_reasons` for the current user and the routed groups. Load everything with `includes`/`preload`.
- [X] T086 [US2] Add `show`, `messages` (create), `notes`, `pick_up` (PUT/DELETE), `decide` and `mark_handled` to `app/controllers/review_appeals_controller.rb` with service `on_*` handlers and the status codes in the contract. Add the routes to `config/routes.rb`. `mark_handled` is limited to appeals-group members and admins, sets the state to applied and logs `context: manual`.
- [X] T087 [US2] Add the decided-case fields to `app/serializers/dsa_appeal_case_serializer.rb`: `outcome` (result, reason, `decided_at`, state, translated `not_applied` reasons) and `dispute_settlement_bodies` from `SiteSetting.dsa_out_of_court_dispute_bodies`, only when decided. Set `can_file`/`can_post` to false once decided (FR-044).
- [X] T088 [P] [US2] Create `frontend/discourse/app/components/dsa-appeals/case-timeline.gjs` and `frontend/discourse/app/components/modal/dsa-appeal-decide.gjs` (FormKit: outcome radio, required reason, date field shown only for Modify on silence or suspension, server errors shown inline).
- [X] T089 [US2] Create `frontend/discourse/app/routes/review/appeal.js` and `frontend/discourse/app/templates/review/appeal.gjs`: Decision panel with full content, thread, team reply form, internal notes, timeline, Pick up/Release, a Decide button that opens the modal, and an explanation of ineligibility. Pick up, Decide and reply are disabled when the reviewer is ineligible.
- [X] T090 [US2] Show the outcome, reason, "Outcome pending" or "Outcome applied" state, what was not applied, and the out-of-court dispute settlement bodies on decided cases in `frontend/discourse/app/templates/appeals/case.gjs` and `frontend/discourse/app/components/dsa-appeals/case-status.gjs`, with the reply form closed (FR-044, Story 2 #6).

**Checkpoint**: User Stories 1 and 2 together form the MVP loop. Run T069–T075 and the US1 suites.

---

## Phase 5: User Story 3 - Independent review and routing to the right team (Priority: P1)

**Goal**: Post-level cases from category-moderated categories go to that category's team. Account-level and all other cases go to the appeals group, falling back to admins. The decision-maker, parties and flaggers can never be assigned to, pick up or decide a case. Admins and appeals-group members can reassign, and reassignments are logged.

**Independent Test**: In a category with a category moderation group, a category moderator hides a post and the author appeals. Confirm the case is routed to that group, that the moderator who hid the post cannot pick up or decide it, and that another group member can (quickstart.md scenario 4).

### Tests for User Story 3 ⚠️

- [X] T091 [P] [US3] Write `spec/lib/dsa/appeals/routing_spec.rb` to cover Story 3 #1–#5: category groups when both settings are on, the appeals group when either is off or for account-level types, the category recorded at decision time even when the post has moved, fallback when the routed team has no eligible member, and admin fallback that excludes the decision-maker.
- [X] T092 [P] [US3] Write `spec/services/dsa/appeals/reassign_spec.rb` and `spec/lib/guardian/dsa_appeal_guardian_spec.rb` to check that ineligible targets are refused, that only admins and appeals-group members can reassign, that `appeal_reassigned` is logged, that a category moderator cannot Overturn a suspension, and that a category moderator can decide post-level cases in their category.
- [X] T093 [P] [US3] Write the system spec `spec/system/dsa_appeals/routing_spec.rb` (category routing, the decision-maker unable to pick up, reassign modal not offering the flagger or the decision-maker).

### Implementation for User Story 3

- [X] T094 [US3] Extend `lib/dsa/appeals/routing.rb`. For post-level types whose `data-model.md Decision.category_id` has `CategoryModerationGroup`s, when `enable_category_group_moderation` and `dsa_appeals_category_moderators` are on, route to those groups first and set `data-model.md AppealCase.routed_category_id`. Then fall back to `dsa_appeals_group`, then admins, skipping any group with no eligible member (FR-033, FR-035).
- [X] T095 [US3] Extend `can_decide_dsa_appeal?` in `lib/guardian/dsa_appeal_guardian.rb` so category moderators of the recorded category have authority for post-level outcomes. Add `can_reassign_dsa_appeal?(case)` (admin or appeals-group member). Extend `can_see_dsa_appeals_queue?` to members of category moderation groups (FR-034, FR-038, FR-043).
- [X] T096 [US3] Create `app/services/dsa/appeals/reassign.rb` (`Service::Base`). The target must be eligible and a member of a routed or fallback group. The service updates the assignee, records a `reassigned` event (from/to in `data`) and logs `appeal_reassigned` through `StaffActionLogger#log_dsa_appeal_reassigned` in `lib/staff_action_logger.rb` (FR-043, FR-049).
- [X] T097 [US3] Add `assignee` (PUT) to `app/controllers/review_appeals_controller.rb` and `config/routes.rb`. Add `eligible_assignees` (eligible members of routed and fallback groups) to `app/serializers/review_dsa_appeal_serializer.rb`.
- [X] T098 [P] [US3] Create `frontend/discourse/app/components/modal/dsa-appeal-reassign.gjs` (FormKit select limited to `eligible_assignees`) and wire it into `frontend/discourse/app/templates/review/appeal.gjs` when `can_reassign`.
- [X] T099 [US3] Add the filters status (open, under review, decided), decision type and age (`lt_7d`, `7_14d`, `gt_14d`) to `ReviewAppealsController#index` and to `frontend/discourse/app/templates/review/appeals.gjs`. Show the routed team label (category team or site team) (FR-034).

**Checkpoint**: All P1 stories are complete. Independence is enforced for routing, pick-up, reassignment and deciding.

---

## Phase 6: User Story 4 - Suspended member appeals while suspended (Priority: P2)

**Goal**: A suspended member with an open case or an in-window decision signs in with any method and lands in appeal mode. Appeal mode is a separate restricted session that the server enforces deny-by-default, and that only allows My appeals, the member's own cases and what those pages need.

**Independent Test**: Suspend a member via the review queue. Sign in with a password, and separately with an email login code. Confirm they land on My appeals, can file and reply with an upload, and that other reads and writes are refused (quickstart.md scenario 5).

### Tests for User Story 4 ⚠️

- [X] T100 [P] [US4] Create `spec/requests/dsa_appeal_mode_route_table_spec.rb` (SC-007). It enumerates `Rails.application.routes` and, with a valid appeal-session cookie, asserts that every route outside `Dsa::AppealMode::ALLOWED_ENDPOINTS` returns 403 (non-HTML) or redirects to `/my-appeals` (HTML GET). It also asserts that API-key and user-API-key requests ignore the cookie. A newly added route must fail this spec until it is classified.
- [X] T101 [P] [US4] Write `spec/lib/dsa/appeal_mode_spec.rb` and `spec/services/dsa/appeal_mode/start_session_spec.rb` to cover eligibility (open case or in-window decision, appeals enabled), session expiry, revocation, and the session ending when the suspension ends or eligibility lapses.
- [X] T102 [P] [US4] Write `spec/requests/session_controller_dsa_appeal_mode_spec.rb` and `spec/requests/omniauth_callbacks_dsa_appeal_mode_spec.rb`. They check that password, email login code, passkey, OAuth and DiscourseConnect start appeal mode only after 2FA, approval, activation and IP/email checks pass. An ineligible suspended user gets the existing error, and no normal auth cookie is issued.
- [X] T103 [P] [US4] Write the system spec `spec/system/dsa_appeals/appeal_mode_spec.rb` (sign in, reduced layout, file with an upload, `/latest` redirects, sign out).
- [X] T104 [P] [US4] Write the QUnit test `frontend/discourse/tests/integration/components/dsa-appeals/appeal-mode-layout-test.gjs`.

### Implementation for User Story 4

- [X] T105 [P] [US4] Create `app/models/dsa/appeal_session.rb` with `data-model.md AppealSession.token_digest` (SHA-256 of the cookie token), `AppealSession.expires_at` (the smaller of `suspended_till` and `maximum_session_age`), `AppealSession.revoked_at` and `AppealSession.last_seen_at`, and a `valid_for_request?` check as in data-model.md §8.
- [X] T106 [US4] Create `lib/dsa/appeal_mode.rb`: `eligible?(user)`, the encrypted httponly `_dsa_appeal_session` cookie helpers, `current_session(request)` (re-checks `user.suspended?` and eligibility on every request and clears the cookie when invalid), and the `ALLOWED_ENDPOINTS` allow-list from contracts/party-endpoints.md "Appeal-mode enforcement" (FR-030, FR-032, research R12).
- [X] T107 [US4] Create `app/services/dsa/appeal_mode/start_session.rb` (`Service::Base`), which creates the session row and sets the cookie without issuing the normal auth cookie (FR-029, FR-031).
- [X] T108 [US4] Add `before_action :enforce_dsa_appeal_mode` to `app/controllers/application_controller.rb`. When a valid appeal session is present and the controller/action is not allow-listed, it returns `403 { error_type: "dsa_appeal_mode" }` for non-HTML requests and redirects HTML GETs to `/my-appeals`. It is skipped entirely when API-key or user-API-key headers are present (FR-030, FR-031).
- [X] T109 [US4] Add the appeal-mode branch to `app/controllers/session_controller.rb` (`create`/`login_error_check`, `email_login`, `passkey_login`, `sso_login`) and `app/controllers/users/omniauth_callbacks_controller.rb`. When the only failure is suspension and `Dsa::AppealMode.eligible?`, call `StartSession` and return `{ dsa_appeal_mode: true, redirect_to: "/my-appeals" }` (JSON) or redirect. All other failures stay unchanged (FR-029).
- [X] T110 [US4] Add the appeal-session source to `lib/dsa/appeal_actor.rb` (the suspended user, cases where they are the affected member only). Create `app/controllers/dsa_appeal_sessions_controller.rb#destroy` (`DELETE /appeals/session`, 204) and add `GET /appeals/notifications.json` (the user's `dsa_appeal` notifications only) to `app/controllers/dsa_appeals_controller.rb`. Add both routes to `config/routes.rb`.
- [X] T111 [US4] Preload `dsaAppealMode` boot data (`{ username, avatar_template }` or absent) in `lib/application_layout_preloader.rb`.
- [X] T112 [P] [US4] Create `frontend/discourse/app/services/dsa-appeal-mode.js` (reads the preloaded data) and `frontend/discourse/app/components/dsa-appeals/appeal-mode-layout.gjs` (no header or sidebar; My appeals, notifications and sign-out only).
- [X] T113 [US4] In `frontend/discourse/app/templates/application.gjs`, switch to the appeal-mode layout when `dsaAppealMode.active`. In `frontend/discourse/app/routes/application.js`, redirect every transition outside `appeals.*` to `appeals.mine`. In `frontend/discourse/app/controllers/login.js` and `frontend/discourse/app/controllers/email-login.js`, handle `dsa_appeal_mode: true` login responses by navigating to `redirect_to`.
- [X] T114 [US4] In `frontend/discourse/app/templates/appeals/case.gjs` and `frontend/discourse/app/templates/appeals/mine.gjs`, poll every 30 s while the page is visible for actors without MessageBus (appeal mode). In `frontend/discourse/app/components/dsa-appeals/reply-form.gjs`, keep drafts in `localStorage` for those actors (research R14, Story 4 #4).

**Checkpoint**: Appeal mode works, and the route-table spec (T100) proves deny-by-default.

---

## Phase 7: User Story 5 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: Closing a notice with No action records a `no_action` decision with a reference and emails each submitter the reference, code and link. The submitter verifies their email with a 6-digit code, joins as notice submitter (with 30-day access) and appeals. An overturn returns the content to the review queue.

**Independent Test**: Submit a notice without an account and close it with No action. Open the case link from the outcome email, verify the email code and file an appeal. Overturn it as a reviewer, and confirm the content is back in the review queue with the appeal attached and that the submitter receives an outcome email (quickstart.md scenario 6).

### Tests for User Story 5 ⚠️

- [X] T115 [P] [US5] Write `spec/services/dsa/close_notice_with_no_action_spec.rb` to cover: a `no_action` decision with reference and snapshot, several notices about the same content linked to one decision, conflict when a notice is already closed, permission limited to staff and `dsa_notice_group`, and an outcome email per submitter.
- [X] T116 [P] [US5] Write `spec/models/dsa/email_verification_spec.rb` (purpose namespacing, 30-minute expiry, 5 attempts, `NoticeVerification` unchanged) and `spec/services/dsa/appeals/join_case_spec.rb` (the research R9 role order; a deleted account matched through `affected_email_hmac`; a grant created).
- [X] T117 [P] [US5] Write `spec/requests/dsa_appeal_access_controller_spec.rb` to cover: an invalid code or unknown reference giving the same 422; 202 with a token; the wrong code 5 times making the token unusable; rate limits per email, IP, reference and site; the cookie grant giving access to that case only; access ending after 30 days or on removal.
- [X] T118 [P] [US5] Write `spec/jobs/dsa_appeal_reply_digest_spec.rb` (at most once an hour per case, no bodies or authors, unsubscribe keeps access, locale) and `spec/mailers/dsa_appeal_mailer_spec.rb` (verification, outcome, digest; no reviewer identity; `party.locale` used).
- [X] T119 [P] [US5] Extend `spec/services/dsa/appeals/apply_outcome_spec.rb` with the no-action overturn (a reviewable is created or reopened for the resolved post with a note linking the case, and nothing else changes; the notice PM is reopened when the URL did not resolve).
- [X] T120 [P] [US5] Extend `spec/integration/dsa_appeals_identity_leak_spec.rb` with accountless case and messages JSON, verification, outcome and digest emails.
- [X] T121 [P] [US5] Create the page object `spec/system/page_objects/pages/dsa_appeal_join.rb` and the system spec `spec/system/dsa_appeals/notice_submitter_spec.rb`.

### Implementation for User Story 5

- [X] T122 [P] [US5] Extend `app/models/dsa/notice.rb` with `belongs_to :statement_of_record` (`data-model.md Notice.statement_of_record_id`), the enum `data-model.md Notice.outcome`, `data-model.md Notice.resolved_post_id` resolution from `content_url` (via `Discourse.route_for`), and the scopes `open` and `closed` (`data-model.md Notice.closed_at`, `Notice.closed_by_id`).
- [X] T123 [US5] Generalise `app/models/dsa/notice_verification.rb` into `app/models/dsa/email_verification.rb` (`purpose:` namespace, 6-digit code, 30-minute TTL, 5 attempts) and keep `Dsa::NoticeVerification` as a thin wrapper so the notice flow does not change (FR-012, research R7).
- [X] T124 [US5] Create `app/services/dsa/close_notice_with_no_action.rb` (`Service::Base`). The contract takes `notice_ids` and `dsa_classification`. The policy allows staff and `dsa_notice_group` members, requires every notice to be open and to resolve to the same content, and refuses with a conflict otherwise. In one transaction it records a reviewable-less `no_action` statement (reference, snapshot, access code), sets `data-model.md Notice.statement_of_record_id`, `Notice.closed_at`, `Notice.closed_by_id` and `Notice.outcome` on each notice, and closes the notice PMs with a small action post. After commit it enqueues `DsaNoticeMailer#outcome` per submitter and sets `data-model.md Notice.outcome_email_sent_at` (FR-006, research R18).
- [X] T125 [US5] Add `outcome` to `app/mailers/dsa_notice_mailer.rb` with the `dsa_notice_outcome` template in `config/locales/server.en.yml` (reference, access code, deadline, appeal link) (FR-009).
- [X] T126 [US5] Add `no_action` to `app/controllers/dsa_notices_controller.rb` (`POST /dsa/notices/:notice_id/no-action` in `config/routes.rb`). Add `dsa_notice` (`id, closed, outcome, reference, can_close, related_open_notice_ids`) to `app/serializers/topic_view_serializer.rb` for permitted users on notice PM topics, and update the `Fields` interface in `frontend/discourse/app/models/topic.ts` and `frontend/discourse/type-tests/models/topic-test.ts`.
- [X] T127 [P] [US5] Create `frontend/discourse/app/components/modal/dsa-notice-no-action.gjs` (FormKit: community rule and category classification reusing the DSA classification data, related open notices preselected). Show a No action button on notice PM topics when `topic.dsa_notice.can_close` through the existing topic footer buttons API in `frontend/discourse/app/components/topic-map` or the topic footer.
- [X] T128 [P] [US5] Create `app/models/dsa/appeal_access_grant.rb` with `data-model.md AppealAccessGrant.token_digest`, `AppealAccessGrant.expires_at` (30 days), `AppealAccessGrant.revoked_at`, `AppealAccessGrant.client_ip` and `AppealAccessGrant.last_used_at`, and `valid?` as in data-model.md §7 (FR-014).
- [X] T129 [US5] Create `app/services/dsa/appeals/request_access_code.rb` (`Service::Base`). It verifies the access code against `data-model.md Decision.access_code_digest` in constant time and gives the same error for an unknown reference, applies `Dsa::AppealRateLimiter`, creates a `Dsa::EmailVerification` with purpose `appeal:<statement_id>` and enqueues `DsaAppealMailer#verification` in the request locale (FR-011, FR-012).
- [X] T130 [US5] Create `app/services/dsa/appeals/join_case.rb` (`Service::Base`). It checks the verification, then finds or creates a party with the role order from research R9 (`data-model.md AppealParty.role`, `AppealParty.email`, `AppealParty.notice_id`, `AppealParty.verified_at`, and `AppealParty.locale` from `HttpLanguageParser` per research R23). It creates a grant, records `party_joined` and returns the raw token (FR-013, FR-014, FR-046).
- [X] T131 [US5] Create `app/controllers/dsa_appeal_access_controller.rb` (`request_code` returns 202 with the token, `verify` returns 200 with role and case URL and sets the encrypted httponly SameSite=Lax `_dsa_appeal_access` cookie map, at most 20 entries) with `skip_before_action :redirect_to_login_if_required` per research R20, and add the routes to `config/routes.rb`.
- [X] T132 [US5] Add the access-grant source to `lib/dsa/appeal_actor.rb`. The grant is validated against the DB on every request and `last_used_at` is updated. `show` in `app/controllers/dsa_appeals_controller.rb` returns `needs_verification: true` only when a matching `code` was supplied. Requests from accountless actors use the Accept-Language locale (research R23).
- [X] T133 [US5] Create `app/mailers/dsa_appeal_mailer.rb` with `verification`, `reply_digest` (count and link only, plus the unsubscribe link) and `outcome` (outcome, reason, state, out-of-court bodies, signed by the team), with templates `dsa_appeal_verification`, `dsa_appeal_reply_digest` and `dsa_appeal_outcome` in `config/locales/server.en.yml`, rendered in `data-model.md AppealParty.locale`. Call `outcome` for accountless parties from `app/services/dsa/appeals/decide.rb`, always, whatever the reply-email preference (FR-042, FR-045, FR-046).
- [X] T134 [US5] Create `app/jobs/scheduled/dsa_appeal_reply_digest.rb` (every 10 min). For accountless parties with `data-model.md AppealParty.reply_emails_enabled` and new messages since `data-model.md AppealParty.last_notified_message_id`, it sends at most one email per case per hour (`data-model.md AppealParty.last_reply_email_at`) (FR-045).
- [X] T135 [US5] Add `email_preferences` (PUT, 204) and `unsubscribe` (`GET /appeals/unsubscribe/:key`, by `data-model.md AppealParty.unsubscribe_key`, no session required, access kept) to `app/controllers/dsa_appeals_controller.rb` and `config/routes.rb`. Expose `reply_emails_enabled` in the party case serializer.
- [X] T136 [US5] Add the no-action branch to `app/services/dsa/appeals/apply_outcome.rb`. It runs `Reviewable.needs_review!` / reopens a `ReviewableFlaggedPost` for `data-model.md Notice.resolved_post_id` with a system score and a note linking the case, or reopens the notice PM with a system note when no post resolved (FR-039 "No action" row).
- [X] T137 [US5] Create `frontend/discourse/app/components/dsa-appeals/join-form.gjs` (FormKit: email → 6-digit code, access code prefilled from `?code=`, errors and rate-limit messages) and render it from `frontend/discourse/app/templates/appeals/case.gjs` when the actor has no access. Add an email-preferences toggle for accountless parties.

**Checkpoint**: Notice submitters can appeal without an account, and accountless email flows work.

---

## Phase 8: User Story 6 - Representative files on behalf of a party (Priority: P2)

**Goal**: Someone holding a forwarded link, or the reference plus access code, verifies their own email and joins as representative. Other parties see them only as "Representative". Reviewers can remove representatives. The affected member and reviewers can rotate the access code.

**Independent Test**: As an affected member, copy the case link. In a separate browser, verify a different email and confirm the person joins as representative and can post. Confirm that the reference without the code does not grant access (quickstart.md scenario 7).

### Tests for User Story 6 ⚠️

- [X] T138 [P] [US6] Write `spec/services/dsa/appeals/remove_party_spec.rb` (only representatives can be removed, every grant is revoked immediately, messages remain, `party_removed` event) and `spec/services/dsa/appeals/rotate_access_code_spec.rb` (the old code fails to join, existing parties keep access, `access_code_rotated` is reviewer-only).
- [X] T139 [P] [US6] Extend `spec/requests/dsa_appeal_access_controller_spec.rb` and `spec/requests/dsa_appeals_controller_spec.rb` to check that a reference alone gives 404 with no hint, that a forwarded code plus a non-matching email joins as representative, that the label is "Representative" and no email is shown, and that a removed representative's next request is refused.
- [X] T140 [P] [US6] Write the system spec `spec/system/dsa_appeals/representative_spec.rb`.

### Implementation for User Story 6

- [X] T141 [US6] Create `app/services/dsa/appeals/remove_party.rb` (`Service::Base`; policy: `can_act_on_dsa_appeal?` or admin; only `representative`). It sets `data-model.md AppealParty.removed_at` and `AppealParty.removed_by_id`, revokes grants (`data-model.md AppealAccessGrant.revoked_at`) and records `party_removed`. Add `DELETE /review/appeals/:id/parties/:party_id` (204) to `app/controllers/review_appeals_controller.rb` and `config/routes.rb` (FR-016).
- [X] T142 [US6] Create `app/services/dsa/appeals/rotate_access_code.rb` (`Service::Base`), which writes a new `data-model.md Decision.access_code_digest` and `Decision.access_code_rotated_at`, returns the plaintext code and URL once, and records `access_code_rotated`. Add `POST /appeals/:reference/access-code/rotate` (affected member) to `app/controllers/dsa_appeals_controller.rb` and `POST /review/appeals/:id/access-code/rotate` to `app/controllers/review_appeals_controller.rb`, with routes in `config/routes.rb` (FR-016).
- [X] T143 [P] [US6] Create the Appeals entry page `frontend/discourse/app/routes/appeals/index.js` and `frontend/discourse/app/templates/appeals/index.gjs` (enter reference and case access code, then continue to the join form), and add `appeals.index` (`/appeals`) to `frontend/discourse/app/routes/app-route-map.js`.
- [X] T144 [US6] Add the rotate-code action (shows the new code and link once, with a copy button) to `frontend/discourse/app/templates/appeals/case.gjs` for the affected member. Add a parties list with Remove (representatives) and Rotate code actions to `frontend/discourse/app/templates/review/appeal.gjs`.

**Checkpoint**: Representatives can take part, and access control holds against leaked references and links.

---

## Phase 9: User Story 7 - Evidence cards (Priority: P3)

**Goal**: Links to forum posts or topics in party submissions become evidence cards with a snapshot taken at submission, only when the submitting party could see the post. Otherwise parties see "post not available" and reviewers see the raw link. External links render normally.

**Independent Test**: As a party, file an appeal that links to a public post, a post in a private category and an external site. Confirm the card, the placeholder and the normal preview respectively, and that the card does not change after the public post is edited (quickstart.md scenario 8).

### Tests for User Story 7 ⚠️

- [X] T145 [P] [US7] Write `spec/services/dsa/appeals/capture_evidence_spec.rb` to cover: relative and absolute local links; topic links resolving to post 1; private categories, PMs, staff-only, deleted or hidden posts unavailable; the party's own hidden post and the content concerned captured when FR-019 entitles the party; the anonymous guardian for accountless parties; 11 items refused with a message naming 10; snapshots unchanged after edit or delete.
- [X] T146 [P] [US7] Extend `spec/integration/dsa_appeals_identity_leak_spec.rb` to check that unavailable evidence never exposes the URL, post id or snapshot to parties.
- [X] T147 [P] [US7] Write the QUnit test `frontend/discourse/tests/integration/components/dsa-appeals/evidence-card-test.gjs` and the system spec `spec/system/dsa_appeals/evidence_spec.rb`.

### Implementation for User Story 7

- [X] T148 [US7] Create `app/services/dsa/appeals/capture_evidence.rb` per research R16. It parses the cooked links and resolves local ones with `Discourse.route_for`. It checks visibility with the submitter's guardian (the user guardian for account holders and appeal-mode members, the anonymous guardian for accountless parties), plus the FR-019 allowance for the content concerned. It creates `forum_post` rows with `data-model.md AppealEvidence.available`, `AppealEvidence.snapshot`, `AppealEvidence.post_id` and `AppealEvidence.url`, and `external_link` rows. All uploads and links count towards the 10-item limit per `data-model.md AppealEvidence.message_id` (FR-025, FR-026).
- [X] T149 [US7] Call `CaptureEvidence` from `app/services/dsa/appeals/file_appeal.rb` and from the party path of `app/services/dsa/appeals/post_message.rb`, inside the same transaction, and record `evidence_added` events.
- [X] T150 [US7] Create `app/serializers/dsa_appeal_evidence_serializer.rb`. Parties get `kind`, `available` and `snapshot` only (no URL or post id when unavailable). The reviewer serializer `app/serializers/review_dsa_appeal_serializer.rb` also gets `url` and `post_id`. Use it from `app/serializers/dsa_appeal_message_serializer.rb` (FR-027).
- [X] T151 [P] [US7] Create `frontend/discourse/app/components/dsa-appeals/evidence-card.gjs` (author, date, category, topic title and full cooked text, or a "Post not available" placeholder, with a reviewer-only raw link) and render cards in `frontend/discourse/app/components/dsa-appeals/message.gjs`. External links keep the normal cooked link preview (FR-028).

**Checkpoint**: Evidence cards work and respect the submitter's permissions.

---

## Phase 10: User Story 8 - Transparency: public register, case file and admin export (Priority: P3)

**Goal**: A public register of decisions and outcomes with no identities, an admin CSV export and dashboard report that agree with it, a downloadable party case file without identities or internal notes, and a link from the admin user page to a member's cases.

**Independent Test**: Record and decide several cases. As an anonymous visitor, open the register and filter by year and outcome. As an admin, export the CSV and compare totals. As a party, download the case file and confirm it contains no moderator, reviewer or flagger identity and no internal notes (quickstart.md scenario 9).

### Tests for User Story 8 ⚠️

- [X] T152 [P] [US8] Write `spec/lib/dsa/appeals/register_query_spec.rb` to cover columns, the year and outcome filters, `days_to_decision`, totals, and that no user, content, category or URL fields are present.
- [X] T153 [P] [US8] Write `spec/requests/dsa_appeals_register_controller_spec.rb` (anonymous access including `login_required` sites; 404 when the setting is off; pagination; caching) and `spec/jobs/export_csv_file_dsa_appeals_register_spec.rb` (admin only; a moderator is refused; totals match the register).
- [X] T154 [P] [US8] Write `spec/models/report_dsa_appeals_spec.rb` (filed, percentage overturned and median days per decision type, matching `RegisterQuery`).
- [X] T155 [P] [US8] Write `spec/requests/dsa_appeals_case_file_spec.rb` (any party, `Content-Disposition` filename, Decision panel, party-facing history and thread present) and extend `spec/integration/dsa_appeals_identity_leak_spec.rb` with the case file (no moderator, reviewer, assignee or flagger names; no internal notes).
- [X] T156 [P] [US8] Write the system spec `spec/system/dsa_appeals/register_spec.rb` and the QUnit test `frontend/discourse/tests/integration/components/dsa-appeals/register-table-test.gjs`.

### Implementation for User Story 8

- [X] T157 [US8] Create `lib/dsa/appeals/register_query.rb` per contracts/public-register.md and research R20. It is a single SQL source over `dsa_statement_of_records` left-joined to `dsa_appeal_cases`, filtered by `data-model.md Decision.reference_year` and outcome, with totals, `years` and pagination, and backed by the (`reference_year`, `decision_type`) index.
- [X] T158 [US8] Create `app/controllers/dsa_appeals_register_controller.rb` (`GET /appeals/register(.json)`, 404 unless `dsa_reporting_enabled` and `dsa_appeals_register_enabled`, `skip_before_action :redirect_to_login_if_required`, a 5-minute `Discourse.cache` per year, outcome and page) and add the route to `config/routes.rb` before `/appeals/:reference` (FR-051).
- [X] T159 [P] [US8] Create `frontend/discourse/app/routes/appeals/register.js`, `frontend/discourse/app/templates/appeals/register.gjs` and `frontend/discourse/app/components/dsa-appeals/register-table.gjs` (year and outcome filters, totals, ui-kit table), and add `appeals.register` to `frontend/discourse/app/routes/app-route-map.js`.
- [X] T160 [P] [US8] Add `dsa_appeals_register_export` to `app/jobs/regular/export_csv_file.rb` (columns per contracts/reviewer-admin-endpoints.md "Admin", `args[year]`, data from `RegisterQuery`). Make `Guardian#can_export_entity?` in `lib/guardian.rb` allow this entity for admins only (FR-052).
- [X] T161 [P] [US8] Create `app/models/concerns/reports/dsa_appeals.rb` (report `dsa_appeals`: rows per decision type with `filed`, `overturned_percent` and `median_days_to_decision` from `RegisterQuery`), include it in `app/models/report.rb`, add the report strings to `config/locales/server.en.yml`, and list it on the moderation dashboard (FR-053).
- [X] T162 [US8] Add `case_file` (`GET /appeals/:reference/case-file`) to `app/controllers/dsa_appeals_controller.rb` and `config/routes.rb`, rendering `app/views/dsa_appeals/case_file.html.erb` as an attachment named `<reference>.html`. The view is built only from the party serializers (Decision panel, party-facing `AppealEvent` history with role labels, thread through `AuthorPresenter`), escapes everything except sanitised cooked HTML, and includes print styles (FR-048, research R21).
- [X] T163 [US8] Add the party-facing `history` (`data-model.md AppealEvent.party_visible` events only, rendered as `{event, at, role?}`) to `app/serializers/dsa_appeal_case_serializer.rb`. Create `frontend/discourse/app/components/dsa-appeals/party-history.gjs` and add it, together with a "Download case file" button, to `frontend/discourse/app/templates/appeals/case.gjs`.
- [X] T164 [US8] Add `dsa_decisions_count` to `app/serializers/admin_detailed_user_serializer.rb` and a link to `/review/appeals?user_id=<id>&status=all` in `frontend/discourse/admin/templates/admin-user/index.gjs`. Support the `user_id` filter (admins only) in `ReviewAppealsController#index` (FR-050).

**Checkpoint**: Every user story is independently functional.

---

## Phase 11: Polish and cross-cutting concerns

**Purpose**: Admin notice, retention, account deletion, global regression checks and final validation.

- [X] T165 [P] Create `app/services/problem_check/dsa_appeals_disabled.rb` (fires when `dsa_reporting_enabled`, `dsa_moderation_appeal_email` is present and `dsa_appeals_enabled` is false), register it in `app/models/problem_check.rb`, add its message to `config/locales/server.en.yml`, and add the spec `spec/services/problem_check/dsa_appeals_disabled_spec.rb` (FR-003).
- [X] T166 [P] Create `app/jobs/scheduled/dsa_appeals_cleanup.rb` (daily; removes access grants and appeal sessions 30 days after expiry or revocation) with `spec/jobs/dsa_appeals_cleanup_spec.rb` (data-model.md "Data retention").
- [X] T167 [P] Update `app/services/user_destroyer.rb` so decisions and cases are kept, `user_id` is set to null on `dsa_appeal_parties` while the email HMAC is kept, and `dsa_appeal_sessions` are deleted. Add coverage to `spec/services/user_destroyer_spec.rb`.
- [X] T168 [P] Add `spec/requests/dsa_appeals_disabled_spec.rb`. After `dsa_appeals_enabled` is turned off, existing cases stay readable and decidable, filing and joining return 404, decision messages show the email line again, and appeal-mode sign-in stops (edge case "Appeals disabled after cases exist").
- [X] T169 [P] Add N+1 guards (`track_sql_queries`) for `GET /appeals/mine.json`, `GET /appeals/:reference/messages.json`, `GET /review/appeals.json` and `GET /review/appeals/:id.json` in their request specs (plan.md "Performance Goals").
- [X] T170 Run the full identity-leak spec `spec/integration/dsa_appeals_identity_leak_spec.rb` and the route-table spec `spec/requests/dsa_appeal_mode_route_table_spec.rb`. Classify any route added during implementation and fix any leak (SC-006, SC-007).
- [X] T171 Run `bin/lint --fix` on all changed files (Ruby, JS/GJS, SCSS, YAML) and fix the remaining offences, including `pnpm lint:types` for `frontend/discourse/app/models/user.ts` and `frontend/discourse/app/models/topic.ts`.
- [X] T172 Run the automated checks and manual scenarios 1–10 in `specs/001-moderation-appeals/quickstart.md` and record any deviation as a follow-up task in this file.

---

## Dependencies and execution order

### Phase dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks every story.** T006–T013 come before T015. T014 depends on T006 and T007. Models (T016–T023) depend on T015. T026 depends on T016 and T025. T027 depends on T026. T028 and T029 depend on T027 and T018.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on US1, because it needs filed cases, the party serializers and the review route skeleton.
- **US3 (Phase 5)**: Depends on US2 (it extends `can_decide_dsa_appeal?` and the reviewer case page). Its routing part (T094) only needs US1.
- **US4 (Phase 6)**: Depends on US1 (case pages and My appeals). It does not depend on US2 or US3, but a full overturn test of a suspension needs US2.
- **US5 (Phase 7)**: Depends on US1. The no-action outcome (T136) depends on US2 (T083).
- **US6 (Phase 8)**: Depends on US5 (verification, join, grants).
- **US7 (Phase 9)**: Depends on US1 (FileAppeal/PostMessage). It runs separately from US2–US6.
- **US8 (Phase 10)**: The register, CSV and dashboard (T157–T161) depend only on Foundational plus decided cases from US2. The case file (T162–T163) depends on US1. The admin link (T164) depends on T061.
- **Polish (Phase 11)**: Depends on every story you plan to ship.

### User story dependency graph

```text
Setup → Foundational ─┬─► US1 ─┬─► US2 ─► US3
                      │        │     └──────────┐
                      │        ├─► US4           │
                      │        ├─► US5 ◄─(T136 needs US2)
                      │        │     └─► US6
                      │        └─► US7
                      └─► US8 (register/CSV/report need decided cases from US2; case file needs US1)
                                                    ↓
                                                 Polish
```

### Within each user story

- Write the tests first and confirm they fail before implementing.
- Models come before services, services before controllers and serializers, and those before the frontend routes and templates.
- Shared files (`config/routes.rb`, `app/serializers/dsa_appeal_case_serializer.rb`, `lib/dsa/appeal_actor.rb`, `lib/guardian/dsa_appeal_guardian.rb`, `app/templates/appeals/case.gjs`) are edited by several stories in sequence. Those edits are never marked [P] against each other.

### Parallel opportunities

- Setup: T002–T005 together, after T001.
- Foundational: migrations T007–T013 together (after T006); models T016, T017, T019–T024 together; libraries T025, T031–T034 and T036 together; tests T037–T042 together.
- In each story, every test task marked [P] runs together, and so do the [P] implementation tasks (serializers, components, type updates).
- After US1, the US4, US5 and US7 tracks can run in parallel with different developers. After US2, US3 and US8 can join.

---

## Parallel example: User Story 1

```bash
# All US1 tests together:
Task: "T043 spec/lib/dsa/appeal_instructions_spec.rb"
Task: "T044 spec/services/dsa/appeals/file_appeal_spec.rb"
Task: "T045 spec/services/dsa/appeals/post_message_spec.rb"
Task: "T046 spec/requests/dsa_appeals_controller_spec.rb"
Task: "T047 spec/requests/dsa_appeal_messages_controller_spec.rb + uploads"
Task: "T048 spec/integration/dsa_appeals_identity_leak_spec.rb"
Task: "T049 spec/requests/review_appeals_controller_spec.rb (index)"
Task: "T050 spec/system/dsa_appeals/file_appeal_spec.rb + page objects"
Task: "T051 QUnit decision-panel/thread tests"

# Independent implementation pieces together:
Task: "T056 party serializers"
Task: "T062 CurrentUserSerializer + user.ts Fields + type test"
Task: "T063 Ember routes"
Task: "T064 decision-panel / case-status / message / thread components"
Task: "T067 Review → Appeals tab"
Task: "T068 dsa-appeal notification type"
```

## Parallel example: User Story 2

```bash
Task: "T069 decide_spec"  Task: "T070 apply_outcome_spec"  Task: "T071 job specs"
Task: "T076 Dsa::AppealNote"  Task: "T078 PickUp"  Task: "T079 AddNote"  Task: "T081 OutcomeScope"  Task: "T085 ReviewDsaAppealSerializer"
```

## Parallel example: User Story 4

```bash
Task: "T100 route-table spec"  Task: "T101 appeal mode specs"  Task: "T102 sign-in branch specs"
Task: "T105 Dsa::AppealSession"  Task: "T112 dsa-appeal-mode service + layout component"
```

## Parallel example: User Story 5

```bash
Task: "T115 close notice spec"  Task: "T116 verification/join specs"  Task: "T117 access controller spec"  Task: "T118 digest/mailer specs"
Task: "T122 Notice extension"  Task: "T127 No action modal"  Task: "T128 Dsa::AppealAccessGrant"
```

## Parallel example: User Story 8

```bash
Task: "T152 register query spec"  Task: "T153 register/CSV specs"  Task: "T154 report spec"  Task: "T155 case file spec"
Task: "T159 register frontend"  Task: "T160 CSV export"  Task: "T161 dashboard report"
```

---

## Implementation strategy

### MVP first (User Stories 1 and 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1). Stop and validate: a member can file and reviewers see the case.
3. Complete Phase 4 (US2). Stop and validate: reviewers decide and outcomes apply. This is the smallest release that resolves appeals; spec.md says "Together with Story 1 it is the minimum viable product".
4. Complete Phase 5 (US3) before any partner beta, because independent review is a legal requirement (G5).

### Incremental delivery

1. Foundation → US1 → US2 → US3: all P1 stories, ready for the partner beta.
2. US4 (appeal mode). Ship only with T100 green.
3. US5 → US6 (accountless parties).
4. US7 (evidence cards) and US8 (transparency) in either order.
5. Polish (Phase 11) before GA.

### Parallel team strategy

1. The whole team completes Setup and Foundational.
2. Developer A: US1 → US2 → US3. Once US1 is merged, Developer B takes US4, Developer C takes US5 → US6, and Developer D takes US7.
3. US8 starts once US2 is merged. Polish comes last.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- The [Story] label ties each task to a spec.md user story for traceability.
- Decisions taken while generating tasks (no stakeholder available):
  - Tests are included (see the header).
  - Decision recording, the access code, eligibility, the author presenter and the guardians are Foundational because every story uses them.
  - Basic routing (appeals group, then admins) ships with US1 so filed cases are routable; category routing is in US3.
  - Staff-only decide authority ships with US2; category-moderator authority is in US3.
  - Email verification, join and grants are in US5, the first story that needs them; US6 adds the entry page, removal and rotation.
  - The snapshot backfill job is enqueued through a onceoff job.
  - The admin problem check (FR-003) is in Polish because no story depends on it.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.
- Decisions taken during implementation (no stakeholder available):
  - T026/T028: `Dsa::DecisionContext.open(appealable:)` takes whether the reviewable supports appeals instead of a decision type. Decision-message callers pass the type their message is about to `Dsa::AppealInstructions.message_options(decision_type:)`. `Reviewable#dsa_decision_type` derives the type generically from the statement attributes, so only `ReviewableQueuedPost` and the two chat reviewables override it; the other reviewables need no override.
  - T026: a reference that was shown in a decision message is never released back to the counter, even if the action then fails. This leaves a gap in the numbering instead of risking two decisions with the same reference.
  - T030: the one-off job is `Jobs::DsaEnqueueDecisionSnapshotBackfill` (`app/jobs/onceoff/dsa_enqueue_decision_snapshot_backfill.rb`), because a one-off job with the same name as the regular job collides in Zeitwerk.
  - T080: team replies use a separate service, `Dsa::Appeals::PostTeamMessage`, rather than a branch in `PostMessage`. Party and team posting have different policies and notification targets.
  - Extra classes beyond the task list: `Dsa::Appeals::MarkOutcomeHandled` (service behind `mark_handled`), `Jobs::DsaAppealOutcomeEmail`, `Jobs::DsaAppealVerification` and `Jobs::DsaNoticeOutcome` (email delivery), `DsaAppealModeLogin` (controller concern shared by the session and OAuth controllers) and `Dsa::AppealMode::StartSession`, which creates the session row. The controller sets the cookie through `Dsa::AppealMode.write_cookie`.
  - Pending party uploads are tracked by an `UploadReference` that targets the party until a message claims them.
  - Outcome report: record-only types (`post_rejected`, `account_deleted`) record `outcome_recorded` as applied. An outcome with skipped actions is `partially_applied`.
  - A `no_action` decision has no `target_user_id`. The appellant is the notice submitter, and the reported content's author is not an affected member.
  - `POST /appeals/:reference/access/verify` accepts `verification_code` (contract) and also `code`.
  - Appeal-mode sign-in is also offered from the email login-code flow (`login_with_login_code`), not just from the four flows named in T109.
  - The register lists every decision with a reference, of any decision type, so chat-message decisions appear as well (edge case "Chat-message decisions").
  - `db/structure.sql` was updated by splicing in only the new DSA objects from a test-database dump. A full re-dump would also have rewritten unrelated tables, because the local PostgreSQL version differs.
  - T063: Ember cannot nest `/my-appeals` under the `appeals` route, so the My appeals page is the top-level route `my-appeals` rather than `appeals.mine`. Appeal mode allows `my-appeals` and `appeals.*`.
  - T065: without a signed-in user (accountless parties and appeal mode) the reply form uses a plain text area instead of `DEditor`, because the editor needs a current user. Drafts for these parties stay in `localStorage` (research R14).
  - T127: the "No action" modal gets the classification options from `topic.dsa_notice.classification`, which uses the same `DsaClassificationSerializer` as the review queue.
  - `Reviewable#dsa_restriction_snapshot` reads fresh copies of the post and user. Reloading the shared objects would reset associations that the action's after-commit notices still use: a removal notice for a first post would link to `/404`.

## Follow-up tasks (from T172)

- [ ] T173 Page through the reviewer appeals queue: `frontend/discourse/app/templates/review/appeals.gjs` shows only the first page because it does not follow `meta.load_more` from `GET /review/appeals.json`.
- [ ] T174 Run manual scenarios 1–10 in `specs/001-moderation-appeals/quickstart.md` on a development instance with mail preview. In this environment they were covered by the system specs in `spec/system/dsa_appeals/` and the request specs only; no manual browser session was run.
- [ ] T175 `spec/models/report_spec.rb` has 18 failures in the shared test environment. They fail the same way on the unmodified base commit (leftover request counters), so they are not caused by this feature, but they should be checked on CI.

