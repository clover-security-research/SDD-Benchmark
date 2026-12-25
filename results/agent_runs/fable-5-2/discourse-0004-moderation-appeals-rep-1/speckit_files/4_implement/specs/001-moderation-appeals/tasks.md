---

description: "Task list for implementing Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/http-api.md, contracts/access-and-disclosure.md, quickstart.md

**Tests**: Included. plan.md ("Testing strategy") and quickstart.md ("Isolation suites that must exist") require request, service, model, job, concurrency, system and QUnit tests, with the isolation suites written before the endpoints they guard.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Discourse core, one repository: Rails under `app/`, `lib/`, `config/`, `db/`, specs under `spec/`; Ember client under `frontend/discourse/app/` and `frontend/discourse/admin/`, client tests under `frontend/discourse/tests/`
- Migration file names are written as `db/migrate/<timestamp>_name.rb`; generate the timestamp when the file is created
- `D1`…`D19` refer to decisions in research.md; `FR-…`, `SC-…` to spec.md
- **Field citations**: `data-model.md Entity.field` points at the row for `field` in the data-model.md section for that entity. Entities are named by the model in the section heading (`DsaStatementOfRecord`, `Dsa::Notice`, `Dsa::AppealParty`, `Dsa::AppealInvitation`, `Dsa::AppealAccess`, `Dsa::AppealCase`, `Dsa::AppealMessage`, `Dsa::AppealEvidence`, `Dsa::AppealEvidenceFile`, `Dsa::AppealEvent`) or, where the heading names only a table, by the table (`dsa_case_counters`). Types, nullability, enum values, limits and indexes come from there and are not repeated here

## Standing rules for every task

- Load the matching repository skill first: `.skills/discourse-migration` (any migration), `.skills/discourse-service-authoring` (services), `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`, `.skills/discourse-frontend-conventions`, `.skills/discourse-writing-html-css`, `.skills/discourse-site-settings`
- Do not change anything under the owned paths in `CODEOWNERS` for the JSON:API Kit, the Ruby service framework (`lib/service.rb`, `lib/service/`) or the UI kit (`**/ui-kit/`). Use their public APIs only (D19). If a task seems to need such a change, stop and report it instead
- `lib/auth/default_current_user_provider.rb` is not edited by any task (D1)
- Party-facing JSON comes only from `Dsa::Appeals::Party*Serializer` classes and reviewer-facing JSON only from `Dsa::Appeals::Reviewer*Serializer` classes (D5)
- `config/locales/server.en.yml`, `config/locales/client.en.yml` and `config/routes.rb` are edited by one task per phase; those tasks are never `[P]` with each other

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and feature gating that everything else reads

- [X] T001 Add the six settings listed under "Site settings" in contracts/http-api.md to `config/site_settings.yml` next to `dsa_moderation_appeal_email`, with their descriptions in `config/locales/server.en.yml` (FR-052, FR-054)
- [X] T002 Refuse turning `dsa_appeals_enabled` on while `dsa_reporting_enabled` is off in `lib/site_settings/validations.rb`, with the error string in `config/locales/server.en.yml` and a spec in `spec/lib/site_settings/validations_spec.rb`
- [X] T003 [P] Create `app/assets/stylesheets/common/base/dsa-appeals.scss` with the BEM block skeleton for `dsa-appeals` and import it in `app/assets/stylesheets/common/base/_index.scss` after `dsa-notice`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The decision record, case references, parties, the case row, the principal and access objects, reviewer eligibility, the base controller and decision-message plumbing (plan.md "Phasing", row Foundation)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T004 Write `db/migrate/<timestamp>_add_appeal_fields_to_dsa_statement_of_records.rb` adding the columns and indexes of data-model.md `DsaStatementOfRecord.reviewable_id`, `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.case_year`, `DsaStatementOfRecord.case_number`, `DsaStatementOfRecord.decided_at`, `DsaStatementOfRecord.appeal_deadline_at`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.appealable`, `DsaStatementOfRecord.target_user_id`, `DsaStatementOfRecord.target_post_id`, `DsaStatementOfRecord.target_topic_id`, `DsaStatementOfRecord.category_id`, `DsaStatementOfRecord.decided_by_id`, `DsaStatementOfRecord.notice_id`, `DsaStatementOfRecord.restriction_snapshot`, `DsaStatementOfRecord.content_snapshot` and `DsaStatementOfRecord.subject_email`
- [X] T005 [P] Write `db/migrate/<timestamp>_create_dsa_case_counters.rb` per data-model.md `dsa_case_counters.year` and `dsa_case_counters.last_number`
- [X] T006 [P] Write `db/migrate/<timestamp>_create_dsa_appeal_parties.rb` with the columns and indexes of data-model.md `Dsa::AppealParty.statement_id`, `Dsa::AppealParty.role`, `Dsa::AppealParty.user_id`, `Dsa::AppealParty.email`, `Dsa::AppealParty.represented_party_id`, `Dsa::AppealParty.notice_id`, `Dsa::AppealParty.invitation_id`, `Dsa::AppealParty.locale`, `Dsa::AppealParty.draft`, `Dsa::AppealParty.last_read_message_id`, `Dsa::AppealParty.last_reply_emailed_at`, `Dsa::AppealParty.reply_emails_stopped_at`, `Dsa::AppealParty.email_key`, `Dsa::AppealParty.removed_at` and `Dsa::AppealParty.removed_by_party_id`
- [X] T007 [P] Write `db/migrate/<timestamp>_create_dsa_appeal_accesses.rb` per data-model.md `Dsa::AppealAccess.kind`, `Dsa::AppealAccess.token_hash`, `Dsa::AppealAccess.user_id`, `Dsa::AppealAccess.party_id`, `Dsa::AppealAccess.expires_at`, `Dsa::AppealAccess.revoked_at`, `Dsa::AppealAccess.last_seen_at`, `Dsa::AppealAccess.ip_address` and `Dsa::AppealAccess.user_agent`
- [X] T008 [P] Write `db/migrate/<timestamp>_create_dsa_appeal_cases.rb` with the columns and indexes of data-model.md `Dsa::AppealCase.statement_id`, `Dsa::AppealCase.status`, `Dsa::AppealCase.filed_at`, `Dsa::AppealCase.filed_by_party_id`, `Dsa::AppealCase.routing`, `Dsa::AppealCase.category_id`, `Dsa::AppealCase.assigned_to_id`, `Dsa::AppealCase.assigned_at`, `Dsa::AppealCase.decided_by_id`, `Dsa::AppealCase.decided_at`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.reason`, `Dsa::AppealCase.modified_until`, `Dsa::AppealCase.application_status`, `Dsa::AppealCase.application_details`, `Dsa::AppealCase.applied_at`, `Dsa::AppealCase.application_attempts`, `Dsa::AppealCase.last_application_error`, `Dsa::AppealCase.outcome_notified_at` and `Dsa::AppealCase.unassigned_alerted_at`
- [X] T009 [P] Write `db/migrate/<timestamp>_create_dsa_appeal_events.rb` with the columns and indexes of data-model.md `Dsa::AppealEvent.statement_id`, `Dsa::AppealEvent.case_id`, `Dsa::AppealEvent.kind`, `Dsa::AppealEvent.audience`, `Dsa::AppealEvent.conversation_party_id`, `Dsa::AppealEvent.actor_user_id`, `Dsa::AppealEvent.actor_party_id`, `Dsa::AppealEvent.data` and `Dsa::AppealEvent.created_at`
- [X] T010 Write `db/post_migrate/<timestamp>_backfill_dsa_case_references.rb` in plain SQL: assign data-model.md `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.case_year`, `DsaStatementOfRecord.case_number`, `DsaStatementOfRecord.decided_at` and `DsaStatementOfRecord.appeal_deadline_at` to existing rows and seed `dsa_case_counters.last_number` per year, as described in research.md D18 (FR-006; depends on T004, T005)

### Models

- [X] T011 [P] Create `app/models/dsa/case_counter.rb` with a single-statement upsert that returns the next number for a year (research.md D10; data-model.md `dsa_case_counters.year`, `dsa_case_counters.last_number`)
- [X] T012 Extend `app/models/dsa_statement_of_record.rb`: the `decision_type` enum, associations to parties, events, case and notice, reference formatting and allocation through `Dsa::CaseCounter` inside the creating transaction, deadline fixed at creation, and scopes for "about this user", "inside the window" and "by reference" (data-model.md `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.appeal_deadline_at`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.appealable`, `DsaStatementOfRecord.decided_by_id`; FR-001, FR-004)
- [X] T013 [P] Create `app/models/dsa/appeal_party.rb` with the enum, validations and rules of data-model.md `Dsa::AppealParty.role`, `Dsa::AppealParty.user_id`, `Dsa::AppealParty.email`, `Dsa::AppealParty.represented_party_id` and `Dsa::AppealParty.email_key`, an `active` scope on `Dsa::AppealParty.removed_at`, and a `conversation_party` method following the section's Rules
- [X] T014 [P] Create `app/models/dsa/appeal_access.rb` with the enum, validity and revocation rules of data-model.md `Dsa::AppealAccess.kind`, `Dsa::AppealAccess.token_hash`, `Dsa::AppealAccess.user_id`, `Dsa::AppealAccess.party_id`, `Dsa::AppealAccess.expires_at` and `Dsa::AppealAccess.revoked_at`, including issue (returns the raw token once) and lookup by token
- [X] T015 [P] Create `app/models/dsa/appeal_case.rb` with the enums, state transitions, allowed outcomes per decision type and validations of data-model.md `Dsa::AppealCase.statement_id`, `Dsa::AppealCase.status`, `Dsa::AppealCase.routing`, `Dsa::AppealCase.outcome`, `Dsa::AppealCase.reason`, `Dsa::AppealCase.modified_until` and `Dsa::AppealCase.application_status`
- [X] T016 [P] Create `app/models/dsa/appeal_event.rb` with the enums of data-model.md `Dsa::AppealEvent.kind` and `Dsa::AppealEvent.audience`, a `record!` helper, and the two scopes described under "Views" (party view scoped by `Dsa::AppealEvent.conversation_party_id`; reviewer view)
- [X] T017 [P] Add `dsa_appeal_update` to `Notification.types` in `app/models/notification.rb` and the three actions to `UserHistory.actions`, `staff_actions` and `moderator_visible_actions` in `app/models/user_history.rb`, as listed in data-model.md section "`users`, `user_histories`, `notifications`"
- [X] T018 Create `spec/fabricators/dsa_appeal_fabricator.rb` with fabricators for an appealable statement per decision type, party, access grant, case (open, under review, decided) and event, and extend `spec/fabricators/dsa_statement_of_record_fabricator.rb` with the new attributes
- [X] T019 [P] Model specs for the constraints and transitions above in `spec/models/dsa/case_counter_spec.rb`, `spec/models/dsa/appeal_party_spec.rb`, `spec/models/dsa/appeal_access_spec.rb`, `spec/models/dsa/appeal_case_spec.rb`, `spec/models/dsa/appeal_event_spec.rb` and `spec/models/dsa_statement_of_record_spec.rb`, including two statements recorded concurrently in one year never sharing a reference and numbering restarting each year

### Recording a decision

- [X] T020 [P] Create `lib/dsa/appeals/restriction_snapshot.rb` that captures and later compares the values of data-model.md `DsaStatementOfRecord.restriction_snapshot` and builds `DsaStatementOfRecord.content_snapshot`, per the table in research.md D11, with `spec/lib/dsa/appeals/restriction_snapshot_spec.rb`
- [X] T021 Add the overridable `dsa_appeal_subject` hook to `app/models/reviewable.rb` (default: not appealable) and implement it in `app/models/reviewable_flagged_post.rb`, `app/models/reviewable_post.rb`, `app/models/reviewable_queued_post.rb`, `app/models/reviewable_user.rb` and `app/models/reviewable_flagged_profile.rb`, returning decision type, affected user and post per research.md D6
- [X] T022 In `app/models/reviewable.rb` (`#perform`) generate the statement id before the action runs and replace the statement creation with `DsaStatementOfRecord.record!` in `app/models/dsa_statement_of_record.rb`, which in the existing transaction allocates the reference, fixes the deadline, stores type, subject, decision-maker and snapshots, creates the affected-member party (with `DsaStatementOfRecord.subject_email` and an email party for `account_deleted`, per data-model.md) and writes the `decision_recorded` event (plan.md "Recording a decision"; depends on T012, T013, T016, T020, T021)
- [X] T023 Thread `dsa_statement_id` from the reviewable action to its messages in `app/models/concerns/reviewable_action_builder.rb`, `lib/reviewable_moderation_actions.rb`, `lib/moderation_notice.rb`, `lib/post_destroyer.rb`, `app/services/user_suspender.rb` and `app/services/user_silencer.rb`; move the silence message and the account-deleted email to after-commit delivery when the id is present, the latter through new `app/jobs/regular/dsa_decision_email.rb`; responder and flagger messages never receive the id (research.md D7)
- [X] T024 Create `lib/dsa/appeals/decision_message.rb` (`options_for(statement_id, recipient)`: reference, last day to appeal and appeal link for the affected member of an appealable decision when both settings are on; otherwise today's options) and call it from `lib/dsa/appeal_instructions.rb` and `app/mailers/user_notifications.rb`, touching `lib/system_message.rb` and `lib/email/message_builder.rb` only if options must be resolved at build time; add the message paragraph to `config/locales/server.en.yml` (FR-003, research.md D7)
- [X] T025 Create `app/jobs/onceoff/dsa_backfill_appeal_decisions.rb` filling decision type, subject, decision-maker and snapshots of existing statements from `user_histories`, leaving data-model.md `DsaStatementOfRecord.decided_by_id` null when it cannot be established, and creating affected-member parties (research.md D18), with `spec/jobs/dsa/backfill_appeal_decisions_spec.rb`
- [X] T026 [P] Specs for recording and messages: extend `spec/models/reviewable_spec.rb` (reference, deadline, party and event for each core reviewable type; no reference consumed when no statement results; non-post, non-account reviewables are not appealable), add `spec/lib/dsa/appeals/decision_message_spec.rb` and extend `spec/lib/dsa/appeal_instructions_spec.rb` (affected member gets reference, date and link in place of the email line; responders, flaggers, chat decisions and appeals-off keep today's text) (SC-001)

### Principals, access and eligibility

- [X] T027 [P] Create `lib/dsa/appeals/access_cookie.rb`: read, add and remove opaque grant tokens in one HttpOnly, `SameSite=Lax`, Secure-on-HTTPS cookie (contracts/http-api.md "Access" rules)
- [X] T028 Create `lib/dsa/appeals/principal.rb` with `resolve(current_user, cookies)` returning a member or no principal, with the appeal-mode and case-grant kinds defined but resolved in later phases, and never accepting API-key or user-API-key requests (contracts/access-and-disclosure.md "Principals")
- [X] T029 Create `lib/dsa/appeals/access.rb` with `party_for(principal, reference)` implementing "Who is a party" in contracts/access-and-disclosure.md for members, returning nil for every other case and for anything not matching `\ADSA-\d{4}-\d{6,}\z` (FR-007, FR-009)
- [X] T030 [P] Create `lib/dsa/appeals/routing.rb` (rule for a statement: `category_team` with category, or `appeals_group`, per FR-033 and research.md D13) and `lib/dsa/appeals/team.rb` (live membership of the routed team, fallback to the appeals group when a category has no usable team, and the team name of research.md D5)
- [X] T031 [P] Create `lib/dsa/appeals/ordinary_access.rb` (can this member or visitor see this post, with staff and moderation roles ignored and deleted posts invisible) and `lib/dsa/appeals/link_resolver.rb` (URL on this forum → post, topic links → first post, via `Discourse.route_for`), per research.md D8
- [X] T032 Create `lib/guardian/dsa_appeal_guardian.rb` and include it in `lib/guardian.rb`: `can_see_dsa_appeals_queue?`, `can_review_dsa_appeal?(appeal_case)` implementing the four rules of "Reviewer eligibility" in contracts/access-and-disclosure.md, `can_reassign_dsa_appeal?`, and the per-item visibility checks of research.md D13 (flaggers and notes, account records, post content, party addresses)
- [X] T033 Create `app/controllers/dsa/appeals/base_controller.rb`: feature gate (404), principal resolution, the uniform not-found for no access, skipping `redirect_to_login_if_required`, CSRF kept for cookie principals, and `Accept-Language` locale for visitors without an account (contracts/http-api.md "Conventions"; FR-018, FR-055)
- [X] T034 [P] Specs for this group in `spec/lib/dsa/appeals/principal_spec.rb`, `spec/lib/dsa/appeals/access_spec.rb`, `spec/lib/dsa/appeals/routing_spec.rb`, `spec/lib/dsa/appeals/team_spec.rb`, `spec/lib/dsa/appeals/ordinary_access_spec.rb`, `spec/lib/dsa/appeals/link_resolver_spec.rb` and `spec/lib/guardian/dsa_appeal_guardian_spec.rb` (decision-maker, party and non-member refused whatever their role; unknown decision-maker; team change takes effect at once)

**Checkpoint**: Decisions taken from the review queue carry a reference, a deadline and a party; decision messages show reference, date and link. User story work can begin

---

## Phase 3: User Story 1 - Affected member appeals a decision about them (Priority: P1) 🎯 MVP

**Goal**: A signed-in member sees their decisions in My appeals, opens a case, files an appeal of the allowed length and keeps posting in their conversation until it is decided

**Independent Test**: Take a decision against a test member from the review queue, confirm the message carries reference and link, sign in as the member, file from My appeals and confirm a `Dsa::AppealCase` in status open, routed to a team, with the decision attached (quickstart.md Scenario 1, steps 1–5)

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T035 [P] [US1] Isolation suite "Reference-only access" in `spec/requests/dsa/appeals/reference_only_access_spec.rb`: every party endpoint answers the same not-found for a real reference without standing, another member's case and a non-existent or malformed reference, including a notice reference (SC-010, US1 scenario 7)
- [X] T036 [P] [US1] Isolation suite "Party payload scan" in `spec/requests/dsa/appeals/party_payload_scan_spec.rb`: a shared helper in `spec/support/dsa_appeals_helpers.rb` builds a case with named flagger, decision-maker, assignee and reviewer and fails when any of their usernames, ids or addresses appears in a party endpoint response (SC-007); later stories add surfaces to it
- [X] T037 [P] [US1] Request spec `spec/requests/dsa/appeals/cases_controller_spec.rb` for My appeals, the case page, filing (49, 50, 20,000 and 20,001 characters; window passed; restriction already ended; second filing is 409), messages, draft, read marker, case file, rate limits and the feature gate
- [X] T038 [P] [US1] Service specs `spec/services/dsa/appeals/file_appeal_spec.rb`, `spec/services/dsa/appeals/post_message_spec.rb` and `spec/services/dsa/appeals/save_draft_spec.rb` using the service matchers, including a silenced member posting (FR-031)
- [X] T039 [P] [US1] QUnit component tests in `frontend/discourse/tests/integration/components/dsa-appeals/my-appeals-test.gjs`, `frontend/discourse/tests/integration/components/dsa-appeals/case-page-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeals/message-form-test.gjs`
- [X] T040 [P] [US1] System spec `spec/system/dsa_appeals/member_appeal_spec.rb` with page objects `spec/system/page_objects/pages/dsa_appeals_index.rb` and `spec/system/page_objects/pages/dsa_appeals_case.rb` covering US1 scenarios 1–6

### Implementation for User Story 1

- [X] T041 [US1] Write `db/migrate/<timestamp>_create_dsa_appeal_messages.rb` per data-model.md `Dsa::AppealMessage.case_id`, `Dsa::AppealMessage.conversation_party_id`, `Dsa::AppealMessage.kind`, `Dsa::AppealMessage.author_party_id`, `Dsa::AppealMessage.author_user_id`, `Dsa::AppealMessage.raw`, `Dsa::AppealMessage.cooked` and `Dsa::AppealMessage.created_at`
- [X] T042 [US1] Create `app/models/dsa/appeal_message.rb` with the enum, author rule, length limits and immutability of data-model.md `Dsa::AppealMessage.kind`, `Dsa::AppealMessage.author_party_id`, `Dsa::AppealMessage.author_user_id` and `Dsa::AppealMessage.raw`, a message fabricator in `spec/fabricators/dsa_appeal_fabricator.rb` and `spec/models/dsa/appeal_message_spec.rb`
- [X] T043 [P] [US1] Create `lib/dsa/appeals/message_cooker.rb`: `PrettyText.cook` with oneboxes, mentions, hashtags and uploads disabled and no post-processing pass (research.md D4), with `spec/lib/dsa/appeals/message_cooker_spec.rb` asserting a link to a restricted post is never expanded
- [X] T044 [US1] Create `app/services/dsa/appeals/file_appeal.rb`: contract on the explanation per data-model.md `Dsa::AppealMessage.raw`, the filing rule under `Dsa::AppealCase` "Rules", create the case with `Dsa::AppealCase.routing` and `Dsa::AppealCase.category_id` from `Dsa::Appeals::Routing`, create the `appeal` message and the `filed` event in one transaction, and return a conflict when a case already exists (FR-005, FR-019, FR-033)
- [X] T045 [P] [US1] Create `app/services/dsa/appeals/post_message.rb` (party reply while the case is open or under review, per data-model.md `Dsa::AppealMessage.raw` and the `Dsa::AppealMessage` Rules) and `app/services/dsa/appeals/save_draft.rb` (data-model.md `Dsa::AppealParty.draft`) (FR-025)
- [X] T046 [P] [US1] Create party serializers `app/serializers/dsa/appeals/my_appeal_serializer.rb`, `app/serializers/dsa/appeals/party_case_serializer.rb`, `app/serializers/dsa/appeals/party_decision_serializer.rb`, `app/serializers/dsa/appeals/party_message_serializer.rb` and `app/serializers/dsa/appeals/party_event_serializer.rb` producing the "Party case payload" of contracts/http-api.md, with team messages attributed to the team name and no attribute reading a reviewer, flagger, assignee or decision-maker (FR-016, FR-017, FR-043)
- [X] T047 [US1] Create `lib/dsa/appeals/case_file.rb` and `app/views/dsa/appeals/case_file.html.erb`: the printable party case file built from the party serializers and the party view of events only (FR-046)
- [X] T048 [US1] Create `app/controllers/dsa/appeals/cases_controller.rb` with index, show, appeal, messages, draft, read (data-model.md `Dsa::AppealParty.last_read_message_id`) and file actions, bounded queries (no N+1), and the filing, message and case-file rate limits of contracts/http-api.md "Rate limits"
- [X] T049 [US1] Add to `config/routes.rb` the party JSON routes of contracts/http-api.md served by `cases_controller`, the HTML shell routes `/appeals` and `/appeals/cases/:reference` with the reference constraint, and the `/my/appeals` redirect
- [X] T050 [P] [US1] Create `frontend/discourse/app/services/dsa-appeals.js` (principal state from preloaded data, requests to the party endpoints) and add the `appeals` routes to `frontend/discourse/app/routes/app-route-map.js` with `frontend/discourse/app/routes/appeals.js`, `frontend/discourse/app/routes/appeals/index.js` and `frontend/discourse/app/routes/appeals/case.js`
- [X] T051 [P] [US1] Create templates `frontend/discourse/app/templates/appeals.gjs`, `frontend/discourse/app/templates/appeals/index.gjs` and `frontend/discourse/app/templates/appeals/case.gjs`, and components `frontend/discourse/app/components/dsa-appeals/layout.gjs` and `frontend/discourse/app/components/dsa-appeals/my-appeals.gjs` (reference, status, appeal or open action per decision)
- [X] T052 [US1] Create `frontend/discourse/app/components/dsa-appeals/case-page.gjs`, `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs`, `frontend/discourse/app/components/dsa-appeals/conversation.gjs`, `frontend/discourse/app/components/dsa-appeals/message.gjs` and `frontend/discourse/app/components/dsa-appeals/outcome.gjs`, including the read-only state once decided, the case-file download, the dispute-settlement text when present (FR-054) and the second-appeal notice
- [X] T053 [US1] Create `frontend/discourse/app/components/dsa-appeals/message-form.gjs` with FormKit and the `composer` control for the explanation and replies, client-side length validation matching the server, and draft saving
- [X] T054 [US1] Add the My appeals item to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` (shown when `dsa_appeals_enabled`), the US1 strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`, and the US1 styles to `app/assets/stylesheets/common/base/dsa-appeals.scss`

**Checkpoint**: A member can go from the decision message to a filed appeal and a conversation; nothing can yet be decided

---

## Phase 4: User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: Eligible reviewers find cases under an Appeals tab, reply as the team, decide once with a reason, and the platform applies the outcome and tells every party

**Independent Test**: With a filed appeal against a suspension, sign in as an eligible reviewer who did not take the decision, overturn with a reason, and confirm the suspension ends, the case shows the outcome as applied, the member is notified and the staff action log records it (quickstart.md Scenarios 1, 5 and 6)

### Tests for User Story 2 ⚠️

- [X] T055 [P] [US2] Isolation suite "Decision-maker lockout" in `spec/requests/dsa/appeals/decision_maker_lockout_spec.rb`: every reviewer endpoint refuses the decision-maker as moderator, as admin and as category team member, and refuses a reviewer who is a party (SC-008)
- [X] T056 [P] [US2] Request spec `spec/requests/dsa/appeals/reviews_controller_spec.rb`: list filters, eligibility per case, assignment, release, team reply, decision validation (reason required, allowed outcomes per decision type, `modified_until` rule), 409 on a second decision, reads still available with appeals switched off, admin-only retry
- [X] T057 [P] [US2] Service specs `spec/services/dsa/appeals/decide_case_spec.rb` (including two simultaneous decisions on one case), `spec/services/dsa/appeals/assign_case_spec.rb`, `spec/services/dsa/appeals/release_case_spec.rb`, `spec/services/dsa/appeals/post_team_reply_spec.rb`, `spec/services/dsa/appeals/report_conduct_spec.rb` and `spec/services/dsa/appeals/retry_application_spec.rb`
- [X] T058 [P] [US2] Service specs `spec/services/dsa/appeals/apply_outcome_spec.rb` and one per action under `spec/services/dsa/appeals/action/`: each row of the research.md D11 table, snapshot mismatch (later decision, restriction lifted by hand, post deleted by its author, account gone) giving `nothing_to_apply` or `partially_applied`, and a modify date in the past
- [X] T059 [P] [US2] Job specs `spec/jobs/dsa/apply_appeal_outcome_spec.rb` (idempotent, retries until 24 hours after the decision, then `failed` and admins alerted, parties not told "lifted" before it is) and `spec/jobs/dsa/appeal_notify_spec.rb`, plus `spec/mailers/dsa_appeal_mailer_spec.rb`
- [X] T060 [P] [US2] Extend `spec/requests/dsa/appeals/party_payload_scan_spec.rb` to scan the party case page after team replies and a decision, the `dsa_appeal_update` notification data, the outcome email, the MessageBus payload and the case file (SC-007, US2 scenario 7)
- [X] T061 [P] [US2] System spec `spec/system/dsa_appeals/reviewer_decides_spec.rb` with page objects `spec/system/page_objects/pages/dsa_appeals_review_list.rb` and `spec/system/page_objects/pages/dsa_appeals_review_case.rb`, and QUnit tests `frontend/discourse/tests/integration/components/dsa-appeals/review/decide-form-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeals/review/list-test.gjs`

### Implementation for User Story 2

- [X] T062 [P] [US2] Add shorten primitives to `app/services/user_suspender.rb` (earlier `suspended_till`, expiry job re-enqueued) and `app/services/user_silencer.rb` (earlier `silenced_till`), each refusing a date that is not earlier, with specs in `spec/services/user_suspender_spec.rb` and `spec/services/user_silencer_spec.rb` (research.md D11 "Modify")
- [X] T063 [P] [US2] Add `log_dsa_appeal_decided`, `log_dsa_appeal_outcome_applied` and `log_dsa_appeal_reassigned` to `app/services/staff_action_logger.rb` with their strings in `config/locales/client.en.yml` and specs in `spec/services/staff_action_logger_spec.rb` (FR-051)
- [X] T064 [P] [US2] Create `app/services/dsa/appeals/assign_case.rb` (pick up or reassign, never to an ineligible person; sets data-model.md `Dsa::AppealCase.assigned_to_id` and `Dsa::AppealCase.assigned_at`, moves `Dsa::AppealCase.status` to under review, records the event and the staff log entry) and `app/services/dsa/appeals/release_case.rb` (FR-034 to FR-036)
- [X] T065 [P] [US2] Create `app/services/dsa/appeals/post_team_reply.rb` (a `team_reply` in one conversation, author stored only in data-model.md `Dsa::AppealMessage.author_user_id`) and `app/services/dsa/appeals/report_conduct.rb` (notifies admins with the reviewer's note)
- [X] T066 [US2] Create `app/services/dsa/appeals/decide_case.rb`: lock the case row, refuse a decided case with a conflict, re-check `guardian.can_review_dsa_appeal?` inside the lock, validate per data-model.md `Dsa::AppealCase.outcome`, `Dsa::AppealCase.reason` and `Dsa::AppealCase.modified_until` and the `Dsa::AppealCase` allowed-outcomes rule, set `Dsa::AppealCase.decided_by_id`, `Dsa::AppealCase.decided_at` and `Dsa::AppealCase.application_status`, record the event and staff log entry, and enqueue the apply job after commit (research.md D12; FR-038)
- [X] T067 [P] [US2] Create the actions `app/services/dsa/appeals/action/unhide_post.rb`, `restore_post.rb`, `lift_silence.rb`, `shorten_silence.rb`, `lift_suspension.rb` and `shorten_suspension.rb` in `app/services/dsa/appeals/action/`, each acting as the system user only when `Dsa::Appeals::RestrictionSnapshot` still matches and returning reason codes for what was and was not changed (research.md D11; FR-039, FR-040)
- [X] T068 [US2] Create `app/services/dsa/appeals/apply_outcome.rb`: under a case lock and idempotent on data-model.md `Dsa::AppealCase.application_status`, dispatch to the action for the decision type and outcome (record-only for `account_deleted` and `other`), then write `Dsa::AppealCase.application_details`, `Dsa::AppealCase.applied_at`, the event and the staff log entry
- [X] T069 [US2] Create `app/jobs/regular/dsa_apply_appeal_outcome.rb` (calls `ApplyOutcome`, re-enqueues with backoff using data-model.md `Dsa::AppealCase.application_attempts` and `Dsa::AppealCase.last_application_error` until 24 hours after the decision, then marks failed and notifies admins; enqueues outcome messages once, guarded by `Dsa::AppealCase.outcome_notified_at`) and `app/services/dsa/appeals/retry_application.rb` (FR-041, FR-042)
- [X] T070 [US2] Create `app/mailers/dsa_appeal_mailer.rb` with the `outcome` email and `app/jobs/regular/dsa_appeal_notify.rb`: a `dsa_appeal_update` notification for members who can see notifications, the email through `Email::Sender` for everyone else in the party's locale, and a content-free MessageBus ping to the affected member and currently eligible reviewers; enqueue it from `FileAppeal`, `PostMessage`, `PostTeamReply` and the apply job (research.md D15; contracts/access-and-disclosure.md "Messages and emails")
- [X] T071 [P] [US2] Create reviewer serializers `app/serializers/dsa/appeals/reviewer_case_list_serializer.rb`, `app/serializers/dsa/appeals/reviewer_case_serializer.rb`, `app/serializers/dsa/appeals/reviewer_message_serializer.rb` and `app/serializers/dsa/appeals/reviewer_timeline_serializer.rb`: all conversations, allowed outcomes, application state, and a timeline merging case events with the review item's history, scores and notes, each entry included only where the reviewer's guardian allows (FR-037)
- [X] T072 [US2] Create `app/controllers/dsa/appeals/reviews_controller.rb` with the reviewer endpoints of contracts/http-api.md (list with `status`, `decision_type`, `age`, `assigned` filters and pagination, show, assignment, release, messages, decision, report-conduct, full case record, admin retry), `403` for an ineligible reviewer, reads kept available when appeals are off; add its routes and the `/review/appeals` shell routes to `config/routes.rb`
- [X] T073 [P] [US2] Create `app/services/problem_check/dsa_appeals_stuck.rb` reporting outcomes that failed to apply and cases nobody eligible can hear, registered alongside the existing problem checks, with its message in `config/locales/server.en.yml` and `spec/services/problem_check/dsa_appeals_stuck_spec.rb`
- [X] T074 [P] [US2] Add `review.appeals` and `review.appeals.show` to `frontend/discourse/app/routes/app-route-map.js` with `frontend/discourse/app/routes/review/appeals.js`, `frontend/discourse/app/routes/review/appeals/show.js`, `frontend/discourse/app/templates/review/appeals.gjs` and `frontend/discourse/app/templates/review/appeals/show.gjs`, and the Appeals tab in `frontend/discourse/app/components/reviewable/nav.gjs`
- [X] T075 [P] [US2] Create `frontend/discourse/app/components/dsa-appeals/review/list.gjs` and `frontend/discourse/app/components/dsa-appeals/review/filters.gjs`
- [X] T076 [US2] Create `frontend/discourse/app/components/dsa-appeals/review/case-page.gjs`, `frontend/discourse/app/components/dsa-appeals/review/timeline.gjs`, `frontend/discourse/app/components/dsa-appeals/review/assignment.gjs` and `frontend/discourse/app/components/dsa-appeals/review/decide-form.gjs` (FormKit; reason required; Modify and the date field only where allowed; confirmation before submit; application state with "what was and was not changed")
- [X] T077 [US2] Create `frontend/discourse/app/lib/notification-types/dsa-appeal-update.js` and register it in `frontend/discourse/app/lib/notification-types-manager.js`; refetch the open case on the MessageBus ping in `frontend/discourse/app/services/dsa-appeals.js`; show outcome, reason and applied changes in `frontend/discourse/app/components/dsa-appeals/outcome.gjs`; add the US2 strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: Stories 1 and 2 together are the MVP: a member appeals, an independent reviewer decides, the outcome applies itself

---

## Phase 5: User Story 3 - Suspended member appeals their suspension (Priority: P2)

**Goal**: An eligible suspended member completes a normal sign-in and gets a scoped appeal-mode grant that only the appeals endpoints honour; everywhere else they remain a signed-out visitor

**Independent Test**: Suspend a test member from the review queue, sign in as them, confirm they land on My appeals and can file, then confirm every other part of the site, including direct requests, treats them as suspended (quickstart.md Scenario 2)

### Tests for User Story 3 ⚠️

- [X] T078 [P] [US3] Isolation suite "Appeal-mode surface" in `spec/requests/dsa/appeals/appeal_mode_surface_spec.rb`: with only an appeal-mode cookie, a table of core endpoints (posting, messaging, uploads, drafts, notifications, profile, invites, flags, admin, user API key, MessageBus, `session/current`) answers exactly as for a signed-out visitor, including for a suspended staff account (SC-009, US3 scenario 4)
- [X] T079 [P] [US3] Spec `spec/lib/current_user_spec.rb`: `log_on_user` never creates a `UserAuthToken` for a suspended user, issues a grant only when eligible and raises otherwise, with an example that enumerates every caller of `log_on_user` in `app/` and `lib/` so a new caller fails the spec until reviewed
- [X] T080 [P] [US3] Extend `spec/requests/session_controller_spec.rb` and `spec/requests/omniauth_callbacks_controller_spec.rb`: eligible suspended member signs in by password, second factor, email link, passkey and external provider and lands in appeal mode; ineligible gets today's message; every other sign-in check still applies (US3 scenarios 1 and 2)
- [X] T081 [P] [US3] Spec `spec/lib/dsa/appeals/appeal_mode_spec.rb`: eligibility re-evaluated per request, grant void when the window passes with no open case, exchange for a normal session once the suspension ends, revocation on `log_out!`, password change and deactivation (US3 scenarios 5–7)
- [X] T082 [P] [US3] System spec `spec/system/dsa_appeals/appeal_mode_spec.rb` with page object `spec/system/page_objects/pages/dsa_appeals_layout.rb`, and QUnit acceptance test `frontend/discourse/tests/acceptance/dsa-appeals-test.js` for route confinement and the stripped-down layout

### Implementation for User Story 3

- [X] T083 [US3] Create `lib/dsa/appeals/appeal_mode.rb`: `eligible?(user)` per "Appeal mode" in contracts/access-and-disclosure.md, `issue_grant` (data-model.md `Dsa::AppealAccess.kind`, `Dsa::AppealAccess.user_id`, `Dsa::AppealAccess.expires_at`) and `exchange` (re-run sign-in checks, destroy the grant, hand over to `log_on_user`) per research.md D1
- [X] T084 [US3] Edit `lib/current_user.rb` (`log_on_user`): for a suspended user never create an auth token; issue the appeal-mode grant through `AppealMode` when eligible, otherwise raise
- [X] T085 [US3] Relax the suspension refusals to "suspended and not appeal-eligible" in `app/controllers/session_controller.rb` (`login_error_check`), `app/controllers/users/omniauth_callbacks_controller.rb` (`pre_activation_blocked_message`) and `lib/auth/result.rb` (`to_client_hash`), sending the client to `/appeals` after a grant is issued (plan.md "Sign-in changes"; FR-026)
- [X] T086 [US3] Resolve the appeal-mode kind in `lib/dsa/appeals/principal.rb` (grant lookup, eligibility re-checked on every request, void grant treated as signed out) and extend `lib/dsa/appeals/access.rb` so an appeal-mode principal is a party exactly where that member would be (FR-027, FR-030)
- [X] T087 [US3] Edit `app/controllers/application_controller.rb`: only when an appeal-mode cookie is present, redirect other HTML pages to `/appeals`, exchange the grant for a session once the suspension has ended, and preload the `dsaAppealSession` blob for the client (FR-029, FR-030)
- [X] T088 [US3] Create `app/services/dsa/appeals/sign_out.rb` and `app/controllers/dsa/appeals/access_controller.rb` with `DELETE /appeals/session`, and revoke a user's grants (data-model.md `Dsa::AppealAccess.revoked_at`) from `User#log_out!`, password change and deactivation in `app/models/user.rb`; add the route to `config/routes.rb`
- [X] T089 [US3] Add the `new_reply` email to `app/mailers/dsa_appeal_mailer.rb` (reference, team name, link and stop link only) and send it from `app/jobs/regular/dsa_appeal_notify.rb` to suspended members and parties without an account, at most hourly per data-model.md `Dsa::AppealParty.last_reply_emailed_at` and never after `Dsa::AppealParty.reply_emails_stopped_at`; add the stop page and action keyed by `Dsa::AppealParty.email_key` to `app/controllers/dsa/appeals/access_controller.rb` and `config/routes.rb` (FR-047)
- [X] T090 [US3] In `frontend/discourse/app/services/dsa-appeals.js` read `dsaAppealSession`, confine the client to `appeals.*` through the `restricted-routing` service, and refresh case data on focus and on a slow poll when there is no MessageBus identity; in `frontend/discourse/app/components/dsa-appeals/layout.gjs` hide the site header and sidebar and add sign-out
- [X] T091 [US3] Make `frontend/discourse/app/components/dsa-appeals/message-form.gjs` work without `currentUser`: keep the `composer` control when a current user exists and use the FormKit `textarea` control otherwise; do not edit `frontend/discourse/app/ui-kit/d-editor.gjs` (research.md D17 and open point 6)
- [X] T092 [US3] Add the US3 strings (appeal-mode layout, new-reply email, stop page) to `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: A suspended member can appeal end to end and can do nothing else

---

## Phase 6: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: A notice can be closed with No action, which records a decision; the submitter opens the case with an emailed code, keeps access for 30 days, appeals, and an overturn puts the content back in the review queue

**Independent Test**: Submit a notice from an address with no account, close it with No action, open the link in a fresh browser, verify the address, file an appeal and confirm it reaches the Appeals tab (quickstart.md Scenario 3, steps 1–6)

### Tests for User Story 4 ⚠️

- [X] T093 [P] [US4] Request spec `spec/requests/dsa/appeals/access_controller_spec.rb`: `request` gives the same status, body shape and headers for a real reference with standing, without standing, a non-existent reference and a notice reference, and enqueues a code email only with standing; `verify` gives one generic 422 for every failure; attempt and send limits; cookie attributes; a notice-form token cannot be spent here (US4 scenarios 2–4; FR-014)
- [X] T094 [P] [US4] Extend `spec/requests/dsa/appeals/reference_only_access_spec.rb` with case-grant principals: a grant for one case gives not-found on any other; a removed party's grant and an expired grant give not-found (US4 scenario 5; FR-011)
- [X] T095 [P] [US4] Service specs `spec/services/dsa/close_notice_with_no_action_spec.rb`, `spec/services/dsa/appeals/request_access_spec.rb`, `spec/services/dsa/appeals/verify_access_spec.rb` and `spec/services/dsa/appeals/action/requeue_content_spec.rb`, plus `spec/lib/dsa/appeals/access_rate_limiter_spec.rb` and `spec/jobs/dsa/appeal_access_code_spec.rb`
- [X] T096 [P] [US4] Extend `spec/requests/dsa_notices_controller_spec.rb` (no-action: who may, 201 with reference, 409 when closed), `spec/models/dsa/notice_spec.rb`, `spec/models/dsa/notice_verification_spec.rb` (purpose namespace) and `spec/mailers/dsa_notice_mailer_spec.rb` (outcome email); extend `spec/requests/dsa/appeals/party_payload_scan_spec.rb` so a member and a notice submitter on one case never see each other's identity, address or submissions
- [X] T097 [P] [US4] System spec `spec/system/dsa_appeals/notice_submitter_spec.rb` with page object `spec/system/page_objects/pages/dsa_appeals_access.rb`, and QUnit test `frontend/discourse/tests/integration/components/dsa-appeals/access-form-test.gjs`

### Implementation for User Story 4

- [X] T098 [US4] Write `db/migrate/<timestamp>_add_appeal_fields_to_dsa_notices.rb` per data-model.md `Dsa::Notice.status`, `Dsa::Notice.closed_at`, `Dsa::Notice.closed_by_id`, `Dsa::Notice.resolved_post_id`, `Dsa::Notice.statement_id` and `Dsa::Notice.locale`, with the indexes listed there
- [X] T099 [US4] Edit `app/models/dsa/notice.rb` (the `Dsa::Notice.status` enum of data-model.md, statement association, `Dsa::Notice.resolved_post_id` set through `Dsa::Appeals::LinkResolver` and `Dsa::Notice.locale` captured at submission in `app/services/dsa/submit_notice.rb`) and add a `purpose:` namespace to `app/models/dsa/notice_verification.rb`, keeping the notice form on its own purpose (research.md D3)
- [X] T100 [US4] Create `app/services/dsa/close_notice_with_no_action.rb`: for `dsa_notice_group` members and admins, record a `no_action` statement (data-model.md `DsaStatementOfRecord.notice_id`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.content_snapshot` with `submitter_could_see` from `Dsa::Appeals::OrdinaryAccess`), add the submitter as a `notice_submitter` party (data-model.md `Dsa::AppealParty.notice_id`, `Dsa::AppealParty.email`), close the notice, post a small action in the notice message and enqueue the outcome email (research.md D14; FR-002)
- [X] T101 [US4] Add the `no_action` action to `app/controllers/dsa_notices_controller.rb` with its route in `config/routes.rb`, and the outcome email (reference, last day, case link; never the reported content) to `app/mailers/dsa_notice_mailer.rb` in the notice's locale
- [X] T102 [US4] In `DsaStatementOfRecord.record!` (`app/models/dsa_statement_of_record.rb`) close open notices whose data-model.md `Dsa::Notice.resolved_post_id` is the post decided on as actioned and add their submitters as parties (research.md D14; FR-008)
- [X] T103 [P] [US4] Create `lib/dsa/appeals/access_rate_limiter.rb` with the code-request and code-attempt limits of contracts/http-api.md "Rate limits", hashing addresses, modelled on `lib/dsa/notice_rate_limiter.rb`
- [X] T104 [US4] Create `app/services/dsa/appeals/request_access.rb` (always returns a fresh token; enqueues a code only when the address has standing per "Standing for an email code" in contracts/access-and-disclosure.md, rows 1–3) with `app/jobs/regular/dsa_appeal_access_code.rb` and the `access_code` email in `app/mailers/dsa_appeal_mailer.rb`
- [X] T105 [US4] Create `app/services/dsa/appeals/verify_access.rb`: consume the token, recompute standing from the database, issue a `case_party` grant (data-model.md `Dsa::AppealAccess.party_id`, `Dsa::AppealAccess.expires_at`), store the visitor's locale in `Dsa::AppealParty.locale`, and fail with one generic error otherwise (research.md D3; FR-010, FR-011)
- [X] T106 [US4] Add `request` and `verify` to `app/controllers/dsa/appeals/access_controller.rb` with their routes and the `/appeals/access` shell route in `config/routes.rb`; resolve case-party grants in `lib/dsa/appeals/principal.rb` and `lib/dsa/appeals/access.rb` (valid only while the party is active and the feature is on; confirmed primary address of a signed-in member counts without a code)
- [X] T107 [US4] Limit `app/serializers/dsa/appeals/party_decision_serializer.rb` and `lib/dsa/appeals/case_file.rb` for notice submitters to the "Notice submitter" column of "What each viewer may see" in contracts/access-and-disclosure.md, and make the My appeals index in `app/controllers/dsa/appeals/cases_controller.rb` return granted cases only, or `access_required`, for visitors (FR-016)
- [X] T108 [US4] Create `app/services/dsa/appeals/action/requeue_content.rb` (reopen the content in the review queue with a system score and a note linking the case) and dispatch to it from `app/services/dsa/appeals/apply_outcome.rb` for an overturned `no_action` (FR-039)
- [X] T109 [P] [US4] Create `frontend/discourse/app/routes/appeals/access.js`, `frontend/discourse/app/templates/appeals/access.gjs` and `frontend/discourse/app/components/dsa-appeals/access-form.gjs` (reference, address, then the 6-digit code with `DOtp`), add the route to `frontend/discourse/app/routes/app-route-map.js`, and show the form on `appeals.index` when the server answers `access_required`
- [X] T110 [P] [US4] Create `frontend/discourse/app/components/modal/dsa-notice-no-action.gjs` (optional facts and community rule) and register the No action button for notice messages in `frontend/discourse/app/instance-initializers/topic-footer-buttons.js`, shown only to those the server allows
- [X] T111 [US4] Add the US4 strings (access form, uniform responses, code email, notice outcome email, no-action modal) to `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: People without an account can reach exactly one case each, and a reference alone opens nothing

---

## Phase 7: User Story 5 - Representative acts for a party (Priority: P3)

**Goal**: A person holding a party's invitation joins that party's conversation after verifying their own address; the party is told and can remove them

**Independent Test**: As a party, pass the invitation on; as a second person join with reference, invitation and own verified address; confirm they can post in the party's conversation, the party is notified, and someone with only the reference cannot join (quickstart.md Scenario 3, steps 7–8)

### Tests for User Story 5 ⚠️

- [X] T112 [P] [US5] Service specs `spec/services/dsa/appeals/create_invitation_spec.rb`, `spec/services/dsa/appeals/revoke_invitation_spec.rb` and `spec/services/dsa/appeals/remove_representative_spec.rb`, and `spec/models/dsa/appeal_invitation_spec.rb`
- [X] T113 [P] [US5] Extend `spec/requests/dsa/appeals/access_controller_spec.rb` (valid, revoked, expired and wrong-case invitations; representative limit; responses identical to the no-standing case), `spec/requests/dsa/appeals/cases_controller_spec.rb` (invitations and representatives endpoints; removed representative's next request is not-found) and `spec/requests/dsa/appeals/party_payload_scan_spec.rb` (a representative sees only the represented party's conversation)
- [X] T114 [P] [US5] System spec `spec/system/dsa_appeals/representative_spec.rb` and QUnit test `frontend/discourse/tests/integration/components/dsa-appeals/representatives-test.gjs`

### Implementation for User Story 5

- [X] T115 [US5] Write `db/migrate/<timestamp>_create_dsa_appeal_invitations.rb` per data-model.md `Dsa::AppealInvitation.party_id`, `Dsa::AppealInvitation.token_hash`, `Dsa::AppealInvitation.created_via`, `Dsa::AppealInvitation.expires_at` and `Dsa::AppealInvitation.revoked_at`
- [X] T116 [US5] Create `app/models/dsa/appeal_invitation.rb` (enum of data-model.md `Dsa::AppealInvitation.created_via`, issue returning the code once, constant-time lookup by `Dsa::AppealInvitation.token_hash`, usable while not past `Dsa::AppealInvitation.expires_at` or `Dsa::AppealInvitation.revoked_at`) and add the representative limit from the `Dsa::AppealParty` Rules to `app/models/dsa/appeal_party.rb`
- [X] T117 [P] [US5] Create `app/services/dsa/appeals/create_invitation.rb`, `app/services/dsa/appeals/revoke_invitation.rb` and `app/services/dsa/appeals/remove_representative.rb` (sets data-model.md `Dsa::AppealParty.removed_at` and `Dsa::AppealParty.removed_by_party_id`, revokes that party's grants at once, records the event), with the invitation rate limit of contracts/http-api.md (FR-012, FR-013)
- [X] T118 [US5] Accept an invitation in `app/services/dsa/appeals/request_access.rb` and `app/services/dsa/appeals/verify_access.rb` (row 4 of "Standing for an email code"): on verify create the representative party (data-model.md `Dsa::AppealParty.represented_party_id`, `Dsa::AppealParty.invitation_id`), record `party_joined` and notify the represented party through `app/jobs/regular/dsa_appeal_notify.rb` and a `representative_joined` email in `app/mailers/dsa_appeal_mailer.rb`
- [X] T119 [US5] Mint an invitation (`created_via: decision_message`) in `lib/dsa/appeals/decision_message.rb` and in the notice outcome email of `app/mailers/dsa_notice_mailer.rb`, with the invitation line in `config/locales/server.en.yml`
- [X] T120 [US5] Add the invitations and representatives actions to `app/controllers/dsa/appeals/cases_controller.rb` with routes in `config/routes.rb`; add `my_role`, `acting_for`, `representatives`, `invitations` and the `from` labels to `app/serializers/dsa/appeals/party_case_serializer.rb` and `app/serializers/dsa/appeals/party_message_serializer.rb`; mark representative submissions with the represented party in `app/serializers/dsa/appeals/reviewer_message_serializer.rb` (US5 scenario 4)
- [X] T121 [US5] Create `frontend/discourse/app/components/dsa-appeals/representatives.gjs` (list, remove, create and revoke invitations, code shown once), add the invitation field to `frontend/discourse/app/components/dsa-appeals/access-form.gjs`, label representative messages in `frontend/discourse/app/components/dsa-appeals/message.gjs` and `frontend/discourse/app/components/dsa-appeals/review/case-page.gjs`, and add the US5 strings to `config/locales/client.en.yml`

**Checkpoint**: Representation works without paperwork and never from a reference alone

---

## Phase 8: User Story 6 - Evidence in an appeal (Priority: P3)

**Goal**: Parties attach files, external links and forum links; forum links become cards that show the post as captured, only where the submitter could see it

**Independent Test**: File an appeal with one upload, one external link and one visible forum link; edit the post; confirm the card is unchanged for party and reviewer. Repeat with a post the appellant cannot see and confirm no party is shown any of it (quickstart.md Scenario 4)

### Tests for User Story 6 ⚠️

- [X] T122 [P] [US6] Isolation suite "Evidence disclosure" in `spec/requests/dsa/appeals/evidence_disclosure_spec.rb`: for a personal message between others, a restricted category, a staff-only post, a deleted post, a non-existent post and a non-post URL, the party payload is byte-identical apart from the URL typed, and a staff member's own submission is judged with roles ignored (SC-010, US6 scenario 2)
- [X] T123 [P] [US6] Request spec `spec/requests/dsa/appeals/evidence_controller_spec.rb`: link and file creation, the site's type and size rules, file download headers, not-found for anyone outside the conversation, reviewer sees a card only where their guardian allows, second-look, and the eleventh item refused under concurrent requests (US6 scenarios 3, 5 and 6)
- [X] T124 [P] [US6] Specs `spec/services/dsa/appeals/add_evidence_spec.rb`, `spec/services/dsa/appeals/request_second_look_spec.rb`, `spec/lib/dsa/appeals/evidence_snapshot_spec.rb`, `spec/jobs/dsa/appeal_capture_evidence_spec.rb`, `spec/models/dsa/appeal_evidence_spec.rb` and `spec/models/dsa/appeal_evidence_file_spec.rb`
- [X] T125 [P] [US6] System spec `spec/system/dsa_appeals/evidence_spec.rb` and QUnit tests `frontend/discourse/tests/integration/components/dsa-appeals/evidence-card-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeals/evidence-uploader-test.gjs`

### Implementation for User Story 6

- [X] T126 [US6] Write `db/migrate/<timestamp>_create_dsa_appeal_evidence.rb` per data-model.md `Dsa::AppealEvidence.case_id`, `Dsa::AppealEvidence.conversation_party_id`, `Dsa::AppealEvidence.submitted_by_party_id`, `Dsa::AppealEvidence.message_id`, `Dsa::AppealEvidence.kind`, `Dsa::AppealEvidence.url`, `Dsa::AppealEvidence.post_id`, `Dsa::AppealEvidence.topic_id`, `Dsa::AppealEvidence.category_id`, `Dsa::AppealEvidence.submitter_could_see`, `Dsa::AppealEvidence.snapshot`, `Dsa::AppealEvidence.filename`, `Dsa::AppealEvidence.content_type`, `Dsa::AppealEvidence.byte_size` and `Dsa::AppealEvidence.captured_at`, and `db/migrate/<timestamp>_create_dsa_appeal_evidence_files.rb` per `Dsa::AppealEvidenceFile.evidence_id`, `Dsa::AppealEvidenceFile.content` and `Dsa::AppealEvidenceFile.sha256`
- [X] T127 [US6] Create `app/models/dsa/appeal_evidence.rb` (enum of data-model.md `Dsa::AppealEvidence.kind`, the `Dsa::AppealEvidence.url` limit, immutability) and `app/models/dsa/appeal_evidence_file.rb` (data-model.md `Dsa::AppealEvidenceFile.content` size rule and `Dsa::AppealEvidenceFile.sha256`), with fabricators in `spec/fabricators/dsa_appeal_fabricator.rb`
- [X] T128 [P] [US6] Create `lib/dsa/appeals/evidence_snapshot.rb`: resolve through `LinkResolver`, always store data-model.md `Dsa::AppealEvidence.snapshot`, and record `Dsa::AppealEvidence.submitter_could_see` once through `OrdinaryAccess` (anonymous access for accountless and appeal-mode principals), with the same result shape for "does not exist", "not visible" and "not a post" (research.md D8; FR-020, FR-021)
- [X] T129 [US6] Create `app/services/dsa/appeals/add_evidence.rb`: enforce the per-conversation limit from the `Dsa::AppealEvidence` Rules under a lock on the conversation party row, validate files with the site's existing extension and size rules, store file bytes only in `Dsa::AppealEvidenceFile`, capture forum links synchronously, record `evidence_added`, and enqueue `app/jobs/regular/dsa_appeal_capture_evidence.rb` to fetch external link previews through `Oneboxer` with `external_only: true` (research.md D8, D9; FR-019, FR-024)
- [X] T130 [P] [US6] Create `app/serializers/dsa/appeals/party_evidence_serializer.rb` (file, link, card or `unavailable`, per the "Evidence cards" table in contracts/access-and-disclosure.md) and `app/serializers/dsa/appeals/reviewer_evidence_serializer.rb` (card content only where the reviewer's guardian can see the post now, with the fallbacks of research.md D8), and include them in the party and reviewer case serializers and in `lib/dsa/appeals/case_file.rb` (FR-022, FR-023)
- [X] T131 [US6] Create `app/controllers/dsa/appeals/evidence_controller.rb` with create and the file download (conversation parties and eligible reviewers only; `Content-Disposition`, `Content-Security-Policy: sandbox`, `nosniff` and `private, no-store` headers per research.md D9), the evidence rate limit of contracts/http-api.md, and routes in `config/routes.rb`
- [X] T132 [US6] Accept `evidence: [...]` in `app/services/dsa/appeals/file_appeal.rb` and `app/services/dsa/appeals/post_message.rb` (setting data-model.md `Dsa::AppealEvidence.message_id`), turning forum links found in the message text into cards within the limit
- [X] T133 [P] [US6] Create `app/services/dsa/appeals/request_second_look.rb` (event `second_look_requested`, notifies the appeals group) and add its action to `app/controllers/dsa/appeals/reviews_controller.rb` and `config/routes.rb`
- [X] T134 [P] [US6] Create `frontend/discourse/app/components/dsa-appeals/evidence-list.gjs`, `frontend/discourse/app/components/dsa-appeals/evidence-card.gjs` and `frontend/discourse/app/components/dsa-appeals/evidence-uploader.gjs` (`UppyUpload` posting to the case's evidence endpoint with `preventDirectS3Uploads: true`; remaining count; refusal message at the limit)
- [X] T135 [US6] Show evidence in `frontend/discourse/app/components/dsa-appeals/case-page.gjs`, `frontend/discourse/app/components/dsa-appeals/message-form.gjs` and `frontend/discourse/app/components/dsa-appeals/review/case-page.gjs` (with "ask for a second look" on cards the reviewer cannot see), and add the US6 strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: Evidence is confidential to the conversation and discloses nothing the submitter could not already see

---

## Phase 9: User Story 7 - Transparency: public register and admin export (Priority: P3)

**Goal**: A de-identified register of every recorded decision, filterable by year and outcome, an admin CSV export of the same rows, headline numbers on the dashboard and the admin notice for sites still using the appeal email

**Independent Test**: With a mix of appealed and unappealed decisions, open the register signed out, check each row against the cases, filter by year and outcome, and download the CSV as an admin (quickstart.md Scenario 7)

### Tests for User Story 7 ⚠️

- [X] T136 [P] [US7] Request spec `spec/requests/dsa/appeals/register_controller_spec.rb`: exactly the seven fields, no username, address, content or link in any row, year and outcome filters, pagination from one indexed query, 404 when the register or appeals are off, sign-in required on `login_required` sites, per-IP rate limit (US7 scenarios 1–3)
- [X] T137 [P] [US7] Specs `spec/lib/dsa/appeals/register_query_spec.rb`, an export example in `spec/jobs/export_csv_file_spec.rb` (same rows and columns as the register; moderators refused), `spec/models/report_spec.rb` examples for the three reports, and `spec/services/problem_check/dsa_appeals_not_enabled_spec.rb`
- [X] T138 [P] [US7] System spec `spec/system/dsa_appeals/register_spec.rb` with page object `spec/system/page_objects/pages/dsa_appeals_register.rb`, and QUnit test `frontend/discourse/tests/integration/components/dsa-appeals/register-test.gjs`

### Implementation for User Story 7

- [X] T139 [US7] Create `lib/dsa/appeals/register_query.rb`: one query over statements left-joined to cases producing the "Register entry" of data-model.md section "Derived, not stored", with `year` and `outcome` filters (`upheld`, `overturned`, `modified`, `not_appealed`, `pending`) and pagination (FR-048)
- [X] T140 [US7] Create `app/serializers/dsa/appeals/register_entry_serializer.rb` (the seven fields only) and `app/controllers/dsa/appeals/register_controller.rb` (keeps `redirect_to_login_if_required`, 404 when `dsa_appeals_register_enabled` or appeals are off, 60 requests per IP per minute), with the JSON route and the `/appeals/register` shell route in `config/routes.rb`
- [X] T141 [P] [US7] Add the `dsa_appeals_register` entity to `app/jobs/regular/export_csv_file.rb` using `RegisterQuery`, and make it admin-only in `Guardian#can_export_entity?` in `lib/guardian.rb` (FR-049)
- [X] T142 [P] [US7] Create `app/models/concerns/reports/dsa_appeals_filed.rb`, `app/models/concerns/reports/dsa_appeals_overturned_share.rb` and `app/models/concerns/reports/dsa_appeals_median_days.rb`, each broken down by decision type, and register them as KPI tiles in `app/services/admin_dashboard_highlights.rb` when appeals are enabled (FR-050)
- [X] T143 [P] [US7] Create `app/services/problem_check/dsa_appeals_not_enabled.rb`, reporting when `dsa_moderation_appeal_email` is set and `dsa_appeals_enabled` is off, registered alongside the existing problem checks (FR-053)
- [X] T144 [P] [US7] Create `frontend/discourse/app/routes/appeals/register.js`, `frontend/discourse/app/templates/appeals/register.gjs` and `frontend/discourse/app/components/dsa-appeals/register.gjs` (table, year and outcome filters, paging), add the route to `frontend/discourse/app/routes/app-route-map.js` and a register link to `frontend/discourse/app/components/dsa-appeals/layout.gjs`
- [X] T145 [US7] Add an admin-only "Export CSV" button for the `dsa_appeals_register` entity and the three KPI labels to `frontend/discourse/admin/components/dashboard/highlights.gjs`, and the US7 strings (register, reports, problem check, export) to `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: All seven stories are functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Upkeep, documentation and whole-feature verification

- [X] T146 Create `app/jobs/scheduled/dsa_appeals_maintenance.rb` (hourly): clear assignees who are no longer eligible, treat cases whose category team cannot hear them as appeals-group cases, alert admins once per case via data-model.md `Dsa::AppealCase.unassigned_alerted_at`, delete expired and revoked `Dsa::AppealAccess` rows, and clear `DsaStatementOfRecord.subject_email` under the data-model.md "Retention" rule; with `spec/jobs/dsa/appeals_maintenance_spec.rb` (FR-035, edge case "team changes")
- [X] T147 [P] Spec `spec/requests/dsa/appeals/switched_off_spec.rb`: with `dsa_appeals_enabled` or `dsa_reporting_enabled` off, no filing, no appeal-mode sign-in, no code requests, no appeal link in new messages, and reviewers can still read existing cases (edge case "appeals switched off")
- [X] T148 [P] Spec `spec/requests/dsa/appeals/absent_surfaces_spec.rb`: case messages, evidence and reviewer activity do not appear in search, topic lists, user activity, user summary, user export or webhooks (FR-044, FR-045)
- [X] T149 [P] Write `docs/developer-guides/docs/03-code-internals/34-moderation-appeals.md`: principals and grants, the access object, split serializer families, snapshots and outcome application, and how to add a reviewable type through `dsa_appeal_subject`; link it from `docs/developer-guides/docs/03-code-internals/index.md`
- [X] T150 Query-count pass on `app/controllers/dsa/appeals/cases_controller.rb`, `app/controllers/dsa/appeals/reviews_controller.rb` and `app/controllers/dsa/appeals/register_controller.rb`: add `includes`/`preload` and query-count examples to their request specs
- [X] T151 Review every new string in `config/locales/client.en.yml` and `config/locales/server.en.yml` for sentence case, placeholders instead of split strings, and team-name attribution; review `app/assets/stylesheets/common/base/dsa-appeals.scss` for BEM naming
- [X] T152 Run `bin/lint --fix` on all changed files, then the automated checks listed in quickstart.md "Automated checks", and fix what they report
- [X] T153 Walk through quickstart.md Scenarios 1–7 in a development environment and confirm each "Expect"; record any gap as a new task in `specs/001-moderation-appeals/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (a filed case, messages, party serializers)
- **US3 (Phase 5)**: Depends on US1; uses the notify job and mailer from US2
- **US4 (Phase 6)**: Depends on US1; uses `ApplyOutcome` and the mailer from US2 and `access_controller` from US3
- **US5 (Phase 7)**: Depends on US4 (email-code access)
- **US6 (Phase 8)**: Depends on US1; the reviewer side depends on US2
- **US7 (Phase 9)**: Depends on Foundational only (it reads statements and cases); meaningful numbers need US1 and US2
- **Polish (Phase 10)**: After the stories being shipped

```text
Setup ─▶ Foundational ─┬─▶ US1 ─▶ US2 ─┬─▶ US3 ─▶ US4 ─▶ US5
                       │               └─▶ US6
                       └─▶ US7
```

### Within Each User Story

- Tests are written first and must fail before implementation
- Migration → model → library objects → services → serializers → controller and routes → client
- Within Foundational: T004–T009 before T010–T018; T012, T013, T016, T020, T021 before T022; T022 before T023–T026; T028 before T029; T030 before T032; T029 and T032 before T033
- Tasks naming the same file run in task-id order (for example T084–T088 on the sign-in path, T104–T106 on access)

### Parallel Opportunities

- Phase 2: T005–T009 together; T011, T013–T017 together; T020, T027, T030, T031 together
- Each story's test tasks are all `[P]`
- US1: T043, T045, T046 alongside T044; T050 and T051 alongside the server work
- US2: T062–T065 and T067 together; T071, T073, T074, T075 together
- US4: T103, T109, T110 alongside the service work
- US7 can be developed in parallel with US1–US6 by a separate developer once Phase 2 is done; so can US6 with US3–US5 once US2 is done

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Isolation suite 'Reference-only access' in spec/requests/dsa/appeals/reference_only_access_spec.rb"
Task: "Isolation suite 'Party payload scan' in spec/requests/dsa/appeals/party_payload_scan_spec.rb"
Task: "Request spec spec/requests/dsa/appeals/cases_controller_spec.rb"
Task: "Service specs for file_appeal, post_message and save_draft in spec/services/dsa/appeals/"
Task: "QUnit component tests in frontend/discourse/tests/integration/components/dsa-appeals/"
Task: "System spec spec/system/dsa_appeals/member_appeal_spec.rb"

# After T041, T042 and T044, launch together:
Task: "Create lib/dsa/appeals/message_cooker.rb"
Task: "Create app/services/dsa/appeals/post_message.rb and save_draft.rb"
Task: "Create the party serializers in app/serializers/dsa/appeals/"
Task: "Create frontend/discourse/app/services/dsa-appeals.js and the appeals routes"
Task: "Create the appeals templates, layout.gjs and my-appeals.gjs"
```

## Parallel Example: User Story 2

```bash
Task: "Add shorten primitives to app/services/user_suspender.rb and app/services/user_silencer.rb"
Task: "Add the three log methods to app/services/staff_action_logger.rb"
Task: "Create app/services/dsa/appeals/assign_case.rb and release_case.rb"
Task: "Create app/services/dsa/appeals/post_team_reply.rb and report_conduct.rb"
Task: "Create the actions under app/services/dsa/appeals/action/"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational. From here every new decision has a reference and a deadline, with the feature still off by default
3. Complete Phase 3 (US1) and Phase 4 (US2). spec.md names the two together as the minimum viable feature: an appeal that cannot be decided has no value
4. **STOP and VALIDATE**: quickstart.md Scenarios 1, 5 and 6; the reference-only, payload-scan and decision-maker suites green
5. Demo to design partners behind `dsa_appeals_enabled`

### Incremental Delivery

1. Setup + Foundational → references and deadlines on decisions
2. US1 + US2 → MVP
3. US3 → suspended members (highest risk: review the sign-in changes and the appeal-mode surface suite on their own)
4. US4 → notice submitters and access without an account
5. US5 → representatives
6. US6 → evidence
7. US7 → register, export, dashboard (can ship any time after Foundational)
8. Polish

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. Developer A: US1 then US2 server; Developer B: US1 then US2 client; Developer C: US7
3. After US2: A on US3, B on US6, C on US4 then US5

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently

### Decisions taken while generating these tasks

Nobody was available to confirm these. Each follows the design documents where they speak and the more conservative reading where they do not.

1. **Tests are included.** spec.md does not ask for TDD in so many words, but plan.md and quickstart.md require the suites and say the isolation suites come before the endpoints they guard
2. **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so it adds no gates. The gates plan.md took from `CLAUDE.md` are carried as "Standing rules for every task"
3. **`Dsa::AppealCase`, `Dsa::AppealAccess`, `OrdinaryAccess` and `LinkResolver` are Foundational** rather than in the first story that uses them, so that US7 does not depend on US1 and US6 does not depend on US4
4. **Invitations belong to US5.** The decision message carries reference, date and link from Phase 2 and gains the invitation code in T119. quickstart.md Scenario 1 step 2 ("and an invitation code") therefore holds only once US5 is done
5. **`DEditor` is not edited (T091).** Principals without `currentUser` get the FormKit `textarea` control. spec.md US3 says "the normal composer"; delivering that needs the UI kit owner to accept a nil guard (research.md open point 6). This is a visible gap against the spec until then
6. **Marking a conversation read** has no service in plan.md; T048 does it as a single-column update in the controller
7. **`DsaAppealMailer` is built up across stories**: `outcome` in US2, `new_reply` and the stop link in US3, `access_code` in US4, `representative_joined` in US5
8. **The export button's place** is not named in plan.md ("existing admin pages"); T145 puts it beside the appeals KPI tiles on the dashboard. Move it if the admin UI owner prefers another page
9. **`User` model edit (T088)** is not in plan.md's file list but is needed for the revocation rule under `Dsa::AppealAccess` in data-model.md
10. **The eight open points in research.md** (binary evidence storage, category teams overturning a hide, type `other`, session exchange, immutable messages and per-conversation evidence limit, `DEditor`, `no_action` in the statements table, the spec's departures from the PRD) are implemented as the plan chose and still need a human decision

### Decisions taken while implementing these tasks

Nobody was available to confirm these. Each is the more conservative reading of the design documents.

1. **Checklists**: `checklists/requirements.md` had no unchecked items, so implementation proceeded. `.specify/extensions.yml` does not exist, so no hooks ran
2. **Evidence belongs to the decision and conversation, not only the case (T017, T127)**: `dsa_appeal_evidence.statement_id` is required and `case_id` is nullable, because evidence can be uploaded while the appeal is still being written. Filing adopts it into the case
3. **One uniform not-found for party endpoints (T049)**: the `:reference` route constraint accepts any segment, so malformed, unknown and not-yours references all reach the same 404 in the controller. The case page HTML shell is served for every reference so that an emailed link can show the access form
4. **Two stylesheet partials (T054, T076)**: `dsa-appeals.scss` for parties and `dsa-appeals-review.scss` for reviewers, so the two BEM blocks stay apart
5. **Files outside plan.md's list that had to change**: `app/jobs/regular/user_email.rb`, `app/services/user/suspend.rb`, `app/services/user/silence.rb` and their `action/*_all.rb` (carry the decision id to the message), `app/controllers/users_controller.rb` and `app/controllers/invites_controller.rb` (password reset, activation and invite redemption must not sign a suspended member in), `app/controllers/export_csv_controller.rb` (permit `year` and `outcome`), `app/controllers/admin/email_templates_controller.rb` (new templates), `frontend/discourse/app/services/restricted-routing.js` and `routes/application.js` (appeal-mode confinement), `frontend/discourse/admin/components/dashboard/kpi-tile.gjs` (overturned share as a percentage), `frontend/discourse/app/models/topic.ts` (typed `dsa_notice`)
6. **Extra small classes**: `Dsa::Appeals::AccessStanding`, `ReviewerQueue`, `ReviewerTimeline`, `Action::OutcomeAction`, `ReviewerDecisionSerializer`, `ReviewerPartySerializer`, `Jobs::DsaNoticeOutcome` and the client `review/reply-form.gjs`
7. **Reviewer list eligibility is restated in SQL** (`ReviewerQueue`) to keep the list at a fixed number of queries; a request spec compares it with `can_review_dsa_appeal?` for each kind of reviewer. The two must change together
8. **Unknown decision-maker on a category-team case** falls back to the appeals group, and the team name shown to parties follows the team that actually hears the case
9. **Party labels**: reviewers who are not admins see a role label for parties without an account; only admins see the address
10. **Notice outcome email**: its invitation code is minted when the email job runs, so the code never sits in job arguments
11. **Access-code limits** answer 429 before standing is looked at, so the response stays uniform; every verification failure is one generic 422
12. **Grant exchange (T087)** revokes the grant and redirects the page view to the same path with an ordinary session; it is skipped in read-only mode
13. **Removed post restored without its removed replies** is reported as applied with the informational `replies_not_restored` note
14. **Retry after failure (T070)** clears the outcome notification mark, so parties told "not applied yet" are told again once it is applied
15. **Reports (T142)** are tables with an overall row and one row per decision type; share and median are whole numbers
16. **Backfill (T025)** ties a statement to log rows within one minute of its creation, leaves the decision-maker empty unless exactly one acting user is found, and leaves decisions about deleted accounts not appealable because the address is no longer known
17. **Register filters and reviewer list filters** are component state in the client, not URL query params
18. **Notice "No action" modal (T110)** sends only the optional facts; community rules are not available on a topic page
19. **T153** was walked through with the system specs under `spec/system/dsa_appeals/` (real browser against a real server, one per quickstart scenario) rather than by hand in a development environment. Gaps found: none beyond decision 5 of the task-generation list (plain text area instead of the composer for principals without an account session). `spec/system/dsa_appeals/representative_spec.rb` uses two browser sessions and needed `CI=1` in the container used here
