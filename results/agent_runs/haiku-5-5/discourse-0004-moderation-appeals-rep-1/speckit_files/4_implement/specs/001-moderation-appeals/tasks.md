# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included as tasks at the end of each phase. The spec does not ask for TDD, so test tasks follow implementation within a phase. The spec names the planned test files (plan.md Project Structure, quickstart.md Automated checks), and CLAUDE.md requires RSpec and QUnit coverage.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1 to US5, from spec.md
- Paths are repository-relative. Field citations use `data-model.md` `Entity.field`.

## Decisions made without a user

These were decided during task generation. Each is also recorded in research.md (T116).

- **D1 Paths for non-service helpers.** CLAUDE.md reserves `app/services` for `Service::Base` classes. Plain helpers therefore go under `lib/dsa/appeal/`: `CaseReference`, `Verification`, `RegisterQuery`, `CaseFile`. plan.md named `app/services/dsa/appeal/` for these. `Route`, `Join`, `Reply`, `AddEvidence`, `File`, `Decide`, and `ApplyOutcome` stay as `Service::Base` services in `app/services/dsa/appeal/`.
- **D2 Model class names.** plan.md names `app/models/dsa/appeal.rb`, which clashes with the `Dsa::Appeal` service namespace. The data model names the classes `DsaAppeal`, `DsaAppealParty`, `DsaAppealEvidence`, and `DsaAppealTimelineEvent`, so those names are used, in `app/models/dsa_*.rb`.
- **D3 Replies after a decision.** Party and reviewer replies are accepted while the case is `open` or `under_review`. They are refused once it is `decided`, because the outcome is final and the case page is then read-only (resolves the open item in contracts/appeals-http.md).
- **D4 Notice triage scope.** Only the "No action" action ships (R5). Its scope is to be confirmed with Trust & Safety before the notice reviewable is released (task T076 gate).
- **D5 Uploads for parties without an account.** Uploads are attached through the case evidence endpoint. They are displayed through the case's signed access check, not through topic ACLs, so no topic or upload ACL changes are needed. The approach is to be verified with a spike (T039) before the upload path is finished.
- **D6 Deleted-account address.** A former owner can join by email only if the verified address equals the address recorded on the statement. If no address is held, they cannot file by email (spec Assumptions). The retention practice is to be confirmed by Trust & Safety.
- **D7 Verification limits.** 6-digit code, 30-minute expiry, 5 attempts per code, 3 code requests per (case, email) per hour, 10 per IP per hour (R9). These are tuned with Trust & Safety later.
- **D8 Outcome retry.** Re-enqueue every 5 minutes until `decided_at + 24 hours`, then `not_applied` and an admin system message (R11).
- **D9 Setting names.** Names follow R2. The PRD §11 names are not in the repository (research F19), so renaming is a one-line change per setting, to be done before any migration ships.
- **D10 Register years.** The register lists all years, filterable by `year` (spec Assumptions).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, strings, and fixed reference data that every later phase reads.

- [X] T001 Add the `dsa_appeals_*` settings in `config/site_settings.yml` next to the existing `dsa_*` settings: `dsa_appeals_enabled` (default false), `dsa_appeals_group` (group, default empty), `dsa_appeals_category_routing` (default true), `dsa_appeals_window_days` (default 180), and `dsa_appeals_register_visibility` (`public` or `staff`, default `public`). Covers FR-004, FR-039, FR-043, FR-044 and research R2 (D9).
- [X] T002 Enforce the setting guards in `config/site_settings.yml` or a validator in `app/validators/`: appeals can be enabled only while `dsa_reporting_enabled` is on (FR-043), and `dsa_appeals_window_days` cannot be set below 180 (FR-004).
- [X] T003 [P] Add server strings under a `dsa_appeals` key in `config/locales/server.en.yml`: decision message line with case reference and "Appeal this decision", team sign-offs, outcome notification titles, verification email, and validation messages including the 50-character minimum (FR-013). Use Sentence case.
- [X] T004 [P] Add client strings in `config/locales/client.en.yml` for My appeals, the case page, the reviewer Appeals tab, the public register, and the admin dashboard.
- [X] T005 [P] Create the fixed Article 21 dispute-settlement link list as a constant in `lib/dsa/article_21_links.rb`. It is shipped with the product, not set through an admin setting, in v1 (spec Assumptions, D9).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the case-reference counter, the models, the Route service, the Guardian methods, and the reviewable types. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

Migrations follow `.skills/discourse-migration`. Tables are new, so their indexes go in the same migration. Indexes on the large `dsa_statement_of_records` table go in `db/post_migrate` and are created concurrently (data-model.md Migration notes).

- [X] T006 Create migration `db/migrate/*_create_dsa_case_reference_counters.rb` for `dsa_case_reference_counters`: `year` integer primary key, and `last_value` integer, not null, default 0. Cite `data-model.md` `dsa_case_reference_counters.last_value` and `dsa_case_reference_counters.year`.
- [X] T007 Create migration `db/migrate/*_add_appeal_columns_to_dsa_statement_of_records.rb` adding nullable `case_reference` (string), `decision_type` (string), `notice_id` (bigint), `decided_at` (datetime), and `appealable_until` (datetime) to `dsa_statement_of_records`. Cite `data-model.md` `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.notice_id`, `DsaStatementOfRecord.decided_at`, and `DsaStatementOfRecord.appealable_until`.
- [X] T008 Create migration `db/migrate/*_create_dsa_appeals.rb` for `dsa_appeals` (`DsaAppeal`): `statement_id` (uuid, not null, unique, FK), `reviewable_id` (bigint, unique, nullable), `status` (integer, not null), `routed_group_id`, `routed_category_id`, `decision_maker_id` (bigint, not null), `outcome` (integer, nullable), `outcome_reason` (text), `modified_until`, `outcome_status` (integer, not null, default 0), `decided_by_id`, `decided_at`, `outcome_applied_at`, `filed_at` (not null), `topic_id`, and timestamps. Add indexes on `(routed_group_id, status)` and `(status, decided_at)`. Cite `data-model.md` `DsaAppeal.statement_id`, `DsaAppeal.reviewable_id`, `DsaAppeal.status`, `DsaAppeal.routed_group_id`, `DsaAppeal.routed_category_id`, `DsaAppeal.decision_maker_id`, `DsaAppeal.outcome`, `DsaAppeal.outcome_reason`, `DsaAppeal.modified_until`, `DsaAppeal.outcome_status`, `DsaAppeal.decided_by_id`, `DsaAppeal.decided_at`, `DsaAppeal.outcome_applied_at`, `DsaAppeal.filed_at`, and `DsaAppeal.topic_id`.
- [X] T009 Create migration `db/migrate/*_create_dsa_appeal_parties.rb` for `dsa_appeal_parties` (`DsaAppealParty`): `appeal_id` (not null), `kind` (integer, not null), `user_id` (nullable), `email` (string, nullable, stored lowercased), `verified_at` (nullable), and `joined_at` (not null). Add a unique index on `(appeal_id, email)` where email is present, and indexes on `appeal_id` and `user_id`. Cite `data-model.md` `DsaAppealParty.kind`, `DsaAppealParty.user_id`, `DsaAppealParty.email`, `DsaAppealParty.verified_at`, and `DsaAppealParty.joined_at`.
- [X] T010 Create migration `db/migrate/*_create_dsa_appeal_evidence.rb` for `dsa_appeal_evidence` (`DsaAppealEvidence`): `appeal_id`, `party_id` (both not null), `kind` (integer, not null), `position` (integer, not null), `url` (text), `post_id`, `upload_id`, `snapshot` (jsonb), `visible_at_capture` (boolean, not null, default false), and `created_at`. Add a unique index on `(appeal_id, position)` and an index on `post_id`. Cite `data-model.md` `DsaAppealEvidence.kind`, `DsaAppealEvidence.position`, `DsaAppealEvidence.url`, `DsaAppealEvidence.post_id`, `DsaAppealEvidence.upload_id`, `DsaAppealEvidence.snapshot`, and `DsaAppealEvidence.visible_at_capture`.
- [X] T011 Create migration `db/migrate/*_create_dsa_appeal_timeline_events.rb` for `dsa_appeal_timeline_events` (`DsaAppealTimelineEvent`): `appeal_id` (not null), `kind` (string, not null), `party_visible` (boolean, not null), `payload` (jsonb, not null, default `{}`), and `created_at`. Add an index on `(appeal_id, created_at)`. Cite `data-model.md` `DsaAppealTimelineEvent.kind`, `DsaAppealTimelineEvent.party_visible`, and `DsaAppealTimelineEvent.payload`.
- [X] T012 Create `lib/dsa/appeal/case_reference.rb` with `Dsa::Appeal::CaseReference.next!(year:)`. It runs `INSERT ... ON CONFLICT (year) DO UPDATE SET last_value = last_value + 1 RETURNING last_value` and returns `DSA-<year>-<six digits>`. It must run inside the statement insert transaction (R4, D1). Cite `data-model.md` `dsa_case_reference_counters.last_value` and `DsaStatementOfRecord.case_reference` (format `\ADSA-\d{4}-\d{6}\z`).
- [X] T013 Create `db/post_migrate/*_add_dsa_statement_appeal_indexes.rb` with `disable_ddl_transaction!`. Create concurrently the unique index on `dsa_statement_of_records.case_reference`, the index on `(decision_type, decided_at)`, and the index on `notice_id`. Set `case_reference` to not null only after T014 has run. Cite `data-model.md` `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.decided_at`, and `DsaStatementOfRecord.notice_id`.
- [X] T014 Create `db/post_migrate/*_backfill_dsa_statement_case_references.rb`. Assign references to existing statements in `created_at, id` order, in batches, using `Dsa::Appeal::CaseReference` (T012). Set `decided_at = created_at` and `appealable_until = decided_at + dsa_appeals_window_days`. Derive `decision_type` from the reviewable action where it is known. Leave it nil where it is not, so those rows are not appealable (FR-046, spec Assumptions). Cite `data-model.md` `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.decided_at`, and `DsaStatementOfRecord.appealable_until`.
- [X] T015 Update `app/models/dsa_statement_of_record.rb`: validate `case_reference` format `\ADSA-\d{4}-\d{6}\z` and uniqueness, validate `appealable_until >= decided_at + 180.days` (model only, not the DB), and restrict `decision_type` to `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`. Cite `data-model.md` `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.decision_type`, and `DsaStatementOfRecord.appealable_until`.
- [X] T016 Update statement creation in `app/models/dsa_statement_of_record.rb` and `app/models/reviewable.rb` (`record!`, around L478-500). Inside the same transaction, assign `case_reference` from T012 and set `decision_type` (from the reviewable action), `notice_id` (for notice-sourced decisions), `decided_at`, and `appealable_until` (FR-001, F1). Cite `data-model.md` `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.notice_id`, `DsaStatementOfRecord.decided_at`, and `DsaStatementOfRecord.appealable_until`.
- [X] T017 Create `app/models/dsa_appeal.rb` (`DsaAppeal`): `belongs_to :statement` (uuid), `has_many` parties, evidence, and timeline events, and an optional reviewable. Add enums `status` (`open` 0, `under_review` 1, `decided` 2), `outcome` (`uphold` 0, `overturn` 1, `modify` 2), and `outcome_status` (`pending` 0, `applied` 1, `not_applied` 2). Keep `decision_maker_id` out of every party-facing serializer. Cite `data-model.md` `DsaAppeal.statement_id`, `DsaAppeal.status`, `DsaAppeal.outcome`, `DsaAppeal.outcome_status`, and `DsaAppeal.decision_maker_id`.
- [X] T018 [P] Create `app/models/dsa_appeal_party.rb` (`DsaAppealParty`): `kind` enum (`affected_member` 0, `notice_submitter` 1, `representative` 2), a before-validation that lowercases `email`, and a uniqueness check on `(appeal_id, email)` when email is present. Cite `data-model.md` `DsaAppealParty.kind`, `DsaAppealParty.email`, and `DsaAppealParty.appeal_id`.
- [X] T019 [P] Create `app/models/dsa_appeal_evidence.rb` (`DsaAppealEvidence`): `kind` enum (`upload` 0, `external_link` 1, `forum_link` 2), a uniqueness check on `position` per appeal, and a `visible_at_capture` default of false. Add a validation that refuses the 11th item, under a row lock on the appeal (FR-014). Cite `data-model.md` `DsaAppealEvidence.kind`, `DsaAppealEvidence.position`, and `DsaAppealEvidence.visible_at_capture`.
- [X] T020 [P] Create `app/models/dsa_appeal_timeline_event.rb` (`DsaAppealTimelineEvent`): allowed `kind` values `filed`, `party_joined`, `evidence_added`, `assigned`, `decided`, `outcome_applied`, `outcome_not_applied`; `party_visible` boolean; `payload` default `{}`; and a `party_visible` scope. Cite `data-model.md` `DsaAppealTimelineEvent.kind`, `DsaAppealTimelineEvent.party_visible`, and `DsaAppealTimelineEvent.payload`.
- [X] T021 Create `app/models/reviewable_dsa_appeal.rb` as a `Reviewable` STI subclass. Its target is `DsaAppeal`, its `category_id` is the decision category (FR-032), and `reviewable_by_moderator` is false because routing is explicit. Register it as `ReviewableUser` and `ReviewablePost` are registered (R3). Actions are added in Phase 4.
- [X] T022 Create `lib/guardian/dsa_appeal_guardian.rb` with `can_file_dsa_appeal?`, `can_view_dsa_appeal?`, and `can_decide_dsa_appeal?`. The last returns false when `user.id == DsaAppeal.decision_maker_id` (FR-030). Include it from `lib/guardian.rb`. CLAUDE.md requires `user.guardian`, not `Guardian.new(user)`.
- [X] T023 Create `lib/dsa/appeal_mode.rb` with `Dsa::AppealMode.eligible?(user)`. A user is eligible if they have a statement with `appealable_until` in the future, or an appeal that is not `decided` (FR-019, FR-021).
- [X] T024 Create `app/services/dsa/appeal/route.rb` (`Service::Base`). If `dsa_appeals_category_routing` is on and the decision category has `CategoryModerationGroup`s (`app/models/category_moderation_group.rb`), route to those groups and set `routed_category_id`. Otherwise set `routed_group_id` to the appeals group (`dsa_appeals_group`), or to `Group[:admins]` if that is unset (FR-031, R7). Cite `data-model.md` `DsaAppeal.routed_group_id` (null when routed to category groups) and `DsaAppeal.routed_category_id`.
- [X] T025 Add a branch to `Reviewable.viewable_by` in `app/models/reviewable.rb` (around L580-630). It matches `ReviewableDsaAppeal` rows where `DsaAppeal.routed_group_id` is one of the user's groups. Relax the early `none` return only for appeals-group members (R6, F8, F9). The change must not alter results for staff. Cite `data-model.md` `DsaAppeal.routed_group_id` and `DsaAppeal.status` (index from T008).

**Checkpoint**: The schema, models, routing, Guardian methods, and reviewable type exist. User stories can start.

### Foundational tests

- [ ] T026 [P] Update `spec/models/dsa_statement_of_record_spec.rb`: case reference format and uniqueness, `appealable_until` at least 180 days after `decided_at`, `decision_type` values, and a backfill spec for `db/post_migrate` ordering (FR-046).
- [X] T027 [P] Create `spec/lib/dsa/appeal/case_reference_spec.rb`: references are ordered within a year, the counter is incremented inside the transaction, and the year rollover produces `DSA-<newyear>-000001`.
- [X] T028 [P] Create `spec/models/dsa_appeal_spec.rb`: `statement_id` uniqueness (FR-005), enum values, and the `decision_maker_id` presence check.
- [X] T029 [P] Create `spec/lib/dsa/appeal_mode_spec.rb`: eligible within the window, ineligible after it, eligible with an open case after the window, and ineligible with only a decided case (FR-019, FR-021).
- [X] T030 [P] Create `spec/services/dsa/appeal/route_spec.rb`: category groups used when routing is on, appeals group used when the category has none, admins used when no appeals group is set, and routing to the appeals group when category routing is off (FR-031).
- [X] T031 [P] Create `spec/models/reviewable_dsa_appeal_spec.rb`: `viewable_by` for an appeals-group member, a non-member, and staff, plus a query-count assertion for the staff path (R6 risk, research open item 3).

---

## Phase 3: User Story 1 - Affected member appeals a decision (Priority: P1) 🎯 MVP

**Goal**: A member whose post was hidden or removed, or whose account was silenced or suspended, sees the decision in a case, files an appeal with explanation and evidence, and follows the thread. A suspended member signs in to **My appeals**.

**Independent Test**: Take a member with a suspension recorded within the last 180 days. Sign in while suspended, open the case from **My appeals**, file an appeal with a 50+ character explanation and one forum-link evidence item, and confirm the case appears to the reviewer with the decision panel, the evidence card and the appeal text.

### Implementation for User Story 1

- [X] T032 [US1] Update `app/controllers/session_controller.rb` `login_error_check` (around L943): skip `failed_to_login` for a suspended user when `Dsa::AppealMode.eligible?(user)` (FR-019, F11). The error and its `reason: "suspended"` payload are unchanged for everyone else.
- [X] T033 [US1] Update `lib/current_user.rb`: add an appeal-mode flag for the request. Keep the F12 refusal of session-derived operations for all routes other than the allowlist (R8, around L88).
- [X] T034 [US1] Create `app/controllers/concerns/dsa_appeal_mode_restriction.rb` and include it from `app/controllers/application_controller.rb`. In appeal mode, any path outside the allowlist (`/dsa/appeals*`, notifications, drafts, sign-out) redirects to `/dsa/appeals` (FR-020).
- [X] T035 [US1] Update `app/serializers/current_user_serializer.rb` to add `in_appeal_mode`, true only in appeal mode. Update the frontend current-user type to match, following `.skills/discourse-writing-typescript` ("Model types follow the server").
- [X] T036 [US1] Update `lib/dsa/appeal_instructions.rb` `message_options`: when `dsa_appeals_enabled` is on, add the case reference and an **Appeal this decision** link in place of the legacy appeal-email line. When it is off, the messages stay unchanged (FR-003, SC-003, F6). Depends on T016.
- [X] T037 [US1] Create `app/services/dsa/appeal/file.rb` (`Service::Base`). It validates the explanation is 50 to 20,000 characters (FR-013) and at most 10 evidence items (FR-014), and allows one appeal per party per statement. It creates `DsaAppeal` (`statement_id`, `filed_at`, `status` open, `decision_maker_id`, `outcome_status` pending) and an `affected_member` `DsaAppealParty`. It calls `Dsa::Appeal::Route` (T024), creates the `ReviewableDsaAppeal` (T021), creates the thread with `PostCreator` as the system user and stores `topic_id` (R10), and writes the `filed` timeline event with `party_visible` true and no staff identity. Cite `data-model.md` `DsaAppeal.statement_id`, `DsaAppeal.filed_at`, `DsaAppeal.status`, `DsaAppeal.decision_maker_id`, `DsaAppeal.topic_id`, `DsaAppealParty.kind`, and `DsaAppealTimelineEvent.kind`.
- [X] T038 [US1] Create `app/services/dsa/appeal/add_evidence.rb` (`Service::Base`) for `upload`, `forum_link`, and `external_link`. A forum link is checked with `Guardian#can_see_post?` at save time. If visible, a snapshot is stored once (`author_username`, `created_at`, `category_id`, `category_name`, `text`, `cooked`). If not visible, or the post does not exist, the item is stored as an ordinary link with `visible_at_capture` false and a warning is returned (FR-015, FR-016, R10). The 11th item is refused. Cite `data-model.md` `DsaAppealEvidence.kind`, `DsaAppealEvidence.position`, `DsaAppealEvidence.url`, `DsaAppealEvidence.post_id`, `DsaAppealEvidence.snapshot`, and `DsaAppealEvidence.visible_at_capture`.
- [X] T039 [US1] Spike the upload access path for parties without an account (D5, R10). Confirm an upload attached through the case endpoint can be displayed through the case's signed access check without changing topic ACLs. Record the result in `research.md` (T116) before the upload path is marked done.
- [X] T040 [US1] Create `app/services/dsa/appeal/reply.rb` (`Service::Base`). It creates a post in the case topic with `PostCreator`, stores `dsa_appeal_party_id` as a post custom field, and snapshots forum-link evidence for links in the reply (FR-015). Replies are allowed while the case is `open` or `under_review`, and refused once it is `decided` (D3). Depends on T037.
- [X] T041 [US1] Create `app/serializers/dsa_appeal_party_serializer.rb`. It renders the decision panel (decision type, community rule, facts, decided date, account username, content `snapshot_text` and `snapshot_at`), the thread with party labels, the evidence cards, and the party timeline (`party_visible` rows only) (FR-012, FR-035, FR-036, US1-2). It never includes `decision_maker_id`, `decided_by_id`, or reviewer ids (contracts/appeals-http.md).
- [X] T042 [US1] Create `app/controllers/dsa_appeals_controller.rb` and routes in `config/routes.rb`, following `DsaNoticesController`: `GET /dsa/appeals` (My appeals, decisions within `dsa_appeals_window_days`, with `can_appeal` false after the window or when an appeal exists), `GET /dsa/appeals/cases/:case_reference` (404 for an unknown or unauthorised case), `POST /dsa/appeals/cases/:case_reference/appeal` (201), `POST .../evidence` (201, 422 for the 11th item), and `POST .../replies` (201). Use status codes per CLAUDE.md. Do not use the JSON:API Kit (R16). Depends on T037 to T041.
- [X] T043 [P] [US1] Create `frontend/discourse/app/routes/dsa-appeals.js` and `frontend/discourse/app/templates/dsa-appeals.gjs`: the My appeals list with case reference, decision type, and an **Appeal** action (FR-007, US1-1, US1-6). Build it from ui-kit primitives (`d-*`).
- [X] T044 [P] [US1] Create `frontend/discourse/app/routes/dsa-appeal-case.js` and `frontend/discourse/app/templates/dsa-appeal-case.gjs`: the case page for a signed-in party, showing the status and the decision panel (FR-012).
- [X] T045 [P] [US1] Create `frontend/discourse/app/components/dsa-appeal/decision-panel.gjs`, `evidence-card.gjs`, and `thread.gjs`. Render text with `{{ }}`. Render cooked HTML through Discourse's existing cooked-content path, never `innerHTML` (CLAUDE.md Security).
- [X] T046 [P] [US1] Create `frontend/discourse/app/components/dsa-appeal/file-form.gjs` using FormKit. It has an explanation field with the 50-character minimum message and an evidence list capped at 10 on the client. The server is authoritative (FR-013, FR-014). Follow `docs/developer-guides/docs/03-code-internals/22-form-kit.md`.
- [X] T047 [US1] Create `frontend/discourse/app/components/dsa-appeal-appeal-mode-layout.gjs`. It replaces the header, sidebar, and navigation when `currentUser.in_appeal_mode` is true (FR-020). Wire it into the application layout that renders the header and sidebar (`frontend/discourse/app/templates/application.gjs`). Depends on T035.

### Tests for User Story 1

- [X] T048 [P] [US1] Create `spec/requests/dsa_appeal_mode_login_spec.rb`: a suspended member with an eligible decision signs in and lands on `/dsa/appeals` (SC-005), and a suspended member with no eligible decision still gets the suspended error.
- [X] T049 [P] [US1] Create `spec/requests/dsa_appeals_controller_spec.rb` (US1 part): My appeals lists only decisions within 180 days (US1-6), case 404 for another user's reference, and the status codes for appeal, evidence, and reply.
- [X] T050 [P] [US1] Create `spec/services/dsa/appeal/file_spec.rb`: 49 characters refused and 50 accepted, 20,000 accepted and 20,001 refused, one appeal per party, routing called, and the thread created (US1-4).
- [X] T051 [P] [US1] Create `spec/services/dsa/appeal/add_evidence_spec.rb`: the snapshot is captured and not updated after the post is edited, a hidden post gives an ordinary link with a warning, and the 11th item is refused (FR-014, Edge Cases).
- [X] T052 [P] [US1] Create `spec/services/dsa/appeal/reply_spec.rb`: replies allowed while `open` and `under_review`, refused when `decided` (D3).
- [X] T053 [P] [US1] Update `spec/lib/dsa/appeal_instructions_spec.rb`: the message includes the case reference and link when enabled, and is unchanged when disabled (FR-003).
- [X] T054 [P] [US1] Create `frontend/discourse/tests/acceptance/dsa-appeals-test.js`: a suspended member lands on My appeals, and the file form shows the minimum-length message.

**Checkpoint**: User Story 1 works. A suspended member can sign in, see the case, and file an appeal that a reviewer can see.

---

## Phase 4: User Story 2 - Reviewer decides and the outcome applies itself (Priority: P1)

**Goal**: A reviewer in the routed team chooses Uphold, Overturn or Modify with a reason. Discourse applies the outcome automatically, retries for 24 hours, and tells every party.

**Independent Test**: Use a case for a hidden post, a suspension, and a silence in turn. Overturn or modify each one and confirm the restriction changes with no other staff action, and that the affected member and notice submitters receive the outcome.

### Implementation for User Story 2

- [X] T055 [US2] Update `app/models/reviewable_dsa_appeal.rb`: `build_actions` offers `uphold` for every decision type, and `overturn` and `modify` only as FR-024 allows. Reason is required (FR-023). Depends on T021.
- [X] T056 [US2] Update `app/models/user_history.rb`: add `appeal_decided`, `outcome_applied`, and `appeal_reassigned` actions for the staff action log (FR-047, F16).
- [X] T057 [US2] Create `app/services/dsa/appeal/decide.rb` (`Service::Base`). It refuses the decision-maker with 403 (`Guardian#can_decide_dsa_appeal?`, FR-030). It refuses an outcome not valid for the decision type with 422 (FR-024), and refuses a Modify end date that is not earlier than the current end or is in the past (FR-025). It writes `outcome`, `outcome_reason`, `modified_until`, `decided_by_id`, `decided_at`, `status` decided, and `outcome_status` pending. It writes the `decided` timeline event with `party_visible` true and no reviewer identity, logs `appeal decided` (FR-047), and enqueues the apply job (T059). Cite `data-model.md` `DsaAppeal.outcome`, `DsaAppeal.outcome_reason`, `DsaAppeal.modified_until`, `DsaAppeal.decided_by_id`, `DsaAppeal.decided_at`, `DsaAppeal.status`, and `DsaAppeal.outcome_status`.
- [X] T058 [US2] Create `app/services/dsa/appeal/apply_outcome.rb` (`Service::Base`). It calls the existing actions directly (R11, FR-026), so it does not check whether the original moderator still has authority. Suspension: `UserSuspender.unsuspend`, or an earlier end date for Modify. Silence: `UserSilencer.unsilence`, or an earlier end for Modify. Hidden post: `Post#unhide!` on Overturn. Removed post: `PostDestroyer#recover` on Overturn, and recover then `hide!` on Modify. Uphold changes nothing. An overturn of a suspension that has already ended records the outcome only (spec Edge Cases). On success it sets `outcome_applied_at` and `outcome_status` applied, writes the `outcome_applied` event, and logs with the system user (FR-047). Cite `data-model.md` `DsaAppeal.outcome_status` and `DsaAppeal.outcome_applied_at`.
- [X] T059 [US2] Create `app/jobs/regular/dsa_appeal_apply_outcome.rb`. On failure it re-enqueues every 5 minutes until `decided_at + 24.hours`. Then it sets `outcome_status` not_applied, writes the `outcome_not_applied` event, and sends a system message to admins (FR-027, D8, R11). Cite `data-model.md` `DsaAppeal.outcome_status` and `DsaAppeal.decided_at`.
- [X] T060 [US2] Send the member's outcome notification, titled as a successful appeal or as the outcome, through the thread's normal notification path (US2-1, FR-028). Its text carries no staff identity (FR-037).
- [X] T061 [US2] Create `app/mailers/dsa_appeal_mailer.rb` and `app/views/dsa_appeal_mailer/` with the outcome template for parties without an account. Sign it "The <site> moderation team", or "<Category> moderation team" when a category team decided (FR-028). It has no staff identity (FR-037).
- [X] T062 [US2] Extend `app/services/dsa/appeal/reply.rb` for reviewer posts. Store `dsa_appeal_reviewer_id` as a custom field, which is never serialized to parties. Show the team name (site or category name) as the author (FR-029, contracts "Team name").
- [X] T063 [US2] Create `app/serializers/reviewable_dsa_appeal_serializer.rb`: the decision panel, the thread, the evidence cards, the full reviewer timeline (`reviewable_histories`, flags, notes, assignments, and `DsaAppealTimelineEvent` rows), and `decided_by` for decided cases. Reviewers only (FR-033, FR-034). Hook it into the existing reviewable show path in `app/controllers/reviewables_controller.rb`.
- [X] T064 [P] [US2] Create `frontend/discourse/app/components/reviewable/dsa-appeal.gjs`: the reviewer queue item, decision panel, thread, evidence cards, and timeline (FR-022, FR-033). Add the action bar with a FormKit reason field and a Modify end-date control, where the end date is limited to earlier than the current end (FR-023, FR-025).
- [X] T065 [P] [US2] Create `frontend/discourse/app/components/dsa-appeal/timeline.gjs`, used for both the reviewer timeline and the party timeline.
- [X] T066 [US2] Extend `frontend/discourse/app/services/reviewable-dsa.js` for the appeal decisions (plan.md). Depends on T055.
- [X] T067 [US2] Update `frontend/discourse/app/templates/dsa-appeal-case.gjs` to show "Outcome applied" once `outcome_status` is applied and "Outcome not applied" when it is not (US2-1, US2-8).

### Tests for User Story 2

- [X] T068 [P] [US2] Update `spec/models/reviewable_dsa_appeal_spec.rb`: action availability for each decision type (FR-024), and the reason requirement (FR-023).
- [X] T069 [P] [US2] Create `spec/services/dsa/appeal/decide_spec.rb`: decision-maker refused with 403 (FR-030), Modify later than the current end refused (FR-025), Modify on `no_action` or `account_deleted` refused (FR-024), and the staff action log entry (FR-047).
- [X] T070 [P] [US2] Create `spec/services/dsa/appeal/apply_outcome_spec.rb`: every row of the FR-024 table, and an overturn still applied after the original moderator has left the team (US2-7).
- [X] T071 [P] [US2] Create `spec/jobs/regular/dsa_appeal_apply_outcome_spec.rb`: 5-minute re-enqueue, `not_applied` after 24 hours, and the admin message (FR-027).
- [X] T072 [P] [US2] Create `spec/requests/dsa_appeals_identity_spec.rb` (part 1): the party case page, the thread, the party timeline, and the notifications contain no moderator, reviewer, or flagger id (SC-007, FR-036, FR-037).
- [X] T073 [P] [US2] Create `frontend/discourse/tests/integration/components/dsa-appeal/reviewer-decision-test.js`: the action bar offers only the FR-024 options, and Modify rejects a later date.

**Checkpoint**: User Stories 1 and 2 work together. A decision applies itself and every party is told.

---

## Phase 5: User Story 3 - Notice submitter or representative contests a decision (Priority: P2)

**Goal**: A notice submitter (with or without an account) can contest a decision, including "no action". A representative can join a case with its reference and their own verified email.

**Independent Test**: Submit a notice without an account, close it with **No action**, use the link in the outcome email, verify the email with the 6-digit code, and file an appeal. Then, with a separate address, join the same case as a representative and confirm both parties see one thread.

### Implementation for User Story 3

- [X] T074 [US3] Create `app/models/reviewable_dsa_notice.rb` as a `Reviewable` STI subclass. Its target is the notice's post, its `category_id` is the notice's category when known, and it has one action, `no_action` (R5, FR-002). Update `app/services/dsa/submit_notice.rb` to create it for each notice.
- [X] T075 [US3] Implement the `no_action` action in `app/models/reviewable_dsa_notice.rb`. It records a statement through `DsaStatementOfRecord.record!` (T016) with `decision_type` `no_action` and the notice's post as the content concerned (FR-002). The decision message then carries the case reference and link (T036). Cite `data-model.md` `DsaStatementOfRecord.decision_type`.
- [ ] T076 [US3] Gate, not code: before the notice reviewable is released, confirm the "No action" triage scope with Trust & Safety, because it changes who sees notices in the queue (research R5, open item 2, D4). This is a release gate for T074 and T075, not a blocker for the other tasks.
- [X] T077 [P] [US3] Create `frontend/discourse/app/components/reviewable/dsa-notice.gjs` with the No action action (R5).
- [X] T078 [US3] Create `lib/dsa/appeal/verification.rb`: a 6-digit code with a 30-minute expiry, stored in Redis under a 64-hex token, with 5 attempts per code and the code invalid after 5 wrong attempts. It follows `app/models/dsa/notice_verification.rb` (F4, R9, D7).
- [X] T079 [US3] Create `lib/dsa/appeal_rate_limiter.rb` with `RateLimiter`. Allow 3 code requests per (case, email) per hour and 10 per IP per hour. Return `retry_after` with the 429 (R9, D7).
- [X] T080 [US3] Create `app/jobs/regular/dsa_appeal_verification.rb` and the code template in `app/mailers/dsa_appeal_mailer.rb` (FR-008, F5).
- [X] T081 [US3] Create `app/services/dsa/appeal/join.rb` (`Service::Base`). Verify the code and apply the FR-010 rules. A verified email matching a notice on the decision joins as `notice_submitter`. One matching the affected account's recorded address joins as `affected_member`. Otherwise `representative`. A former owner of a deleted account joins only on a matching recorded address, and cannot file by email if none is held (D6). It creates the `DsaAppealParty` and a `party_joined` event with `party_visible` true and no identity. Cite `data-model.md` `DsaAppealParty.kind`, `DsaAppealParty.email`, `DsaAppealParty.verified_at`, `DsaAppealParty.joined_at`, and `DsaAppealParty.user_id`.
- [X] T082 [US3] Create `app/controllers/concerns/dsa_appeal_access.rb`. It sets the signed, HttpOnly, SameSite=Lax `dsa_appeal_access` cookie for 30 days (FR-009), and on each request checks the signature, the expiry, that `party_id` belongs to the appeal, and that the party row still exists (R9).
- [X] T083 [US3] Extend `app/controllers/dsa_appeals_controller.rb`: `POST /dsa/appeals/cases/:case_reference/verify-email` (200 with `token` and `expires_in`, or 429 with `retry_after`), and `POST .../verify-code` (200 sets the cookie, 422 for a wrong or expired code). Case, evidence, and reply endpoints accept a cookie party as well as a signed-in party. Unauthorised access returns 404 (contracts/appeals-http.md). Depends on T078 to T082.
- [X] T084 [US3] Create `lib/dsa/appeal/case_file.rb` and a `GET /dsa/appeals/cases/:case_reference/case-file` action. The response is text/plain with an attachment filename `DSA-<year>-<six digits>.txt`. The body is the party timeline followed by the thread, with no staff, reviewer, or flagger identity (FR-035, FR-036).
- [X] T085 [US3] Create `app/jobs/regular/dsa_appeal_digest.rb`. For parties without an account, it sends new-reply digests at most once per hour per party, keyed by a Redis timestamp, each with a link back to the case (FR-038, R12).
- [X] T086 [P] [US3] Create `frontend/discourse/app/components/dsa-appeal/verify-form.gjs` using FormKit: email, then the 6-digit code, with a resend that respects the 429 response (FR-008, US3-5).
- [X] T087 [US3] Update `frontend/discourse/app/routes/dsa-appeal-case.js` so that a case opened without a valid cookie or session shows the verify form. Depends on T086.

### Tests for User Story 3

- [X] T088 [P] [US3] Create `spec/models/reviewable_dsa_notice_spec.rb`: `no_action` records a statement with `decision_type` `no_action` and the notice's post (FR-002, US3-1).
- [X] T089 [P] [US3] Create `spec/lib/dsa/appeal/verification_spec.rb`: a wrong code is refused, an expired code is refused, 5 attempts are allowed, and a new code can be requested (US3-5).
- [X] T090 [P] [US3] Create `spec/lib/dsa/appeal_rate_limiter_spec.rb`: 3 requests per (case, email) per hour, and 10 per IP per hour, both returning 429 with `retry_after` (R9).
- [X] T091 [P] [US3] Create `spec/services/dsa/appeal/join_spec.rb`: the notice-submitter, affected-member, and representative joins (FR-010, US3-4, US3-6), and the deleted-account refusal when no address is held (D6).
- [X] T092 [P] [US3] Extend `spec/requests/dsa_appeals_controller_spec.rb` (US3 part): the cookie expires after 30 days (FR-009), the cookie is refused once the party row is removed (R9), and unknown references return 404.
- [X] T093 [P] [US3] Create `spec/jobs/regular/dsa_appeal_digest_spec.rb`: no more than one digest per party per hour (FR-038).
- [X] T094 [P] [US3] Create `spec/lib/dsa/appeal/case_file_spec.rb`: the case file has the party timeline then the thread, and no staff, reviewer, or flagger identity (FR-036).
- [X] T095 [P] [US3] Create `frontend/discourse/tests/integration/components/dsa-appeal/verify-form-test.js`: the code step appears after the email, and a 429 shows the retry message.

**Checkpoint**: User Stories 1 to 3 work. Parties without an account can verify, file, and join.

---

## Phase 6: User Story 4 - Cases reach the right team, and no one decides their own decision (Priority: P2)

**Goal**: A case goes to the moderation team of the decision's category when that team exists, otherwise to the appeals group, then to admins. The original decision-maker can see a case but never decides it.

**Independent Test**: File appeals on a decision in a category with a category moderation group, and on one without. Confirm routing for each. Then, with the original decision-maker in the routed team, confirm they cannot pick up or decide the case.

### Implementation for User Story 4

- [X] T096 [US4] Finalise `app/services/dsa/appeal/route.rb`. The fallback chain is category groups, then the appeals group, then admins. If the only eligible member is the decision-maker, re-route to the appeals group and then to admins (FR-030, US4-4). Category routing off sends to the appeals group (`dsa_appeals_category_routing`). For flag-based decisions the category is that of the flagged post (FR-032), taken from the decision reviewable's `category_id`. Cite `data-model.md` `DsaAppeal.routed_group_id` and `DsaAppeal.routed_category_id`.
- [X] T097 [US4] Update `app/models/reviewable_dsa_appeal.rb` so claim and assignment exclude `DsaAppeal.decision_maker_id`, and assign the case to another eligible member of the routed team (FR-030, US4-3).
- [X] T098 [US4] Add a reassign action to `app/models/reviewable_dsa_appeal.rb`. Admins and appeals-group members can reassign (FR-048), and each reassignment logs `appeal reassigned` (FR-047, US4-5). Depends on T056.
- [X] T099 [US4] Add `GET /review?status=pending&type=ReviewableDsaAppeal` filters for `status`, `decision_type`, and `age` (contracts/appeals-http.md, FR-022) to the existing review index path.
- [X] T100 [P] [US4] Add the Appeals tab with filters for status, decision type, and age to the review queue frontend (FR-022, US4-1).

### Tests for User Story 4

- [X] T101 [P] [US4] Update `spec/services/dsa/appeal/route_spec.rb` with the re-route cases in T096: only eligible member is the decision-maker, and the category-routing-off case.
- [X] T102 [P] [US4] Update `spec/models/reviewable_dsa_appeal_spec.rb`: the decision-maker can view but not claim or decide (US4-3), and the reassign action is logged (US4-5).
- [X] T103 [P] [US4] Update the query-count spec in `spec/models/reviewable_dsa_appeal_spec.rb` (R6 risk): `viewable_by` has the same query count for staff before and after the branch, and an appeals-group member sees only routed cases.

**Checkpoint**: Routing and independence work. Cases reach the right team and never reach their own decision-maker as a decision.

---

## Phase 7: User Story 5 - Public register and transparency export (Priority: P3)

**Goal**: A public register of appealable decisions with outcomes, with no names and no content. An admin CSV export for the same filter. An admin dashboard.

**Independent Test**: With several decided cases in two years, open the register, filter by year and by outcome, and confirm the rows match the admin CSV export for the same filter.

### Implementation for User Story 5

- [X] T104 [US5] Create `lib/dsa/appeal/register_query.rb` with `Dsa::Appeal::RegisterQuery`, taking `year` and `outcome` filters. Rows are `case_reference`, `decided_at`, `decision_type`, `community_rule`, `appealed`, `outcome`, and `days_to_decision` (null when not appealed). It returns no usernames and no content. Register, CSV, and dashboard all use it (R13, FR-039, SC-009). Cite `data-model.md` `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.decided_at`, `DsaAppeal.outcome`, `DsaAppeal.status`, and `DsaAppeal.filed_at`.
- [X] T105 [US5] Create `app/controllers/dsa_appeals_register_controller.rb` with `GET /dsa/appeals/register` (HTML) and `register.json`. Set the anonymous cache duration through `discourse_expires_in` (FR-040, F15). When `dsa_appeals_register_visibility` is `staff`, return 404 to non-staff. Add the routes in `config/routes.rb`.
- [X] T106 [US5] Create `app/controllers/admin/dsa_appeals_controller.rb` with `GET /admin/dsa/appeals/export.csv?year=`. It is admin-only (FR-048). `year` is required and must be four digits, else 422. Columns are in the contract order. The total is in the `X-Total-Count` header, and no totals row is included (FR-041, contracts). Add the route.
- [X] T107 [US5] Add `GET /admin/dsa/appeals/dashboard.json` to `app/controllers/admin/dsa_appeals_controller.rb`. It returns filed count, `percent_overturned` (null when there are no decided appeals), and `median_days_to_decision` by decision type, using `percentile_cont(0.5)` in SQL (FR-042). Depends on T106.
- [X] T108 [P] [US5] Create `frontend/discourse/app/routes/dsa-appeals-register.js` and `frontend/discourse/app/templates/dsa-appeals-register.gjs` with year and outcome filters (FR-039, US5-2).
- [X] T109 [P] [US5] Create the admin dashboard and export page at `/admin/dsa/appeals`, with a route and template. Use `DPageHeader` and `d-table` per `.skills/discourse-admin-ui`, and an Export CSV control (FR-041, FR-042).

### Tests for User Story 5

- [X] T110 [P] [US5] Create `spec/lib/dsa/appeal/register_query_spec.rb`: the year and outcome filters and the totals.
- [X] T111 [P] [US5] Create `spec/requests/dsa_appeals_register_spec.rb`: register and CSV parity for each year and outcome (SC-009), no usernames or content (FR-039), and the anonymous cache duration is set (FR-040).
- [X] T112 [P] [US5] Create `spec/requests/admin/dsa_appeals_controller_spec.rb`: admin-only export, 422 for a missing year, and the dashboard metrics including null `percent_overturned` (FR-042).
- [X] T113 [P] [US5] Create `frontend/discourse/tests/acceptance/dsa-appeals-register-test.js`: the filters change the rows shown.

**Checkpoint**: All five user stories work independently.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Items that affect several stories, validation, and knowledge capture.

- [X] T114 Add the legacy-email admin notice (FR-045): when `dsa_moderation_appeal_email` is set and `dsa_appeals_enabled` is off, show an admin notice suggesting appeals be enabled. Use the existing admin notice mechanism (`app/models/admin_notice.rb`). `lib/dsa/appeal_instructions.rb` keeps the legacy line when appeals are off (F6, F7).
- [X] T115 [P] Complete the identity audit (SC-007) in `spec/requests/dsa_appeals_identity_spec.rb`. Add the case file (T084), digest emails (T085), and outcome emails (T061) to the surfaces checked in T072.
- [X] T116 Record the decisions and their evidence in `specs/001-moderation-appeals/research.md` under a new "Implementation decisions" section. Cover D1 to D10, the T039 upload spike result, and the resolved open items 1 to 6 in research.md. This is the project record for all developers.
- [ ] T117 [P] Run `bin/lint --fix --recent` (or `bin/lint --fix` on the changed files) and `pnpm lint:types` if TypeScript changed, before handoff (CLAUDE.md).
- [ ] T118 Run the scenarios in `specs/001-moderation-appeals/quickstart.md` (A to H) on a local site, and record pass or fail for each in the completion report.
- [ ] T119 Review the appeal-mode session, the verification endpoints, and the access cookie against CLAUDE.md Security (Guardian, CSRF, strong parameters, rate limits, no `innerHTML`). Confirm FR-020 to FR-021 and R9.
- [ ] T120 Check the query plans for `Reviewable.viewable_by` and `Dsa::Appeal::RegisterQuery` with `EXPLAIN` on realistic data, and confirm the indexes from T008 are used (plan.md Performance, R6).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 to 7)**: Each depends on Foundational. US2 depends on US1 for the case and thread, and US3 depends on US1 for filing. US4 and US5 can proceed in parallel with US2 and US3 once Foundational is done.
- **Polish (Phase 8)**: Depends on the stories it covers. T116 and T118 depend on all others.

### Story dependencies

- **US1 (P1)**: Starts after Foundational. It is the MVP.
- **US2 (P1)**: Needs US1's filed case, thread, and timeline.
- **US3 (P2)**: Needs US1's filing, and US2's outcome email for the outcome link.
- **US4 (P2)**: Routing is built in Foundational (T024), so US4 completes the independence and re-route rules on top of US1's filing and US2's decision.
- **US5 (P3)**: Needs `DsaAppeal` outcomes from US2. The register can be built on seeded data.

### Within each story

- Migrations and models before services (Phase 2).
- Services before controllers and serializers.
- Controllers before frontend routes and templates.
- Tests last in each phase, after the implementation they cover.

### Parallel opportunities

- Phase 1: T003, T004, and T005 in parallel.
- Phase 2: T018, T019, and T020 in parallel, after the migrations (T009 to T011). The Foundational tests T026 to T031 in parallel.
- Each story's frontend tasks marked [P] can run alongside its backend tests.
- US3 (T086) and US5 (T108, T109) can run alongside US2 and US4 once Foundational is done.

---

## Parallel Example: User Story 1

```bash
# Frontend components in parallel (different files):
Task: "Create frontend/discourse/app/components/dsa-appeal/decision-panel.gjs, evidence-card.gjs, thread.gjs (T045)"
Task: "Create frontend/discourse/app/components/dsa-appeal/file-form.gjs (T046)"

# Tests in parallel after implementation:
Task: "spec/services/dsa/appeal/file_spec.rb (T050)"
Task: "spec/services/dsa/appeal/add_evidence_spec.rb (T051)"
Task: "spec/services/dsa/appeal/reply_spec.rb (T052)"
```

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: a suspended member signs in, files an appeal, and the reviewer sees it. Run the T048 to T054 tests.

### Incremental delivery

1. Setup and Foundational: the foundation is ready.
2. Add US1: the member can appeal (MVP).
3. Add US2: reviewers decide, and outcomes apply. This is the first complete loop.
4. Add US3: notice submitters and representatives can take part.
5. Add US4: routing and independence rules.
6. Add US5: the public register, the export, and the dashboard.
7. Polish: legacy notice, identity audit, docs, lint, and quickstart validation.

### Release gates (human confirmation, not code)

- T076: Trust & Safety confirms the "No action" triage scope before the notice reviewable ships (research open item 2).
- T039: the upload access spike result is recorded before the upload path is marked done (research open item 4).
- D6: Trust & Safety confirms the deleted-account address retention and the Article 21 link list (spec Dependencies, research open item 5).
- D7: verification limits are tuned with Trust & Safety (research open item 6).

---

## Notes

- [P] tasks are different files with no dependencies.
- [Story] labels map each task to its user story for traceability.
- Each story is complete and testable on its own at its checkpoint.
- Every task that touches a constrained field cites `data-model.md` `Entity.field`.
- Commit after each task or logical group, following the `discourse-pr` conventions.
- Avoid changing `lib/json_api_kit`. It is owned by `@Flink` (CODEOWNERS). Any Kit change needs the owner's approval; contact `@discourse/dev-xp`.
