# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/appeals-api.md, contracts/register-and-export.md, quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing) and quickstart.md require RSpec and QUnit coverage, and SC-006/SC-009 are only verifiable by tests. Write each story's tests first and confirm they fail.

**Organization**: Tasks are grouped by user story. Paths follow plan.md (Rails + Ember monolith, core not plugin).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US6, mapping to spec.md
- Field constraints are cited as `data-model.md` `Entity.field`; the canonical definition is in data-model.md and is not repeated here.

## Guardrails (apply to every task)

- Use standard controllers and serializers. Do **not** touch `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb` or `config/api_changes/`. If a Kit need appears, stop and ask the engineer to contact `@discourse/dev-xp`.
- Load the `discourse-migration` skill before T004–T007; `discourse-service-authoring` before service tasks; `discourse-site-settings` before T003; `discourse-writing-rspec-tests` / `discourse-writing-js-tests` before test tasks; `discourse-frontend-conventions`, `discourse-warpdrive-models` and `discourse-admin-ui` before the matching frontend tasks.
- Party-facing output uses allow-list serializers only (FR-013). All strings translatable, sentence case. No plugin or library names in core comments.
- Run `bin/lint --fix <changed files>` once at the end (T069).

---

## Phase 1: Setup

- [ ] T001 Confirm baseline: read `app/models/dsa_statement_of_record.rb`, `app/services/dsa/`, `lib/dsa/appeal_instructions.rb`, `app/controllers/dsa_notices_controller.rb` and `app/controllers/dsa_statements_controller.rb`; note the extension points (statement creation, notice closure, message builders) in a scratch note, no file change
- [ ] T002 [P] Create empty namespaced directories and stubs: `app/services/dsa_appeal/`, `spec/services/dsa_appeal/`, `frontend/discourse/app/components/dsa-appeal/`, `spec/support/dsa_appeal_helpers.rb` (fabricators for statement with reference, appeal, party)
- [ ] T003 Add settings `dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_moderators`, `dsa_appeal_window_days` (min 180, FR-004), `dsa_appeals_register_enabled`, `dsa_dispute_settlement_links` to `config/site_settings.yml` (admin-only; expose only the computed enabled-and-reporting flag to the client per research R14), with `config/locales/server.en.yml` descriptions and a validator for the window minimum

---

## Phase 2: Foundational (blocks all stories)

**⚠️ No user story work starts until this phase is complete.**

- [ ] T004 Migration in `db/migrate/` adding columns and indexes to `dsa_statement_of_records` per data-model.md: `DsaStatementOfRecord.case_reference`, `.case_year`, `.case_number`, `.access_code_digest`, `.appeal_deadline_at`, `.appeal_kind`, `.appealable`, `.decided_by_id`, `.subject_user_id`, `.subject_post_id`, `.category_id`, `.user_history_id`, `.appeal_overturned_at`; plus `supports_suspension_history_id` from research R7 if distinct from `user_history_id`
- [ ] T005 Migration creating `dsa_case_reference_counters` (`DsaCaseReferenceCounter.year` PK, `.last_number`) in `db/migrate/`
- [ ] T006 Migration creating `dsa_appeals`, `dsa_appeal_parties`, `dsa_appeal_accesses` in `db/migrate/` per data-model.md (`DsaAppeal.status`, `.outcome`, `.outcome_reason`, `.modified_until`, `.apply_state`, `.team_group_ids`; `DsaAppealParty.role`, `.email_digest`; `DsaAppealAccess.token_digest`, `.expires_at`); parties key on `statement_id`, `appeal_id` nullable, unique indexes as specified
- [ ] T007 Migration creating `dsa_appeal_posts`, `dsa_appeal_evidence`, `dsa_appeal_events` in `db/migrate/` per data-model.md (`DsaAppealPost.raw`, `.author_role`; `DsaAppealEvidence.kind`, `.snapshot`; `DsaAppealEvent.event_type`, `.party_visible`, `.party_label`)
- [ ] T008 [P] Models `app/models/dsa_appeal.rb`, `dsa_appeal_party.rb`, `dsa_appeal_access.rb` with enums and validations from data-model.md (`DsaAppeal.status`, `.outcome`, `.apply_state`, `.outcome_reason`; `DsaAppealParty.role`; `DsaAppealAccess.expires_at` = now + 30 days); regenerate annotations
- [ ] T009 [P] Models `app/models/dsa_appeal_post.rb` (validates `DsaAppealPost.raw` length per data-model.md, cooks with restricted markdown, no mentions/onebox), `dsa_appeal_evidence.rb` (immutable: no update path; `DsaAppealEvidence.kind`; ≤10 per post), `dsa_appeal_event.rb` (`DsaAppealEvent.event_type`, `.party_visible`), `dsa_case_reference_counter.rb`
- [ ] T010 Extend `app/models/dsa_statement_of_record.rb` with associations (appeal, parties, events), `appeal_kind` enum (`DsaStatementOfRecord.appeal_kind`) and `appealable`/window helpers (`DsaStatementOfRecord.appeal_deadline_at`)
- [ ] T011 [P] Spec `spec/services/dsa_appeal/allocate_reference_spec.rb`: format `DSA-<year>-<6 digits>` (`DsaStatementOfRecord.case_reference`), UTC year, concurrent allocation yields no duplicates or gaps (FR-001)
- [ ] T012 Service `app/services/dsa_appeal/allocate_reference.rb`: row-locked increment of `DsaCaseReferenceCounter.last_number` inside the decision transaction; sets `DsaStatementOfRecord.case_year/case_number/case_reference`, generates access code (≥16 chars `SecureRandom`, store only `DsaStatementOfRecord.access_code_digest`), fixes `DsaStatementOfRecord.appeal_deadline_at` from `dsa_appeal_window_days` (FR-004)
- [ ] T013 Hook `AllocateReference` into the existing statement-of-record creation path (the code found in T001) and populate `decided_by_id`, `subject_user_id`, `subject_post_id`, `category_id`, `user_history_id`, `appeal_kind`, `appealable` (false for chat, FR-003/spec Assumptions); write a `decision_recorded` event
- [ ] T014 [P] Guardian extension `lib/guardian/appeal_guardian.rb` (`can_file_appeal?`, `can_review_appeal?`, `can_decide_appeal?` rejecting decision-maker, parties and non-team members, FR-026) included in `lib/guardian.rb`, with `spec/lib/guardian/appeal_guardian_spec.rb`
- [ ] T015 [P] Party access object `lib/dsa/appeal_party_access.rb` resolving a member or a signed party cookie to a party for one case only (FR-008/015); spec `spec/lib/dsa/appeal_party_access_spec.rb`
- [ ] T016 [P] `PartyView` presenter and event-labelling helper `lib/dsa/appeal_party_view.rb`: role labels (`affected_member | reporter | representative | moderation_team`) and team name ("<Site>/<Category> moderation team"), computed `party_label` at write time (FR-011/013, research R10)
- [ ] T017 [P] Shared leak spec `spec/support/shared_examples/dsa_appeal_party_leak.rb`: asserts no moderator/reviewer/flagger/reporter identity, internal note or score in a given payload (SC-006); reused by later stories
- [ ] T018 Routes in `config/routes.rb` for all endpoints in contracts/appeals-api.md and contracts/register-and-export.md, gated so every route 404s when `dsa_appeals_enabled` or `dsa_reporting_enabled` is off (shared `before_action` in a base concern `app/controllers/concerns/dsa_appeals_gate.rb`)
- [ ] T019 [P] Client strings skeleton in `config/locales/client.en.yml` and `server.en.yml` for appeals (sentence case, placeholders) — add keys incrementally per story
- [ ] T020 Backfill job/migration `db/post_migrate/` (or `Jobs::` per research R3a) assigning references in `created_at` order and a 180-day window (`DsaStatementOfRecord.appeal_deadline_at`) to `status = ready` statements (FR-006); spec `spec/jobs/dsa_backfill_case_references_spec.rb`
- [ ] T021 Timeline recorder `app/services/dsa_appeal/record_event.rb` writing `DsaAppealEvent` rows with `party_visible`/`party_label` (FR-033/034); spec alongside

**Checkpoint**: Schema, models, reference allocation, guardian, masking primitives ready.

---

## Phase 3: User Story 1 — Suspended member appeals a suspension (P1) 🎯 MVP

**Goal**: A suspended member signs in in appeal mode, sees My appeals, files an appeal with evidence and follows the thread.

**Independent Test**: Suspend a member via the review queue, sign in as them, file an appeal with evidence. (Deciding and applying the outcome is completed by US2; for a standalone check, decide via a console/spec helper calling `DsaAppeal::Decide` once T037–T038 exist.)

### Tests for US1

- [ ] T022 [P] [US1] Spec `spec/lib/dsa/appeal_mode_spec.rb`: eligibility only for a suspension supported by a statement in-window or an open case; unrelated older decision does not qualify (FR-021, edge case)
- [ ] T023 [P] [US1] Request spec `spec/requests/dsa_appeals_spec.rb`: `GET /my/appeals.json`, `GET /dsa/appeals/:reference.json`, `POST /dsa/appeals/:reference` (201; explanation bounds per `DsaAppealPost.raw`; deadline per `DsaStatementOfRecord.appeal_deadline_at`; one appeal per decision), reply, access-code rotation 204, leak shared example
- [ ] T024 [P] [US1] Request spec `spec/requests/dsa_appeal_mode_spec.rb`: appeal-mode session gets 403 JSON / redirect HTML for `/latest`, `/latest.json`, other APIs; allowed: appeals endpoints, notifications, drafts for own cases, case uploads, logout (FR-022)
- [ ] T025 [P] [US1] Spec `spec/services/dsa_appeal/capture_evidence_spec.rb`: own hidden/deleted post, decision's post, parent post captured; private/restricted links give "could not be attached" without existence leak; snapshot immutable (FR-018/019, `DsaAppealEvidence.snapshot`)
- [ ] T026 [P] [US1] Spec `spec/services/dsa_appeal/file_spec.rb` and `post_message_spec.rb`: silenced/new-member limits do not block (FR-017); max 10 evidence; replies allowed until decided, including after window
- [ ] T027 [P] [US1] System spec `spec/system/dsa_appeals_member_spec.rb` with page objects in `spec/system/page_objects/pages/dsa_appeals.rb`: sign in as suspended member → My appeals → file → see evidence cards
- [ ] T028 [P] [US1] QUnit tests `frontend/discourse/tests/unit/routes/dsa-appeal-route-guard-test.js` and integration tests for case page/evidence card components in `frontend/discourse/tests/integration/components/dsa-appeal/`

### Implementation for US1

- [ ] T029 [P] [US1] `lib/dsa/appeal_mode.rb` (`eligible?(user)`, allow-list of controller actions) and `app/controllers/concerns/` enforcement hook in `ApplicationController` (fail closed, JSON 403 / HTML redirect to `/my/appeals`)
- [ ] T030 [US1] Update `SessionController` (password, social, passkey, email-code login paths) to admit eligible suspended users in appeal mode instead of the suspended error; serialize `appeal_mode` in the current-user serializer (depends on T029)
- [ ] T031 [P] [US1] Service `app/services/dsa_appeal/capture_evidence.rb` (link parsing, `Guardian#can_see?` plus explicit allowances, SSRF-safe: no external fetch beyond existing onebox) and endpoint `POST /dsa/appeals/:reference/evidence/preview`
- [ ] T032 [US1] Service `app/services/dsa_appeal/file.rb` (creates `DsaAppeal` open, filing post, evidence, `appeal_filed` event, then calls routing from US2 `Route` when available else appeals group) and `app/services/dsa_appeal/post_message.rb` (reply; secure uploads via `UploadCreator`, bypassing Post limits)
- [ ] T033 [US1] `app/controllers/dsa_appeals_controller.rb`: `index` (`/my/appeals`), `show`, `create`, `posts`, `access_code` (rotate/re-deliver), evidence preview, uploads streaming `GET /dsa/appeals/:reference/uploads/:sha1` (party/reviewer only, never public, FR-014)
- [ ] T034 [P] [US1] Party allow-list serializers `app/serializers/dsa_appeal_party_serializer.rb` (case page, thread with role labels, evidence, party timeline projecting only `event_type`, `party_label`, `created_at`) and my-appeals list serializer
- [ ] T035 [P] [US1] MessageBus channel `/dsa-appeals/:reference` restricted to parties/reviewers and member notification type `dsa_appeal_update` (`Notification.types`, data `{reference, event}`) in `app/models/notification.rb` and notification renderer
- [ ] T036 [P] [US1] Extend `lib/dsa/appeal_instructions.rb` so suspension/silence/post hidden/removed messages and emails include reference, deadline and appeal link with access code, replacing `dsa_moderation_appeal_email` when enabled; chat/non-appealable keep email line (FR-003, SC-002); spec `spec/lib/dsa/appeal_instructions_spec.rb`
- [ ] T037 [P] [US1] Frontend routes `frontend/discourse/app/routes/my-appeals.js`, `dsa-appeal.js`, router entries, route guard redirecting appeal-mode users (UX only), and dedicated appeals layout template without header/sidebar (research R13)
- [ ] T038 [P] [US1] WarpDrive models in `frontend/discourse/app/data/` for appeal/case (per `discourse-warpdrive-models` skill) with Fields types
- [ ] T039 [US1] Components `frontend/discourse/app/components/dsa-appeal/` (`case-page.gjs`, `decision-panel.gjs`, `thread.gjs`, `evidence-card.gjs`, `appeal-form.gjs` using FormKit and ui-kit, BEM styles in `frontend/discourse/app/stylesheets/`), dispute-settlement links section hidden when empty (FR-035), locale from browser for accountless (FR-035)

**Checkpoint**: US1 deliverable: member can sign in in appeal mode, view, file and converse.

---

## Phase 4: User Story 2 — Reviewer routes, reviews and decides (P1)

**Goal**: Reviewers see routed appeals under the review-queue Appeals tab, reply as the team, and decide; outcomes apply automatically.

**Independent Test**: File appeals for each decision type in categories with and without moderation groups; verify routing, decision-maker exclusion, each FR-028 outcome and notifications.

### Tests for US2

- [ ] T040 [P] [US2] Specs `spec/services/dsa_appeal/route_spec.rb` and `assign_spec.rb`: category groups vs appeals group, no-category fallback, decision-maker excluded even if admin, system decisions exclude nobody, flagged unassigned (`DsaAppeal.flagged_unassigned_at`), party reviewer excluded (FR-025/026)
- [ ] T041 [P] [US2] Spec `spec/services/dsa_appeal/decide_spec.rb`: reason minimum per `DsaAppeal.outcome_reason`, Modify only on allowed kinds with `DsaAppeal.modified_until` earlier than current end, past date ends restriction, terminal status (FR-027)
- [ ] T042 [P] [US2] Specs `spec/services/dsa_appeal/apply_outcome_spec.rb` and `spec/jobs/dsa_apply_appeal_outcome_spec.rb`: every row of the FR-028 table, `apply_state` values (`DsaAppeal.apply_state`) incl. nothing_to_apply, other_restriction_remains, expired-silence overturn sets `DsaStatementOfRecord.appeal_overturned_at`, 24 h retry then failed, idempotent, no "lifted" message before applied
- [ ] T043 [P] [US2] Request spec `spec/requests/dsa_appeals_review_spec.rb` for all reviewer endpoints (scoping, assign, decision 200/422, remove party 204) plus leak shared example on party views of reviewer replies/notifications/emails (FR-013)
- [ ] T044 [P] [US2] System spec `spec/system/dsa_appeals_review_spec.rb` and QUnit for the Appeals tab filters/overdue marker

### Implementation for US2

- [ ] T045 [P] [US2] Service `app/services/dsa_appeal/route.rb` (sets `DsaAppeal.team_group_ids` per FR-025, R8)
- [ ] T046 [P] [US2] Service `app/services/dsa_appeal/assign.rb` (rejects decision-maker/party, admin or appeals-group reassign, `assigned`/`reassigned` events, admin log per FR-034, admin alert when unassignable)
- [ ] T047 [US2] Service `app/services/dsa_appeal/decide.rb` (policies via `can_decide_appeal?`; transaction recording outcome, enqueue `Jobs::DsaApplyAppealOutcome`; first reviewer action moves `open → under_review`)
- [ ] T048 [US2] Service `app/services/dsa_appeal/apply_outcome.rb` reusing `PostRevealer`/`PostDestroyer`/`PostRecovery`/`UserSilencer`/`UserSuspender` per R9; "no action" overturn returns content to review queue with appeal attached; account-deleted records outcome only; writes `outcome_applied`/`outcome_failed` events
- [ ] T049 [P] [US2] Jobs `app/jobs/regular/dsa_apply_appeal_outcome.rb` (retry for 24 h), `app/jobs/scheduled/dsa_appeal_outcome_failure_alert.rb` (admins alerted, "Outcome not applied"), `app/jobs/scheduled/dsa_appeal_overdue_check.rb` (open > 14 days)
- [ ] T050 [P] [US2] Service `app/services/dsa_appeal/remove_party.rb` (revokes `DsaAppealAccess`, `party_removed` event; FR-016)
- [ ] T051 [US2] `app/controllers/dsa_appeals_review_controller.rb` and `app/serializers/dsa_appeal_reviewer_serializer.rb` (real authors, internal timeline FR-033); team-label for reviewer posts; admin logs via `StaffActionLogger` for decide/apply/reassign (FR-034)
- [ ] T052 [P] [US2] Party notifications/emails for outcome and reviewer replies signed by the moderation team (FR-029), email `app/jobs/regular/dsa_send_appeal_reply_email.rb` throttled once/hour/case (FR-015)
- [ ] T053 [P] [US2] Frontend `frontend/discourse/app/routes/review/appeals.js`, Appeals tab in review queue, reviewer case view with decision panel component `decision-panel-reviewer.gjs` (FormKit; outcome, reason, `modified_until`), assign control, remove-party control, overdue badge

**Checkpoint**: US1 + US2 give the full suspended-member lifecycle (quickstart scenarios 1–2, 8).

---

## Phase 5: User Story 3 — Notice submitter contests "no action" (P2)

**Goal**: A notice submitter, with or without account, gets a case and can appeal.

**Independent Test**: Submit notice, close with "No action", open outcome-email link signed out, verify email code, appeal, have a reviewer decide.

### Tests for US3

- [ ] T054 [P] [US3] Specs `spec/services/dsa_appeal/join_spec.rb` and `verify_access_spec.rb`, request spec `spec/requests/dsa_appeals_join_spec.rb`: 202 token identical for unknown case/wrong code, 404 generic on failure, role by notice-email match (`DsaAppealParty.role`), cookie 30 days (`DsaAppealAccess.expires_at`), re-verify after expiry, rate limits mirror `Dsa::NoticeRateLimiter`; "no action" case creation and outcome email content

### Implementation for US3

- [ ] T055 [US3] "No action" button in the notice message and handler recording a decision with `appeal_kind: no_action` and the notice's post as `DsaStatementOfRecord.subject_post_id` (FR-002), in the existing notice-closure code (`app/controllers/dsa_statements_controller.rb` or services found in T001); outcome email includes reference and Appeal link (FR-003); author of reported content not notified (FR-007)
- [ ] T056 [US3] Services `app/services/dsa_appeal/verify_access.rb` and `join.rb` reusing `Dsa::RequestNoticeVerification`/`Dsa::VerifyNoticeEmail`; create `DsaAppealParty` (`email_digest`, `notice_id` match) and `DsaAppealAccess` (hashed `token_digest`), signed `HttpOnly` `SameSite=Lax` cookie; endpoints `POST /dsa/appeals/join/verify-email` and `/join` in `dsa_appeals_controller.rb`
- [ ] T057 [P] [US3] Frontend join flow component `frontend/discourse/app/components/dsa-appeal/join-form.gjs` and route (reference, optional code from link, email, 6-digit code); reporter view of account concerned limited to public visibility (FR-012)

**Checkpoint**: Quickstart scenario 3 passes.

---

## Phase 6: User Story 4 — Representative (P2)

**Goal**: A representative joins with reference + access code + verified email and posts in the thread.

**Independent Test**: Use a forwarded decision email to join with a fresh address, post, member sees the post.

- [ ] T058 [P] [US4] Specs in `spec/requests/dsa_appeals_join_spec.rb` (extend): reference only → refused identically to unknown case; valid code + non-notice email → representative; notice email → submitter; representative posts appear to the member by role only; removed party loses access immediately (SC-009)
- [ ] T059 [US4] Ensure `Join` enforces access-code check against `DsaStatementOfRecord.access_code_digest` (constant-time compare) before sending any email code, and an Appeals entry page `frontend/discourse/app/routes/dsa-appeals-join.js` with reference and access-code fields (extends T056/T057)

**Checkpoint**: Quickstart scenario 4 passes.

---

## Phase 7: User Story 5 — Public register and export (P3)

**Goal**: Anonymous register and admin CSV/totals.

**Independent Test**: Create cases of varied outcome/year; check register and filters anonymously; download CSV as admin; non-admin 403.

- [ ] T060 [P] [US5] Specs `spec/services/dsa_appeal/export_register_spec.rb`, `spec/requests/dsa_appeals_register_spec.rb`: allowed fields only, filters `year`/`outcome`, pagination, 404 when `dsa_appeals_register_enabled` off, chat/non-appealable excluded, CSV admin-only streamed, totals (filed, overturned share, median via `percentile_cont`, per type)
- [ ] T061 [US5] Implement `app/services/dsa_appeal/export_register.rb`, `app/controllers/dsa_appeals_register_controller.rb`, `app/serializers/dsa_appeal_register_entry_serializer.rb`, `app/controllers/admin/dsa_appeals_controller.rb` (export.csv, totals.json, reassign) per contracts/register-and-export.md; frontend `frontend/discourse/app/routes/dsa-appeals-register.js` with filters and admin page for totals/export (use `discourse-admin-ui` skill); admin notice for sites with `dsa_moderation_appeal_email` (FR-036)

---

## Phase 8: User Story 6 — Case file download (P3)

**Goal**: Parties and reviewers download a self-contained case file.

**Independent Test**: Download as each party type for a case with reviewer replies, notes, flaggers, moderators; nothing forbidden by FR-013 appears.

- [ ] T062 [P] [US6] Spec `spec/services/dsa_appeal/build_case_file_spec.rb` and request spec for `GET /dsa/appeals/:reference/case-file` (party-safe for parties via leak shared example, full for reviewers, 403 otherwise)
- [ ] T063 [US6] Service `app/services/dsa_appeal/build_case_file.rb` (self-contained HTML from the party view or reviewer view) and controller action in `dsa_appeals_controller.rb`; download buttons in `case-page.gjs`

---

## Phase 9: Polish & Cross-Cutting

- [ ] T064 [P] Account deletion/anonymisation: scrub party rows and `DsaAppealPost.author_user_id` in `UserDestroyer`/anonymiser while keeping register fields (R15); spec
- [ ] T065 [P] Appeals disabled/reporting disabled behaviour: new appeals stop, messages revert to email line, open cases remain usable; spec in `spec/requests/dsa_appeals_spec.rb`
- [ ] T066 [P] Security pass: rate limits on all accountless endpoints, XSS review of cooked thread and evidence snapshots, uploads never public, guess-testing references (SC-009); add specs where gaps found
- [ ] T067 [P] Developer docs update under `docs/` describing the appeals architecture and masking rules; confirm `CODEOWNERS` JSON:API Kit section untouched
- [ ] T068 Run quickstart.md automated checks and manual scenarios 1–8; fix failures
- [ ] T069 Run `bin/lint --fix` on all changed files, then `bin/rspec` and `bin/qunit` commands from quickstart.md

---

## Dependencies & Execution Order

- **Setup (1)** → **Foundational (2)** → stories. Within Foundational: T004–T007 (migrations, sequential) → T008–T010 → T012–T013; T014–T017, T019 parallel after models.
- **US1 (P1)** depends on Phase 2 only. **US2 (P1)** depends on Phase 2 and uses US1's `File`/thread (T032–T033); its Route (T045) is wired into T032. Full "decided and applied" check for US1 needs US2.
- **US3 (P2)** needs Phase 2 and US1 case page/controller; **US4 (P2)** extends US3's `Join` (T056); **US5** and **US6** need only Phase 2 plus existing cases (US6 needs the case page from US1 for UI).
- Within a story: tests → models/services → controllers → frontend. Shared file `dsa_appeals_controller.rb` is edited by T033, T056, T063: do these sequentially.

## Parallel Examples

```text
Foundational: T011 [P], T014 [P], T015 [P], T016 [P], T017 [P] after T010
US1 tests:    T022–T028 together
US1 impl:     T029, T031, T034, T035, T036, T037, T038 together; then T030, T032, T033, T039
US2 impl:     T045, T046, T049, T050, T052, T053 together; then T047 → T048 → T051
US5 / US6:    can be staffed in parallel once Phase 2 is complete
```

## Implementation Strategy

- **MVP**: Phase 1 + 2 + US1 + the decide/apply core of US2 (T040–T042, T045–T049) — a suspended member can appeal and a reviewer's decision lifts the suspension.
- **Incremental**: add US2 UI (T051–T053) → US3 → US4 → US5 → US6 → Polish. Ship behind `dsa_appeals_enabled` (default off) so each increment is inert until enabled.
- Stop at each checkpoint and run the matching quickstart scenario.
