---

description: "Task list for implementing Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md ("Security verification") makes nine test suites part of the feature, and the spec's success criteria SC-005 to SC-010 are stated as results "in testing". Each story therefore has test tasks; write them first and see them fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Stories appear in the spec's priority order (P1: US1–US3, P2: US4–US7, P3: US8–US10).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Server: `app/`, `lib/`, `config/`, `db/`, `spec/` at the repository root (Discourse core, `Dsa::` namespace)
- Interface: `frontend/discourse/app/`, tests in `frontend/discourse/tests/`
- Design documents referred to below (`data-model.md`, `research.md`, `contracts/…`, `quickstart.md`, `plan.md`, `spec.md`) are in `specs/001-moderation-appeals/`
- `Entity.field` citations (for example `Dsa::Decision.reference`) point at the field's definition in `data-model.md`, which is the only source for column types, nullability, defaults, enum values and length rules

## Rules that apply to every task

- Follow `CLAUDE.md`. Load the named skill before the matching kind of work: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-site-settings` (settings), `.skills/discourse-writing-rspec-tests` (RSpec), `.skills/discourse-writing-js-tests` (QUnit), `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` (interface), `.skills/discourse-admin-ui` (admin screens).
- Do not change the JSON:API Kit or any path in the **JSON:API Kit** section of `CODEOWNERS` (research R21). If a task seems to need it, stop and report instead.
- Party serializers are allow-lists in `app/serializers/dsa/appeals/party/`; reviewer serializers are separate classes in `app/serializers/dsa/appeals/reviewer/`. Never share a class between them (research R7).
- Every endpoint obtains its case through `Dsa::Appeals::CaseAccess` and nothing else (research R8).
- Use `bin/rspec`, `bin/qunit`, `bin/rake`, `bin/lint`; run `bin/lint --fix` once at the end (T158), not after each task.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and a known-good baseline. Nothing here changes behaviour while `dsa_appeals_enabled` is off.

- [X] T001 Confirm the baseline before changing anything: run `bin/rspec spec/models/dsa spec/services/dsa spec/lib/dsa spec/requests/dsa_notices_controller_spec.rb spec/system/dsa_notice_spec.rb` and note any existing failure in `specs/001-moderation-appeals/tasks.md` under Notes
- [X] T002 Add the six settings from the "Site settings" table of contracts/settings-and-messages.md beside the existing DSA settings in `config/site_settings.yml` (names, types, defaults, client flags and the 180 minimum exactly as in that table)
- [X] T003 Add the validations in `lib/site_settings/validations.rb`: `dsa_appeals_enabled` cannot be turned on unless `dsa_reporting_enabled` is on, and `dsa_reporting_enabled` cannot be turned off while `dsa_appeals_enabled` is on (FR-072), with error strings in `config/locales/server.en.yml`
- [X] T004 [P] Add the setting descriptions to `config/locales/server.en.yml`; the `dsa_appeals_group` description must say that members can decide appeals routed to the group, subject to their own permissions (research R12 "Consequence recorded")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Decision records, the tables, the single access decision, the two serializer families and the decision-message text that every story builds on (plan.md delivery stages 1 and 2)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T005 Generate (`bin/rails generate migration CreateDsaAppealsTables`) and write the pre-deploy migration in `db/migrate/` that creates every table under "New tables" in data-model.md with its columns and indexes, and adds the `Dsa::Notice.status`, `Dsa::Notice.closed_at`, `Dsa::Notice.closed_by_id`, `Dsa::Notice.outcome`, `Dsa::Notice.resolved_post_id` and `Dsa::Notice.outcome_sent_at` columns to `dsa_notices`; the two tables without a model are defined by `dsa_decision_sequences.year`, `dsa_decision_sequences.last_number`, `dsa_decision_notices.decision_id`, `dsa_decision_notices.notice_id` and `dsa_decision_notices.created_at` in data-model.md (including its unique pair)
- [X] T006 Generate (`bin/rails generate migration BackfillDsaDecisions`) and write the second pre-deploy migration in `db/migrate/`, SQL only, as step 2 of "Migrations" in data-model.md: one `dsa_decisions` row per existing statement of reasons with kind `other` pending the catch-up job, references numbered per year, the deadline formula given there, seeded `dsa_decision_sequences`, and no rows on a fresh install (FR-007)
- [X] T007 Run `bin/rake db:migrate` and `RAILS_ENV=test bin/rake db:migrate`, then regenerate `db/structure.sql` (`bin/rake db:dump_structure`) and confirm `bin/rake db:check_structure_dump` passes

### Models

- [X] T008 [P] Create `Dsa::Decision` in `app/models/dsa/decision.rb` and the scoped current value `Dsa::Decision::Current` in `app/models/dsa/decision/current.rb` (research R3), mapping data-model.md fields `Dsa::Decision.reference`, `Dsa::Decision.reference_year`, `Dsa::Decision.reference_number`, `Dsa::Decision.kind`, `Dsa::Decision.appealable_in_product`, `Dsa::Decision.statement_of_record_id`, `Dsa::Decision.reviewable_id`, `Dsa::Decision.action_id`, `Dsa::Decision.decided_at`, `Dsa::Decision.appeal_deadline_at`, `Dsa::Decision.decided_by_id`, `Dsa::Decision.excluded_user_ids`, `Dsa::Decision.target_user_id`, `Dsa::Decision.target_email_digest`, `Dsa::Decision.target_was_staff`, `Dsa::Decision.post_id`, `Dsa::Decision.topic_id`, `Dsa::Decision.category_id`, `Dsa::Decision.content_url`, `Dsa::Decision.community_rule`, `Dsa::Decision.facts`, `Dsa::Decision.restriction_ends_at`, `Dsa::Decision.snapshot`, `Dsa::Decision.anonymous_viewable`, `Dsa::Decision.effect_markers`, `Dsa::Decision.content_withheld_at`, `Dsa::Decision.content_withheld_by_id` and `Dsa::Decision.content_withheld_description`; implement the "Rules" listed under that table, atomic reference allocation from `dsa_decision_sequences` (research R2), the "Appealable now" derived value, and removal of dependent records as in "Account lifecycle"
- [X] T009 [P] Create `Dsa::AppealCase` in `app/models/dsa/appeal_case.rb`, mapping data-model.md fields `Dsa::AppealCase.decision_id`, `Dsa::AppealCase.status`, `Dsa::AppealCase.filed_at`, `Dsa::AppealCase.filed_by_party_id`, `Dsa::AppealCase.routed_team`, `Dsa::AppealCase.routed_category_id`, `Dsa::AppealCase.assigned_to_id`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.outcome_reason`, `Dsa::AppealCase.outcome_reason_cooked`, `Dsa::AppealCase.outcome_team_label`, `Dsa::AppealCase.modified_ends_at`, `Dsa::AppealCase.decided_at`, `Dsa::AppealCase.decided_by_id`, `Dsa::AppealCase.application_status`, `Dsa::AppealCase.application_result`, `Dsa::AppealCase.applied_at`, `Dsa::AppealCase.application_attempts`, `Dsa::AppealCase.returned_reviewable_id` and `Dsa::AppealCase.lock_version`, with the state transitions and "Rules" listed under that table
- [X] T010 [P] Create `Dsa::AppealParty` in `app/models/dsa/appeal_party.rb`, mapping data-model.md fields `Dsa::AppealParty.public_id`, `Dsa::AppealParty.decision_id`, `Dsa::AppealParty.role`, `Dsa::AppealParty.principal_party_id`, `Dsa::AppealParty.user_id`, `Dsa::AppealParty.email`, `Dsa::AppealParty.display_name`, `Dsa::AppealParty.notice_id`, `Dsa::AppealParty.locale`, `Dsa::AppealParty.representative_code_version`, `Dsa::AppealParty.joined_at`, `Dsa::AppealParty.removed_at`, `Dsa::AppealParty.removed_by_party_id`, `Dsa::AppealParty.removed_by_user_id`, `Dsa::AppealParty.reply_emails_stopped_at` and `Dsa::AppealParty.last_reply_email_at`, with a `side` method and the "Rules" listed under that table
- [X] T011 [P] Create `Dsa::AppealAccess` in `app/models/dsa/appeal_access.rb`, mapping data-model.md fields `Dsa::AppealAccess.party_id`, `Dsa::AppealAccess.token_digest`, `Dsa::AppealAccess.expires_at`, `Dsa::AppealAccess.revoked_at` and `Dsa::AppealAccess.last_used_at`, with the validity rule stated under that table
- [X] T012 [P] Create `Dsa::AppealSubmission` in `app/models/dsa/appeal_submission.rb`, mapping data-model.md fields `Dsa::AppealSubmission.public_id`, `Dsa::AppealSubmission.case_id`, `Dsa::AppealSubmission.author_kind`, `Dsa::AppealSubmission.author_party_id`, `Dsa::AppealSubmission.author_user_id`, `Dsa::AppealSubmission.side_party_id`, `Dsa::AppealSubmission.to_all_sides`, `Dsa::AppealSubmission.audience_side_ids`, `Dsa::AppealSubmission.team_label`, `Dsa::AppealSubmission.kind`, `Dsa::AppealSubmission.raw` and `Dsa::AppealSubmission.cooked`; add the `visible_to_side` scope from the last rule under that table and cooking with the reduced rule set in research R6 (no oneboxes, mentions or hashtags)
- [X] T013 [P] Create `Dsa::AppealEvidenceItem` in `app/models/dsa/appeal_evidence_item.rb`, mapping data-model.md fields `Dsa::AppealEvidenceItem.public_id`, `Dsa::AppealEvidenceItem.submission_id`, `Dsa::AppealEvidenceItem.position`, `Dsa::AppealEvidenceItem.kind`, `Dsa::AppealEvidenceItem.upload_id`, `Dsa::AppealEvidenceItem.original_filename`, `Dsa::AppealEvidenceItem.url`, `Dsa::AppealEvidenceItem.preview_html`, `Dsa::AppealEvidenceItem.linked_post_id`, `Dsa::AppealEvidenceItem.submitter_could_view` and `Dsa::AppealEvidenceItem.card`
- [X] T014 [P] Create `Dsa::AppealEvent` in `app/models/dsa/appeal_event.rb`, mapping data-model.md fields `Dsa::AppealEvent.public_id`, `Dsa::AppealEvent.decision_id`, `Dsa::AppealEvent.kind`, `Dsa::AppealEvent.visibility`, `Dsa::AppealEvent.side_party_id`, `Dsa::AppealEvent.actor_user_id`, `Dsa::AppealEvent.actor_party_id` and `Dsa::AppealEvent.data`, with a `record` class method that enforces the fixed visibility per kind stated under that table
- [X] T015 [P] Create `Dsa::AppealDraft` in `app/models/dsa/appeal_draft.rb`, mapping data-model.md fields `Dsa::AppealDraft.party_id`, `Dsa::AppealDraft.raw` and `Dsa::AppealDraft.evidence`
- [X] T016 [P] Extend `Dsa::Notice` in `app/models/dsa/notice.rb` with the enums for `Dsa::Notice.status` and `Dsa::Notice.outcome` (data-model.md) and the association to decisions through `dsa_decision_notices`
- [X] T017 [P] Add `dsa_appeal` to `Notification.types` in `app/models/notification.rb` and keep it out of the notification web hook in `config/initializers/012-web_hook_events.rb` (data-model.md "Existing models extended without schema change", research R17)
- [X] T018 [P] Add `dsa_appeal_decided`, `dsa_appeal_outcome_applied` and `dsa_appeal_reassigned` to `UserHistory.actions` in `app/models/user_history.rb`, visible to admins only (research R22, FR-070), with their labels in `config/locales/client.en.yml`
- [X] T019 Run `bin/rake annotate:clean` so the new and changed models in `app/models/dsa/` carry schema annotations
- [X] T020 [P] Add fabricators for decisions, cases, parties, accesses, submissions, evidence items and events in `spec/fabricators/dsa_appeal_fabricator.rb`
- [X] T021 [P] Write model specs for the rules implemented in T008–T016 (reference numbering and year rollover, deadline never decreased, immutable fields, one case per decision, terminal `decided`, side resolution, submission visibility by side, event visibility by kind) in `spec/models/dsa/decision_spec.rb`, `spec/models/dsa/appeal_case_spec.rb`, `spec/models/dsa/appeal_party_spec.rb`, `spec/models/dsa/appeal_submission_spec.rb` and `spec/models/dsa/appeal_event_spec.rb`

### Recording decisions and decision messages

- [X] T022 Add `Reviewable#dsa_decision_kind(action_id)` beside each `dsa_statement_attributes` in `app/models/reviewable.rb`, `app/models/reviewable_flagged_post.rb`, `app/models/reviewable_queued_post.rb`, `app/models/reviewable_post.rb`, `app/models/reviewable_user.rb`, `app/models/reviewable_flagged_profile.rb` and `app/models/concerns/reviewable_action_builder.rb`, returning the kinds in the research R4 table and `other` (not appealable in the product) for everything else, including chat and post-voting content
- [X] T023 Add prepare and finalize around `perform_*` inside the existing transaction in `app/models/reviewable.rb` as research R3 describes: prepare creates the `Dsa::Decision` (snapshot, `Dsa::Decision.anonymous_viewable` measured before the action, `Dsa::Decision.excluded_user_ids`, `Dsa::Decision.target_email_digest` for account deletion) and the affected party and sets `Dsa::Decision::Current`; finalize links the statement and stores `Dsa::Decision.effect_markers` per the research R14 marker table, or deletes the prepared row when no statement resulted
- [X] T024 [P] Implement the derived representative code (HMAC, 20 base-32 characters, constant-time check, valid only while appealable or the case is open) in `lib/dsa/appeals/representative_code.rb` (research R10), using `Dsa::AppealParty.representative_code_version` from data-model.md
- [X] T025 Change `lib/dsa/appeal_instructions.rb` so `message_options` picks the appended text per the "Decision messages" table in contracts/settings-and-messages.md, reading `Dsa::Decision::Current` or a decision id, computing the representative code at render time, and never giving the reference or code to a recipient who is not the affected member; add the strings to `config/locales/server.en.yml` (FR-004)
- [X] T026 Pass the decision id (never the code) through the after-commit message call sites so jobs can render the new text: `app/jobs/regular/send_system_message.rb`, `app/mailers/user_notifications.rb`, `app/models/post.rb`, `lib/post_destroyer.rb`, `app/services/user_silencer.rb`, `app/models/user.rb`, `lib/reviewable_moderation_actions.rb` and `lib/moderation_notice.rb`
- [X] T027 Send the account-deleted email when an account is deleted from the user review item and a decision is recorded, in `app/models/reviewable_user.rb` (contracts/settings-and-messages.md, last paragraph of "Decision messages")
- [X] T028 [P] Write specs for T022–T027: a decision row per recorded statement whether or not appeals are enabled, gaps when no statement results, snapshot and anonymous-viewable measured before the action, the three message variants, chat decisions unchanged, in `spec/models/reviewable_dsa_decision_spec.rb` and `spec/lib/dsa/appeal_instructions_spec.rb`

### Access core

- [X] T029 [P] Implement the viewer value object (party with side, or reviewer; `can_file`, `can_post`) in `lib/dsa/appeals/viewer.rb`
- [X] T030 [P] Implement exclusions in `lib/dsa/appeals/exclusions.rb`: decision-maker, classifier, flaggers and reporters, every party, and a staff account whose email equals an accountless party's email (research R12, FR-048)
- [X] T031 [P] Implement routing in `lib/dsa/appeals/routing.rb`: content kinds to the category recorded at decision time when the conditions in research R12 hold, everything else to the appeals group (FR-046)
- [X] T032 Implement eligibility in `lib/dsa/appeals/eligibility.rb`, evaluated from live data on every call: not excluded, admin or current member of the routed team, and personally permitted per the kind table in research R12; add any small helper it needs under `lib/guardian/` (FR-047)
- [X] T033 [P] Implement the team signature in `lib/dsa/appeals/team_label.rb`: site team by default, the category team name only with at least three eligible members (FR-025, contracts/settings-and-messages.md "Team signature")
- [X] T034 [P] Implement the rate limits listed in contracts/settings-and-messages.md "Rate limits" in `lib/dsa/appeals/rate_limits.rb`, starting from the numbers in `lib/dsa/notice_rate_limiter.rb`
- [X] T035 Implement `Dsa::Appeals::CaseAccess.resolve(reference:, actor:)` in `lib/dsa/appeals/case_access.rb`: the only way to obtain a case, returning a viewer or raising `Discourse::NotFound` identically for malformed, unknown, inaccessible, removed-representative and expired-access inputs (research R8, FR-015, FR-017)
- [X] T036 Create `app/controllers/dsa/appeals/base_controller.rb`: actor resolution (browser session only; API keys, user API keys and impersonated sessions get the uniform not-found, research R22), the uniform `404` body, and the feature-off rule from contracts/http-api.md "Conventions"
- [X] T037 [P] Create the party allow-list serializers `app/serializers/dsa/appeals/party/case_serializer.rb`, `decision_serializer.rb`, `submission_serializer.rb`, `evidence_item_serializer.rb`, `event_serializer.rb` and `decision_summary_serializer.rb` (same directory) producing exactly the `GET /appeals/:reference.json` and `GET /appeals/mine.json` shapes in contracts/http-api.md, applying FR-021 and FR-022 to `decision.account` and `decision.content`, and including `dispute_settlement_cooked` when configured (FR-069)
- [X] T038 [P] Create the reviewer serializers `app/serializers/dsa/appeals/reviewer/case_serializer.rb`, `case_list_serializer.rb`, `submission_serializer.rb`, `evidence_item_serializer.rb` and `event_serializer.rb` (same directory) for the reviewer endpoints in contracts/http-api.md, with party emails only for admins and appeals-group members (FR-023)
- [X] T039 Add the page-shell routes from contracts/http-api.md "Pages" to `config/routes.rb` (skipping the login-required redirect) and the `appeals` (`index`, `mine`, `register`, `show`) and `review.appeals`, `review.appeals-show` routes to `frontend/discourse/app/routes/app-route-map.js`
- [X] T040 [P] Add the notification renderer for the `dsa_appeal` type in `frontend/discourse/app/lib/notification-types/dsa-appeal.js` (events and link targets from contracts/settings-and-messages.md "Notifications") with its strings in `config/locales/client.en.yml`
- [X] T041 [P] Write specs for T029–T036 in `spec/lib/dsa/appeals/case_access_spec.rb`, `spec/lib/dsa/appeals/eligibility_spec.rb`, `spec/lib/dsa/appeals/routing_spec.rb`, `spec/lib/dsa/appeals/exclusions_spec.rb`, `spec/lib/dsa/appeals/team_label_spec.rb` and `spec/lib/dsa/appeals/representative_code_spec.rb`
- [X] T042 [P] Add the shared helpers the security suites use in `spec/support/dsa_appeals_helpers.rb`: a two-sided case builder (affected member, two reporters, representatives, decision-maker, classifier, flagger, reviewers) and matchers that scan a response body, mail or notification for a list of forbidden identifiers

**Checkpoint**: Decisions are recorded with references and deadlines, messages carry the new text when appeals are on, and a case can be resolved for a viewer. User stories can start.

---

## Phase 3: User Story 1 - Affected member appeals a decision and gets an outcome (Priority: P1) 🎯 MVP

**Goal**: A signed-in member sees their decisions on My appeals, files an appeal on the case page, and a different moderator upholds it or overturns a hidden post, with the outcome applied and notified.

**Independent Test**: quickstart.md Scenario 1 — hide a member's post from the review queue, file from My appeals as that member, decide as another moderator, confirm the post is visible again and the member is notified.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T043 [P] [US1] Service specs for filing, replying, drafting and deciding (length rules of `Dsa::AppealSubmission.raw` in data-model.md, window closed, not a party, reason required, already decided) in `spec/services/dsa/appeals/file_appeal_spec.rb`, `spec/services/dsa/appeals/post_reply_spec.rb`, `spec/services/dsa/appeals/save_draft_spec.rb` and `spec/services/dsa/appeals/decide_spec.rb`
- [X] T044 [P] [US1] Request specs for the member and case endpoints (acceptance scenarios 2, 3, 6 and 7: only own decisions inside the window, uniform not found, refused after the deadline) in `spec/requests/dsa/appeals/mine_controller_spec.rb`, `spec/requests/dsa/appeals/cases_controller_spec.rb` and `spec/requests/dsa/appeals/submissions_controller_spec.rb`
- [X] T045 [P] [US1] Request spec for the reviewer list, case and outcome endpoints (uphold, overturn of a hidden post, `409` on a second decision) in `spec/requests/dsa/appeals/review_controller_spec.rb`
- [X] T046 [P] [US1] Spec for applying `post_hidden` overturn and for uphold changing nothing, including running the job twice, in `spec/services/dsa/appeals/apply_outcome_spec.rb`
- [X] T047 [P] [US1] System spec for quickstart.md Scenario 1 in `spec/system/dsa_appeals/member_appeal_spec.rb`, with page objects in `spec/system/page_objects/pages/dsa_appeal_case.rb`, `spec/system/page_objects/pages/dsa_my_appeals.rb` and `spec/system/page_objects/pages/dsa_review_appeals.rb`
- [X] T048 [P] [US1] Component tests for the Decision panel and the composer's length message in `frontend/discourse/tests/integration/components/dsa-appeals/decision-panel-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeals/composer-test.gjs`

### Implementation for User Story 1

- [X] T049 [P] [US1] Implement `Dsa::Appeals::FileAppeal` in `app/services/dsa/appeals/file_appeal.rb`: contract enforcing the `appeal` length rule of `Dsa::AppealSubmission.raw` (data-model.md), principal or representative on an appealable decision, creates the case (routed with `Dsa::Appeals::Routing`), the submission and the `filed` event in one transaction; a concurrent second filing becomes a reply (FR-006, FR-028, FR-029)
- [X] T050 [P] [US1] Implement `Dsa::Appeals::PostReply` in `app/services/dsa/appeals/post_reply.rb`: reply length rule of `Dsa::AppealSubmission.raw` (data-model.md), case open or under review, per-party rate limit (FR-029)
- [X] T051 [P] [US1] Implement `Dsa::Appeals::SaveDraft` (save and discard) in `app/services/dsa/appeals/save_draft.rb` using `Dsa::AppealDraft.raw` and `Dsa::AppealDraft.evidence` as defined in data-model.md
- [X] T052 [US1] Implement `Dsa::Appeals::Decide` for Uphold and Overturn in `app/services/dsa/appeals/decide.rb`: row lock using `Dsa::AppealCase.lock_version`, eligibility re-check, undecided, reason required, sets the outcome fields together with `Dsa::AppealCase.outcome_team_label` (data-model.md), records the `decided` event and the `dsa_appeal_decided` staff log entry, sets `Dsa::AppealCase.application_status`, enqueues the apply job (research R14)
- [X] T053 [US1] Implement `Dsa::Appeals::ApplyOutcome` in `app/services/dsa/appeals/apply_outcome.rb` with the job `app/jobs/regular/dsa_appeal_apply_outcome.rb` and the first effect class `app/services/dsa/appeals/action/unhide_post.rb`: compare current state with `Dsa::Decision.effect_markers` for `post_hidden` (research R14), act as the deciding reviewer through `Post#unhide!`, write `Dsa::AppealCase.application_result`, record `applied`; uphold applies nothing
- [X] T054 [US1] Notify parties who are members of the outcome and of its application with the `dsa_appeal` notification (events `outcome`, `outcome_applied`), signed with the stored team label and holding only the data allowed in contracts/settings-and-messages.md, in `app/services/dsa/appeals/notify_parties.rb` called from T052 and T053 (FR-059)
- [X] T055 [P] [US1] Create `app/controllers/dsa/appeals/mine_controller.rb` (`GET /appeals/mine.json`, FR-009) and `app/controllers/dsa/appeals/cases_controller.rb` (`GET /appeals/:reference.json`)
- [X] T056 [P] [US1] Create `app/controllers/dsa/appeals/submissions_controller.rb` (`POST /appeals/:reference/submissions`: files or replies, `201`/`422`/`429`) and `app/controllers/dsa/appeals/drafts_controller.rb` (`PUT` and `DELETE /appeals/:reference/draft`, `204`)
- [X] T057 [US1] Create `app/controllers/dsa/appeals/review_controller.rb` with `index` (eligible cases only), `show` and `outcome` (`201`, `422`, `409`, uniform not found) per contracts/http-api.md "Reviewer"
- [X] T058 [US1] Add the JSON routes for T055–T057 to `config/routes.rb`
- [X] T059 [P] [US1] Build My appeals: `frontend/discourse/app/routes/appeals/mine.js` and `frontend/discourse/app/templates/appeals/mine.gjs` (reference, status, Appeal action; signed-out visitors sent to sign in)
- [X] T060 [P] [US1] Build the party case components from ui-kit and FormKit: `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs`, `conversation.gjs`, `composer.gjs` (with draft saving) and `case-status.gjs` (same directory)
- [X] T061 [US1] Build the party case page `frontend/discourse/app/routes/appeals/show.js` and `frontend/discourse/app/templates/appeals/show.gjs` from T060: Decision panel, status, conversation, composer, outcome with "Outcome applied", dispute-settlement information, refresh on load and on a timer (plan.md "Decisions needing confirmation" 4)
- [X] T062 [P] [US1] Add the **Appeals** tab to `frontend/discourse/app/components/reviewable/nav.gjs` and the list page `frontend/discourse/app/routes/review/appeals.js` with `frontend/discourse/app/templates/review/appeals.gjs`
- [X] T063 [US1] Build the reviewer case page `frontend/discourse/app/routes/review/appeals-show.js` and `frontend/discourse/app/templates/review/appeals-show.gjs` with `frontend/discourse/app/components/dsa-appeals/outcome-form.gjs` (Uphold and Overturn, mandatory reason, warning that the reason goes to all parties, FR-019)
- [X] T064 [P] [US1] Add all strings for T059–T063 to `config/locales/client.en.yml` (sentence case, placeholders) and BEM styles in `app/assets/stylesheets/common/base/dsa-appeals.scss`, imported from `app/assets/stylesheets/common/base/_index.scss`

**Checkpoint**: quickstart.md Scenario 1 passes for a hidden post. This is the MVP loop; it must not be enabled in production before Phases 4 and 5 pass (plan.md "Delivery order").

---

## Phase 4: User Story 2 - Suspended member signs in only to appeal (Priority: P1)

**Goal**: A suspended member with appeal access signs in with their usual method into appeal mode, can use only their own appeals, and the site itself refuses everything else.

**Independent Test**: quickstart.md Scenario 2 — suspend a member from a flag, sign in as them, reach My appeals, file, and confirm every other page and direct request is refused.

### Tests for User Story 2 ⚠️

- [X] T065 [P] [US2] Integrity spec in `spec/integrity/appeal_mode_allowlist_spec.rb`, in the style of `spec/lib/read_only_mixin_spec.rb`: enumerate every `ApplicationController` descendant (core and plugins), assert the exact set of actions marked `allow_in_appeal_mode`, and that no controller skips the filter (SC-008, FR-040)
- [X] T066 [P] [US2] Request spec `spec/requests/dsa/appeals/appeal_mode_spec.rb` covering every request kind in plan.md "Security verification" row 2 (read topic, post, message, like, profile, search, user list, upload, API key and user API key creation, notifications, drafts, message bus, API key and user API key credentials, MCP), page-navigation redirects, and the FR-044 transitions (suspension ends, access ends, sign-out)
- [X] T067 [P] [US2] Provider and sign-in specs: appeal member only from a browser session cookie and never as `current_user`; order of sign-in checks unchanged; password reset, activation and invite paths yield appeal mode and nothing more; members without appeal access refused as today — in `spec/lib/auth/default_current_user_provider_spec.rb`, `spec/requests/session_controller_spec.rb`, `spec/requests/omniauth_callbacks_controller_spec.rb` and `spec/lib/dsa/appeals/access_spec.rb`
- [X] T068 [P] [US2] Conversation containment spec `spec/requests/dsa/appeals/containment_spec.rb`: a case filed with mentions, group mentions, quotes and topic links creates no notification, search entry, link record, web hook event, user statistic or badge (FR-036, FR-037)
- [X] T069 [P] [US2] System spec for quickstart.md Scenario 2 steps 1–5 and 7 in `spec/system/dsa_appeals/appeal_mode_spec.rb`, and a unit test for the redirect rule in `frontend/discourse/tests/unit/services/restricted-routing-test.js`

### Implementation for User Story 2

- [X] T070 [US2] Implement appeal access for a suspended member in `lib/dsa/appeals/access.rb` as the derived value in data-model.md ("Appeal access for a suspended member"): one indexed query on `Dsa::Decision.target_user_id` and `Dsa::Decision.appeal_deadline_at`, undecided cases only when appeals are off (FR-038, FR-073)
- [X] T071 [US2] Record the appeal member in `lib/auth/default_current_user_provider.rb` and expose it in `lib/current_user.rb`: keep discarding suspended users; when the discarded user came from a browser session cookie and has appeal access, keep the cookie under the normal lifetime and set the appeal member; no query for other requests (research R11, FR-045)
- [X] T072 [US2] Add the `allow_in_appeal_mode` class macro and the before-action filter in `app/controllers/application_controller.rb` (page navigations redirect to `/appeals/mine`, everything else `403`), and mark only the appeals controllers in `app/controllers/dsa/appeals/`, sign-out and the CSRF endpoint in `app/controllers/session_controller.rb`, and the asset endpoints the page needs
- [X] T073 [US2] Treat the appeal member as the *Member* actor in `app/controllers/dsa/appeals/base_controller.rb` and `lib/dsa/appeals/case_access.rb`, and add `GET /appeals/notifications.json` (the member's `dsa_appeal` notifications only, FR-043) to `app/controllers/dsa/appeals/mine_controller.rb` and `config/routes.rb`
- [X] T074 [US2] Relax only the suspension check when the member has appeal access, keeping every other check and its order, and tell the client to go to `/appeals/mine`, in `app/controllers/session_controller.rb` (password, passkey, email login, login code), `app/controllers/users/omniauth_callbacks_controller.rb` and `lib/auth/result.rb` (FR-039)
- [X] T075 [P] [US2] Refuse message bus connections that carry an appeal member in `config/initializers/004-message_bus.rb`
- [X] T076 [P] [US2] Create `app/mailers/dsa_appeal_mailer.rb` with the `dsa_appeal_outcome` template (contracts/settings-and-messages.md "New email templates"), its job `app/jobs/regular/dsa_appeal_outcome_email.rb` and strings in `config/locales/server.en.yml`, and send it from `app/services/dsa/appeals/notify_parties.rb` to members who are suspended (FR-059)
- [X] T077 [US2] Preload `appealSession` (username and the fact of appeal mode) instead of a current user in `lib/application_layout_preloader.rb` (contracts/ui-routes.md "Appeal mode")
- [X] T078 [P] [US2] Build the appeals layout `frontend/discourse/app/components/dsa-appeals/layout.gjs` (site logo, appeals notifications list, sign out) and render it in place of the header, sidebar and navigation in `frontend/discourse/app/templates/application.gjs` when `appealSession` is present (FR-042)
- [X] T079 [P] [US2] Add the appeal-mode rule that redirects every other route to `appeals.mine` in `frontend/discourse/app/services/restricted-routing.js`
- [X] T080 [P] [US2] Follow the server's instruction to go to `/appeals/mine` for every sign-in method in `frontend/discourse/app/controllers/login.js` and `frontend/discourse/app/instance-initializers/auth-complete.js`

**Checkpoint**: A suspended member can file an appeal end to end; T065 and T066 pass. (Acceptance scenario 7, access restored on overturn, is verified by T133 once US7 adds the suspension effect.)

---

## Phase 5: User Story 3 - Reviewer handles appeals independently and with full context (Priority: P1)

**Goal**: Cases reach the right team with fallbacks, only eligible and non-excluded people can see, pick up, reply to or decide them, reviewers get the timeline, and nothing a party receives identifies a staff member.

**Independent Test**: File appeals against a content decision in a category with a moderation group and against a suspension from a flag in the same category; confirm who can see, pick up and decide each, that the decision-maker cannot, and that party output names no staff member.

### Tests for User Story 3 ⚠️

- [X] T081 [P] [US3] Independence and permission suite `spec/requests/dsa/appeals/independence_spec.rb`: decision-maker, classifier, flagger, reporter, party (including by matching email) and admins in those roles cannot list, open, reply, be assigned or decide; category moderators cannot reach account cases; removal from a team takes effect on the next request (SC-007, acceptance scenarios 1–5 and 8)
- [X] T082 [P] [US3] Party payload scan `spec/requests/dsa/appeals/party_payload_scan_spec.rb` using T042: for every party endpoint and notification that exists so far, the output has no username, name, id, avatar or profile path of the decision-maker, classifier, reviewers, assignees or flaggers, and no internal event or note (SC-006, FR-024, FR-026); later stories extend this file
- [X] T083 [P] [US3] Service specs for routing fallbacks, assignment and team replies in `spec/services/dsa/appeals/route_spec.rb`, `spec/services/dsa/appeals/assign_spec.rb`, `spec/services/dsa/appeals/post_team_reply_spec.rb` and `spec/services/dsa/appeals/withhold_content_spec.rb`
- [X] T084 [P] [US3] System spec for the Appeals tab filters, pick-up, an addressed reply and the timeline in `spec/system/dsa_appeals/reviewer_spec.rb`

### Implementation for User Story 3

- [X] T085 [US3] Implement `Dsa::Appeals::Route` in `app/services/dsa/appeals/route.rb` and call it from `app/services/dsa/appeals/file_appeal.rb`: store `Dsa::AppealCase.routed_team` and `Dsa::AppealCase.routed_category_id` (data-model.md), apply the FR-049 fallbacks (appeals group, admins, unassignable), record `rerouted`, and alert admins with the `needs_independent_reviewer` notification
- [X] T086 [P] [US3] Add the scheduled job `app/jobs/scheduled/dsa_appeals_reroute.rb` that re-evaluates routing for undecided cases (team membership changes, category losing its moderation groups)
- [X] T087 [P] [US3] Implement `Dsa::Appeals::Assign` in `app/services/dsa/appeals/assign.rb`: pick up, unassign, and reassignment by admins and appeals-group members to an eligible target only; records `assigned`/`reassigned`, the `dsa_appeal_reassigned` staff log entry and the `assigned` notification (FR-051)
- [X] T088 [P] [US3] Implement `Dsa::Appeals::PostTeamReply` in `app/services/dsa/appeals/post_team_reply.rb`: addressed to all sides or chosen sides via `Dsa::AppealSubmission.to_all_sides` and `Dsa::AppealSubmission.audience_side_ids`, signature fixed in `Dsa::AppealSubmission.team_label` (data-model.md), `reply` notification to members of the addressed sides (FR-019, FR-025, FR-061)
- [X] T089 [P] [US3] Implement `Dsa::Appeals::WithholdContent` in `app/services/dsa/appeals/withhold_content.rb` using `Dsa::Decision.content_withheld_at`, `Dsa::Decision.content_withheld_by_id` and `Dsa::Decision.content_withheld_description` (data-model.md), recording the internal event (FR-022)
- [X] T090 [P] [US3] Build the reviewer timeline in `app/serializers/dsa/appeals/reviewer/timeline_serializer.rb`: decision, case events and review history, the last only when `Reviewable.viewable_by(reviewer)` includes the review item; links to the member's other cases and admin page only where permitted (research R13, FR-027, FR-052)
- [X] T091 [US3] Add `assignment`, `replies`, `content_withholding` actions and the `status`, `kind`, `age`, `page` filters to `app/controllers/dsa/appeals/review_controller.rb`, include the timeline and the per-option reply audience in `app/serializers/dsa/appeals/reviewer/case_serializer.rb`, and add the routes to `config/routes.rb`
- [X] T092 [P] [US3] Publish reviewer-only count updates for the Appeals tab (no party channel) from `app/models/dsa/appeal_case.rb`, consumed in `frontend/discourse/app/components/reviewable/nav.gjs`
- [X] T093 [P] [US3] Add the status, decision type and age filters to `frontend/discourse/app/templates/review/appeals.gjs` and `frontend/discourse/app/routes/review/appeals.js` (FR-050)
- [X] T094 [P] [US3] Build `frontend/discourse/app/components/dsa-appeals/timeline.gjs`, `reply-form.gjs` (explicit "visible to" selector and audience preview) and `assignment.gjs` (same directory)
- [X] T095 [US3] Add the components from T094, the conversation labelled by side, and the withhold-content control to `frontend/discourse/app/templates/review/appeals-show.gjs`, with strings in `config/locales/client.en.yml`

**Checkpoint**: All P1 stories work together; T065, T066, T081 and T082 pass. This is the earliest point at which the setting may be turned on for a test site.

---

## Phase 6: User Story 4 - Notice submitter contests a decision without an account (Priority: P2)

**Goal**: A notice can be closed with No action (or linked to decisions), the reporter gets an outcome email, proves their email with a code, files an appeal with access limited to that case and side, and an overturn returns the content to the review queue.

**Independent Test**: quickstart.md Scenario 3 steps 1–4 and 6–7, and Scenario 4.

### Tests for User Story 4 ⚠️

- [X] T096 [P] [US4] Service specs in `spec/services/dsa/close_notice_spec.rb`, `spec/services/dsa/appeals/request_access_spec.rb`, `spec/services/dsa/appeals/verify_access_spec.rb` and `spec/services/dsa/appeals/end_access_spec.rb` (entitlement per FR-011, five attempts, 30-minute expiry, 30-day access, deleted-account claim by digest)
- [X] T097 [P] [US4] Enumeration uniformity suite `spec/requests/dsa/appeals/enumeration_spec.rb`: unknown, malformed and inaccessible references, non-entitled addresses and wrong codes give byte-identical responses and send no mail; rate limits per email, reference and origin (SC-009, FR-015, FR-016)
- [X] T098 [P] [US4] Cross-side isolation suite `spec/requests/dsa/appeals/cross_side_isolation_spec.rb` using T042: no side's output contains the other's submissions, evidence, names, emails, identifiers, event counts or timestamps; notice side sees content only per FR-021 (SC-006, FR-018)
- [X] T099 [P] [US4] Request and mailer specs in `spec/requests/dsa/appeals/access_controller_spec.rb`, `spec/requests/dsa_notices_controller_spec.rb` (close) and `spec/mailers/dsa_appeal_mailer_spec.rb` (no conversation text, hourly limit, stop link, recorded language), extending `spec/requests/dsa/appeals/party_payload_scan_spec.rb` to the new mail
- [X] T100 [P] [US4] System spec for quickstart.md Scenario 3 (steps 1–4, 6, 7) and Scenario 4 in `spec/system/dsa_appeals/notice_submitter_spec.rb`

### Implementation for User Story 4

- [X] T101 [US4] Implement `Dsa::CloseNotice` in `app/services/dsa/close_notice.rb` (research R5): No action records a `no_action` `Dsa::Decision` with `Dsa::Decision.content_url`, the resolved post and snapshot; Action taken links existing decisions about the resolved post through `dsa_decision_notices`; both set the `Dsa::Notice.status`, `Dsa::Notice.outcome`, `Dsa::Notice.closed_at`, `Dsa::Notice.closed_by_id` and `Dsa::Notice.resolved_post_id` fields (data-model.md), create the notice-submitter party and enqueue the outcome email once (`Dsa::Notice.outcome_sent_at`); `no_action` rows are never treated as statements of reasons (FR-003)
- [X] T102 [US4] Add `PUT /dsa/notices/:id/close` (notice-handling group and admins, `200`, `409` when already closed) to `app/controllers/dsa_notices_controller.rb` and `config/routes.rb`
- [X] T103 [P] [US4] Add the `dsa_notice_outcome` mail (notice reference and case reference labelled separately, deadline, link, representative code computed at render time) to `app/mailers/dsa_notice_mailer.rb` with a job `app/jobs/regular/dsa_notice_outcome.rb` and strings in `config/locales/server.en.yml`
- [X] T104 [US4] Generalise `app/models/dsa/notice_verification.rb` so the notice form and appeals share one token, code, expiry and attempt mechanism (research R9, FR-010), keeping `app/services/dsa/request_notice_verification.rb` and `app/services/dsa/verify_notice_email.rb` working
- [X] T105 [US4] Implement `Dsa::Appeals::RequestAccess` in `app/services/dsa/appeals/request_access.rb` and the job `app/jobs/regular/dsa_appeal_access_code.rb`: the request does identical work for every input and returns the token; the job decides entitlement (notice email on the case, or the deleted account's `Dsa::Decision.target_email_digest`) and mails the code only to an entitled address using the `dsa_appeal_verification` template added to `app/mailers/dsa_appeal_mailer.rb` (FR-011, FR-016)
- [X] T106 [US4] Implement `Dsa::Appeals::VerifyAccess` and `Dsa::Appeals::EndAccess` in `app/services/dsa/appeals/verify_access.rb` and `app/services/dsa/appeals/end_access.rb`: create the `Dsa::AppealAccess` row storing only `Dsa::AppealAccess.token_digest` with `Dsa::AppealAccess.expires_at` (data-model.md), set `Dsa::AppealParty.joined_at`, `Dsa::AppealParty.display_name` and `Dsa::AppealParty.locale`, record `party_joined`; ending sets `Dsa::AppealAccess.revoked_at` (FR-014)
- [X] T107 [US4] Create `app/controllers/dsa/appeals/access_controller.rb` (`POST /appeals/access` → `202`, `POST /appeals/access/verify` → `201` or generic `422`, `DELETE /appeals/:reference/access` → `204`, unsubscribe `GET`/`POST`) with routes in `config/routes.rb`, and resolve the *Accountless* actor from the encrypted `HttpOnly` `SameSite=Lax` cookie scoped to `/appeals` in `app/controllers/dsa/appeals/base_controller.rb` and `lib/dsa/appeals/case_access.rb`; a signed-in member whose verified address matches the notice joins directly
- [X] T108 [P] [US4] Add the `dsa_appeal_new_reply` mail (no conversation content, link, stop-emails link from a derived per-party token) to `app/mailers/dsa_appeal_mailer.rb` with the job `app/jobs/regular/dsa_appeal_reply_email.rb` enforcing the hourly limit through `Dsa::AppealParty.last_reply_email_at` and honouring `Dsa::AppealParty.reply_emails_stopped_at` (data-model.md); send outcome mail to accountless parties from `app/services/dsa/appeals/notify_parties.rb` in the language in `Dsa::AppealParty.locale` (FR-061, FR-062, FR-075)
- [X] T109 [US4] Add the `no_action` overturn effect in `app/services/dsa/appeals/action/return_to_review_queue.rb` (review item for the resolved post with the appeal reference attached, stored in `Dsa::AppealCase.returned_reviewable_id`; reopen the notice when the link resolves to no post) and refuse `perform` on that item for the person who took the "no action" decision in `app/models/reviewable.rb` (research R14, FR-060)
- [X] T110 [P] [US4] Add the scheduled job `app/jobs/scheduled/dsa_appeals_maintenance.rb`: remove expired and revoked accesses and purge `Dsa::Decision.target_email_digest` once the window and any case have ended (data-model.md)
- [X] T111 [P] [US4] Build the lookup and access screens: `frontend/discourse/app/routes/appeals/index.js`, `frontend/discourse/app/templates/appeals/index.gjs` and `frontend/discourse/app/components/dsa-appeals/access-form.gjs` (reference, email, name, code step, the same neutral confirmation for every input), reused in `frontend/discourse/app/templates/appeals/show.gjs` when the visitor has no access, plus "End access on this browser"
- [X] T112 [US4] Add the **Close notice** control `frontend/discourse/app/components/dsa-notice-close.gjs` (No action; Action taken with a choice of decisions on the reported post) to the notice topic, exposing the notice state in `app/serializers/topic_view_serializer.rb` and updating the `Fields` interface in `frontend/discourse/app/models/topic.ts` and its type test in the same change (contracts/ui-routes.md "Model types")
- [X] T113 [P] [US4] Add strings for T111 and T112 to `config/locales/client.en.yml` and a component test in `frontend/discourse/tests/integration/components/dsa-appeals/access-form-test.gjs`

**Checkpoint**: A reporter without an account can contest a "no action" outcome end to end; T097 and T098 pass.

---

## Phase 7: User Story 5 - Evidence the reviewer can rely on (Priority: P2)

**Goal**: Up to 10 evidence items per submission — private uploads, external links with previews, and forum links captured as evidence cards that never show anyone content they may not view.

**Independent Test**: quickstart.md Scenario 5.

### Tests for User Story 5 ⚠️

- [X] T114 [P] [US5] Evidence visibility suite `spec/requests/dsa/appeals/evidence_visibility_spec.rb`: cards withheld for posts the submitter or the viewer cannot see with the same output as a non-existent post; captured card unchanged after edit and delete for a permitted reviewer; files not retrievable without case access, after representative removal, or by storage address in any response (SC-010, FR-031 to FR-034)
- [X] T115 [P] [US5] Specs in `spec/services/dsa/appeals/upload_evidence_spec.rb`, `spec/lib/dsa/appeals/evidence_visibility_spec.rb`, `spec/lib/upload_creator_spec.rb` (private option) and `spec/requests/dsa/appeals/evidence_controller_spec.rb` (member type and size limits, headers, more than the allowed number of items refused)
- [X] T116 [P] [US5] System spec for quickstart.md Scenario 5 in `spec/system/dsa_appeals/evidence_spec.rb` and a component test in `frontend/discourse/tests/integration/components/dsa-appeals/evidence-card-test.gjs`

### Implementation for User Story 5

- [X] T117 [P] [US5] Add the private option (random storage key, no content-hash de-duplication, no thumbnails) to `lib/upload_creator.rb` and the `Dsa::AppealEvidenceItem` target type to `app/models/upload_reference.rb` (research R15)
- [X] T118 [P] [US5] Implement viewer and submitter permission checks in `lib/dsa/appeals/evidence_visibility.rb`: member guardian, or anonymous guardian and the site not requiring login for accountless parties; parties additionally need `Dsa::AppealEvidenceItem.submitter_could_view` (data-model.md, research R16)
- [X] T119 [US5] Implement `Dsa::Appeals::UploadEvidence` in `app/services/dsa/appeals/upload_evidence.rb` and `app/controllers/dsa/appeals/evidence_controller.rb` with routes in `config/routes.rb`: `POST /appeals/:reference/evidence-uploads` (member file limits checked before creation, per-party rate limit, tighter when accountless, no storage address in the response) and `GET /appeals/:reference/evidence/:id/file` (case access for that side, then the headers in contracts/http-api.md; SVG never inline)
- [X] T120 [US5] Accept the `evidence` array in `app/services/dsa/appeals/file_appeal.rb` and `app/services/dsa/appeals/post_reply.rb`: enforce the per-submission item limit stated for `Dsa::AppealSubmission` in data-model.md, create items with `Dsa::AppealEvidenceItem.position` and `Dsa::AppealEvidenceItem.kind`, resolve forum links through the router into `Dsa::AppealEvidenceItem.linked_post_id`, capture `Dsa::AppealEvidenceItem.card` only when permitted, record `evidence_added` (FR-028, FR-030, FR-031)
- [X] T121 [P] [US5] Add the job `app/jobs/regular/dsa_appeal_link_preview.rb` that fills `Dsa::AppealEvidenceItem.preview_html` (data-model.md) for external links through the existing onebox engine only (FR-035)
- [X] T122 [US5] Apply `lib/dsa/appeals/evidence_visibility.rb` in `app/serializers/dsa/appeals/party/evidence_item_serializer.rb` and `app/serializers/dsa/appeals/reviewer/evidence_item_serializer.rb` so `card` is `null` unless the viewer may see it, in the identical form used for a missing post, and uploads expose only `filename` and `download_path` (FR-032, FR-033)
- [X] T123 [US5] Build `frontend/discourse/app/components/dsa-appeals/evidence-card.gjs` and `evidence-picker.gjs` (same directory; uploads through the appeals endpoint, links, the limit message) and use them in `frontend/discourse/app/components/dsa-appeals/composer.gjs` and `conversation.gjs`, with strings in `config/locales/client.en.yml`

**Checkpoint**: quickstart.md Scenario 5 passes; T114 passes.

---

## Phase 8: User Story 6 - Representative acts for a party (Priority: P2)

**Goal**: A person with the case reference, a party's representative code and a verified email joins on that party's side; the party sees, removes and re-keys representatives.

**Independent Test**: quickstart.md Scenario 3 step 5 — join with reference, code and email code, post, confirm the party sees the join and the post, then remove the representative and confirm access ends.

### Tests for User Story 6 ⚠️

- [X] T124 [P] [US6] Specs in `spec/services/dsa/appeals/remove_representative_spec.rb`, `spec/services/dsa/appeals/reset_representative_code_spec.rb` and `spec/requests/dsa/appeals/representatives_controller_spec.rb`: join only with the current code, wrong or missing code learns nothing (extend `spec/requests/dsa/appeals/enumeration_spec.rb`), removal ends access on the next request, reset invalidates the old code, a representative sees exactly their principal's side (extend `spec/requests/dsa/appeals/cross_side_isolation_spec.rb`)
- [X] T125 [P] [US6] System spec for the join, post, remove flow in `spec/system/dsa_appeals/representative_spec.rb`

### Implementation for User Story 6

- [X] T126 [US6] Admit representatives in `app/jobs/regular/dsa_appeal_access_code.rb` and `app/services/dsa/appeals/verify_access.rb`: an address presented with the current code of a principal on that decision is entitled; verification creates the party with `Dsa::AppealParty.role` and `Dsa::AppealParty.principal_party_id` (data-model.md), records the `side` event and notifies the principal (`representative_joined` notification, or the `dsa_appeal_representative_joined` mail added to `app/mailers/dsa_appeal_mailer.rb` for an accountless principal) (FR-011 to FR-013)
- [X] T127 [P] [US6] Implement `Dsa::Appeals::RemoveRepresentative` in `app/services/dsa/appeals/remove_representative.rb` (by the principal or a reviewer; sets `Dsa::AppealParty.removed_at` and `Dsa::AppealParty.removed_by_party_id` or `Dsa::AppealParty.removed_by_user_id`, revokes their accesses, records the event) and `Dsa::Appeals::ResetRepresentativeCode` in `app/services/dsa/appeals/reset_representative_code.rb` (increments `Dsa::AppealParty.representative_code_version`, records the event)
- [X] T128 [US6] Create `app/controllers/dsa/appeals/representatives_controller.rb` (`DELETE /appeals/:reference/representatives/:id` → `204`, `POST /appeals/:reference/representative-code/reset` → `200`), add the reviewer `DELETE /review/appeals/:reference/representatives/:id` to `app/controllers/dsa/appeals/review_controller.rb`, and the routes to `config/routes.rb`
- [X] T129 [US6] Mark representative posts in `app/serializers/dsa/appeals/party/submission_serializer.rb` and expose `representatives` and, for a principal only, `representative_code` in `app/serializers/dsa/appeals/party/case_serializer.rb`
- [X] T130 [US6] Build `frontend/discourse/app/components/dsa-appeals/representatives.gjs` (list, remove, show and reset code) on `frontend/discourse/app/templates/appeals/show.gjs`, and add the representative code field to `frontend/discourse/app/components/dsa-appeals/access-form.gjs`, with strings in `config/locales/client.en.yml`

**Checkpoint**: Representatives can join, act and be removed on either side.

---

## Phase 9: User Story 7 - Outcomes apply themselves, safely (Priority: P2)

**Goal**: Every row of the outcome table applies itself, Modify can only lighten, outcomes never touch a later or different measure, failures are retried for 24 hours and then flagged, and the staff log records it.

**Independent Test**: quickstart.md Scenario 6, plus each decision type overturned or modified with and without a second, later restriction in force.

### Tests for User Story 7 ⚠️

- [X] T131 [P] [US7] Outcome safety suite extending `spec/services/dsa/appeals/apply_outcome_spec.rb` with one file per effect under `spec/services/dsa/appeals/action/`: every row of the table in spec.md User Story 7; later or different measures untouched; expired restriction only recorded; applying twice changes nothing; the 24-hour failure path with "Outcome not applied" and alerts (SC-005, FR-054 to FR-058)
- [X] T132 [P] [US7] Extend `spec/services/dsa/appeals/decide_spec.rb` and `spec/requests/dsa/appeals/review_controller_spec.rb`: Modify offered only for the kinds allowed by `Dsa::AppealCase.outcome` rules in data-model.md, a later end date refused, a category moderator refused on a suspension case with no change, staff log entries present and admin-only
- [X] T133 [P] [US7] System spec `spec/system/dsa_appeals/outcomes_spec.rb`: a suspended member in appeal mode regains normal access on the next page load after overturn with the "Your appeal was successful" notification (US2 scenario 7), and Modify of a silence end date

### Implementation for User Story 7

- [X] T134 [P] [US7] Implement the removed-post effects in `app/services/dsa/appeals/action/recover_post.rb`: marker check from research R14, `PostDestroyer#recover` as the deciding reviewer, then `Post#hide!` for Modify
- [X] T135 [P] [US7] Implement the silence effects in `app/services/dsa/appeals/action/end_silence.rb`: marker check, `UserSilencer.unsilence` for Overturn, earlier end date with rescheduled expiry for Modify
- [X] T136 [P] [US7] Implement the suspension effects in `app/services/dsa/appeals/action/end_suspension.rb`: marker check, `UserSuspender.unsuspend` for Overturn, earlier end date with rescheduled expiry for Modify, and the `outcome_applied` notification worded "Your appeal was successful"
- [X] T137 [P] [US7] Implement the account-deletion effect in `app/services/dsa/appeals/action/record_account_deleted.rb`: record only, invite the person to register again in the outcome mail, restore nothing
- [X] T138 [US7] Extend `app/services/dsa/appeals/decide.rb` with Modify: allowed kinds, and `Dsa::AppealCase.modified_ends_at` (data-model.md) validated against the end date currently in force (FR-053, FR-054)
- [X] T139 [US7] Complete `app/services/dsa/appeals/apply_outcome.rb` and `app/jobs/regular/dsa_appeal_apply_outcome.rb`: dispatch to all effect classes, re-check state at apply time, retry schedule from research R14 counted in `Dsa::AppealCase.application_attempts`, `not_applied` after 24 hours with the `outcome_not_applied` notification to the assigned and deciding reviewers and admins, parties told "applied" only after success, the `dsa_appeal_outcome_applied` staff log entry against the member, and overturned account decisions no longer counted in the member's penalty totals (FR-056 to FR-058, FR-070)
- [X] T140 [US7] Add Modify (recover and hide; new end date) and the application result ("what was and was not changed, and why") to `frontend/discourse/app/components/dsa-appeals/outcome-form.gjs` and `frontend/discourse/app/templates/review/appeals-show.gjs`, with "Outcome applied" / "Outcome not applied" on `frontend/discourse/app/components/dsa-appeals/case-status.gjs` and strings in `config/locales/client.en.yml`

**Checkpoint**: quickstart.md Scenarios 2 (step 6) and 6 pass; T131 passes.

---

## Phase 10: User Story 8 - Parties keep a record: the case file (Priority: P3)

**Goal**: Any party or eligible reviewer downloads a self-contained HTML case file holding exactly what that person may see on their case page.

**Independent Test**: Download the case file as the affected member, as the reporter and as a reviewer for the same case and compare each with what that role may see.

### Tests for User Story 8 ⚠️

- [X] T141 [P] [US8] Request spec `spec/requests/dsa/appeals/case_files_controller_spec.rb` (contents per acceptance scenario 1, reviewer file includes the internal timeline, uniform not found, rate limit), and extend `spec/requests/dsa/appeals/party_payload_scan_spec.rb`, `spec/requests/dsa/appeals/cross_side_isolation_spec.rb` and `spec/requests/dsa/appeals/evidence_visibility_spec.rb` to scan the file's full markup

### Implementation for User Story 8

- [X] T142 [US8] Create `app/controllers/dsa/appeals/case_files_controller.rb` (`GET /appeals/:reference/case-file`, download disposition, rate limited per viewer) with its route in `config/routes.rb`, rendering `app/views/dsa/appeals/case_file.html.erb` from the same serializer output as the viewer's case page; attachments listed by name, not embedded (research R18, FR-063, FR-064)
- [X] T143 [P] [US8] Add the download control to `frontend/discourse/app/templates/appeals/show.gjs` and `frontend/discourse/app/templates/review/appeals-show.gjs` with strings in `config/locales/client.en.yml`

**Checkpoint**: Case files match each role's case page.

---

## Phase 11: User Story 9 - Public register and transparency export (Priority: P3)

**Goal**: A public, non-identifying register with year and outcome filters, an admin-only CSV with the same rows, and an admin report by decision type.

**Independent Test**: quickstart.md Scenario 7.

### Tests for User Story 9 ⚠️

- [X] T144 [P] [US9] Specs in `spec/lib/dsa/appeals/register_query_spec.rb`, `spec/requests/dsa/appeals/register_controller_spec.rb`, `spec/requests/admin/dsa_appeals_controller_spec.rb` and `spec/models/report_spec.rb`: only the FR-065 columns, none of the FR-066 data, register and CSV identical for the same filters, register `404` when the setting is off while the export works, export refused to non-admins, signed-out access on a login-required site, formula-injection neutralised

### Implementation for User Story 9

- [X] T145 [US9] Implement the register query in `lib/dsa/appeals/register_query.rb` (the "Register entry" derived value in data-model.md; year and outcome filters, paging, list of years) (research R19)
- [X] T146 [P] [US9] Create `app/controllers/dsa/appeals/register_controller.rb` (`GET /appeals/register.json`) and `app/controllers/admin/dsa_appeals_controller.rb` (`GET /admin/dsa/appeals/export.csv`, admins only, synchronous, cells neutralised) with routes in `config/routes.rb` (FR-065 to FR-067)
- [X] T147 [P] [US9] Add the report concern `app/models/concerns/reports/dsa_appeals.rb` (appeals filed, share overturned, median days to decision, by kind), include it in `app/models/report.rb`, with titles in `config/locales/server.en.yml` (FR-068)
- [X] T148 [P] [US9] Build the register page `frontend/discourse/app/routes/appeals/register.js` and `frontend/discourse/app/templates/appeals/register.gjs` (table with year and outcome filters), and add the CSV export button beside the appeals report in the admin reports area under `frontend/discourse/admin/`, with strings in `config/locales/client.en.yml`

**Checkpoint**: quickstart.md Scenario 7 passes.

---

## Phase 12: User Story 10 - Admin turns appeals on and configures them (Priority: P3)

**Goal**: The settings behave as specified, existing statements are appealable from the first day, turning appeals off leaves open cases finishable, and admins still using the appeal email are prompted to switch.

**Independent Test**: Toggle each setting and confirm its effect on messages, routing, the window and the register (quickstart.md "Setup" expectations).

### Tests for User Story 10 ⚠️

- [X] T149 [P] [US10] Specs in `spec/lib/site_settings/validations_spec.rb` (acceptance scenarios 1 and 3), `spec/services/problem_check/dsa_appeal_email_in_use_spec.rb`, `spec/jobs/scheduled/dsa_decisions_catch_up_spec.rb` and `spec/requests/dsa/appeals/feature_off_spec.rb` (every endpoint `404` with appeals off except undecided cases and the admin export; messages behave as today; raising the window never shortens a recorded deadline)

### Implementation for User Story 10

- [X] T150 [P] [US10] Add the problem check `app/services/problem_check/dsa_appeal_email_in_use.rb` (appeal email set, reporting on, appeals off), register it in `app/models/problem_check.rb`, with its message in `config/locales/server.en.yml` (FR-074)
- [X] T151 [P] [US10] Add the scheduled job `app/jobs/scheduled/dsa_decisions_catch_up.rb` (research R20): for backfilled rows set `Dsa::Decision.kind`, `Dsa::Decision.appealable_in_product`, `Dsa::Decision.target_user_id`, the content columns and `Dsa::Decision.snapshot` with source `backfill` (data-model.md), leave `Dsa::Decision.anonymous_viewable` false, create the affected party, and create rows for statements recorded by old code during a deploy

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Work that spans stories, and the final gates

- [X] T152 [P] Handle the account lifecycle table in data-model.md: move `Dsa::Decision.target_user_id`, `Dsa::AppealParty.user_id` and the internal user columns in `app/services/user_merger.rb`; role fallback and snapshot author replacement in `app/services/user_anonymizer.rb`; nulling on deletion in `app/services/user_destroyer.rb`; with specs in `spec/services/user_merger_spec.rb`, `spec/services/user_anonymizer_spec.rb` and `spec/services/user_destroyer_spec.rb`
- [X] T153 [P] Write the developer guide `docs/developer-guides/docs/03-code-internals/34-moderation-appeals.md`: how to mark an action `allow_in_appeal_mode` and why the list is pinned by a spec, the party/reviewer serializer split, and `CaseAccess` as the only entry point (plan.md gate "No new knowledge silos"); describe by mechanism, without naming plugins
- [X] T154 Run every suite in plan.md "Security verification" together and confirm each of its nine rows has a passing file: `bin/rspec spec/integrity/appeal_mode_allowlist_spec.rb spec/requests/dsa spec/services/dsa spec/lib/dsa spec/models/dsa`
- [X] T155 Confirm the performance goal in plan.md: the appeal-access check runs one indexed query and only for requests carrying a suspended member's session, with a query-count assertion in `spec/lib/auth/default_current_user_provider_spec.rb`
- [X] T156 [P] Check translations and strings: every new key in `config/locales/server.en.yml` and `config/locales/client.en.yml` is sentence case, uses placeholders and passes `bin/rspec spec/integrity/i18n_spec.rb`
- [X] T157 Run the automated checks in quickstart.md "Automated checks" (`bin/rspec` groups, `bin/qunit --filter "appeals"`, `bin/rake db:check_structure_dump`) and walk through quickstart.md Scenarios 1–7 on a development site
- [X] T158 Run `bin/lint --fix --recent` once and fix anything it reports in the changed files under `app/`, `lib/`, `spec/` and `frontend/discourse/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational and on US1's endpoints and pages (appeal mode restricts a member to them)
- **US3 (Phase 5)**: Depends on Foundational and on US1's `FileAppeal`, `Decide` and reviewer controller
- **US4 (Phase 6)**: Depends on US1 (case loop) and US3 (team replies, for reply mail); uses `DsaAppealMailer` from US2 (T076)
- **US5 (Phase 7)**: Depends on US1; accountless uploads need US4
- **US6 (Phase 8)**: Depends on US4 (access request and verification)
- **US7 (Phase 9)**: Depends on US1 (`Decide`, `ApplyOutcome`); the `no_action` effect is in US4 (T109)
- **US8 (Phase 10)**: Depends on US1; scans are complete once US3–US6 exist
- **US9 (Phase 11)**: Depends on Foundational only for the register; figures are meaningful once US1 exists
- **US10 (Phase 12)**: Depends on Foundational
- **Polish (Phase 13)**: Depends on all stories being complete

```text
Setup → Foundational ─┬→ US1 ─┬→ US2 ──────────────┐
                      │       ├→ US3 ─→ US4 ─→ US6 ├→ Polish
                      │       ├→ US5 (accountless part after US4)
                      │       ├→ US7
                      │       └→ US8
                      ├→ US9
                      └→ US10
```

The three P1 stories ship together: the setting stays off until T065, T066, T081 and T082 pass (plan.md "Delivery order").

### Within Each User Story

- Tests are written first and fail before implementation
- Models before services, services before controllers, controllers before interface
- `config/routes.rb`, `config/locales/client.en.yml` and `config/locales/server.en.yml` are shared files: tasks that touch them are not parallel with each other inside a phase unless marked [P] for a separate section of the file and merged carefully
- Complete a story and pass its checkpoint before moving to the next priority

### Key task dependencies

- T005 → T006 → T007 → T008–T016 → T019
- T008, T010 → T023 → T025 → T026, T027
- T030, T031 → T032 → T035 → T036 → every controller task
- T049 → T085 (routing service replaces the direct routing call); T052 → T138; T053 → T109, T134–T137, T139
- T071 → T072 → T073, T074; T076 → T105, T108, T126
- T104 → T105 → T106 → T107 → T126
- T117, T118 → T119, T120 → T122 → T123

### Parallel Opportunities

- Phase 2: T008–T018 (one file each) after T007; T029–T031, T033, T034 together; T037 and T038 together
- Every story's test tasks marked [P] can be written together
- US1: T049–T051 together; T055 and T056 together; T059, T060, T062 together
- US2: T075, T076, T078, T079, T080 together once T071–T074 are done
- US3: T086–T090 together; T093 and T094 together
- US7: T134–T137 together
- After Phase 5, US4, US5 (member part), US7, US8, US9 and US10 can be worked on by different people

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Service specs in spec/services/dsa/appeals/file_appeal_spec.rb, post_reply_spec.rb, save_draft_spec.rb, decide_spec.rb"
Task: "Request specs in spec/requests/dsa/appeals/mine_controller_spec.rb, cases_controller_spec.rb, submissions_controller_spec.rb"
Task: "Request spec in spec/requests/dsa/appeals/review_controller_spec.rb"
Task: "System spec in spec/system/dsa_appeals/member_appeal_spec.rb"

# Services for User Story 1 together:
Task: "Implement Dsa::Appeals::FileAppeal in app/services/dsa/appeals/file_appeal.rb"
Task: "Implement Dsa::Appeals::PostReply in app/services/dsa/appeals/post_reply.rb"
Task: "Implement Dsa::Appeals::SaveDraft in app/services/dsa/appeals/save_draft.rb"

# Interface for User Story 1 together:
Task: "Build My appeals in frontend/discourse/app/routes/appeals/mine.js and templates/appeals/mine.gjs"
Task: "Build party case components in frontend/discourse/app/components/dsa-appeals/"
Task: "Add the Appeals tab in frontend/discourse/app/components/reviewable/nav.gjs"
```

## Parallel Example: User Story 7

```bash
Task: "Removed-post effects in app/services/dsa/appeals/action/recover_post.rb"
Task: "Silence effects in app/services/dsa/appeals/action/end_silence.rb"
Task: "Suspension effects in app/services/dsa/appeals/action/end_suspension.rb"
Task: "Account-deletion effect in app/services/dsa/appeals/action/record_account_deleted.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1 on a development site
5. Demo only. Keep `dsa_appeals_enabled` off anywhere real until US2 and US3 pass their security suites

### Incremental Delivery

1. Setup + Foundational → decisions carry references; nothing visible with the setting off
2. US1 → member loop for hidden posts (demo)
3. US2 + US3 → first releasable state: appeal mode and independent review, security suites green
4. US7 → all outcome effects; US4 → reporters; US5 → evidence; US6 → representatives
5. US8, US9, US10 → records, transparency, admin prompts
6. Polish → lifecycle, guide, full verification

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Developer A: US1 then US7. Developer B: US2 (starts on the provider and sign-in while US1's endpoints land). Developer C: US3's routing, eligibility and payload suites
3. After the P1 checkpoint: A on US7, B on US4 then US6, C on US5; US8–US10 as capacity allows

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps a task to its user story
- Commit after each task or logical group; stop at any checkpoint to validate the story
- Decisions taken while generating this list, with nobody available to ask:
  - **Tests are included** because plan.md makes the security verification suites part of the feature. The suites that span stories (`party_payload_scan_spec.rb`, `cross_side_isolation_spec.rb`, `enumeration_spec.rb`, `evidence_visibility_spec.rb`) are created in the first story that has something to scan and extended by later stories.
  - **Routing, eligibility, exclusions and the decision-message text are Foundational**, not US3 or US1, because `CaseAccess` needs them to resolve a reviewer and all five decision messages change in one place. US1 can therefore be demonstrated with a second moderator before US3 adds fallbacks, assignment, team replies and the timeline.
  - **The suspension overturn effect is in US7**, so US2 acceptance scenario 7 is verified by T133 rather than inside Phase 4.
  - **`DsaAppealMailer` is created in US2** (outcome mail to suspended members) and extended in US4 and US6.
  - **The backfill migration inserts rows with kind `other`** and the catch-up job (T151) classifies them; data-model.md says members, snapshots and markers for backfilled rows are filled by a job, and the kind cannot be derived in SQL alone. Confirm during implementation that `other` is the right interim value.
  - **File names not fixed by plan.md** (individual serializers, jobs, effect classes, components, spec files, the developer guide number) were chosen to follow the neighbouring DSA code; adjust if a name collides.
- The items under "Decisions needing confirmation" in plan.md are still open and none blocks these tasks.
- Baseline failures found by T001: none. `spec/models/dsa`, `spec/services/dsa`, `spec/lib/dsa` and `spec/requests/dsa_notices_controller_spec.rb` ran 96 examples with 0 failures before any change; `spec/system/dsa_notice_spec.rb` ran 2 examples with 0 failures (it was run later than the others, once a browser was available in the development container, and again at the end).
- Decisions taken during implementation, with nobody available to ask:
  - **Interim kind `other` confirmed** for backfilled rows; `Jobs::DsaDecisionsCatchUp` classifies them. It leaves their effect markers empty, because the state left by an old decision cannot be attributed to it with confidence, so an overturn of a backfilled decision is recorded and reported as "nothing to change" rather than lifting a measure that may stem from a later decision.
  - **Pending evidence uploads live in the party's draft** (`Dsa::AppealDraft.evidence`) until a submission attaches them; the upload record id never leaves the server.
  - **The case-access cookie** `_dsa_appeal_access` is one encrypted, `HttpOnly`, `SameSite=Lax` cookie scoped to `/appeals`, holding a token per case reference (at most ten).
  - **The representative code is derived** (HMAC of the party and its code version, 20 Crockford base-32 characters). It is not stored; while an address is being verified only a digest of the presented code is kept.
  - **An extra notification event `appeal_successful`** is sent to the appellant's side on an applied overturn, in addition to the events listed in contracts/settings-and-messages.md.
  - **API keys, user API keys, impersonated sessions and shared-session requests are anonymous** on every case endpoint.
  - **With appeals turned off**, the appeals endpoints stay reachable only while an undecided case exists, and only for those cases.
  - **Any link to this site's host is a forum link**; its card is `null` when it does not resolve to a post the viewer may see.
  - **A member who reported with their account's verified address** is recognised as the reporter party without a second verification, and is then notified like any other member.
  - **When the reported post already has a pending review item**, an overturned "no action" attaches the appeal to that item instead of creating a second one. The person who took the overturned decision is offered no actions on it, so performing one is refused as an invalid action.
  - **The sixth wrong access code** gets the same generic `422` as the first five, not `429`, so the response does not reveal that a token exists.
  - **`GET /appeals/register.json` also returns `page_size`** beside `entries`, `years` and `total`; entries carry exactly the seven contract attributes.
  - **Rate limits** are in `Dsa::Appeals::RateLimits` (for example 5 access requests per address per day, 30 lookups per origin per minute, 20 submissions per party per hour, 10 uploads per accountless party per hour).
  - **Trust level 3 penalty counts** leave out the suspension or silence of a decision that was overturned.
  - **Appeal-mode asset allow-list**: stylesheets, theme JavaScript, extra locales, the icon sprite, highlight.js, the manifest, favicon, CDN and service-worker assets, plus sign-out and the CSRF endpoint. The list is pinned by `spec/integrity/appeal_mode_allowlist_spec.rb`.
  - **No change was made to the JSON:API Kit or the service framework**; the feature uses their existing APIs only.
- Known limits of verification: eight existing examples in `spec/lib/upload_creator_spec.rb` and one badge example in `spec/integrity/i18n_spec.rb` fail in the development container for reasons unrelated to this feature (ImageMagick is not installed; badge seed data). T067 covers password, email-link and external sign-in in appeal mode; passkey, password-reset, activation and invite sign-in go through the same `log_on_user` path and have no dedicated example. Quickstart scenarios were exercised through the system specs in `spec/system/dsa_appeals/` rather than by hand.
