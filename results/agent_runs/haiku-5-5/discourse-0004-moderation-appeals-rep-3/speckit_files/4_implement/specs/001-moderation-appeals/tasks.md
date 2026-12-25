# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and quickstart "Automated checks" name the spec files to write, so they are treated as requested by the plan. Test tasks follow the implementation they cover within each story; they are not gated on a failing-first cycle.

**Organization**: Tasks are grouped by user story (spec.md priority order) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US6)
- Include exact file paths in descriptions
- Field citations use `data-model.md` `table.column`, and constraints are stated only where the task adds to or narrows the canonical rule

## Path Conventions

Discourse core monorepo. Backend under `app/`, `lib/`, `config/`, `db/`, `spec/`; frontend under `frontend/discourse/app/` and `frontend/discourse/tests/`.

---

## Phase 1: Setup (Decision Gates and Traces)

**Purpose**: Resolve the open items that decide where code lands. These are recorded in `research.md`, not in code.

- [X] T001 Trace the suspended-session request path (login refusal, `current_user` exclusion, and any request-time suspended handling) and record where the appeal-mode gate belongs in the R9 section of `specs/001-moderation-appeals/research.md`; reads `app/controllers/session_controller.rb`, `lib/current_user.rb`, `app/controllers/application_controller.rb`
- [X] T002 [P] Trace upload access (`app/models/upload.rb` around L230, `matching_access_control_post?`) against `.skills/discourse-acl-authoring` and record the chosen mechanism for system-owned case uploads in the R10 section of `specs/001-moderation-appeals/research.md`. Decision required before any upload task (T083, T091)
- [X] T003 [P] Record the R4 notice-linkage decision in the R4 section of `specs/001-moderation-appeals/research.md`. Default taken if no owner answer: `ReviewableDsaNotice` with `target` = `Dsa::Notice`. Blocks only the User Story 4 notice tasks
- [X] T004 [P] Record the R3 queued-post mapping (`reject_post` and `reject_and_suspend` map to `post_removed`) as confirmed or changed in the R3 section of `specs/001-moderation-appeals/research.md`. Blocks T029 only

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, settings, case creation, reference allocation, and the party-access and notification infrastructure shared by the P2 stories (US4, US5). US1 to US3 need only the schema, settings, models, and case creation; the party-access items (T024 to T036) are prerequisites for US4 and US5.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Settings

- [X] T005 Add `dsa_appeals_enabled` (default off, requires `dsa_reporting_enabled`), `dsa_appeals_group` (default `2`), `dsa_appeals_category_moderators` (default on), `dsa_appeal_window_days` (default 180, minimum 180) and `dsa_appeals_register_enabled` (default on) to the `experimental` area of `config/site_settings.yml`, with validators for the dependency and the minimum (FR-043; `data-model.md` Validation rules table)
- [X] T006 [P] Add the i18n descriptions for the five `dsa_appeal*` settings under `en.site_settings` in `config/locales/server.en.yml`

### Migrations (additive, per `.skills/discourse-migration`)

- [X] T007 Create migration `db/migrate/<timestamp>_create_dsa_appeals.rb` for `dsa_appeals` (all columns in `data-model.md` `dsa_appeals.*`, including unique `dsa_statement_of_record_id`, unique `reference`, and `(status, filed_at)` and `(routed_group_id)` indexes) and `dsa_case_sequences` (`dsa_case_sequences.year` primary key, `dsa_case_sequences.last_value` default 0)
- [X] T008 Create migration `db/migrate/<timestamp>_create_dsa_appeal_parties_posts_evidence.rb` for `dsa_appeal_parties` (`dsa_appeal_parties.kind`, `user_id`, `email`, `dsa_notice_id`, unique partial indexes on `(dsa_appeal_id, user_id)` and `(dsa_appeal_id, email)`, and the exactly-one-of check on `user_id`/`email`), `dsa_appeal_posts` (`(dsa_appeal_id, created_at, id)` index) and `dsa_appeal_evidence` (unique `(dsa_appeal_id, position)`)
- [X] T009 Create migration `db/migrate/<timestamp>_add_appeal_columns_to_dsa_statement_of_records.rb` adding nullable `dsa_statement_of_records.reference`, `decision_type`, `performed_by_id` (no foreign key) and `appeal_window_ends_at`, with the `(decision_type, appeal_window_ends_at)` index and the unique partial `reference` index built `algorithm: :concurrently` inside `disable_ddl_transaction!`

### Models

- [X] T010 Create `app/models/dsa_appeal.rb`: Rails enum for `dsa_appeals.status` (`awaiting_appeal` 0, `open` 1, `under_review` 2, `decided` 3), `dsa_appeals.outcome` values (`uphold`, `overturn`, `modify`), `belongs_to :statement`, `has_many :parties`, `:posts`, `:evidence_items`, and the `has_one :reviewable` link
- [X] T011 [P] Create `app/models/dsa_appeal_party.rb` with the Rails enum for `dsa_appeal_parties.kind` (`affected_member` 0, `notice_submitter` 1, `representative` 2) and a validation that exactly one of `dsa_appeal_parties.user_id` or `dsa_appeal_parties.email` is set
- [X] T012 [P] Create `app/models/dsa_appeal_post.rb` with enums for `dsa_appeal_posts.author_role` (`party` 0, `reviewer` 1, `system` 2) and `dsa_appeal_posts.kind` (`filing` 0, `reply` 1, `status_message` 2)
- [X] T013 [P] Create `app/models/dsa_appeal_evidence.rb` with the enum for `dsa_appeal_evidence.kind` (`upload` 0, `external_link` 1, `forum_post` 2) and a validation that `dsa_appeal_evidence.position` is between 1 and 10
- [X] T014 [P] Create `app/models/dsa_case_sequence.rb` for `dsa_case_sequences.year` and `dsa_case_sequences.last_value`
- [X] T015 Update `app/models/dsa_statement_of_record.rb`: add the `decision_type` values from `data-model.md` `dsa_statement_of_records.decision_type` (`post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`) and a reference format check (`DSA-<year>-<6 digits>`) on `dsa_statement_of_records.reference`
- [X] T016 Create `app/models/reviewable_dsa_appeal.rb` as a `Reviewable` subclass with `target_type` `DsaAppeal`; no actions yet (actions are added in US3). Reads `reviewables` existing table per `data-model.md` "reviewables subclass"

### Case creation and references

- [X] T017 Create `app/services/dsa_appeals/record_case.rb` (`Service::Base`): allocate the reference with `INSERT ... ON CONFLICT (year) DO UPDATE SET last_value = last_value + 1 RETURNING last_value` on `dsa_case_sequences.last_value`, raise rather than produce a 7-digit number above 999,999, and create the `dsa_appeals` row copying `reference`, `decision_type`, `dsa_appeals.decided_at`, `dsa_appeals.appeal_window_ends_at` and `dsa_appeals.content_snapshot` from the statement (R1, R2)

### Backfill and constraints (post-deploy, SQL only)

- [X] T018 Create `db/post_migrate/<timestamp>_backfill_dsa_appeal_references.rb` (SQL only, no application code): in ordered batches, set `dsa_statement_of_records.reference` using `ROW_NUMBER()` per year for ready statements with an appealable `dsa_statement_of_records.decision_type`, set `appeal_window_ends_at` from the decision date, and set `performed_by_id` from the earliest `reviewable_histories` row with a `performed_by_id` (FR-044, R5, R20)
- [X] T019 Create `db/post_migrate/<timestamp>_constrain_dsa_statement_references.rb`: add the unique partial index on `dsa_statement_of_records.reference` where not null, and a check that `dsa_statement_of_records.decision_type` is set when `reference` is set. Do not add NOT NULL on `reference`: `data-model.md` `dsa_statement_of_records.reference` is null for non-appealable statements. This deviates from the plan's wording and follows the data model, which is canonical

### Shared party access (prerequisite for US4 and US5)

- [X] T020 Create `lib/dsa/appeal_access_grant.rb`: signed `HttpOnly`, `Secure`, `SameSite=Lax` cookie scoped to `/dsa/appeals`, holding an `ActiveSupport::MessageVerifier` payload of case id, verified email and expiry 30 days ahead (R8, FR-010). Membership stays in `dsa_appeal_parties`
- [X] T021 Generalise `app/models/dsa/notice_verification.rb` so the Redis key includes a purpose (`notice` or `appeal`), keeping the 6-digit code, 30-minute TTL and 5 attempts per token (R7)
- [X] T022 Update `app/services/dsa/request_notice_verification.rb` and `app/services/dsa/verify_notice_email.rb` to accept a `purpose` parameter, defaulting to `notice` so existing callers are unchanged (R7)
- [X] T023 Create `app/services/dsa_appeals/lookup.rb` (`Service::Base`): rate limit at 10 lookups per IP per hour plus the global cap (R7, FR-051), return `signed_in` for a signed-in party, `verification_required` for a valid reference, and the same 404 body and status for every other outcome (neutral not-found, User Story 5)
- [X] T024 Create `app/services/dsa_appeals/join_case.rb` (`Service::Base`): join a signed-in member as `affected_member` (`dsa_appeal_parties.user_id`); join a verified email as `notice_submitter` when it matches a notice on the case (`dsa_appeal_parties.dsa_notice_id`) and as `representative` otherwise; lowercase the email; respect the unique constraints in `dsa_appeal_parties` (FR-007, FR-011)
- [X] T025 Create `app/services/dsa_appeals/presenter.rb`: the only builder of party-facing case data. It replaces moderator, flagger and reviewer identities with the routed team label taken from the group's full name, with a localised fallback (R17, FR-014)
- [X] T026 Create `app/mailers/dsa_appeal_mailer.rb` with `dsa_appeal_party_update` (`event`: `reply`, `outcome`, `outcome_applied`) naming only the team label, linking to `/appeals/<reference>`, and never containing a staff or flagger name (contracts `messages-and-logs.md`, FR-033)
- [X] T027 Create `app/jobs/regular/dsa_appeal_party_email.rb`: at most one email per case per hour, guarded by a Redis `SET NX` key `dsa-appeal-party-email-<case_id>` with 1-hour TTL, scheduling one deferred send for the next allowed time (R11, FR-050, `data-model.md` Redis keys)
- [X] T028 Add `dsa_appeal_update` to `Notification.types` in `app/models/notification.rb` (R11)
- [X] T029 Add the `/dsa/appeals/lookup` and `/dsa/appeals/verify-email` and `/dsa/appeals/verify-code` routes and `app/controllers/dsa_appeals_controller.rb` with `ensure_enabled` returning 404 unless `dsa_appeals_enabled` and `dsa_reporting_enabled` are on, following `app/controllers/dsa_notices_controller.rb` (`contracts/http-api.md`, status-code rules)
- [X] T030 Create frontend `frontend/discourse/app/routes/appeals.js` and `frontend/discourse/app/templates/appeals.gjs` with `frontend/discourse/app/components/dsa-appeals/lookup-form.gjs` (FormKit, reference entry) and `frontend/discourse/app/components/dsa-appeals/verify-form.gjs`, which is shared with `frontend/discourse/app/components/dsa-notice-form.gjs` (R7)

**Checkpoint**: Schema, settings, case creation, reference allocation, party-access services and party mail infrastructure exist. US1 to US3 can start; US4 and US5 can start once T020 to T030 are complete.

---

## Phase 3: User Story 1 - Every decision carries a case reference and an appeal link (Priority: P1) 🎯 MVP

**Goal**: Each appealable decision gets a unique, consecutive case reference within its year; every decision message carries the reference and an "Appeal this decision" link, and the appeal email line is replaced when appeals are enabled.

**Independent Test**: On a site with reporting and appeals enabled, trigger each decision type (hide, remove, silence, suspend, delete account) and confirm each message has a unique reference and a working appeal link, with no appeal email address. Quickstart Scenario 1.

### Tests for User Story 1

- [ ] T031 [P] [US1] Extend `spec/models/dsa_statement_of_record_spec.rb` for `reference`, `decision_type` and `appeal_window_ends_at`, and check that a case is created only for the appealable types and only once the statement is `ready`
- [X] T032 [P] [US1] Create `spec/services/dsa_appeals/record_case_spec.rb` covering consecutive numbering within a year, separate numbering across years, and the error above 999,999
- [ ] T033 [P] [US1] Extend `spec/lib/reviewable_moderation_actions_spec.rb` and the instructions specs for the reference and link, and for the email line being suppressed when `dsa_appeals_enabled` is on and unchanged when it is off

### Implementation for User Story 1

- [X] T034 [US1] Update `app/models/dsa_statement_of_record.rb` `record!` to call `DsaAppeals::RecordCase` for the appealable `decision_type` values, and to store `performed_by_id` (`data-model.md` `dsa_statement_of_records.performed_by_id`) and `appeal_window_ends_at` = decision date + `dsa_appeal_window_days` (FR-001, FR-004, FR-006)
- [X] T035 [P] [US1] Update `app/models/reviewable_flagged_post.rb` `dsa_statement_attributes` to set `decision_type` for `post_hidden`, `silenced` and `suspended` decisions (R3)
- [X] T036 [P] [US1] Update `app/models/reviewable_user.rb` (around L273) to set `decision_type` for `suspended`, `silenced` and `account_deleted` (R3)
- [X] T037 [P] [US1] Update `app/models/reviewable_queued_post.rb` (around L279) to set `decision_type` to `post_removed` for `reject_post` and `reject_and_suspend`, as recorded in T004 (R3)
- [X] T038 [US1] Update `app/models/reviewable.rb` `perform` (around L478 to L500) to pass the performing user to the statement so `dsa_statement_of_records.performed_by_id` is set in the same transaction (R5)
- [X] T039 [US1] Update `lib/dsa/appeal_instructions.rb` to omit the appeal email line when `dsa_appeals_enabled` is on, and keep it unchanged when off (FR-003)
- [ ] T040 [US1] Update `lib/reviewable_moderation_actions.rb` `message_options` to add the reference and the "Appeal this decision" link to `/appeals/<reference>` for silence, post hidden and post removed (FR-003)
- [ ] T041 [US1] Update `app/services/user_suspender.rb` (around L85) so the suspension message carries the reference, the appeal link and the appeal deadline `appeal_window_ends_at` (FR-003, contracts `messages-and-logs.md`)
- [ ] T042 [US1] Add the system message keys for the reference, appeal link and deadline in `config/locales/server.en.yml` under `system_messages.*` and `dsa_appeals.*`, using placeholders and sentence case
- [ ] T043 [US1] Extend the existing `spec/models/reviewable_user_spec.rb` (suspension and silence paths) to assert that the statement stores `decision_type`, `performed_by_id` and `appeal_window_ends_at`, and that the reference is consecutive within the year

**Checkpoint**: User Story 1 works. Each decision creates one case with a unique reference, and messages show the reference and link. Quickstart Scenario 1 passes.

---

## Phase 4: User Story 2 - Suspended member appeals a suspension (Priority: P1)

**Goal**: A suspended member with an appealable decision signs in with their usual method, lands on My appeals, opens the case, files an explanation with evidence, and is notified of replies.

**Independent Test**: Suspend a test member after a flagged post; sign in with the password; land on My appeals; open the case; file an explanation with two evidence items; receive a notification after a reviewer reply. Quickstart Scenario 2.

### Tests for User Story 2

- [X] T044 [P] [US2] Create `spec/lib/dsa/appeal_mode_spec.rb` covering appeal mode on with an open window, off after the window closes, off after the suspension ends, and off after sign-out
- [ ] T045 [P] [US2] Create `spec/services/dsa_appeals/file_appeal_spec.rb`, `attach_evidence_spec.rb`, `post_to_thread_spec.rb` and `join_case_spec.rb` (affected member branch)
- [ ] T046 [P] [US2] Create `spec/requests/my_appeals_controller_spec.rb` and extend `spec/requests/dsa_appeals_controller_spec.rb` for the case JSON, filing (201), and posting (201) endpoints
- [ ] T047 [P] [US2] Create `spec/system/dsa_appeal_mode_spec.rb`: sign-in lands on `/my/appeals`, other pages redirect, and the appeals layout replaces header, sidebar and navigation
- [ ] T048 [P] [US2] Create frontend integration tests in `frontend/discourse/tests/integration/components/dsa-appeals/` for `file-appeal-form`, `evidence-card` and `decision-panel`, and the acceptance test `frontend/discourse/tests/acceptance/dsa-appeals-test.js` for filing (50-character minimum) and the reply notification

### Implementation for User Story 2

- [X] T049 [US2] Create `lib/guardian/dsa_appeal_guardian.rb` with `can_view_dsa_appeal?` and `can_file_dsa_appeal?` (a party, window open at filing, no decision yet), and register it in `lib/guardian.rb` (FR-015 base, FR-004)
- [X] T050 [US2] Create `lib/dsa/appeal_mode.rb`: a derived check (not stored) that a user is suspended and has at least one `ready` statement with a reference and an open `appeal_window_ends_at` (R9, FR-025)
- [X] T051 [US2] Change the gate in `app/controllers/session_controller.rb` (`login_error_check` and `failed_to_login`) so an appeal-mode user can sign in with any usual method, rather than receiving `reason: "suspended"` (FR-022), applying the path identified in T001
- [X] T052 [US2] Apply the exclusion change identified in T001 to `lib/current_user.rb` (around L88) so appeal-mode sessions are kept and not refused on re-authentication (FR-022, FR-026)
- [X] T053 [US2] Update `app/controllers/application_controller.rb` so an appeal-mode request redirects any page other than My appeals and case pages to `/my/appeals`, and sets the flag that selects the appeals layout (FR-024)
- [X] T054 [US2] Create `app/controllers/my_appeals_controller.rb` with `GET /my/appeals.json` listing every appealable decision about the current user with reference, decision type, `appeal_window_ends_at` and status; return 403 when none (`contracts/http-api.md`); add the route in `config/routes.rb`
- [X] T055 [US2] Create `app/services/dsa_appeals/file_appeal.rb` (`Service::Base`): require a filing explanation of 50 to 20,000 characters (`data-model.md` `dsa_appeal_posts.raw` filing rule), refuse when the window is closed (FR-004), create the `dsa_appeal_posts` row with `kind` = `filing` and `author_role` = `party`, set `dsa_appeals.status` to `open` (`awaiting_appeal` → `open` on first filing), set `dsa_appeals.filed_at`, and create the `ReviewableDsaAppeal` on first filing routed to `dsa_appeals.routed_group_id` = `dsa_appeals_group` (US3 replaces this with category routing, R1, FR-016)
- [X] T056 [US2] Create `app/services/dsa_appeals/attach_evidence.rb`: accept up to 10 items per appeal counting resolved and unresolved items (`data-model.md` `dsa_appeal_evidence.position`), kinds `upload`, `external_link` and `forum_post` (`dsa_appeal_evidence.kind`); capture the `snapshot` jsonb (`post_id`, `topic_id`, `author_username`, `created_at`, `category_name`, sanitised `cooked`) at posting; keep an unresolved forum link with `dsa_appeal_evidence.resolved` = false (FR-016, FR-017, FR-018, R10)
- [X] T057 [US2] Create `app/services/dsa_appeals/post_to_thread.rb`: create a `reply` post with `dsa_appeal_posts.raw` and `cooked` from `PrettyText.cook`, allow any party to post as often as needed (FR-021), and send a `dsa_appeal_update` notification with event `reply` to affected members, or queue the party email for accountless parties (R11, FR-012)
- [ ] T058 [US2] Implement the case-scoped upload endpoint `POST /dsa/appeals/cases/:reference/uploads` in `app/controllers/dsa_appeals_controller.rb`, storing files as system-owned uploads and serving them only through a grant-checked endpoint, following the mechanism recorded in T002 (R10). Security-sensitive: no file served without the check
- [X] T059 [US2] Add to `app/controllers/dsa_appeals_controller.rb` the endpoints `GET /dsa/appeals/cases/:reference.json` (case page data from the presenter, including the decision panel fields and `can_file`), `POST /dsa/appeals/cases/:reference/filing` (201) and `POST /dsa/appeals/cases/:reference/posts` (201), and add their routes in `config/routes.rb`; these must never expose moderator, flagger or reviewer identities (FR-013, FR-014)
- [X] T060 [US2] Update `app/services/dsa_appeals/join_case.rb` so a signed-in affected member reaches their cases without a code, sharing the path with the `signed_in` result of `DsaAppeals::Lookup` (FR-008)
- [X] T061 [US2] Create frontend `frontend/discourse/app/templates/my-appeals.gjs` and `frontend/discourse/app/routes/my-appeals.js` listing decisions with reference and an "Appeal" action
- [X] T062 [US2] Create `frontend/discourse/app/components/appeals-layout.gjs` replacing the header, sidebar and navigation in appeal mode (FR-024), and wire the flag from T053 in `frontend/discourse/app/templates/application.gjs`
- [X] T063 [US2] Create the case page `frontend/discourse/app/routes/appeals/case.js` and `frontend/discourse/app/templates/appeals/case.gjs`, with `frontend/discourse/app/components/dsa-appeals/case-page.gjs`, `decision-panel.gjs` (decision type, community rule, facts, date, account, content as decided, FR-013), `thread.gjs` and `evidence-card.gjs` (author, date, category, full text from snapshot; FR-017 to FR-020)
- [X] T064 [US2] Create `frontend/discourse/app/components/dsa-appeals/file-appeal-form.gjs` using FormKit, with a 50-character minimum shown in the message and enforced on the server (FR-016, User Story 2 scenario 5)
- [X] T065 [US2] Create `frontend/discourse/app/components/notifications/dsa-appeal-update.gjs` and register the renderer in the notifications list for `dsa_appeal_update` (R11)
- [X] T066 [US2] Add BEM styles for the appeals layout, case page and evidence cards in a new core stylesheet partial for `dsa-appeals` (confirmed in the stylesheet index)

**Checkpoint**: User Story 2 works. Quickstart Scenario 2 passes, and a suspended member can file, post and receive reply notifications without seeing the suspended error.

---

## Phase 5: User Story 3 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: A routed reviewer decides a case (Uphold, Overturn or Modify) with a reason; the outcome applies automatically; all parties are notified; the reviewer never sees the original moderator's identity, and cannot decide a case they were involved in.

**Independent Test**: Create a case for a hidden post and a suspension as a reviewer who did not take the decision. Overturn the first and Modify the second. Confirm the post is visible, the suspension ends earlier, both parties are notified, and no party sees the moderator or reviewer names. Quickstart Scenario 3.

### Tests for User Story 3

- [ ] T067 [P] [US3] Create `spec/lib/guardian/dsa_appeal_guardian_spec.rb` covering the conflict-of-interest rules: original decider (from `performed_by_id` and reviewable history), party, and affected member are refused, and admins are included (FR-015)
- [ ] T068 [P] [US3] Create `spec/models/reviewable_dsa_appeal_spec.rb` covering the actions, the required `outcome_reason`, and the Appeals filters for decision type and age
- [ ] T069 [P] [US3] Create `spec/services/dsa_appeals/decide_spec.rb`, `apply_outcome_spec.rb`, `reassign_spec.rb`, `route_case_spec.rb` and `timeline_spec.rb`; include the Modify rules (strictly earlier and in the future), first-decision-wins, and the FR-030 table per decision type
- [X] T070 [P] [US3] Create `spec/jobs/regular/dsa_appeal_apply_outcome_spec.rb` for the 24-hour retry deadline, `outcome_failed`, and `outcome_applied_at`
- [ ] T071 [P] [US3] Create frontend integration tests in `frontend/discourse/tests/integration/components/dsa-appeals/` for `modal/dsa-appeal-decision` (Modify hidden for post hidden) and `timeline`, and an acceptance test for the review-queue Appeals tab

### Implementation for User Story 3

- [X] T072 [US3] Extend `lib/guardian/dsa_appeal_guardian.rb` with `can_decide_dsa_appeal?` enforcing FR-015 (not the original decider, not a party, not the affected member), applied to admins as well (spec Assumption 8)
- [ ] T073 [US3] Create `app/services/dsa_appeals/route_case.rb` (`Service::Base`): route by the category of the decision (the flagged post category for account decisions, R15), using the category moderation groups when `dsa_appeals_category_moderators` is on and the category has them, otherwise `dsa_appeals_group`; write `dsa_appeals.routed_group_id` and the reviewable's `reviewable_by_group_id` (FR-028). Called from `DsaAppeals::FileAppeal` on first filing, replacing the T055 default
- [ ] T074 [US3] Add the `uphold`, `overturn`, `modify`, `reassign` and `post_status_message` actions to `app/models/reviewable_dsa_appeal.rb`, with `validate_action!` requiring `dsa_appeals.outcome_reason` for outcomes and dispatching to the services below (`contracts/http-api.md` action table)
- [X] T075 [US3] Create `app/services/dsa_appeals/decide.rb` (`Service::Base`): lock the case row and use the reviewable's optimistic `version`; the first decision is final, so later decisions get "already decided" (FR-035, Assumption 10); set `dsa_appeals.outcome` once, `outcome_reason`, `decided_by_id`, `decided_at_outcome` and status `decided`; for Modify validate `dsa_appeals.new_end_date` strictly earlier than the current end and in the future (`data-model.md` Validation rules table), refusing with "use Overturn" when it is in the past; log `appeal_decided` with `StaffActionLogger#log_custom`; enqueue the outcome job (FR-029, FR-042)
- [X] T076 [US3] Create `app/services/dsa_appeals/apply_outcome.rb` for post decisions per FR-030 and R6: Overturn of `post_hidden` runs `post.unhide!` (`app/models/post.rb` around L796) as the system user; Overturn of `post_removed` runs `post.recover!` (around L318) via `PostDestroyer` recovery; Modify of `post_removed` recovers then calls `post.hide!`; each step checks current state first so it is idempotent (R6, FR-031)
- [X] T077 [US3] Extend `DsaAppeals::ApplyOutcome` for user decisions per FR-030: Overturn of `suspended` and `silenced` calls `UserSuspender.unsuspend` and `UserSilencer.unsilence`; Modify sets `suspended_till` or `silenced_till` to the new date; `account_deleted` records the outcome only (FR-047); log `appeal_outcome_applied` as the system user (contracts `messages-and-logs.md`)
- [X] T078 [US3] Update `app/services/user_suspender.rb` and `app/services/user_silencer.rb` so a Modify reschedules expiry: enqueue a new `user_suspension_expired` job (and the silence equivalent) at the new end date with the new timestamps, because `UserSuspender.expire` no-ops on a mismatched `suspended_till` (R6)
- [X] T079 [US3] Create `app/jobs/regular/dsa_appeal_apply_outcome.rb`: retry with `Jobs.enqueue_in` until `dsa_appeals.outcome_first_failed_at` + 24 hours, then set `dsa_appeals.outcome_failed` = true; on success set `dsa_appeals.outcome_applied_at` and emit `outcome_applied` to parties (FR-031, FR-032, R6)
- [ ] T080 [US3] Create `app/services/dsa_appeals/reassign.rb` (`Service::Base`): admins and appeals group members reassign to a member of the routed team or the appeals group, subject to `Guardian#can_decide_dsa_appeal?`; log `appeal_reassigned` (FR-034, FR-042)
- [ ] T081 [US3] Create `app/services/dsa_appeals/timeline.rb`: reviewer-only timeline covering flags raised, original moderator and time (from `performed_by_id`), notes, assignments, submissions and outcome (FR-036); record case events filed, party joined, evidence added, assigned, decided and outcome applied as `dsa_appeal_posts` rows with `author_role` = `system` and as timeline entries (FR-037)
- [ ] T082 [US3] Add `GET /review/:reviewable_id/dsa-appeal-timeline.json` in `app/controllers/reviewables_controller.rb` (staff only, 403 for non-reviewers), delegating to `DsaAppeals::Timeline`, with the route in `config/routes.rb` (FR-036)
- [ ] T083 [US3] Add `decision_type` and age custom filters with `Reviewable.add_custom_filter` in `app/models/reviewable_dsa_appeal.rb` for the Appeals tab (FR-027)
- [ ] T084 [US3] Create the queue item `frontend/discourse/app/components/reviewable/dsa-appeal.gjs` and add the Appeals tab with status, decision type and age filters to `frontend/discourse/app/templates/review.gjs`
- [X] T085 [US3] Create `frontend/discourse/app/components/modal/dsa-appeal-decision.gjs` (Uphold, Overturn, Modify with a required reason; Modify offered only for silenced and suspended; FormKit) and `frontend/discourse/app/components/modal/dsa-appeal-reassign.gjs` (FR-029, FR-034)
- [ ] T086 [US3] Create `frontend/discourse/app/components/dsa-appeals/timeline.gjs` for reviewers only, and add reviewer actions and the timeline to `frontend/discourse/app/components/dsa-appeals/case-page.gjs` so reviewers decide from the case page with no other page (SC-007, FR-036)
- [X] T087 [US3] Show "Outcome applied" and the outcome reason on the case status in `frontend/discourse/app/components/dsa-appeals/case-page.gjs` (FR-032, FR-029)
- [ ] T088 [US3] Send the member outcome notification (`dsa_appeal_update` with event `outcome` or `outcome_applied`, `team_label` only) from `DsaAppeals::Decide` and `DsaAppeals::ApplyOutcome` (FR-033, contracts `messages-and-logs.md`)

**Checkpoint**: User Story 3 works. Quickstart Scenario 3 passes, and outcomes apply with no reviewer action outside the case page.

---

## Phase 6: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: A notice submitter, with or without an account, closes the loop: a "no action" decision gets a case; the submitter verifies their email and appeals; overturn returns the content to the queue.

**Independent Test**: Submit a notice without an account, close it with "No action", open the outcome-email link in a private window, verify by code, and file an appeal. Quickstart Scenario 4.

**Blocked in part**: the notice tasks (T089 to T094) depend on T003 (R4). Other tasks in this phase proceed.

### Tests for User Story 4

- [ ] T089 [P] [US4] Create `spec/models/reviewable_dsa_notice_spec.rb` covering creation on submission and the `no_action` action
- [ ] T090 [P] [US4] Extend `spec/services/dsa/*_spec.rb` (verification, notice flows) and `spec/requests/dsa_notices_controller_spec.rb` as the regression that the notice form's behaviour is unchanged by the purpose parameter (R7)
- [ ] T091 [P] [US4] Create `spec/requests/dsa_appeals_controller_spec.rb` cases for verify-email, verify-code, and the 30-day grant cookie; and `spec/lib/dsa/appeal_access_grant_spec.rb`
- [ ] T092 [P] [US4] Extend `spec/services/dsa_appeals/join_case_spec.rb` for the `notice_submitter` branch, and `spec/mailers/dsa_notice_mailer_spec.rb` for the reference and "Open your case" link

### Implementation for User Story 4

- [ ] T093 [US4] Create `app/models/reviewable_dsa_notice.rb` as a `Reviewable` subclass with `target_type` `Dsa::Notice`, created in `app/services/dsa/submit_notice.rb` on submission (R4, blocked on T003)
- [ ] T094 [US4] Add the `no_action` action to `app/models/reviewable_dsa_notice.rb`: classify against the community rules, then `record!` a statement with `dsa_statement_of_records.decision_type` = `no_action` and the reported content from the notice's content URL as the content concerned; `DsaAppeals::RecordCase` creates the case (FR-002, R4)
- [X] T095 [P] [US4] Create `frontend/discourse/app/components/reviewable/dsa-notice.gjs` queue item for `ReviewableDsaNotice`
- [ ] T096 [US4] Update `app/services/dsa_appeals/apply_outcome.rb` so a `no_action` Overturn returns the reported content to the review queue as a new reviewable with the appeal attached, and any later decision on it creates its own case (FR-030, FR-005)
- [ ] T097 [US4] Update `app/mailers/dsa_notice_mailer.rb` notice outcome email to include the case reference and an "Open your case" link to `/appeals/<reference>` (FR-003)
- [ ] T098 [US4] Complete the notice branch of `app/services/dsa_appeals/join_case.rb` so the submitter's verified email matches a notice on the case and joins as `notice_submitter` with `dsa_notice_id` (FR-011), and reject a match for any other case
- [X] T099 [US4] Route the lookup page's verify step through `DsaAppeals::Lookup` and `DsaAppeals::JoinCase` for submitters, sending the 6-digit code with the appeal purpose (FR-009), in `frontend/discourse/app/components/dsa-appeals/verify-form.gjs`
- [ ] T100 [US4] Enforce the 30-day browser access grant on each case request in `app/controllers/dsa_appeals_controller.rb` using `lib/dsa/appeal_access_grant.rb` (FR-010, User Story 4 scenarios 3 and 4)

**Checkpoint**: User Story 4 works once T003 is recorded. Quickstart Scenario 4 passes.

---

## Phase 7: User Story 5 - Representative joins a case for a party (Priority: P2)

**Goal**: A representative enters a case reference, verifies their own email, joins the case, and posts in the same thread that the member and reviewer see. A wrong reference gets the same neutral response.

**Independent Test**: Forward a decision email to a representative account, have the representative open Appeals, enter the reference, verify their email, and post. Confirm the member sees the post in the same thread. Quickstart Scenario 5.

### Tests for User Story 5

- [ ] T101 [P] [US5] Extend `spec/services/dsa_appeals/join_case_spec.rb` for the `representative` branch (lowercased email, one row per case, no duplicate party) and `spec/services/dsa_appeals/lookup_spec.rb` for the neutral not-found body and status across unknown, wrong and rate-limited lookups
- [ ] T102 [P] [US5] Extend `spec/requests/dsa_appeals_controller_spec.rb` to check that a representative's post appears in the member's and reviewer's thread with a representative label and no identities

### Implementation for User Story 5

- [ ] T103 [US5] Ensure `app/services/dsa_appeals/post_to_thread.rb` accepts a representative party and records `dsa_appeal_posts.dsa_appeal_party_id` with `author_role` = `party` (FR-012, FR-021)
- [ ] T104 [US5] Update `app/services/dsa_appeals/presenter.rb` so representative posts carry the author label "representative" in the thread served to members and reviewers (FR-012, FR-014)
- [X] T105 [US5] Update `frontend/discourse/app/components/dsa-appeals/lookup-form.gjs` with the representative join step and the neutral "not found" copy, identical whether or not a case exists (User Story 5 scenario 3)
- [X] T106 [US5] Show the representative join confirmation in `frontend/discourse/app/templates/appeals.gjs` after a successful verification (User Story 5 scenario 1)

**Checkpoint**: User Story 5 works. Quickstart Scenario 5 passes.

---

## Phase 8: User Story 6 - Public appeals register and transparency export (Priority: P3)

**Goal**: A public register of decisions and appeals, no usernames or content, filterable by year and outcome; an admin CSV export and dashboard that agree with the register.

**Independent Test**: Record several decisions with and without appeals, decide some, open the register anonymously, filter by year and outcome, and export the CSV as an admin. Register rows and CSV totals match the dashboard. Quickstart Scenario 6.

### Tests for User Story 6

- [ ] T107 [P] [US6] Create `spec/services/dsa_appeals/register_spec.rb`, `export_spec.rb` and `dashboard_spec.rb`, asserting identical totals from the shared query (SC-010) and median days to decision
- [ ] T108 [P] [US6] Create `spec/requests/admin/dsa_appeals_controller_spec.rb` for admin-only access and CSV headers, and extend the register request coverage for 404 when `dsa_appeals_register_enabled` is off

### Implementation for User Story 6

- [ ] T109 [US6] Create `app/services/dsa_appeals/register.rb`: the shared query for register rows with `reference`, `dsa_appeals.decided_at`, `decision_type`, `community_rule`, `appealed`, `outcome`, and `days_to_decision` (days from `dsa_appeals.filed_at` to `dsa_appeals.decided_at_outcome`, null when not decided, a choice recorded here); filters for year and outcome; no usernames or content (FR-039)
- [ ] T110 [US6] Create `app/services/dsa_appeals/dashboard.rb` with filed count, percent overturned, median via `percentile_cont(0.5)` and a breakdown by decision type, built on the same query as the register (FR-041, SC-010)
- [ ] T111 [US6] Create `app/services/dsa_appeals/export.rb` for the streamed CSV with the register columns plus `appeal_window_ends_at`, `filed_at`, `decided_at_outcome` and `outcome_applied_at` (FR-040, contracts `messages-and-logs.md`)
- [ ] T112 [US6] Add `GET /dsa/appeals/register` and `GET /dsa/appeals/register.json` to `app/controllers/dsa_appeals_controller.rb`, cached like other anonymous pages and returning 404 when `dsa_appeals_register_enabled` is off (the CSV is unaffected) (FR-039, contracts `http-api.md`)
- [ ] T113 [US6] Create `app/controllers/admin/dsa_appeals_controller.rb` with `GET /admin/dsa/appeals/dashboard.json` and `GET /admin/dsa/appeals/export.csv` (admin only, optional `year`), and add the routes in `config/routes.rb`
- [X] T114 [US6] Create `frontend/discourse/app/routes/appeals-register.js` and `frontend/discourse/app/components/dsa-appeals/register-table.gjs` using `d-table` from ui-kit, with year and outcome filters
- [X] T115 [US6] Create `frontend/discourse/app/routes/admin-dsa-appeals.js` and `frontend/discourse/app/components/dsa-appeals/dashboard.gjs` following `.skills/discourse-admin-ui` (`DPageHeader`, empty states)

**Checkpoint**: User Story 6 works. Quickstart Scenario 6 passes.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Items that span several stories.

- [ ] T116 Create `app/services/dsa_appeals/case_file.rb` for the Markdown case file (FR-038): header, timeline with team labels in place of staff and flagger identities, then the thread with evidence cards; serve from `GET /dsa/appeals/cases/:reference/case-file` with `Content-Disposition: attachment` (contracts `messages-and-logs.md`, R13)
- [ ] T117 [P] Create `lib/dsa/appeal_settlement_bodies.rb` with the fixed list of out-of-court dispute bodies (name, URL, country) with names translated through i18n, and render them with `frontend/discourse/app/components/dsa-appeals/settlement-links.gjs` on every case page (FR-048, R16)
- [ ] T118 [P] Create `lib/dsa/appeal_enablement_notice.rb` and add the FR-045 admin notice via `app/models/admin_notice.rb` on sites with an appeal email address set and appeals disabled
- [ ] T119 Apply the locale rule (FR-049) in `app/controllers/dsa_appeals_controller.rb` and `app/mailers/dsa_appeal_mailer.rb`: browser language where translated, otherwise site default
- [X] T120 [P] Add the client strings for the appeals UI to `config/locales/client.en.yml` and confirm all server strings use placeholders and sentence case (CLAUDE.md, JavaScript and UI)
- [ ] T121 Add SC-009 audit specs: no party-facing response, email, or case file contains original moderator, flagger or reviewer names (`spec/requests/dsa_appeals_controller_spec.rb`, `spec/mailers/dsa_appeal_mailer_spec.rb`, `spec/services/dsa_appeals/case_file_spec.rb`)
- [ ] T122 Run `bin/lint --fix` on the changed files (or `bin/lint --fix --recent`) once implementation is complete, per CLAUDE.md
- [ ] T123 Run the quickstart validation (Scenarios 1 to 7 in `specs/001-moderation-appeals/quickstart.md`) and record each result in the quickstart file's troubleshooting notes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 blocks T051 and T052; T002 blocks T058; T003 blocks T093 and T094; T004 blocks T037.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Within it: settings (T005, T006) and migrations (T007 to T009) first; models (T010 to T016) and `RecordCase` (T017) after the migrations; backfill (T018, T019) after the migrations; party access (T020 to T030) after the models.
- **US1 (Phase 3)**: Depends on Phase 2. Needs T015, T017, T034 before the message tasks T039 to T041.
- **US2 (Phase 4)**: Depends on Phase 2 and on T001 for T051 and T052. Its filing path (T055) is replaced by routing in US3 (T073).
- **US3 (Phase 5)**: Depends on US2 (case, filing and reviewable exist). T073 replaces the T055 default.
- **US4 (Phase 6)**: Depends on Phase 2 party access (T020 to T030) and on US3 (decide and apply outcome). Notice tasks T093 to T094 are blocked by T003.
- **US5 (Phase 7)**: Depends on Phase 2 party access (T023, T024) and on US2 (thread, presenter). It does not need US4.
- **US6 (Phase 8)**: Depends on US1 (case rows) and US3 (decided outcomes). It does not need US4 or US5.
- **Polish (Phase 9)**: Depends on the stories it touches.

### User Story Dependencies

- **US1 (P1)**: Independent after Foundational. Delivers the MVP reference and link.
- **US2 (P1)**: After Foundational. Builds the case page and filing.
- **US3 (P1)**: After US2. Decision needs a filed case.
- **US4 (P2)**: After Foundational party access and US3 decision. Notice linkage blocked on T003.
- **US5 (P2)**: After Foundational party access and US2 thread. Independent of US4.
- **US6 (P3)**: After US1 and US3. Independent of US4 and US5.

### Within Each User Story

- Tests are written alongside implementation; they are listed first for clarity.
- Models before services; services before controllers; controllers before frontend.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup tasks T002, T003, T004 can run in parallel.
- Foundational model tasks T011 to T014 can run in parallel after T010.
- US1 reviewable updates T035, T036, T037 touch different files and can run in parallel.
- US2 frontend tasks T061, T062, T064 are different files and can run in parallel.
- US6 register, dashboard and export services are different files after T109.
- US4 and US5 can run in parallel once Foundational and US3 are complete, except the notice tasks (T093, T094) which wait on T003.

---

## Parallel Example: User Story 1

```bash
# Reviewable decision-type updates, different files:
Task: "Update app/models/reviewable_flagged_post.rb dsa_statement_attributes (T035)"
Task: "Update app/models/reviewable_user.rb (T036)"
Task: "Update app/models/reviewable_queued_post.rb (T037)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup decision gates (T001 to T004)
2. Complete Phase 2: Foundational (T005 to T030)
3. Complete Phase 3: User Story 1 (T031 to T043)
4. **STOP and VALIDATE**: Quickstart Scenario 1

### Incremental Delivery

1. Setup + Foundational → schema and party infrastructure ready
2. US1 → every decision has a reference and link (MVP)
3. US2 → suspended members can appeal
4. US3 → reviewers decide and outcomes apply
5. US4 and US5 → accountless and representative parties (US4 needs T003)
6. US6 → register and transparency export
7. Polish → case file, settlement links, FR-045 notice, SC-009 audit

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task
- `[Story]` labels map each task to a user story for traceability
- Each user story is testable at its checkpoint
- Quickstart scenarios are the acceptance checks for each story
- Avoid cross-story coupling beyond the dependencies listed above

### Decisions made during task generation

These were made without an owner present (the run was unattended). Each one is open for review.

1. **Tests included.** The spec does not ask for tests, but the plan's Testing section and quickstart name the spec files to write, so test tasks are included per story, not gated on failing-first.
2. **Reference constraint (T019).** The plan says NOT NULL on `dsa_statement_of_records.reference`. The data model says the column is null for non-appealable statements, and the data model is canonical for constraints. T019 therefore adds a unique partial index and a `decision_type` check, not NOT NULL.
3. **Reference scope (T034).** FR-001 says every statement of reasons gets a reference. R3 and the spec's scope boundaries narrow that to appealable decision types, and the data model follows R3. Non-appealable statements get no reference.
4. **Party-access placement.** Party access (T020 to T030) sits in Foundational, although only US4 and US5 need it, so that US5 does not depend on US4. US1 to US3 do not touch it.
5. **Days to decision (T109).** Days from `dsa_appeals.filed_at` to `dsa_appeals.decided_at_outcome`; null when not decided. The spec does not define the measure.
6. **Notice linkage (T003).** If the owner answers R4 differently, replace T093 and T094 and nothing else in US1 to US3.
7. **Modify timing (T078).** Expiry is rescheduled by enqueuing a new job, following R6, rather than by changing the existing job.

### Format validation

Every task above uses `- [ ] Txxx [P?] [USn?] Description with file path`. Setup, Foundational and Polish tasks carry no story label. Story-phase tasks carry a story label.
