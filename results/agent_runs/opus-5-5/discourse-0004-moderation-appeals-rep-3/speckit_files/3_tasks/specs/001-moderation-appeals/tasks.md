---

description: "Task list for Moderation Appeals (001-moderation-appeals)"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/http-api.md, contracts/ui-and-messages.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the plan makes tests a gate (plan.md Constitution Check G13), research.md R20 defines the test strategy, and quickstart.md lists the spec files that must pass. The tests below are those files. Within each story, write the tests first and make sure they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US9 from spec.md)
- Every task names exact file paths. Paths are relative to the repository root (Discourse core monolith, see plan.md "Project Structure").

## Conventions used in this file

- **Data-model citations** take the form `data-model.md` `Entity.field` (for example `data-model.md` `Dsa::AppealCase.status`). data-model.md is the canonical source for column types, nullability, enum values, lengths, indexes and validation rules. Tasks cite fields and do not repeat those constraints. Where a task adds to or narrows a canonical rule, it says so.
- **Generating migrations**: use `bin/rails g migration` (pre-deploy) and `bin/rails g post_migration` (post-deploy), and load `.skills/discourse-migration` before writing any of them. Timestamps in file names below are shown as `<ts>`.
- **Services**: every write goes through a `Service::Base` service (load `.skills/discourse-service-authoring`). Controllers only map `on_*` outcomes, like `app/controllers/dsa_notices_controller.rb`.
- **Specs**: load `.skills/discourse-writing-rspec-tests` for RSpec and `.skills/discourse-writing-js-tests` for QUnit. Load `.skills/discourse-frontend-conventions` for `.gjs` files and `.skills/discourse-site-settings` for settings.
- **Anonymity rule** (FR-035/FR-036, contracts/http-api.md "Party responses never contain"): every party-facing serializer, mailer, notification and file added below must not expose staff, flagger or other-party identity. US8 adds the tests that check all of them.
- **Decisions taken while generating tasks** (nobody was available to answer):
  - Story phases follow spec priority. Within P1 the order is US1 → US8 → US2 → US3, as in plan.md "Phase overview". Within P2 it is US7 → US4 → US5 → US6, also as in the plan.
  - US1 builds the party flow for the signed-in affected member only. Grant cookies, the key/email/code flow and accountless parties start in US4.
  - Basic routing (everything goes to the appeals group) ships with US1. US7 adds category routing, conflicts of interest and reassignment.
  - The "no action" branch of `ApplyOutcome` ships with US4, because no-action cases exist only from US4.
  - Email to accountless parties (outcome, digest, access code) ships with US4. US2 only sends in-site notifications, since before US4 every party has an account.
  - The account-deleted email and joining as the affected party of a deleted account ship with US5, which owns the key + email path for people who are not notice submitters.
  - The NOT NULL migration from research R18 is in the Polish phase and is marked for the following release.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, strings and the stylesheet that every story needs.

- [ ] T001 Add the six appeal settings from research.md R17 (`dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_routing_enabled`, `dsa_appeal_window_days`, `dsa_appeals_register_enabled`, `dsa_out_of_court_dispute_bodies`) to the existing DSA block in `config/site_settings.yml`, with the types, defaults, `client` flags and min/max values R17 lists, and add their `site_settings.*` descriptions in sentence case to `config/locales/server.en.yml`
- [ ] T002 [P] Add a validator to `lib/site_settings/validations.rb` that refuses enabling `dsa_appeals_enabled` while `dsa_reporting_enabled` is off, with its error string in `config/locales/server.en.yml`, and cover it in `spec/lib/site_settings/validations_spec.rb`
- [ ] T003 [P] Add the client string namespace `js.dsa_appeals.*` (page titles, role labels "Affected member", "Notice submitter", "Representative", "Moderation team", status and outcome labels, error messages for `dsa_case_access_key_required`, `dsa_appeal_window_passed`, `dsa_case_decided`, `dsa_too_much_evidence`) and `js.review.appeals.title` to `config/locales/client.en.yml`, in sentence case and with placeholders instead of split strings
- [ ] T004 [P] Create `app/assets/stylesheets/common/dsa-appeals.scss` with the BEM block roots `.dsa-appeal-case`, `.dsa-appeal-evidence-card`, `.dsa-appeals-register` and `.appeal-mode`, and import it where the other `common/` stylesheets are imported

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, references, access keys, the decision context, decision messages, the case models and base access control. Every story depends on this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation

- [ ] T005 [P] Write `spec/models/dsa/case_reference_counter_spec.rb`: consecutive numbers per year, a new year restarts at 1, a rolled-back transaction leaves no gap, and two concurrent allocations never get the same number
- [ ] T006 [P] Extend `spec/models/dsa_statement_of_record_spec.rb`: `decision_kind_for` maps every payload row of the derivation table in data-model.md §1, `record!` uses the reference and key allocated by `Dsa::DecisionContext`, `record!` allocates them itself when no message asked, chat or other non-`Post`/`User` targets are not appealable, and the `appealable`, `within_window`, `for_affected_user` and `register_visible` scopes work
- [ ] T007 [P] Write `spec/models/dsa/decision_context_spec.rb`: lazy allocation, the pre-action snapshot, release of an allocation when `perform` records no statement, and closing in `ensure` after an exception
- [ ] T008 [P] Extend `spec/lib/dsa/appeal_instructions_spec.rb` (create it if missing): with appeals enabled and an open context it returns the case-instruction options of contracts/ui-and-messages.md; with appeals disabled, or for chat/non-appealable targets, it returns the existing email options unchanged (FR-003, FR-046)
- [ ] T009 [P] Write `spec/models/reviewable_dsa_appeal_messages_spec.rb`: hiding, removing, silencing and suspending from the review queue with appeals enabled sends messages that contain the same reference and access key as the recorded statement, a deadline 180 days out, an "Appeal this decision" link and no email line (US1.1)
- [ ] T010 [P] Write `spec/migrations/backfill_dsa_case_references_spec.rb` for the backfill in T019: consecutive per-year references ordered by `created_at, id`, a seeded counter, unique keys, kinds derived as in data-model.md §1, and `dsa_notices.target_post_id` resolved for `/t/<slug>/<id>/<n>` and `/p/<id>` URLs
- [ ] T011 [P] Write `spec/lib/dsa/appeals/internal_link_resolver_spec.rb`: relative links, links on the site's own hosts, topic links resolving to post 1, and external links resolving to nothing

### Schema

- [ ] T012 Generate a pre-deploy migration `db/migrate/<ts>_add_appeal_columns_to_dsa_statement_of_records.rb` that makes `reviewable_id` nullable and adds the nullable columns and indexes for `data-model.md` `DsaStatementOfRecord.reference`, `DsaStatementOfRecord.reference_year`, `DsaStatementOfRecord.reference_number`, `DsaStatementOfRecord.access_key`, `DsaStatementOfRecord.decision_kind`, `DsaStatementOfRecord.appealable`, `DsaStatementOfRecord.decided_at`, `DsaStatementOfRecord.decided_by_id`, `DsaStatementOfRecord.target_user_id`, `DsaStatementOfRecord.target_post_id`, `DsaStatementOfRecord.category_id`, `DsaStatementOfRecord.dsa_notice_id`, `DsaStatementOfRecord.content_snapshot`, `DsaStatementOfRecord.content_public_at_decision`, `DsaStatementOfRecord.affected_email_digest`, `DsaStatementOfRecord.restriction_started_at` and `DsaStatementOfRecord.restriction_ends_at`, plus the `dsa_notices` columns `data-model.md` `Dsa::Notice.target_post_id`, `Dsa::Notice.dsa_statement_of_record_id`, `Dsa::Notice.closed_at` and `Dsa::Notice.outcome_sent_at`. Columns that become NOT NULL after the backfill stay nullable here (research.md R18).
- [ ] T013 Generate a pre-deploy migration `db/migrate/<ts>_create_dsa_appeal_tables.rb` and in it create `dsa_case_reference_counters` (`data-model.md` `Dsa::CaseReferenceCounter.year`, `Dsa::CaseReferenceCounter.last_number`) and `dsa_appeal_cases` with its indexes (`data-model.md` `Dsa::AppealCase.dsa_statement_of_record_id`, `Dsa::AppealCase.topic_id`, `Dsa::AppealCase.status`, `Dsa::AppealCase.filed_at`, `Dsa::AppealCase.assigned_user_id`, `Dsa::AppealCase.decided_by_id`, `Dsa::AppealCase.decided_at`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.outcome_reason`, `Dsa::AppealCase.modified_ends_at`, `Dsa::AppealCase.outcome_status`, `Dsa::AppealCase.outcome_status_reason`, `Dsa::AppealCase.outcome_applied_at`)
- [ ] T014 In the same migration `db/migrate/<ts>_create_dsa_appeal_tables.rb`, create `dsa_appeal_case_parties` with its partial unique indexes (`data-model.md` `Dsa::AppealCaseParty.dsa_appeal_case_id`, `Dsa::AppealCaseParty.role`, `Dsa::AppealCaseParty.user_id`, `Dsa::AppealCaseParty.email`, `Dsa::AppealCaseParty.dsa_notice_id`, `Dsa::AppealCaseParty.locale`, `Dsa::AppealCaseParty.verified_at`, `Dsa::AppealCaseParty.removed_at`, `Dsa::AppealCaseParty.removed_by_party_id`, `Dsa::AppealCaseParty.last_digest_sent_at`, `Dsa::AppealCaseParty.last_read_post_number`), `dsa_appeal_case_access_grants` (`data-model.md` `Dsa::AppealCaseAccessGrant.dsa_appeal_case_party_id`, `Dsa::AppealCaseAccessGrant.token_digest`, `Dsa::AppealCaseAccessGrant.expires_at`, `Dsa::AppealCaseAccessGrant.last_used_at`, `Dsa::AppealCaseAccessGrant.created_at`) and `dsa_appeal_case_groups` (`data-model.md` `Dsa::AppealCaseGroup.dsa_appeal_case_id`, `Dsa::AppealCaseGroup.group_id`, `Dsa::AppealCaseGroup.role`)
- [ ] T015 In the same migration `db/migrate/<ts>_create_dsa_appeal_tables.rb`, create `dsa_appeal_case_posts` with its check constraint (`data-model.md` `Dsa::AppealCasePost.post_id`, `Dsa::AppealCasePost.dsa_appeal_case_id`, `Dsa::AppealCasePost.author_party_id`, `Dsa::AppealCasePost.author_reviewer_id`, `Dsa::AppealCasePost.kind`), `dsa_appeal_evidences` (`data-model.md` `Dsa::AppealEvidence.dsa_appeal_case_post_id`, `Dsa::AppealEvidence.url`, `Dsa::AppealEvidence.status`, `Dsa::AppealEvidence.linked_post_id`, `Dsa::AppealEvidence.linked_topic_id`, `Dsa::AppealEvidence.snapshot`, `Dsa::AppealEvidence.captured_at`) and `dsa_appeal_case_events` (`data-model.md` `Dsa::AppealCaseEvent.dsa_appeal_case_id`, `Dsa::AppealCaseEvent.event_type`, `Dsa::AppealCaseEvent.acting_user_id`, `Dsa::AppealCaseEvent.acting_party_id`, `Dsa::AppealCaseEvent.data`, `Dsa::AppealCaseEvent.party_visible`, `Dsa::AppealCaseEvent.created_at`)

### Models and core logic

- [ ] T016 [P] Create `app/models/dsa/case_reference_counter.rb` with `allocate!(year)` (the `INSERT … ON CONFLICT … RETURNING` statement of data-model.md §2) and `release!(year)`, using `data-model.md` `Dsa::CaseReferenceCounter.year` and `Dsa::CaseReferenceCounter.last_number`; add the reference formatter `DSA-%<year>d-%<number>06d` (research.md R2)
- [ ] T017 [P] Create `app/models/dsa/decision_context.rb` (non-AR, `ActiveSupport::IsolatedExecutionState`) per data-model.md §12: `open`/`current`/`close`, lazy `reference`/`access_key` allocation through `Dsa::CaseReferenceCounter`, and capture before the action of `data-model.md` `DsaStatementOfRecord.content_snapshot`, `DsaStatementOfRecord.content_public_at_decision` (checked with `Guardian.new(nil).can_see?`) and `DsaStatementOfRecord.affected_email_digest` (only when the action can delete the account). Generate keys with `SecureRandom.hex(10)` (research.md R3).
- [ ] T018 Update `app/models/dsa_statement_of_record.rb` (depends on T016, T017): the `decision_kind` enum and `decision_kind_for(payload)` for `data-model.md` `DsaStatementOfRecord.decision_kind`; the presence/format validations for `data-model.md` `DsaStatementOfRecord.reference`, `DsaStatementOfRecord.access_key` and `DsaStatementOfRecord.appealable`; `record!` taking the context's reference, key and snapshot (or allocating its own), setting `data-model.md` `DsaStatementOfRecord.decided_at`, `DsaStatementOfRecord.decided_by_id`, `DsaStatementOfRecord.target_user_id`, `DsaStatementOfRecord.target_post_id` and `DsaStatementOfRecord.category_id`, and reading `data-model.md` `DsaStatementOfRecord.restriction_started_at` and `DsaStatementOfRecord.restriction_ends_at` after the action; `belongs_to :reviewable, optional: true`; the scopes `appealable`, `within_window`, `for_affected_user`, `register_visible`; `appeal_deadline` (computed from `SiteSetting.dsa_appeal_window_days`, never stored); and `formatted_access_key` (`xxxx-xxxx-xxxx-xxxx-xxxx`) plus a `normalize_access_key` that ignores case, dashes and spaces
- [ ] T019 Generate a post-deploy migration `db/post_migrate/<ts>_backfill_dsa_case_references.rb` (pure SQL, no application code) that fills `data-model.md` `DsaStatementOfRecord.reference`, `DsaStatementOfRecord.reference_year`, `DsaStatementOfRecord.reference_number`, `DsaStatementOfRecord.access_key`, `DsaStatementOfRecord.decision_kind`, `DsaStatementOfRecord.appealable`, `DsaStatementOfRecord.decided_at`, `DsaStatementOfRecord.target_user_id`, `DsaStatementOfRecord.target_post_id` and `DsaStatementOfRecord.category_id` from `reviewables` as research.md R18 describes, seeds `dsa_case_reference_counters`, and fills `data-model.md` `Dsa::Notice.target_post_id` for simple URLs (FR-044)
- [ ] T020 Wrap `perform_<action>` in `Reviewable#perform` in `app/models/reviewable.rb` with `Dsa::DecisionContext` when `dsa_reporting_enabled` is on and the target is a `Post` or `User` (closing it in `ensure` and releasing an unused allocation), and pass `performed_by` through to `record!` as the decision-maker
- [ ] T021 [P] Create `app/models/dsa/appeal_case.rb` with the `status`, `outcome` and `outcome_status` enums (`data-model.md` `Dsa::AppealCase.status`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.outcome_status`), associations to the statement, topic, parties, groups, posts and events, `ensure_for!(statement)` that creates the case and its case-thread topic as a private message owned by `Discourse.system_user` with **no** `TopicAllowedUser`/`TopicAllowedGroup` rows (research.md R6), `deciding_groups`/`observer_groups`, and `moderation_team_label` ("<site title> moderation team" or "<Category> moderation team", contracts/http-api.md)
- [ ] T022 [P] Create `app/models/dsa/appeal_case_party.rb` with the `role` enum (`data-model.md` `Dsa::AppealCaseParty.role`), the scope `active` (`removed_at` null, `data-model.md` `Dsa::AppealCaseParty.removed_at`), presence of either `data-model.md` `Dsa::AppealCaseParty.user_id` or `Dsa::AppealCaseParty.email` (except the deleted-account affected party, which has an email and no user), and `role_label`
- [ ] T023 [P] Create `app/models/dsa/appeal_case_access_grant.rb` with `issue!(party)` (returns the raw 32-byte token, stores `data-model.md` `Dsa::AppealCaseAccessGrant.token_digest` and `Dsa::AppealCaseAccessGrant.expires_at`), `find_valid(token)` updating `data-model.md` `Dsa::AppealCaseAccessGrant.last_used_at`, and the scope `expired`
- [ ] T024 [P] Create `app/models/dsa/appeal_case_group.rb` with the `role` enum (`data-model.md` `Dsa::AppealCaseGroup.role`) and the uniqueness of `data-model.md` `Dsa::AppealCaseGroup.group_id` per case
- [ ] T025 [P] Create `app/models/dsa/appeal_case_post.rb` (primary key `post_id`) with the `kind` enum (`data-model.md` `Dsa::AppealCasePost.kind`) and a validation that mirrors the check on `data-model.md` `Dsa::AppealCasePost.author_party_id` / `Dsa::AppealCasePost.author_reviewer_id`
- [ ] T026 [P] Create `app/models/dsa/appeal_evidence.rb` with the `status` enum (`data-model.md` `Dsa::AppealEvidence.status`), the length limit on `data-model.md` `Dsa::AppealEvidence.url`, `data-model.md` `Dsa::AppealEvidence.snapshot` required only when captured, and `readonly?` once persisted (snapshot immutability, FR-017)
- [ ] T027 [P] Create `app/models/dsa/appeal_case_event.rb` with the `event_type` enum (`data-model.md` `Dsa::AppealCaseEvent.event_type`), a `log!(case, type, acting_user:, acting_party:, data:)` helper that sets `data-model.md` `Dsa::AppealCaseEvent.party_visible` from the list in data-model.md §9, and the scope `party_visible`
- [ ] T028 [P] Update `app/models/dsa/notice.rb`: `belongs_to :target_post` (`data-model.md` `Dsa::Notice.target_post_id`), `belongs_to :statement_of_record` (`data-model.md` `Dsa::Notice.dsa_statement_of_record_id`), `closed?` from `data-model.md` `Dsa::Notice.closed_at`, and the scope `open`
- [ ] T029 [P] Add `dsa_appeal_decided`, `dsa_appeal_outcome_applied` and `dsa_appeal_reassigned` to `UserHistory.actions` and `staff_actions` in `app/models/user_history.rb`, and `dsa_appeal_reply`, `dsa_appeal_decided` and `dsa_appeal_reviewer_alert` to `Notification.types` in `app/models/notification.rb`, using the next free ids after checking for plugin registrations (data-model.md §11)
- [ ] T030 [P] Create `lib/dsa/appeals/internal_link_resolver.rb`: resolve a URL to `(topic_id, post_number)` for relative links and the site's own hosts the way `TopicLink` does (`Discourse.route_for`), topic links to post 1 (research.md R9)
- [ ] T031 Update `app/services/dsa/submit_notice.rb` to resolve `data-model.md` `Dsa::Notice.target_post_id` from `content_url` with `Dsa::Appeals::InternalLinkResolver` (depends on T028, T030)

### Decision messages (FR-003, FR-046)

- [ ] T032 Add the case branch to `Dsa::AppealInstructions.message_options(statement: nil)` in `lib/dsa/appeal_instructions.rb` (depends on T017, T018), returning `body_suffix_key`, `reference`, `appeal_deadline`, `access_key` (grouped) and `appeal_url` (`/appeals/<reference>?key=<key>`) exactly as in contracts/ui-and-messages.md, and add `system_messages.moderation_appeal_case_instructions` to `config/locales/server.en.yml`
- [ ] T033 Pass the case options through every caller listed in contracts/ui-and-messages.md: `Post#hide!` in `app/models/post.rb`, `lib/post_destroyer.rb`, `app/services/user_silencer.rb`, `lib/reviewable_moderation_actions.rb`, `app/models/reviewable_queued_post.rb`, and the suspension email in `app/mailers/user_notifications.rb` (which resolves its statement from `user_history.reviewable_id` and the `user_suspended` kind) (depends on T032)

### Access control and fixtures

- [ ] T034 Create `lib/dsa/appeals/case_access.rb` with `Dsa::Appeals::CaseAccess.for(case, user:, grant_tokens: [])` returning `affected_member | notice_submitter | representative | reviewer_deciding | reviewer_observer | none` per contracts/http-api.md "Common rules": party access from an active party row with `user_id` (or a valid grant token), reviewer access from membership in the case's `dsa_appeal_case_groups` or admin, and a user who is both party and reviewer treated as party only
- [ ] T035 Create `lib/guardian/dsa_appeal_guardian.rb` (`can_view_dsa_appeal_case?`, `can_post_in_dsa_appeal_case?`, `can_review_dsa_appeal_case?`, `can_decide_dsa_appeal_case?`, `can_review_dsa_appeals?`) built on `CaseAccess`, and include it in `lib/guardian.rb`
- [ ] T036 [P] Create the fabricators `spec/fabricators/dsa_appeal_case_fabricator.rb`, `spec/fabricators/dsa_appeal_case_party_fabricator.rb`, `spec/fabricators/dsa_appeal_case_post_fabricator.rb` and `spec/fabricators/dsa_appeal_evidence_fabricator.rb`, and extend `spec/fabricators/dsa_statement_of_record_fabricator.rb` with a reference, an access key and one trait per decision kind
- [ ] T037 Add the shared appeals route scope to `config/routes.rb`: a reference constraint `/DSA-\d{4}-\d{6,}/` and an empty `Dsa::AppealsController` in `app/controllers/dsa/appeals_controller.rb` with a `before_action` that returns 404 when reporting or appeals are off, except for reads and decisions on cases that already exist (contracts/http-api.md intro)

**Checkpoint**: Decisions get references, keys and new decision messages; the case tables and models exist. User stories can start.

---

## Phase 3: User Story 1 - Affected member appeals a decision about their post or account (Priority: P1) 🎯 MVP

**Goal**: A signed-in affected member sees their decisions in My appeals, opens a case, files an appeal in the editor and talks with the moderation team in the case thread.

**Independent Test**: Hide a member's post from the review queue with appeals enabled, sign in as that member, open the case from the decision message, file an appeal with text and one forum link, and confirm the case is open with the appeal in the thread (the evidence card itself arrives with US6).

### Tests for User Story 1 ⚠️

- [ ] T038 [P] [US1] Write `spec/services/dsa/appeals/file_appeal_spec.rb`: 49 and 20,001 characters are refused, 11 evidence items are refused, an appeal past the window is refused with `dsa_appeal_window_passed`, a valid appeal opens the case (`awaiting_appeal` → `open`, `filed_at` set, `filed` event), a restriction that has already ended but is inside the window can still be appealed, and a decision can only have one case
- [ ] T039 [P] [US1] Write `spec/services/dsa/appeals/create_case_post_spec.rb`: replies of 1–20,000 characters, refused once the case is decided (`dsa_case_decided`), accepted for a silenced member (FR-023), rate limits of 6/minute and 60/day, and no `PostAlerter` mention or watching notifications from case posts
- [ ] T040 [P] [US1] Write `spec/requests/dsa/appeals_controller_spec.rb` for `GET /appeals/mine.json` (three decisions → three rows; expired restriction still listed; past-window decisions without a case not appealable), `GET /appeals/:reference.json` (Decision panel fields, `not_yet_classified` rule, no decision-maker), `POST /appeals/:reference/posts` (201 with `PartyPost`, 422 errors) and the 403 `dsa_case_access_key_required` body for another member's case and for an unknown reference
- [ ] T041 [P] [US1] Write the system spec `spec/system/dsa_appeals_spec.rb` with the page object `spec/system/page_objects/pages/dsa_appeal_case.rb`: open the decision PM, follow "Appeal this decision", see the Decision panel, get refused with too short a text, file a valid appeal, and see it in the thread
- [ ] T042 [P] [US1] Write QUnit tests `frontend/discourse/tests/integration/components/dsa-appeal/decision-panel-test.gjs` (kind, rule or "Not yet classified", facts, date, account, content and deadline; no decision-maker) and `frontend/discourse/tests/integration/components/dsa-appeal/editor-test.gjs` (character and evidence counters)

### Implementation for User Story 1

- [ ] T043 [P] [US1] Create `app/services/dsa/appeals/route_case.rb` in its basic form: write a deciding `Dsa::AppealCaseGroup` row for `SiteSetting.dsa_appeals_group`, falling back to staff when the group is missing or empty (research.md R17). US7 adds category routing and assignment.
- [ ] T044 [US1] Create `app/services/dsa/appeals/create_case_post.rb`: contract `raw` 1–20,000 characters and `upload_ids`; policy that the case is not `decided`; per-party rate limits (research.md R11); at most 10 evidence items counted from the cooked result (uploads + external links + same-site links, research.md R9, FR-014); create the post with `PostCreator` (`skip_guardian: true`, never `NewPostManager`) as the member, or as `Discourse.system_user` when no account is given; cook without same-site oneboxes and without mention/`PostAlerter` notifications (research.md R6); write the `Dsa::AppealCasePost` row with `data-model.md` `Dsa::AppealCasePost.author_party_id` and `Dsa::AppealCasePost.kind`; enqueue `Jobs::NotifyDsaAppealParties`
- [ ] T045 [US1] Create `app/services/dsa/appeals/file_appeal.rb` (depends on T043, T044): narrows the `raw` contract to 50–20,000 characters for the appeal; requires the statement to be appealable and within its window; calls `Dsa::AppealCase.ensure_for!`, adds the signed-in affected member as an `affected_member` party, creates the post with kind `appeal` through `CreateCasePost`, sets `data-model.md` `Dsa::AppealCase.status` to `open` and `Dsa::AppealCase.filed_at`, calls `RouteCase`, and logs `filed`/`party_joined` events
- [ ] T046 [P] [US1] Create `app/serializers/dsa/appeals/party_post_serializer.rb`: only the whitelisted `PartyPost` fields of contracts/http-api.md, author `{kind, role, label, is_viewer}` from `Dsa::AppealCasePost` (party role label, moderation team label, or system), and never `user_id`, `username`, `name` or `avatar_template`
- [ ] T047 [P] [US1] Create `app/serializers/dsa/appeals/party_case_serializer.rb` with the party case payload of contracts/http-api.md: the Decision panel from `data-model.md` `DsaStatementOfRecord.content_snapshot` (or the live post with `captured_at_decision: false` for backfilled rows, research.md R18), `account` and `content.available` gated by viewer role and `data-model.md` `DsaStatementOfRecord.content_public_at_decision`, `community_rule_status`, `can_file`, `can_post`, `access_key`, `out_of_court_bodies` and preloaded `posts`; never `decided_by_id` or `assigned_user_id`
- [ ] T048 [US1] Implement `mine`, `show` and `posts` in `app/controllers/dsa/appeals_controller.rb` and add `GET /appeals`, `GET /appeals/mine`, `GET /appeals/:reference` and `POST /appeals/:reference/posts` to `config/routes.rb` (`requires_login` for `mine`); `show` returns the party payload, or the fixed 403 `dsa_case_access_key_required` body when `CaseAccess` gives `none`; `mine` lists the member's decisions within their window or with a case, newest first, with an `includes` to avoid N+1
- [ ] T049 [US1] Add `POST /appeals/:reference/uploads` to `app/controllers/dsa/appeals_controller.rb` and `config/routes.rb` for signed-in parties, creating uploads with `UploadCreator` under the site's upload rules and returning the upload JSON without `user_id` (FR-018)
- [ ] T050 [US1] Let case-thread uploads pass secure-upload checks: in `lib/guardian/upload_guardian.rb` (and `lib/upload_security.rb` if needed), defer to `Dsa::Appeals::CaseAccess` when the upload's post is in a case topic (research.md R6)
- [ ] T051 [P] [US1] Create `app/jobs/regular/notify_dsa_appeal_parties.rb`: on a new case post, send `dsa_appeal_reply` notifications to party members with an account (not the author) and to the case's deciding and observer reviewers, with `data` holding only `reference` and `display_name` (contracts/ui-and-messages.md "Notifications")
- [ ] T052 [P] [US1] Add the client notification renderer `frontend/discourse/app/lib/notification-types/dsa-appeal-reply.js` linking to `/appeals/:reference` for parties and `/review/appeals/:reference` for reviewers, and register it where the other notification types are registered
- [ ] T053 [P] [US1] Create `frontend/discourse/app/lib/dsa-appeals/ajax.js` (calls to the party endpoints) and `frontend/discourse/app/lib/dsa-appeals/case-state.js` (a tracked class holding the case, posts and status) per research.md R19
- [ ] T054 [US1] Add the `appeals` and `appeals.case` routes (`/appeals`, `/appeals/:reference`) to `frontend/discourse/app/routes/app-route-map.js` and create `frontend/discourse/app/routes/appeals.js`, `frontend/discourse/app/routes/appeals/index.js` and `frontend/discourse/app/routes/appeals/case.js`
- [ ] T055 [P] [US1] Create `frontend/discourse/app/components/dsa-appeal/decision-panel.gjs` from the ui-kit primitives, showing the server-sanitized cooked snapshot and a "captured after the decision" note when `captured_at_decision` is false
- [ ] T056 [P] [US1] Create `frontend/discourse/app/components/dsa-appeal/thread.gjs` showing each post's author label and cooked HTML
- [ ] T057 [P] [US1] Create `frontend/discourse/app/components/dsa-appeal/editor.gjs` with `DEditor`, the upload pipeline, the draft key `dsa-appeal-<case_id>` (research.md R7), a live character counter (50–20,000 for the appeal, 1–20,000 for replies) and an evidence counter (≤10)
- [ ] T058 [US1] Create `frontend/discourse/app/templates/appeals/index.gjs` (My appeals list with reference, type, date, status and an **Appeal** action while appealable) and `frontend/discourse/app/templates/appeals/case.gjs` (Decision panel, status, deadline, thread, editor while `can_post`, out-of-court bodies section only when non-empty), styled in `app/assets/stylesheets/common/dsa-appeals.scss`
- [ ] T059 [US1] Make sure `DraftsController` accepts the `dsa-appeal-<case_id>` draft key for the case's own parties in `app/controllers/drafts_controller.rb` (or `app/models/draft.rb` if keys are validated there)

**Checkpoint**: The affected member can file and follow an appeal. This is the MVP.

---

## Phase 4: User Story 8 - Moderators stay anonymous to parties (Priority: P1)

**Goal**: No party-facing surface reveals the decision-maker, reviewers or flaggers; parties see each other only by role; parties can download an anonymized case file.

**Independent Test**: As a reviewer, reply in a case thread and decide it; as a party, inspect the case page, the JSON, the notification, the email and the case file, and confirm no staff username, name, avatar, profile link or id appears.

### Tests for User Story 8 ⚠️

- [ ] T060 [P] [US8] Write `spec/lib/dsa/appeals/anonymize_cooked_spec.rb`: quote headers (`aside.quote` `data-username`, avatar `img`, title link) and `a.mention`/`a.mention-group` become neutral labels; other HTML is unchanged
- [ ] T061 [P] [US8] Write `spec/requests/dsa/appeal_anonymity_spec.rb`: the matrix of research.md R20 for `/appeals/:reference.json`, `/appeals/mine.json`, the case file and party notifications, asserting that no reviewer or decision-maker `id`, `username`, `name` or avatar path and no flagger identity appears (SC-006); later stories extend it in T160
- [ ] T062 [P] [US8] Add case-file examples to `spec/requests/dsa/appeals_controller_spec.rb`: `GET /appeals/:reference/case-file` returns an HTML attachment named `<reference>.html` with the Decision panel, party-visible events and the thread, and without reviewable notes, flaggers or other parties' emails (US8.3)
- [ ] T063 [P] [US8] Write `frontend/discourse/tests/integration/components/dsa-appeal/parties-test.gjs`: parties are shown by role label only

### Implementation for User Story 8

- [ ] T064 [P] [US8] Create `lib/dsa/appeals/anonymize_cooked.rb` (Nokogiri rewrite of quote headers and mentions, research.md R6) and apply it in `app/serializers/dsa/appeals/party_post_serializer.rb`
- [ ] T065 [P] [US8] Add `parties` to `app/serializers/dsa/appeals/party_case_serializer.rb`: `{id, role, is_viewer, removable}` from `data-model.md` `Dsa::AppealCaseParty.role`, never `data-model.md` `Dsa::AppealCaseParty.email` or `Dsa::AppealCaseParty.user_id` of other parties (FR-036)
- [ ] T066 [US8] Create `lib/dsa/appeals/case_file_builder.rb` with a party renderer (Decision panel, events where `data-model.md` `Dsa::AppealCaseEvent.party_visible` is true, anonymized thread, evidence) and the view `app/views/dsa/appeals/case_file.html.erb` as a self-contained HTML file (research.md R15)
- [ ] T067 [US8] Add `GET /appeals/:reference/case-file` to `app/controllers/dsa/appeals_controller.rb` and `config/routes.rb`, served as `text/html` with `Content-Disposition: attachment` to every party, including after the decision
- [ ] T068 [P] [US8] Create `frontend/discourse/app/components/dsa-appeal/parties.gjs` (role labels) and add it and a "Download case file" link to `frontend/discourse/app/templates/appeals/case.gjs`
- [ ] T069 [US8] Make sure case topics never reach standard surfaces that would show identity: exclude case topics from search indexing, user activity streams and topic/post routes for non-admins in `app/models/dsa/appeal_case.rb` hooks and the matching places (`lib/search.rb`, `app/models/user_action.rb`), and check that `Topic`/`Post` JSON for a case topic is refused to everyone but admins (research.md R6 "Known limitation")

**Checkpoint**: Party surfaces are anonymous and the case file can be downloaded.

---

## Phase 5: User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: Reviewers see cases in an **Appeals** tab, read the timeline, reply as the moderation team, decide Uphold/Overturn/Modify with a reason, and the system applies the outcome with retries.

**Independent Test**: With an open case against a suspension, sign in as an eligible reviewer, Overturn with a reason, and confirm the member is unsuspended, the case shows "Outcome applied", parties are notified and the staff log records the decision.

### Tests for User Story 2 ⚠️

- [ ] T070 [P] [US2] Write `spec/services/dsa/appeals/decide_case_spec.rb`: a missing or too-short reason is refused, outcomes not offered for the kind are refused (hidden/deleted/no action have no Modify), Modify dates outside `(now, current end)` are refused, deciding twice is refused, a concurrent decision gets a conflict, `dsa_appeal_decided` is logged, and the apply job is enqueued
- [ ] T071 [P] [US2] Write `spec/services/dsa/appeals/apply_outcome_spec.rb`: one example per row of the FR-029 table except "no action" (unhide, recover, recover and hide, unsilence, new silence end, unsuspend, new suspension end, deleted account recorded); already unrestricted → `already_unrestricted`; a restriction from a later decision → `needs_manual_resolution`; a permanently deleted post → `not_applicable` with a reason; idempotency; acting as the system user; `dsa_appeal_outcome_applied` logged
- [ ] T072 [P] [US2] Write `spec/jobs/apply_dsa_appeal_outcome_spec.rb` and `spec/jobs/retry_dsa_appeal_outcomes_spec.rb`: retries while younger than 24 hours, then `failed` with a `dsa_appeal_reviewer_alert`
- [ ] T073 [P] [US2] Write `spec/requests/dsa/appeal_reviews_controller_spec.rb`: index filters (`status`, `decision_kind`, `age`, `assigned`), show with timeline, routing, `available_outcomes` and `modify_bounds`, reviewer posts stored as the system user, decide 200/403/409/422, and non-reviewers refused
- [ ] T074 [P] [US2] Write the system spec `spec/system/dsa_appeal_review_spec.rb` with the page object `spec/system/page_objects/pages/dsa_appeal_review.rb`: open the Appeals tab, filter, open a case, reply, Overturn with a reason, and see "Outcome applied"
- [ ] T075 [P] [US2] Write `frontend/discourse/tests/integration/components/dsa-appeal/decide-form-test.gjs`: only offered outcomes are shown, the reason is required, and the Modify date is bounded

### Implementation for User Story 2

- [ ] T076 [P] [US2] Add `log_dsa_appeal_decided`, `log_dsa_appeal_outcome_applied` and `log_dsa_appeal_reassigned` to `app/services/staff_action_logger.rb` with the `details` of contracts/ui-and-messages.md "Staff action log" (FR-043)
- [ ] T077 [P] [US2] Create `lib/dsa/appeals/case_timeline.rb`: merge `Dsa::AppealCaseEvent` rows, the reviewable's `reviewable_scores`, `reviewable_histories` (with actor), `reviewable_notes` and the statement, ordered by time (FR-034), with preloading
- [ ] T078 [P] [US2] Create `app/serializers/dsa/appeals/reviewer_case_list_serializer.rb` (row of contracts/http-api.md `GET /review/appeals.json`) and `app/serializers/dsa/appeals/reviewer_case_serializer.rb` (party payload plus `timeline`, `assigned_to`, `routing`, `available_outcomes`, `modify_bounds` and real post authors)
- [ ] T079 [US2] Create `app/services/dsa/appeals/create_reviewer_post.rb`: post as `Discourse.system_user` with `data-model.md` `Dsa::AppealCasePost.author_reviewer_id` set, allowed for deciding and observer reviewers while the case is not decided, move `data-model.md` `Dsa::AppealCase.status` from `open` to `under_review` when the assignee posts, and enqueue `Jobs::NotifyDsaAppealParties`
- [ ] T080 [US2] Create `app/services/dsa/appeals/decide_case.rb`: contract `outcome`, `reason` and `modified_ends_at` (`data-model.md` `Dsa::AppealCase.outcome`, `Dsa::AppealCase.outcome_reason`, `Dsa::AppealCase.modified_ends_at`); policies: deciding reviewer, offered outcome per kind, Modify bounds and the reversing-action guardian check of research.md R12 (FR-027); lock the case row; set `data-model.md` `Dsa::AppealCase.status` to `decided`, `Dsa::AppealCase.decided_by_id`, `Dsa::AppealCase.decided_at` and `Dsa::AppealCase.outcome_status` (`pending`); post an `outcome` case post with the reason; log the event and the staff action; enqueue the apply job and the outcome notifications after commit
- [ ] T081 [US2] Create `app/services/dsa/appeals/apply_outcome.rb` per research.md R13 and the FR-029 table (except "no action", added in T135): act as `Discourse.system_user`; compare the current restriction with `data-model.md` `DsaStatementOfRecord.restriction_started_at` and `DsaStatementOfRecord.restriction_ends_at` to touch only this decision's restriction (FR-030); set `data-model.md` `Dsa::AppealCase.outcome_status`, `Dsa::AppealCase.outcome_status_reason` and `Dsa::AppealCase.outcome_applied_at`; log the event and `dsa_appeal_outcome_applied`; alert reviewers on `needs_manual_resolution`
- [ ] T082 [P] [US2] Create `app/jobs/regular/apply_dsa_appeal_outcome.rb` (idempotent, keyed on `outcome_status`) and `app/jobs/scheduled/retry_dsa_appeal_outcomes.rb` (every 15 minutes; re-enqueue `pending` outcomes younger than 24 hours; mark older ones `failed` and send `dsa_appeal_reviewer_alert` to the routed reviewers and the appeals group, FR-031)
- [ ] T083 [US2] Send outcome notifications: `dsa_appeal_decided` to party members with an account, with `data` holding only `reference`, `outcome` and the moderation team label, and the text "Your appeal was successful" for overturns; for `user_deleted` overturns, tell the person they may register again. Put this in `app/jobs/regular/notify_dsa_appeal_parties.rb` (FR-032).
- [ ] T084 [US2] Create `app/controllers/dsa/appeal_reviews_controller.rb` with `index`, `show`, `posts` and `decide`, and add `GET /review/appeals`, `GET /review/appeals/:reference`, `POST /review/appeals/:reference/posts` and `PUT /review/appeals/:reference/decide` to `config/routes.rb`; reviewer access comes from `Guardian#can_review_dsa_appeal_case?`/`#can_decide_dsa_appeal_case?`
- [ ] T085 [US2] Add `can_review_dsa_appeals` to `app/serializers/current_user_serializer.rb`, and update the current-user `Fields` interface in `frontend/discourse/app/models/user.ts` and its type test `frontend/discourse/type-tests/models/user-test.ts` in the same change (CLAUDE.md "Model types follow the server")
- [ ] T086 [P] [US2] Add the client notification renderers `frontend/discourse/app/lib/notification-types/dsa-appeal-decided.js` and `frontend/discourse/app/lib/notification-types/dsa-appeal-reviewer-alert.js`, and register them
- [ ] T087 [US2] Add `<DNavItem @label="review.appeals.title" @route="review.appeals" />` to `frontend/discourse/app/components/reviewable/nav.gjs`, shown when `currentUser.can_review_dsa_appeals`, and add the `review.appeals` and `review.appeal` routes to `frontend/discourse/app/routes/app-route-map.js`
- [ ] T088 [US2] Create `frontend/discourse/app/routes/review/appeals.js`, `frontend/discourse/app/routes/review/appeal.js`, `frontend/discourse/app/templates/review/appeals.gjs` (list with status, decision type, age and assignment filters) and `frontend/discourse/app/templates/review/appeal.gjs` (Decision panel, thread, timeline, reviewer reply editor, decide form, "Outcome applied"/pending/failed status)
- [ ] T089 [P] [US2] Create `frontend/discourse/app/components/dsa-appeal/decide-form.gjs` (FormKit: outcome radio of the offered outcomes only, required reason, Modify date within `modify_bounds`, confirmation dialog) and `frontend/discourse/app/components/dsa-appeal/timeline.gjs`
- [ ] T090 [US2] Make the case thread read-only for parties once decided: `can_post: false` in `app/serializers/dsa/appeals/party_case_serializer.rb` and the editor hidden in `frontend/discourse/app/templates/appeals/case.gjs` (US2.8)

**Checkpoint**: Appeals can be decided end to end, and outcomes apply themselves with retries.

---

## Phase 6: User Story 3 - Suspended member signs in to appeal (Priority: P1)

**Goal**: An eligible suspended member signs in with any method, lands in appeal mode, and the server refuses everything outside their own cases.

**Independent Test**: Suspend a member from a flag, sign in with a password, land on My appeals, file and reply, and confirm the server refuses every other page and action.

### Tests for User Story 3 ⚠️

- [ ] T091 [P] [US3] Write `spec/lib/dsa/appeals/appeal_mode_spec.rb`: `eligible?` is true for a suspended member with an open case or a decision within its window, false when appeals are off, false past the window with no open case, and true for an open case past the window
- [ ] T092 [P] [US3] Write `spec/requests/dsa/appeal_mode_spec.rb`: walk `Rails.application.routes` and assert every route outside `Dsa::Appeals::AppealModeAllowlist` returns 403 JSON (`error_type: "dsa_appeal_mode"`) or a redirect to `/appeals` for an appeal-mode session, plus explicit examples for `POST /posts`, a personal message, chat, `PUT /u/:username.json`, likes, flags and API key creation; API keys and user API keys still refuse suspended users
- [ ] T093 [P] [US3] Add appeal-mode sign-in examples to `spec/requests/session_controller_spec.rb` (password, passkey, email code; ineligible suspended members get the existing error, US3.2) and to `spec/requests/omniauth_callbacks_controller_spec.rb`
- [ ] T094 [P] [US3] Add cookie-session examples to `spec/lib/auth/default_current_user_provider_spec.rb`: an eligible suspended user is kept and flagged `discourse.dsa_appeal_mode`; an ineligible one is still refused
- [ ] T095 [P] [US3] Write `spec/jobs/dsa_appeal_mode_expiry_spec.rb`: logs out a member who is still suspended and no longer eligible; does nothing when the suspension ended
- [ ] T096 [P] [US3] Write the system spec `spec/system/dsa_appeal_mode_spec.rb`: sign in as a suspended member, land on `/appeals` with the appeals layout, visiting `/latest` redirects, file an appeal, and after an overturn the normal layout returns
- [ ] T097 [P] [US3] Write `frontend/discourse/tests/acceptance/dsa-appeal-mode-test.gjs`: with `dsa_appeal_mode` set, transitions to other routes redirect to `appeals`

### Implementation for User Story 3

- [ ] T098 [US3] Create `lib/dsa/appeals/appeal_mode.rb` with `eligible?(user)` (one indexed query, memoised per request) and `allow_sign_in?(user)` per research.md R8
- [ ] T099 [US3] Create `lib/dsa/appeals/appeal_mode_allowlist.rb` with the deny-by-default allowlist of research.md R8: case controllers, `SessionController#destroy`/`#current`/`#csrf`, notification index/read/totals, drafts only for `dsa-appeal-<own case id>`, `UploadsController#create` (types `composer`/`dsa_appeal`) and `#show`/`#show_secure`, and the static/asset controllers the app needs to boot; describe plugin denial by mechanism, not by name
- [ ] T100 [US3] In `lib/auth/default_current_user_provider.rb`, for cookie sessions only, keep a suspended `current_user` when `AppealMode.eligible?` holds and set `env["discourse.dsa_appeal_mode"] = true`; API keys and user API keys keep refusing suspended users
- [ ] T101 [US3] Add `before_action :enforce_dsa_appeal_mode` to `app/controllers/application_controller.rb`: when the env flag is set and the action is not allowlisted, return 403 JSON with `error_type: "dsa_appeal_mode"` or redirect HTML requests to `/appeals` (FR-021)
- [ ] T102 [US3] Allow eligible suspended members to sign in and return `"dsa_appeal_mode": true` in `SessionController#login_error_check`, `#passkey_login` and `#email_login` in `app/controllers/session_controller.rb`, in `app/controllers/users/omniauth_callbacks_controller.rb`, in `lib/auth/result.rb` and in `lib/auth/managed_authenticator.rb`
- [ ] T103 [US3] Add `dsa_appeal_mode` to `app/serializers/current_user_serializer.rb` and update `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts` in the same change
- [ ] T104 [US3] Create `app/jobs/regular/dsa_appeal_mode_expiry.rb` (calls `user.log_out!` when still suspended and no longer eligible, FR-022), scheduled at the window end when a suspension decision is recorded (`app/models/dsa_statement_of_record.rb`) and enqueued after a decision or applied outcome (`app/services/dsa/appeals/decide_case.rb`, `app/services/dsa/appeals/apply_outcome.rb`)
- [ ] T105 [P] [US3] Create `frontend/discourse/app/instance-initializers/dsa-appeal-mode.js`: when `currentUser.dsa_appeal_mode` is set, a `router.on("routeWillChange")` guard redirects every route other than `appeals`/`appeals.case` to `appeals`
- [ ] T106 [P] [US3] Create `frontend/discourse/app/components/dsa-appeal/appeal-mode-layout.gjs` (site logo, notifications, sign-out) and use it in `frontend/discourse/app/templates/application.gjs` instead of the site header and sidebar when in appeal mode, with the `.appeal-mode` body class
- [ ] T107 [US3] After a sign-in response with `dsa_appeal_mode: true`, send the client to `/appeals` in `frontend/discourse/app/services/login.js` and the other client sign-in success handlers that read the login response

**Checkpoint**: Suspended members can appeal, and the server enforces appeal mode.

---

## Phase 7: User Story 7 - Cases are routed to the right team and never decided by the decision-maker (Priority: P2)

**Goal**: Content decisions go to category moderation groups, account decisions to the appeals group (category groups observe), with conflict-of-interest exclusion and reassignment.

**Independent Test**: Hide a post in a category moderated by a group that includes the moderator, file an appeal, and confirm the case is routed to that group, assigned to someone else, and refused to the original moderator.

### Tests for User Story 7 ⚠️

- [ ] T108 [P] [US7] Extend `spec/services/dsa/appeals/route_case_spec.rb`: category routing on/off, a category without moderators, account decisions with observer groups, a conflicted decision-maker skipped in assignment, fallback to the appeals group when nobody else is eligible, the least-loaded assignee, and an admin alert when nobody is eligible
- [ ] T109 [P] [US7] Write `spec/services/dsa/appeals/reassign_case_spec.rb`: only admins and appeals-group members can reassign, the assignee must be eligible and not conflicted, and the reassignment is logged
- [ ] T110 [P] [US7] Write `spec/lib/dsa/appeals/case_access_spec.rb` and add request examples to `spec/requests/dsa/appeal_reviews_controller_spec.rb`: the decision-maker gets 403 on decide, a reviewer who is a party does not see the case in the Appeals tab, observers can read and post but not decide, and only an admin can overturn an account restriction of a staff member

### Implementation for User Story 7

- [ ] T111 [US7] Complete `app/services/dsa/appeals/route_case.rb` per research.md R12: content kinds to category moderating groups as deciding groups when both settings are on (using `data-model.md` `DsaStatementOfRecord.category_id`); account kinds and `other` to the appeals group with category groups as observers (`data-model.md` `Dsa::AppealCaseGroup.role`); the least-loaded eligible assignee (`data-model.md` `Dsa::AppealCase.assigned_user_id`); fallback to the appeals group; an `unassignable` `dsa_appeal_reviewer_alert` and an `assigned` event
- [ ] T112 [US7] Add conflicts of interest to `lib/dsa/appeals/case_access.rb`: `data-model.md` `DsaStatementOfRecord.decided_by_id`, every party with an account, the affected member, and for backfilled statements every user in the reviewable's `reviewable_histories`; conflicted users get no reviewer access (FR-026)
- [ ] T113 [US7] Exclude conflicted cases from `index` and refuse them in `show`/`decide` in `app/controllers/dsa/appeal_reviews_controller.rb` (US7.6) through the guardian
- [ ] T114 [US7] Create `app/services/dsa/appeals/reassign_case.rb` (log `dsa_appeal_reassigned` and a `reassigned` event) and add `PUT /review/appeals/:reference/assign` to `app/controllers/dsa/appeal_reviews_controller.rb` and `config/routes.rb` (FR-033)
- [ ] T115 [P] [US7] Add a reassign control (eligible reviewers only) to `frontend/discourse/app/templates/review/appeal.gjs`, and the routed team label in `frontend/discourse/app/templates/review/appeals.gjs`

**Checkpoint**: Routing, conflict rules and reassignment work.

---

## Phase 8: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: Notice handlers close notices with **No action**; submitters, with or without an account, open the case with the emailed link, verify their email with a code and file an appeal.

**Independent Test**: Submit a notice without an account, close it with **No action**, follow the outcome email link, verify the email, file an appeal, and confirm the submitter is a notice-submitter party.

### Tests for User Story 4 ⚠️

- [ ] T116 [P] [US4] Write `spec/services/dsa/close_notice_with_no_action_spec.rb` and add examples to `spec/requests/dsa_notices_controller_spec.rb` for `PUT /dsa/notices/:id/no-action` (200 with reference, 409 when already closed, refused for non-handlers)
- [ ] T117 [P] [US4] Write `spec/services/dsa/appeals/open_case_with_key_spec.rb`, `spec/services/dsa/appeals/request_access_code_spec.rb` and `spec/services/dsa/appeals/verify_access_code_spec.rb`: the same 403 for a wrong key and an unknown reference, rate limits (research.md R11), a refused token after 5 wrong codes, role resolution to notice submitter, a 30-day grant, and the locale taken from `Accept-Language`
- [ ] T118 [P] [US4] Add access-flow and accountless examples to `spec/requests/dsa/appeals_controller_spec.rb`: the access endpoints, a grant cookie that works within 30 days and not after, uploads for an accountless party, and the content author of a no-action case never seeing the case (US4.5)
- [ ] T119 [P] [US4] Write `spec/mailers/dsa_appeal_mailer_spec.rb` (access code, digest, outcome; signed by the moderation team, link back to the case) and add `outcome` examples to `spec/mailers/dsa_notice_mailer_spec.rb`
- [ ] T120 [P] [US4] Write `spec/jobs/dsa_appeal_digest_spec.rb` (at most one email per party per hour, only when there are unread posts) and `spec/jobs/clean_up_dsa_appeal_access_grants_spec.rb`
- [ ] T121 [P] [US4] Add the no-action overturn example to `spec/services/dsa/appeals/apply_outcome_spec.rb`: a system flag of type `illegal` with the appeal attached sends the content back to the review queue
- [ ] T122 [P] [US4] Add an accountless notice-submitter scenario to `spec/system/dsa_appeals_spec.rb`, and write `frontend/discourse/tests/integration/components/dsa-appeal/access-form-test.gjs`

### Implementation for User Story 4

- [ ] T123 [US4] Create `app/services/dsa/close_notice_with_no_action.rb`: record a `no_action` statement without a reviewable (`data-model.md` `DsaStatementOfRecord.dsa_notice_id`, `DsaStatementOfRecord.target_post_id` from `data-model.md` `Dsa::Notice.target_post_id`, `DsaStatementOfRecord.target_user_id` left null, payload as in research.md R5), set `data-model.md` `Dsa::Notice.dsa_statement_of_record_id` and `Dsa::Notice.closed_at`, refuse already closed notices, and enqueue `Jobs::DsaNoticeOutcome`
- [ ] T124 [US4] Add `no_action` to `app/controllers/dsa_notices_controller.rb` and `PUT /dsa/notices/:id/no-action` to `config/routes.rb` (notice group members or admins)
- [ ] T125 [US4] Add `dsa_notice: { id, closed, reference }` to `app/serializers/topic_view_serializer.rb` for notice-group members viewing a notice PM
- [ ] T126 [P] [US4] Create `frontend/discourse/app/components/dsa-notice-no-action-button.gjs` (a `DButton` with a confirm dialog that calls `PUT /dsa/notices/:id/no-action`) and render it in the topic footer of open notice PMs
- [ ] T127 [US4] When `DsaStatementOfRecord.record!` records a decision on a post, link every open notice whose `data-model.md` `Dsa::Notice.target_post_id` matches (set `data-model.md` `Dsa::Notice.dsa_statement_of_record_id`) and enqueue `Jobs::DsaNoticeOutcome`, in `app/models/dsa_statement_of_record.rb` (research.md R5)
- [ ] T128 [US4] Create `app/jobs/regular/dsa_notice_outcome.rb` and `DsaNoticeMailer#outcome` in `app/mailers/dsa_notice_mailer.rb` (reference, access key, deadline and case link; idempotent through `data-model.md` `Dsa::Notice.outcome_sent_at`), with its email template strings in `config/locales/server.en.yml`
- [ ] T129 [P] [US4] Create `lib/dsa/appeals/access_rate_limiter.rb` with the limits of research.md R11 (key attempts per IP and per reference, code requests per IP, per email and globally)
- [ ] T130 [US4] Create `app/services/dsa/appeals/open_case_with_key.rb` (constant-time compare with `ActiveSupport::SecurityUtils.secure_compare`, the same failure path for unknown references, the key held in server session state), `app/services/dsa/appeals/request_access_code.rb` (reuses `Dsa::NoticeVerification`, sends `DsaAppealMailer.access_code`) and `app/services/dsa/appeals/verify_access_code.rb` (resolves the role per research.md R10, creates or reuses the party with `data-model.md` `Dsa::AppealCaseParty.email`, `Dsa::AppealCaseParty.dsa_notice_id`, `Dsa::AppealCaseParty.locale` and `Dsa::AppealCaseParty.verified_at`, links `data-model.md` `Dsa::AppealCaseParty.user_id` when the signed-in member's confirmed email matches, issues a grant, logs `party_joined`); a no-action case never makes the content author a party (FR-007)
- [ ] T131 [US4] Add `access`, `access/request-code` and `access/verify-code` to `app/controllers/dsa/appeals_controller.rb` and `config/routes.rb`; keep the `_dsa_case_access` encrypted `httponly`, `same_site: :lax` cookie mapping references to grant tokens; pass the cookie's tokens to `CaseAccess`; let accountless parties post and upload as the system user; and render case pages and API errors in the party's stored locale (FR-039)
- [ ] T132 [P] [US4] Create `app/mailers/dsa_appeal_mailer.rb` with `access_code`, `digest` and `outcome`, sent in the party's stored locale, signed by the moderation team label, with strings in `config/locales/server.en.yml`
- [ ] T133 [US4] Send `DsaAppealMailer.outcome` to accountless parties from `app/jobs/regular/notify_dsa_appeal_parties.rb` when a case is decided (FR-032)
- [ ] T134 [P] [US4] Create `app/jobs/scheduled/dsa_appeal_digest.rb` (hourly, updates `data-model.md` `Dsa::AppealCaseParty.last_digest_sent_at` and reads `Dsa::AppealCaseParty.last_read_post_number`, FR-038) and `app/jobs/scheduled/clean_up_dsa_appeal_access_grants.rb` (daily purge of expired grants)
- [ ] T135 [US4] Add the "no action" overturn to `app/services/dsa/appeals/apply_outcome.rb`: flag the content with `PostActionCreator` as the system user, type `illegal`, with a note linking the case and the appeal text (research.md R13)
- [ ] T136 [P] [US4] Create `frontend/discourse/app/components/dsa-appeal/access-form.gjs` (FormKit in three steps: key → email → code); show it on `/appeals` for anonymous visitors and on the case page when the server answers `dsa_case_access_key_required`; when `?key=` is present, prefill it and strip it from the URL in `frontend/discourse/app/routes/appeals/case.js`

**Checkpoint**: Notice submitters can contest "no action" decisions, with or without an account.

---

## Phase 9: User Story 5 - Representative files on behalf of a party (Priority: P2)

**Goal**: Someone with the reference and the access key joins as a representative; the affected member can see and remove them. A person whose account was deleted joins as the affected party.

**Independent Test**: Forward a suspension message to an unrelated address, open the case with reference and key, verify, post, and confirm the affected member sees a "Representative" post and can remove the representative.

### Tests for User Story 5 ⚠️

- [ ] T137 [P] [US5] Write `spec/services/dsa/appeals/remove_representative_spec.rb` (only the affected member, only representatives, grants revoked in the same transaction, `party_removed` event) and add request examples to `spec/requests/dsa/appeals_controller_spec.rb` (`DELETE /appeals/:reference/parties/:id` → 204; the removed representative's next request → 403; the reference alone reveals nothing; representative posts are labelled "Representative" without an email)
- [ ] T138 [P] [US5] Add deleted-account examples to `spec/services/dsa/appeals/verify_access_code_spec.rb` (an email matching the deletion digest joins as the affected party) and an `account_deleted` example to `spec/mailers/user_notifications_spec.rb`

### Implementation for User Story 5

- [ ] T139 [US5] Create `app/services/dsa/appeals/remove_representative.rb`: set `data-model.md` `Dsa::AppealCaseParty.removed_at` and `Dsa::AppealCaseParty.removed_by_party_id`, delete the party's grants in the same transaction, and log `party_removed`
- [ ] T140 [US5] Add `DELETE /appeals/:reference/parties/:party_id` to `app/controllers/dsa/appeals_controller.rb` and `config/routes.rb` (204 on success)
- [ ] T141 [P] [US5] Add the **Remove** action for representatives (affected member only, with a confirm dialog) to `frontend/discourse/app/components/dsa-appeal/parties.gjs`
- [ ] T142 [US5] Add `UserNotifications.account_deleted` to `app/mailers/user_notifications.rb`, sent to the address captured before destruction (`data-model.md` `DsaStatementOfRecord.affected_email_digest` is the digest of that address) with the case instructions, when appeals are on; call it from the account-deletion path of the review queue
- [ ] T143 [US5] In `app/services/dsa/appeals/verify_access_code.rb`, join `user_deleted` cases as `affected_member` with no `user_id` when the email digest matches `data-model.md` `DsaStatementOfRecord.affected_email_digest`, and otherwise as `representative`

**Checkpoint**: Representatives and people whose account was deleted can take part.

---

## Phase 10: User Story 6 - Evidence cards show exactly what a party pointed at (Priority: P2)

**Goal**: Links to forum posts or topics in party posts become permission-checked, immutable evidence snapshots.

**Independent Test**: File an appeal linking a visible post, edit that post, and confirm the card still shows the original text to the party and the reviewer.

### Tests for User Story 6 ⚠️

- [ ] T144 [P] [US6] Write `spec/services/dsa/appeals/capture_evidence_spec.rb`: a visible post is captured with author, date, category and text; a topic link uses post 1; a PM the submitter is not part of, a restricted category and a deleted post are `unavailable` with no content; accountless submitters are checked as anonymous; external links get no card; the snapshot survives later edits, hiding and deletion
- [ ] T145 [P] [US6] Add evidence examples to `spec/requests/dsa/appeals_controller_spec.rb` and `spec/requests/dsa/appeal_reviews_controller_spec.rb`: parties never receive `linked_post_id`/`linked_topic_id`; reviewers receive them and `can_open` on unavailable cards
- [ ] T146 [P] [US6] Write `frontend/discourse/tests/integration/components/dsa-appeal/evidence-card-test.gjs`: a captured snapshot, and "The linked content is not available" with an "Open link" action for reviewers only

### Implementation for User Story 6

- [ ] T147 [US6] Create `app/services/dsa/appeals/capture_evidence.rb`: resolve same-site links in the cooked post with `Dsa::Appeals::InternalLinkResolver`; check visibility with the submitter's guardian (or `Guardian.new(nil)` for accountless parties) at capture time (FR-016); write `data-model.md` `Dsa::AppealEvidence.url`, `Dsa::AppealEvidence.status`, `Dsa::AppealEvidence.linked_post_id`, `Dsa::AppealEvidence.linked_topic_id`, `Dsa::AppealEvidence.snapshot` (sanitized cooked with mentions anonymized by `AnonymizeCooked` and same-site oneboxes stripped) and `Dsa::AppealEvidence.captured_at`; log `evidence_added`
- [ ] T148 [US6] Call `CaptureEvidence` synchronously from `app/services/dsa/appeals/create_case_post.rb` after the post is created, inside the same service call
- [ ] T149 [US6] Serialize `evidence` in `app/serializers/dsa/appeals/party_post_serializer.rb` (identical for parties and reviewers) and add `linked_post_id`, `linked_topic_id` and `can_open` for reviewers only in `app/serializers/dsa/appeals/reviewer_case_serializer.rb`; include evidence in `lib/dsa/appeals/case_file_builder.rb`; preload evidence to avoid N+1
- [ ] T150 [P] [US6] Create `frontend/discourse/app/components/dsa-appeal/evidence-card.gjs` and render it under each post in `frontend/discourse/app/components/dsa-appeal/thread.gjs`, styled as `.dsa-appeal-evidence-card` in `app/assets/stylesheets/common/dsa-appeals.scss`

**Checkpoint**: Evidence cards work for parties and reviewers.

---

## Phase 11: User Story 9 - Public appeals register and transparency export (Priority: P3)

**Goal**: A public, anonymous register of cases, and an admin summary with a CSV export.

**Independent Test**: Create cases with each outcome across two years, open the register anonymously, filter by year and outcome, and compare with the admin CSV.

### Tests for User Story 9 ⚠️

- [ ] T151 [P] [US9] Write `spec/requests/dsa/appeals_register_controller_spec.rb`: 404 when disabled, all years listed, filters by year and outcome, keyset pagination, and no usernames, emails, content or content links
- [ ] T152 [P] [US9] Write `spec/requests/admin/dsa_appeals_controller_spec.rb`: summary figures (filed, % overturned, median days by kind), CSV rows equal to the register rows for a year, and non-admins refused
- [ ] T153 [P] [US9] Write `frontend/discourse/tests/integration/components/dsa-appeal/register-table-test.gjs`: rows and filters

### Implementation for User Story 9

- [ ] T154 [P] [US9] Create `app/serializers/dsa/appeals/register_row_serializer.rb` with exactly the register fields of contracts/http-api.md (FR-040)
- [ ] T155 [US9] Create `app/controllers/dsa/appeals_register_controller.rb` (public, needs `dsa_appeals_register_enabled` and `dsa_appeals_enabled`; selects only the needed columns with a `LEFT JOIN` to cases; 50 rows per page, keyset on `(decided_at, id)` as indexed in data-model.md §1) and add `GET /appeals/register` before the reference route in `config/routes.rb`
- [ ] T156 [US9] Create `app/controllers/admin/dsa_appeals_controller.rb` with `show` (summary with `percentile_cont(0.5)`, years, settings) and `export` (streams `text/csv` with `find_each`), and add `GET /admin/config/appeals` and `GET /admin/appeals/export.csv` under the admin constraint in `config/routes.rb` (FR-041)
- [ ] T157 [P] [US9] Add the `appeals.register` route to `frontend/discourse/app/routes/app-route-map.js`, create `frontend/discourse/app/routes/appeals/register.js` and `frontend/discourse/app/templates/appeals/register.gjs`, and create `frontend/discourse/app/components/dsa-appeal/register-table.gjs` (`d-table` with year and outcome filters)
- [ ] T158 [P] [US9] Following the `discourse-admin-ui` skill, add the `adminConfig.appeals` route in `frontend/discourse/admin/routes/admin-route-map.js`, `frontend/discourse/admin/routes/admin-config/appeals.js` and `frontend/discourse/admin/templates/admin-config/appeals.gjs` (`DPageHeader`, appeal settings, an `AdminConfigAreaCard` summary and an **Export CSV** button), plus an admin sidebar link

**Checkpoint**: All user stories are complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Admin notice, schema hardening, cross-story anonymity and edge cases, lint and validation.

- [ ] T159 [P] Create `app/services/problem_check/dsa_appeals_not_enabled.rb` (fires when reporting is on, the appeal email is set and appeals are off; message from contracts/ui-and-messages.md "Admin notice"), register it with the other problem checks, add its string to `config/locales/server.en.yml`, and cover it in `spec/services/problem_check/dsa_appeals_not_enabled_spec.rb` (FR-045)
- [ ] T160 Extend `spec/requests/dsa/appeal_anonymity_spec.rb` to every party surface added after US8: reviewer posts, outcome notifications, `DsaAppealMailer` emails and digests, `DsaNoticeMailer.outcome`, the case file with evidence, representative labels, and the register (SC-006)
- [ ] T161 [P] Add edge-case specs to `spec/requests/dsa/appeals_controller_spec.rb` and `spec/requests/dsa/appeal_reviews_controller_spec.rb`: with appeals turned off after cases exist, existing cases stay viewable and decidable, no new case can be filed, and suspended members can no longer enter appeal mode; chat-message decisions keep the email line (FR-046)
- [ ] T162 Generate a post-deploy migration `db/post_migrate/<ts>_make_dsa_statement_appeal_columns_not_null.rb` that adds NOT NULL to `data-model.md` `DsaStatementOfRecord.reference`, `DsaStatementOfRecord.access_key` and `DsaStatementOfRecord.decision_kind` where `appealable` is true (via a check constraint, since non-appealable rows may have no reference). **Ship it in the release after the backfill** (research.md R18), and keep the code treating a missing reference as "not appealable" until then.
- [ ] T163 [P] Check that `Reviewable#perform` overhead stays within the ≤5 ms p95 goal of plan.md "Performance Goals" and that the register query uses the `(decided_at, id)` index, with `explain` against a seeded database
- [ ] T164 [P] Review all new strings in `config/locales/server.en.yml` and `config/locales/client.en.yml` for sentence case and placeholders, and make sure core comments describe plugins by mechanism, not by name (plan.md G10)
- [ ] T165 Run `bin/lint --fix` on every file changed by this feature
- [ ] T166 Run the automated checks and the 16 manual scenarios of `specs/001-moderation-appeals/quickstart.md`, including the anonymity spot-check, and fix whatever fails

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **US1 (Phase 3)**: Depends on Foundational. MVP.
- **US8 (Phase 4)**: Depends on US1 (it hardens the party serializers, thread and case page that US1 creates).
- **US2 (Phase 5)**: Depends on US1 (cases must exist to be decided). Can run in parallel with US8 if two people share `party_case_serializer.rb` carefully.
- **US3 (Phase 6)**: Depends on US1 (My appeals and the case page are the only allowed surfaces). It uses `DecideCase`/`ApplyOutcome` from US2 only for the expiry hook in T104 and the overturn checks in T096; those parts can follow US2.
- **US7 (Phase 7)**: Depends on US1 (basic `RouteCase`) and US2 (reviewer endpoints).
- **US4 (Phase 8)**: Depends on US1 and US2 (no-action outcome in `ApplyOutcome`, outcome notifications).
- **US5 (Phase 9)**: Depends on US4 (key/email/code access flow and grants) and US8 (parties component).
- **US6 (Phase 10)**: Depends on US1 (`CreateCasePost`) and US2 (reviewer serializer). Independent of US3–US5.
- **US9 (Phase 11)**: Depends only on Foundational and on cases existing (US1/US2) for meaningful data; can start right after Foundational.
- **Polish (Phase 12)**: Depends on every story it touches; T162 ships in the following release.

### Story completion order (dependency graph)

```text
Setup → Foundational ─┬─ US1 ─┬─ US8 ──────────────┐
                      │       ├─ US2 ─┬─ US7        ├─ US5
                      │       │       ├─ US4 ───────┘
                      │       │       └─ US6
                      │       └─ US3 (expiry hook after US2)
                      └─ US9 (data from US1/US2)
                                   → Polish
```

### Within each user story

- Tests first; they must fail before implementation.
- Models → services → serializers → controllers and routes → frontend.
- `config/routes.rb`, `app/controllers/dsa/appeals_controller.rb` and `app/serializers/dsa/appeals/party_case_serializer.rb` are touched by several stories: never mark two tasks on these files as parallel.

### Parallel opportunities

- Setup: T002, T003 and T004 in parallel after T001.
- Foundational: all test tasks T005–T011; the model files T016, T017 and T021–T030 in parallel once the migrations T012–T015 exist; T036 in parallel with the models.
- Each story: all tasks marked [P] in its tests block, and [P] frontend components alongside backend services.
- Across stories: once US1 and US2 are done, US7, US4, US6 and US9 can be worked on by different people; US3 can start right after US1.

---

## Parallel Example: User Story 1

```bash
# Tests, together:
Task: "T038 file_appeal_spec.rb"
Task: "T039 create_case_post_spec.rb"
Task: "T040 appeals_controller_spec.rb"
Task: "T041 dsa_appeals_spec.rb + page object"
Task: "T042 decision-panel and editor QUnit tests"

# Backend and frontend building blocks, together:
Task: "T043 route_case.rb (basic)"
Task: "T046 party_post_serializer.rb"
Task: "T047 party_case_serializer.rb"
Task: "T051 notify_dsa_appeal_parties.rb"
Task: "T053 lib/dsa-appeals/ajax.js + case-state.js"
Task: "T055 decision-panel.gjs"
Task: "T056 thread.gjs"
Task: "T057 editor.gjs"
```

## Parallel Example: User Story 2

```bash
Task: "T070 decide_case_spec.rb"
Task: "T071 apply_outcome_spec.rb"
Task: "T072 job specs"
Task: "T073 appeal_reviews_controller_spec.rb"
Task: "T076 staff_action_logger.rb"
Task: "T077 case_timeline.rb"
Task: "T078 reviewer serializers"
Task: "T089 decide-form.gjs + timeline.gjs"
```

## Parallel Example: User Story 3

```bash
Task: "T091 appeal_mode_spec.rb"
Task: "T092 appeal_mode_spec.rb (route sweep)"
Task: "T093 session/omniauth specs"
Task: "T094 default_current_user_provider_spec.rb"
Task: "T105 dsa-appeal-mode.js instance initializer"
Task: "T106 appeal-mode-layout.gjs"
```

## Parallel Example: User Stories 4, 6 and 9 (different people, after US2)

```bash
Task: "T129 access_rate_limiter.rb"            # US4
Task: "T132 dsa_appeal_mailer.rb"              # US4
Task: "T144 capture_evidence_spec.rb"          # US6
Task: "T150 evidence-card.gjs"                 # US6
Task: "T154 register_row_serializer.rb"        # US9
Task: "T157 register route + register-table"   # US9
```

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Phase 1: Setup.
2. Phase 2: Foundational. Decisions now print a case reference and a link.
3. Phase 3: US1. Affected members can file appeals and talk in the case thread.
4. **Stop and validate**: run quickstart scenarios 1–2 and the US1 specs. Do not enable on production sites yet: anonymity (US8) and deciding (US2) are still missing.

### Minimum shippable release (all P1 stories)

US1 → US8 → US2 → US3. This covers DSA Article 20 for affected members, including suspended ones, with moderator anonymity. It is the smallest set that can be enabled on a real site.

### Incremental delivery after that

1. US7: category routing and conflict-of-interest rules (independent review, G5).
2. US4 → US5: notice submitters, then representatives and deleted accounts.
3. US6: evidence cards.
4. US9: register and export.
5. Polish, with T162 in the following release.

### Parallel team strategy

After Foundational, one developer takes US1 then US8; a second starts US9's backend. After US1, a third takes US3. After US2, US7, US4 and US6 split across developers.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- [Story] labels map tasks to user stories for traceability.
- Verify that tests fail before implementing.
- Commit after each task or logical group.
- Stop at any checkpoint to validate a story on its own.
- Avoid vague tasks, conflicts on the same file, and dependencies across stories that break independence.
