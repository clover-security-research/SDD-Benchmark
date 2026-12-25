# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1–R23), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan names RSpec and QUnit suites, [contracts/appeal-mode.md](./contracts/appeal-mode.md) requires a route-walking spec, and SC-006 to SC-008 need disclosure and access tests. Write each story's tests first and see them fail.

**Organization**: One phase per user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- `Entity.field` names refer to [data-model.md](./data-model.md), which is the only source for field constraints. Tasks do not repeat them

## Conventions for every task

- Load the matching skill in `.skills/` first: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui`.
- Generate migrations with `bin/rails g migration` or `post_migration`. `<ts>` below stands for the generated timestamp. Migrations use SQL only, no application code.
- Never name a plugin in core code or comments.
- Inside `Dsa::Appeal`, `File` resolves to the filing service. Write `::File` for Ruby's class.
- Server strings go in `config/locales/server.en.yml` and client strings in `config/locales/client.en.yml`. Each story has one task that adds its client strings, so parallel UI tasks do not edit the same file.

## Decisions made while generating tasks

Nobody was available to confirm these. Each fills a gap between the design documents without changing them.

1. **Party rows are created with the case**, for the affected member, including backfilled cases. Representatives and drafts need a party row to attach to.
2. **A member who submitted a notice, on an "Action taken" case,** gets `can_read_content` when the content was publicly readable, or when they can see the recorded category and the snapshot shows the post was neither hidden nor deleted. Private messages have no category and are never readable. The data model stores only public readability.
3. **Backfilled decisions about removed chat messages are made non-appealable by the plugins that own them**, in plugin post-deploy migrations, because core may not name plugins. Appeals are off while these run.
4. **"Outcome applied" is recorded only when something was applied.** Upheld and "nothing to apply" cases stay "Decided" for parties.
5. **Issuing a new access code is in US1**, because the on-site message tells members they can do so.
6. **The two alerts reviewers depend on** (no eligible reviewer, outcome not applied) are in US2. The suggestion to enable appeals is in the final phase.

---

## Phase 1: Setup

**Purpose**: Settings and a safe starting point

- [X] T001 Run the regression suite listed in `specs/001-moderation-appeals/quickstart.md` ("Regression, since shared code changes") and note any failures that exist before this work
- [X] T002 Add the six `moderation_appeals_*` settings from research R19 to `config/site_settings.yml` next to `dsa_moderation_appeal_email`, with descriptions, confirmation text and validation errors in `config/locales/server.en.yml`. The group description must say that members can lift suspensions and silences (FR-047)
- [X] T003 Add to `lib/site_settings/validations.rb`: `validate_moderation_appeals_enabled` (needs DSA reporting), a check in `validate_dsa_reporting_enabled` that refuses to switch reporting off while appeals are on, and http(s) validation of dispute settlement URLs. Cover all three in `spec/lib/site_settings/validations_spec.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Record every decision as a case, in its transaction, with correct snapshots and references (plan step 1)

**⚠️ CRITICAL**: No user story can start until this phase is complete

### Schema

- [X] T004 Create `db/migrate/<ts>_create_dsa_cases.rb` with `dsa_cases` and `dsa_case_counters`, including every type, constraint, check constraint and index in data-model.md for `Dsa::Case.reference_year`, `Dsa::Case.reference_number`, `Dsa::Case.statement_id`, `Dsa::Case.notice_id`, `Dsa::Case.decision_type`, `Dsa::Case.decided_at`, `Dsa::Case.appeal_deadline`, `Dsa::Case.affected_user_id`, `Dsa::Case.account_username`, `Dsa::Case.target_type`, `Dsa::Case.target_id`, `Dsa::Case.category_id`, `Dsa::Case.reviewable_id`, `Dsa::Case.decision_maker_ids`, `Dsa::Case.reporter_ids`, `Dsa::Case.content_snapshot`, `Dsa::Case.snapshot_exact`, `Dsa::Case.publicly_readable`, `Dsa::Case.restriction`, `Dsa::Case.overturned_at`, `Dsa::Case.content_erased_at`, `dsa_case_counters.year` and `dsa_case_counters.last_number`
- [X] T005 Create `db/migrate/<ts>_create_dsa_appeals.rb` with the columns and indexes in data-model.md for `Dsa::Appeal.case_id`, `Dsa::Appeal.filed_by_party_id`, `Dsa::Appeal.status`, `Dsa::Appeal.routed_to`, `Dsa::Appeal.routed_category_id`, `Dsa::Appeal.assigned_to_id`, `Dsa::Appeal.outcome`, `Dsa::Appeal.outcome_reason`, `Dsa::Appeal.new_end_at`, `Dsa::Appeal.decided_by_id`, `Dsa::Appeal.decided_at`, `Dsa::Appeal.application_state`, `Dsa::Appeal.applied_at`, `Dsa::Appeal.needs_follow_up`, `Dsa::Appeal.follow_up_reason` and `Dsa::Appeal.last_activity_at`
- [X] T006 Create `db/migrate/<ts>_create_dsa_case_parties.rb` with `dsa_case_parties` and `dsa_case_accesses`: the columns, partial indexes and unique indexes in data-model.md for `Dsa::CaseParty.case_id`, `Dsa::CaseParty.role`, `Dsa::CaseParty.represents_party_id`, `Dsa::CaseParty.role_number`, `Dsa::CaseParty.user_id`, `Dsa::CaseParty.email`, `Dsa::CaseParty.notice_id`, `Dsa::CaseParty.can_read_content`, `Dsa::CaseParty.access_code_digest`, `Dsa::CaseParty.access_code_issued_at`, `Dsa::CaseParty.locale`, `Dsa::CaseParty.draft`, `Dsa::CaseParty.last_reply_email_at`, `Dsa::CaseParty.removed_at`, `Dsa::CaseAccess.party_id`, `Dsa::CaseAccess.token_digest`, `Dsa::CaseAccess.expires_at` and `Dsa::CaseAccess.revoked_at`
- [X] T007 Create `db/migrate/<ts>_create_dsa_case_messages.rb` with `dsa_case_messages`, `dsa_evidence_items` and `dsa_case_events`: the columns in data-model.md for `Dsa::CaseMessage.case_id`, `Dsa::CaseMessage.kind`, `Dsa::CaseMessage.party_id`, `Dsa::CaseMessage.reviewer_id`, `Dsa::CaseMessage.raw`, `Dsa::CaseMessage.cooked`, `Dsa::EvidenceItem.case_id`, `Dsa::EvidenceItem.party_id`, `Dsa::EvidenceItem.message_id`, `Dsa::EvidenceItem.kind`, `Dsa::EvidenceItem.url`, `Dsa::EvidenceItem.upload_id`, `Dsa::EvidenceItem.post_id`, `Dsa::EvidenceItem.snapshot`, `Dsa::EvidenceItem.attacher_could_read`, `Dsa::EvidenceItem.was_public_state`, `Dsa::EvidenceItem.erased_at`, `Dsa::CaseEvent.case_id`, `Dsa::CaseEvent.event_type`, `Dsa::CaseEvent.visibility`, `Dsa::CaseEvent.party_id`, `Dsa::CaseEvent.actor_id` and `Dsa::CaseEvent.data`
- [X] T008 Create `db/migrate/<ts>_add_outcome_to_dsa_notices.rb`, adding the columns in data-model.md for `Dsa::Notice.outcome`, `Dsa::Notice.closed_by_id`, `Dsa::Notice.closed_at` and `Dsa::Notice.outcome_sent_at`, and creating `dsa_notice_cases` with the unique key on `dsa_notice_cases.notice_id` and `dsa_notice_cases.case_id` from data-model.md
- [X] T009 Create `db/migrate/<ts>_add_overturned_at_to_user_histories.rb`, adding `UserHistory.overturned_at` as defined in data-model.md

### Tests

- [X] T010 [P] Write `spec/models/dsa/case_spec.rb`: reference format, ordering and rollback, year taken in UTC, seven-digit numbers, deadline at the end of the last UTC day and unaffected by a later window change, `appealable?`, and the statement/notice check constraints
- [X] T011 [P] Write `spec/lib/dsa/decision_context_spec.rb` and `spec/lib/dsa/decision_type_spec.rb`: capture before the action changes anything, nested `perform` calls keep separate data, rollback leaves nothing, and every payload shape in core maps to the right type
- [X] T012 [P] Extend `spec/models/reviewable_spec.rb` and `spec/models/reviewable_flagged_post_spec.rb`: with DSA reporting on, each action that records a statement creates exactly one case with decision-maker, reporters, category, snapshot, restriction and party. With reporting off, none is created
- [X] T013 [P] Write `spec/db/migrate/<ts>_backfill_dsa_cases_spec.rb` (same timestamp as the migration in T025): numbering by original date within each year, counters matching, all decision-makers collected, `snapshot_exact` false, running twice adds nothing, and a database without statements gains no rows
- [X] T014 [P] Write `spec/lib/dsa/conflict_of_interest_spec.rb` and `spec/lib/dsa/case_viewer_spec.rb`: every conflict source in research R14 including admins, one role per request, and party role winning over staff role

### Implementation

- [X] T015 Create `app/models/dsa/case.rb` with associations, the enum for data-model.md `Dsa::Case.decision_type`, `reference`, `.find_by_reference`, `community_rule`, `window_open?`, `appealable?` and `.allocate_number!(year)` using the counter upsert in research R3. Set data-model.md `Dsa::Case.appeal_deadline` once from the window setting
- [X] T016 [P] Create `app/models/dsa/case_party.rb`, enforcing data-model.md `Dsa::CaseParty.role`, `Dsa::CaseParty.represents_party_id`, `Dsa::CaseParty.role_number` and `Dsa::CaseParty.draft`, with an `active` scope and a translated role label
- [X] T017 [P] Create `app/models/dsa/case_event.rb`, append-only, with the event types from data-model.md, `Dsa::CaseEvent.visibility` derived from the type, and the per-type key allowlist for data-model.md `Dsa::CaseEvent.data`
- [X] T018 [P] Create `app/models/dsa/appeal.rb` with enums and validations for data-model.md `Dsa::Appeal.status`, `Dsa::Appeal.routed_to`, `Dsa::Appeal.routed_category_id`, `Dsa::Appeal.outcome`, `Dsa::Appeal.outcome_reason`, `Dsa::Appeal.new_end_at`, `Dsa::Appeal.decided_by_id`, `Dsa::Appeal.decided_at` and `Dsa::Appeal.application_state`, plus the transition guards and "Allowed outcomes" table there
- [X] T019 [P] Add fabricators for case, party, event and appeal in `spec/fabricators/dsa_case_fabricator.rb`
- [X] T020 Create `lib/dsa/decision_type.rb` per research R5. Tell `post_hidden` and `post_rejected` apart by the reviewable, since both payloads use `DECISION_VISIBILITY_CONTENT_DISABLED`
- [X] T021 Create `lib/dsa/decision_context.rb` per research R4: a `CurrentAttributes` stack holding the pre-generated statement UUID, content (queued posts from their payload), category, author, author's email, reporters and public readability
- [X] T022 Add overridable `dsa_affected_user` and `dsa_decision_appealable?(action_id)` to `app/models/reviewable.rb`, with overrides in `app/models/reviewable_user.rb` and `app/models/reviewable_flagged_profile.rb` where the target is the account itself
- [X] T023 Open the context around the action in `Reviewable#perform` (`app/models/reviewable.rb`), and have `record!` in `app/models/dsa_statement_of_record.rb` use its UUID, create the case, party, restriction and `decision_recorded` event, and allocate the number last (depends on T015, T016, T017, T020, T021, T022). Record whenever DSA reporting is on, whatever the appeals setting
- [X] T024 [P] Override the two methods where needed in `plugins/chat/app/models/chat/reviewable_message.rb`, `plugins/discourse-ai/app/models/reviewable_ai_chat_message.rb`, `plugins/discourse-ai/app/models/reviewable_ai_tool_action.rb`, `plugins/discourse-post-voting/app/models/reviewable_post_voting_comment.rb` and `plugins/live/app/models/reviewable_live_user.rb`. Chat message removal is not appealable; suspensions and silences are. Extend each plugin's reviewable model spec
- [X] T025 Create `db/migrate/<ts>_backfill_dsa_cases.rb` and `db/post_migrate/<ts>_backfill_dsa_cases_from_deploy.rb` per research R18, inserting cases, affected-member parties and `decision_recorded` events, and setting counters. Both insert only statements without a case (depends on T004, T006, T007)
- [X] T026 Add plugin post-deploy migrations, timestamped after T025: `plugins/chat/db/post_migrate/<ts>_mark_chat_removal_cases_not_appealable.rb` and `plugins/discourse-ai/db/post_migrate/<ts>_correct_backfilled_dsa_cases.rb` (chat removals lose their deadline, and tool actions point at the member acted on)
- [X] T027 [P] Create `lib/dsa/conflict_of_interest.rb` per research R14
- [X] T028 Create `lib/guardian/dsa_case_guardian.rb` and include it in `lib/guardian.rb`: `can_review_moderation_appeal?(case)`, `can_reassign_moderation_appeal?(case)`, `can_see_moderation_appeals?`. Appeals group members need not be staff. Never treat a conflict as resolved by admin rights
- [X] T029 Create `lib/dsa/case_viewer.rb` per research R13, resolving a member or accountless access to one role and its permissions, on every request (depends on T027, T028)
- [X] T030 Run `bin/rake db:migrate` in development and test, regenerate `db/structure.sql` and model annotations, and confirm `bin/rake db:check_structure_dump` passes. Confirm T010–T014 pass

**Checkpoint**: Every recorded decision has a case. Nothing is visible to users

---

## Phase 3: User Story 1 - Affected member appeals a decision (Priority: P1) 🎯 MVP

**Goal**: A decision message carries the reference, deadline and link. The member opens the case, files an appeal with evidence and follows the thread

**Independent Test**: Hide a member's post from the review queue, follow the link in the message as that member, file an appeal and confirm it is recorded against that decision

### Tests for User Story 1

- [X] T031 [P] [US1] Extend `spec/lib/dsa/appeal_instructions_spec.rb` and write `spec/jobs/dsa_decision_message_spec.rb`: message sent after commit with the appeal block, email line for recipients with no case of their own, unchanged output with appeals off, nothing sent on rollback, no code in job arguments
- [X] T032 [P] [US1] Write `spec/mailers/dsa_case_mailer_spec.rb` for the full appeal block, fragment link, signature, headers and "replies are not accepted" text
- [X] T033 [P] [US1] Write `spec/services/dsa/appeal/file_spec.rb`, `spec/services/dsa/case/post_message_spec.rb`, `spec/services/dsa/case/attach_evidence_spec.rb` and `spec/services/dsa/case/reissue_code_spec.rb`: length and count limits, wrong side of the case, expired window, second appeal, expired silence, and silenced member accepted
- [X] T034 [P] [US1] Write `spec/requests/dsa_appeals_controller_spec.rb` and `spec/requests/dsa_case_evidence_controller_spec.rb` against [contracts/http-api.md](./contracts/http-api.md): identical 404s, response headers, 404 with appeals off, `login_required` sites, and status codes
- [X] T035 [P] [US1] Extend `spec/lib/upload_creator_spec.rb`, `spec/lib/upload_security_spec.rb` and `spec/requests/uploads_controller_spec.rb`: case files are never shared by checksum, stay secure and are refused by the generic endpoints
- [X] T036 [P] [US1] Write `spec/system/moderation_appeals/file_appeal_spec.rb` with page object `spec/system/page_objects/pages/moderation_appeal_case.rb`: open from My appeals, refused short explanation with draft kept, file, reply

### Messages

- [X] T037 [P] [US1] Create `lib/dsa/access_code.rb` per research R6: generate, normalise, digest and find by code, writing data-model.md `Dsa::CaseParty.access_code_digest` and `Dsa::CaseParty.access_code_issued_at`
- [X] T038 [P] [US1] Create `lib/dsa/signature.rb` with the three-member rule (FR-062) and `spec/lib/dsa/signature_spec.rb`
- [X] T039 [US1] Create `app/mailers/dsa_case_mailer.rb` with the decision email, generating the code while rendering, and add its templates and both appeal blocks from [contracts/messages.md](./contracts/messages.md) to `config/locales/server.en.yml` (depends on T037, T038)
- [X] T040 [US1] Change `lib/dsa/appeal_instructions.rb` to return only `dsa_decision_id` when appeals are on and a decision context is open, and today's options otherwise
- [X] T041 [US1] Create `app/jobs/regular/dsa_decision_message.rb`: look the case up when sending, check that the recipient is its affected member, send the on-site message without its notification email, and send the dedicated email directly through `Email::Sender` so suspended and deleted recipients still get it. Retries must not send twice (depends on T039)
- [X] T042 [US1] Defer every sender that carries a `dsa_decision_id` with `DB.after_commit` to that job: `app/services/user_silencer.rb`, `app/models/post.rb` (`hide!`), `app/models/reviewable_queued_post.rb`, `app/models/concerns/reviewable_action_builder.rb` (deleted account), `app/mailers/user_notifications.rb`, `lib/reviewable_moderation_actions.rb`, `lib/post_destroyer.rb`, `lib/moderation_notice.rb` and `lib/system_message.rb`. Keep the current path when appeals are off (depends on T040, T041)
- [X] T043 [US1] In `app/models/reviewable.rb`, send `moderation_decision_recorded` after commit when an appealable decision queued no message to the affected member (research R7), as one removable step

### Case, thread and evidence

- [X] T044 [P] [US1] Create `app/models/dsa/case_message.rb`: immutable, validating data-model.md `Dsa::CaseMessage.kind`, `Dsa::CaseMessage.party_id`, `Dsa::CaseMessage.reviewer_id`, `Dsa::CaseMessage.raw` and `Dsa::CaseMessage.cooked`, cooked with the restricted feature list in research R8
- [X] T045 [P] [US1] Create `app/models/dsa/evidence_item.rb`, validating data-model.md `Dsa::EvidenceItem.kind`, `Dsa::EvidenceItem.url`, `Dsa::EvidenceItem.upload_id` and the per-message limit defined there, with an `UploadReference` for files
- [X] T046 [US1] Add the `private_file: true` option to `lib/upload_creator.rb`, keep uploads referenced by evidence secure in `lib/upload_security.rb`, and refuse them in `app/controllers/uploads_controller.rb` (research R9)
- [X] T047 [US1] Create `app/services/dsa/case/attach_evidence.rb` for files, external links (preview through the existing external `Oneboxer` path) and forum links stored as plain links until US6 (depends on T045, T046)
- [X] T048 [US1] Create `app/services/dsa/case/post_message.rb`, claiming evidence items and recording `message_posted`. Parties can post only from filing to decision (depends on T044)
- [X] T049 [US1] Create `app/services/dsa/appeal/file.rb`: lock the case, re-check FR-031 and the deadline, create the appeal and its first message, clear the draft and record `appeal_filed`. Route to `admins` until T072 replaces it (depends on T048)
- [X] T050 [P] [US1] Create `app/services/dsa/case/reissue_code.rb`, replacing the old code and returning the new one once
- [X] T051 [US1] Create `app/serializers/dsa/party_case_serializer.rb` and `app/serializers/dsa/case_summary_serializer.rb` with exactly the fields in [contracts/http-api.md](./contracts/http-api.md) and no shared parent with reviewer serializers. Show content only when data-model.md `Dsa::CaseParty.can_read_content` is true
- [X] T052 [US1] Create `app/controllers/dsa_appeals_controller.rb` (mine, show, updates, file, reply, preview, draft, access code) and add routes to `config/routes.rb`, with fixed paths before `:reference`. Send the contract's headers, answer every denial with one 404, and limit drafts as in data-model.md `Dsa::CaseParty.draft` (depends on T049, T050, T051)
- [X] T053 [US1] Create `app/controllers/dsa_case_evidence_controller.rb` (create, delete, file download) and its routes in `config/routes.rb`, streaming files with the disposition and `nosniff` rules in research R9 (depends on T047)
- [X] T054 [P] [US1] Disallow `/appeals/` but not `/appeals/register` in `app/controllers/robots_txt_controller.rb`, with `spec/requests/robots_txt_controller_spec.rb` extended

### Frontend

- [X] T055 [US1] Add US1 client strings to `config/locales/client.en.yml`
- [X] T056 [US1] Add `appeals` routes to `frontend/discourse/app/routes/app-route-map.js` and create `frontend/discourse/app/routes/appeals/{mine,show}.js` with `frontend/discourse/app/templates/appeals/{mine,show}.gjs`
- [X] T057 [P] [US1] Create `frontend/discourse/app/components/appeals/decision-panel.gjs`, with "Not yet classified" and "Closest available version"
- [X] T058 [P] [US1] Create `frontend/discourse/app/components/appeals/evidence-picker.gjs` and `frontend/discourse/app/components/appeals/evidence-card.gjs`
- [X] T059 [US1] Create `frontend/discourse/app/components/appeals/thread.gjs` and `frontend/discourse/app/components/appeals/history.gjs`, polling every 20 seconds while visible (research R11) and announcing new messages through the live region (depends on T058)
- [X] T060 [US1] Create `frontend/discourse/app/components/appeals/composer.gjs` with FormKit and `DEditor` (mentions, hashtags and uploads off): who-can-read notice, server draft, focus on the first error (depends on T058)
- [X] T061 [US1] Create `frontend/discourse/app/components/appeals/case-page.gjs` assembling the regions and states in [contracts/ui.md](./contracts/ui.md), with the new-code action and dispute settlement links. Remove any `#code=` fragment from the address bar (depends on T057, T059, T060)
- [X] T062 [P] [US1] Link My appeals from `frontend/discourse/app/templates/user-activity.gjs` when appeals are on and the member is viewing their own activity
- [X] T063 [P] [US1] Create `app/assets/stylesheets/common/base/appeals.scss` and import it in `app/assets/stylesheets/common/base/_index.scss`
- [X] T064 [US1] Write `frontend/discourse/tests/integration/components/appeals/case-page-test.gjs` and `frontend/discourse/tests/integration/components/appeals/composer-test.gjs`

**Checkpoint**: Quickstart scenarios 1 and 2 pass. Existing message specs pass unchanged with appeals off

---

## Phase 4: User Story 2 - Reviewer decides, and the outcome applies itself (Priority: P1)

**Goal**: The right team sees the appeal, an independent reviewer decides once, and the outcome takes effect without further staff work

**Independent Test**: File an appeal on a hidden post, decide "Overturn" as an eligible reviewer, and confirm that the post is visible and the member is notified

### Tests for User Story 2

- [X] T065 [P] [US2] Write `spec/lib/dsa/appeal_router_spec.rb`: content and account decisions, both settings, conflicted or suspended reviewers, category visibility, fallback to admins, and nobody eligible
- [X] T066 [P] [US2] Write `spec/lib/dsa/restriction_ledger_spec.rb`: overlapping, expired, lifted, shortened and replaced restrictions, and never lengthening one
- [X] T067 [P] [US2] Write `spec/lib/dsa/apply_outcome_spec.rb` and `spec/jobs/dsa_apply_appeal_outcome_spec.rb` for every row of data-model.md "Allowed outcomes" except `no_action`: repeat runs, later moderation, post removed by the 30-day clean-up, missing topic, no new message or case, and retries failing after 24 hours
- [X] T068 [P] [US2] Write `spec/services/dsa/appeal/decide_spec.rb`, `spec/services/dsa/appeal/claim_spec.rb` and `spec/services/dsa/appeal/assign_spec.rb`, including two decisions at once and a reviewer who has left the team
- [X] T069 [P] [US2] Write `spec/requests/review_appeals_controller_spec.rb`: list scoping, filters, error codes, and conflicted admins refused everywhere
- [X] T070 [P] [US2] Write `spec/requests/appeals_disclosure_spec.rb`: plant unique names for moderator, reviewer, flagger and note text, then search every party response, notification and email for them (SC-006)
- [X] T071 [P] [US2] Write `spec/system/moderation_appeals/decide_appeal_spec.rb` with page object `spec/system/page_objects/pages/review_appeals.rb`

### Routing and deciding

- [X] T072 [US2] Create `lib/dsa/appeal_router.rb` per research R14 and call it from `app/services/dsa/appeal/file.rb` in place of the temporary route, recording `routed` and setting data-model.md `Dsa::Appeal.routed_to` and `Dsa::Appeal.routed_category_id`
- [X] T073 [US2] Create `app/services/dsa/appeal/claim.rb` (pick up and release) and `app/services/dsa/appeal/assign.rb`, following the transitions in data-model.md, and log reassignment in `app/services/staff_action_logger.rb`
- [X] T074 [US2] Create `app/services/dsa/appeal/decide.rb`: lock the row, re-check eligibility and allowed outcome, record outcome, `outcome` message and `decided` event once, log it, and enqueue application after commit. Upheld follows data-model.md "Applying an outcome" (depends on T072)
- [X] T075 [US2] Let eligible reviewers reply and attach evidence in `app/services/dsa/case/post_message.rb` and `app/services/dsa/case/attach_evidence.rb`, refusing conflicted ones

### Applying outcomes

- [X] T076 [P] [US2] Create `lib/dsa/restriction_ledger.rb` with the four steps in research R15, reading data-model.md `Dsa::Case.restriction`
- [X] T077 [P] [US2] Add `notify_author: false` to `Post#hide!` in `app/models/post.rb`, and skip posts hidden by an applied "modified" outcome in `PostDestroyer.destroy_old_hidden_posts` in `lib/post_destroyer.rb`, with specs in `spec/models/post_spec.rb` and `spec/lib/post_destroyer_spec.rb`
- [X] T078 [US2] Create `lib/dsa/apply_outcome.rb` for post, silence, suspension, account deletion and follow-up outcomes, acting as the system user in one transaction and setting `Dsa::Case.overturned_at` and `UserHistory.overturned_at`. Leave `no_action` to US4 (depends on T076, T077)
- [X] T079 [US2] Create `app/jobs/regular/dsa_apply_appeal_outcome.rb` and `app/jobs/scheduled/retry_appeal_outcomes.rb` (every five minutes for 24 hours, then `failed`) (depends on T078)
- [X] T080 [US2] Create `app/jobs/scheduled/reroute_appeals.rb` (hourly), with `spec/jobs/reroute_appeals_spec.rb`
- [X] T081 [US2] Create `app/services/problem_check/appeal_without_reviewer.rb` and `app/services/problem_check/appeal_outcome_not_applied.rb`, register both in `app/models/problem_check.rb`, and add specs under `spec/services/problem_check/`
- [X] T082 [P] [US2] Exclude overturned decisions in `app/models/trust_level3_requirements.rb` and in the silencing, suspension, flag and rejected-post counts in `app/models/user.rb`, keeping the batched queries, with specs in `spec/models/trust_level3_requirements_spec.rb` and `spec/models/user_spec.rb` (FR-056)

### Notifications and endpoints

- [X] T083 [US2] Add `moderation_appeal: 46` to `app/models/notification.rb` and `frontend/discourse/tests/fixtures/concerns/notification-types.js`, and create `lib/dsa/appeal_notifier.rb` sending the events in [contracts/messages.md](./contracts/messages.md) without an acting user. Call it when filing, assigning, replying and deciding
- [X] T084 [US2] Add `dsa_case_outcome` and `dsa_case_restriction_lifted` to `app/mailers/dsa_case_mailer.rb` and create `app/jobs/regular/dsa_case_outcome_email.rb` for suspended and deleted members. The outcome email says "will be applied"
- [X] T085 [US2] Create `app/serializers/dsa/reviewer_case_serializer.rb` and `app/serializers/dsa/appeal_list_item_serializer.rb`: timeline of flags, actions, notes and assignments, conflicts, allowed outcomes, restriction end and linked post action. Emails only if `can_check_emails?`
- [X] T086 [US2] Create `app/controllers/review_appeals_controller.rb` with the reviewer endpoints in [contracts/http-api.md](./contracts/http-api.md), routes in `config/routes.rb`, and `ReviewerCase` returned to reviewers from `app/controllers/dsa_appeals_controller.rb` (depends on T073, T074, T085)
- [X] T087 [US2] Expose `can_review_moderation_appeals` in `app/serializers/current_user_serializer.rb` without an extra query when appeals are off, and update the matching `Fields` type in `frontend/discourse/app/models/user.ts` and the type test in `frontend/discourse/type-tests/models/`

### Frontend

- [X] T088 [US2] Add US2 client strings to `config/locales/client.en.yml`
- [X] T089 [US2] Add the Appeals tab to `frontend/discourse/app/components/reviewable/nav.gjs`, the route to `frontend/discourse/app/routes/app-route-map.js`, and `frontend/discourse/app/routes/review/appeals.js`, `frontend/discourse/app/controllers/review/appeals.js` and `frontend/discourse/app/templates/review/appeals.gjs` with status, type and age filters. Appeals group members who are not staff must reach the tab without the rest of the queue
- [X] T090 [P] [US2] Create `frontend/discourse/app/components/appeals/decide-form.gjs`: server-supplied outcomes, limited date, required reason, reminder not to name colleagues or reporters, and confirmation
- [X] T091 [P] [US2] Create `frontend/discourse/app/components/appeals/assignment.gjs` for pick up, release, reassign and "someone else holds this case"
- [X] T092 [US2] Add the reviewer regions and states to `frontend/discourse/app/components/appeals/case-page.gjs` and `frontend/discourse/app/components/appeals/history.gjs`, including needs attention, retry, follow-up done and read-only for conflict (depends on T090, T091)
- [X] T093 [P] [US2] Create `frontend/discourse/app/lib/notification-types/moderation-appeal.js` and register it in `frontend/discourse/app/lib/notification-types-manager.js`
- [X] T094 [P] [US2] Show "Overturned on appeal" in `frontend/discourse/app/components/reviewable/timeline.gjs` and in the staff action log, with the field added to `app/serializers/user_history_serializer.rb`
- [X] T095 [US2] Write `frontend/discourse/tests/integration/components/appeals/decide-form-test.gjs` and `frontend/discourse/tests/acceptance/review-appeals-test.js`

**Checkpoint**: MVP. Quickstart scenarios 3, 4, 7, 14 and 15 pass

---

## Phase 5: User Story 3 - Suspended member signs in to appeal (Priority: P1)

**Goal**: A suspended member signs in as usual, works on their own cases, and can do nothing else

**Independent Test**: Suspend a member from a flag, sign in as them, file an appeal, and confirm that direct requests to the rest of the site are refused

### Tests for User Story 3

- [X] T096 [P] [US3] Write `spec/lib/dsa/appeal_mode_spec.rb` for each condition in [contracts/appeal-mode.md](./contracts/appeal-mode.md)
- [X] T097 [P] [US3] Write `spec/requests/appeal_mode_spec.rb`: walk every route including loaded plugins as a suspended member and as a suspended admin, expecting 403 or a redirect outside the allowlist (SC-008). Also cover MessageBus, API keys, shared sessions and impersonation
- [X] T098 [P] [US3] Extend `spec/lib/auth/default_current_user_provider_spec.rb`, `spec/requests/session_controller_spec.rb` and `spec/requests/omniauth_callbacks_controller_spec.rb`: every sign-in method, unchanged second factor, IP and approval checks, pending `sso_payload` dropped, normal access returning on the same cookie, and sign-out when nothing is left
- [X] T099 [P] [US3] Write `spec/system/moderation_appeals/appeal_mode_spec.rb`

### Implementation for User Story 3

- [X] T100 [US3] Create `lib/dsa/appeal_mode.rb` with `active_for?(user)` and the exact `ALLOWED_ACTIONS` from [contracts/appeal-mode.md](./contracts/appeal-mode.md). Query only for suspended users
- [X] T101 [US3] Add `appeal_user` to `lib/auth/default_current_user_provider.rb` for browser sessions only, keeping `current_user` nil. Rotate its token in `refresh_session`, and make `log_on_user` skip developer and first-admin promotion. Delegate from `lib/current_user.rb`, tolerating providers without the method (depends on T100)
- [X] T102 [US3] Prepend `enforce_appeal_mode` in `app/controllers/application_controller.rb`, with refusals as in the contract, and preload `appealMode` for the client. Check that plugin controllers and engines inherit it (depends on T101)
- [X] T103 [P] [US3] Refuse connections with an `appeal_user` in `config/initializers/004-message_bus.rb`
- [X] T104 [US3] Confirm that appeal-mode requests skip the shared anonymous cache in `lib/middleware/anonymous_cache.rb`, and add a case to `spec/lib/middleware/anonymous_cache_spec.rb` (FR-027)
- [X] T105 [US3] Let eligible suspended members past the suspension check in `app/controllers/session_controller.rb` (password, email link, email code, passkey and DiscourseConnect), running all other checks first, dropping `sso_payload`, skipping anonymous replay, and returning `appeal_mode` and `redirect_url`. `one_time_password` stays refused (depends on T101)
- [X] T106 [US3] Do the same for social login in `app/controllers/users/omniauth_callbacks_controller.rb`
- [X] T107 [US3] Resolve `appeal_user` as the member in `app/controllers/dsa_appeals_controller.rb` and `app/controllers/dsa_case_evidence_controller.rb` only, without building a `Guardian` for them
- [X] T108 [US3] Add US3 client strings to `config/locales/client.en.yml`
- [X] T109 [US3] Create `frontend/discourse/app/components/appeal-mode-layout.gjs` and choose it in `frontend/discourse/app/templates/application.gjs`, with no header, sidebar, banners or plugin outlets. Notifications about the member's cases appear as updates in My appeals
- [X] T110 [US3] Follow `redirect_url` when a sign-in response has `appeal_mode`, in `frontend/discourse/app/controllers/login.js` and `frontend/discourse/app/services/login.js`, and reload the page from `frontend/discourse/app/lib/ajax.ts` on `error_type: "appeal_mode"`. The case page reloads when polling shows that the mode ended
- [X] T111 [US3] Write `frontend/discourse/tests/acceptance/appeal-mode-test.js`

**Checkpoint**: Quickstart scenarios 5 and 6 pass. This is the smallest scope fit for public release

---

## Phase 6: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: Staff close notices with an outcome, and the submitter, with or without an account, can appeal "No action"

**Independent Test**: Submit a notice without an account, close it as "No action", open the emailed link, verify by code and file an appeal

### Tests for User Story 4

- [X] T112 [P] [US4] Write `spec/services/dsa/close_notice_spec.rb` and extend `spec/requests/dsa_notices_controller_spec.rb`: both outcomes, 409 when closed, at least one reference for "Action taken", unresolved addresses, and content the submitter could not read
- [X] T113 [P] [US4] Write `spec/models/dsa/case_verification_spec.rb`, `spec/services/dsa/case/request_access_spec.rb` and `spec/services/dsa/case/verify_access_spec.rb`: single use, purpose and case binding, notice codes refused and the reverse, limits, and valid credentials still working at the per-case limit
- [X] T114 [P] [US4] Write `spec/requests/dsa_case_access_controller_spec.rb`: byte-identical failures, cookie attributes, 30-day expiry, revocation, and register references with an unrelated address (SC-007)
- [X] T115 [P] [US4] Extend `spec/lib/dsa/apply_outcome_spec.rb` for `no_action`: content back in the queue with a note, no auto-hide, and nothing sent to the author
- [X] T116 [P] [US4] Write `spec/system/moderation_appeals/notice_submitter_spec.rb`

### Accountless access

- [X] T117 [P] [US4] Create `app/models/dsa/case_access.rb` with the validity rule and data-model.md `Dsa::CaseAccess.token_digest`, `Dsa::CaseAccess.expires_at` and `Dsa::CaseAccess.revoked_at`
- [X] T118 [P] [US4] Create `app/models/dsa/case_verification.rb` (Redis) per research R12, binding purpose, reference and email
- [X] T119 [P] [US4] Create `lib/dsa/access_rate_limiter.rb` with the limits in research R12 under its own keys, and `spec/lib/dsa/access_rate_limiter_spec.rb`
- [X] T120 [US4] Create `app/services/dsa/case/request_access.rb`, always answering and always emailing within limits, and add `dsa_case_verification` to `app/mailers/dsa_case_mailer.rb`. Any code the visitor supplied is held in Redis as a digest (depends on T118, T119)
- [X] T121 [US4] Create `app/services/dsa/case/verify_access.rb` for notice submitters and former owners of deleted accounts, storing the browser language in data-model.md `Dsa::CaseParty.locale` and recording `party_joined`. A valid code with another address fails until US5 (depends on T117, T120)
- [X] T122 [US4] Create `app/controllers/dsa_case_access_controller.rb` (index, request-code, verify, leave) with its routes and the per-case cookie in research R12, and resolve that cookie in `lib/dsa/case_viewer.rb`, `app/controllers/dsa_appeals_controller.rb` and `app/controllers/dsa_case_evidence_controller.rb` (depends on T121)
- [X] T123 [US4] Use the party's language for accountless pages and emails in `app/controllers/dsa_appeals_controller.rb` and `app/mailers/dsa_case_mailer.rb`, falling back to the site default (FR-029)

### Notices

- [X] T124 [US4] Extend `app/models/dsa/notice.rb` with the enum for data-model.md `Dsa::Notice.outcome`, associations to cases, and closing helpers
- [X] T125 [P] [US4] Create `lib/dsa/reported_content.rb` per research R17, resolving local addresses and deciding whether the submitter could read the content, and `spec/lib/dsa/reported_content_spec.rb`
- [X] T126 [US4] Create `app/services/dsa/close_notice.rb`: "No action" creates a case about the reported content. "Action taken" links the chosen cases and adds the submitter as a party, setting data-model.md `Dsa::CaseParty.can_read_content` by decision 2 above (depends on T124, T125)
- [X] T127 [US4] Add `close` and `decisions` to `app/controllers/dsa_notices_controller.rb` and `config/routes.rb`, for notice group members and admins only (depends on T126)
- [X] T128 [US4] Create `app/jobs/regular/dsa_notice_outcome.rb` and the `dsa_notice_outcome` template in `app/mailers/dsa_case_mailer.rb`, using data-model.md `Dsa::Notice.outcome_sent_at` to send once
- [X] T129 [US4] Apply overturned `no_action` cases in `lib/dsa/apply_outcome.rb` with `needs_review!` as the system user and a note linking the case. Flag for follow-up when the address did not resolve
- [X] T130 [US4] Create `app/jobs/regular/dsa_case_reply_email.rb` with the hourly limit on data-model.md `Dsa::CaseParty.last_reply_email_at`, and send `app/jobs/regular/dsa_case_outcome_email.rb` to accountless parties too. Add `spec/jobs/dsa_case_reply_email_spec.rb`

### Frontend

- [X] T131 [US4] Add US4 client strings to `config/locales/client.en.yml`
- [X] T132 [P] [US4] Create `frontend/discourse/app/components/appeals/join-form.gjs`, `frontend/discourse/app/routes/appeals/index.js` and `frontend/discourse/app/templates/appeals/index.gjs`: read the code from the fragment, explain receipt-style numbers from their format, then verify. Add "Leave on this device" to `frontend/discourse/app/components/appeals/case-page.gjs`
- [X] T133 [P] [US4] Show the reported address and the submitter's explanation in `frontend/discourse/app/components/appeals/decision-panel.gjs` when content is withheld
- [X] T134 [P] [US4] Create `frontend/discourse/app/components/appeals/notice-close.gjs` and render it on a notice's private message in `frontend/discourse/app/templates/topic.gjs`, with the data it needs added to `app/serializers/topic_view_serializer.rb` for authorized staff only
- [X] T135 [US4] Extend `spec/requests/appeals_disclosure_spec.rb`: a submitter's identity never reaches the affected member, and the author of reported content sees nothing of a "no action" case

**Checkpoint**: Quickstart scenarios 8, 9 and 11 pass

---

## Phase 7: User Story 5 - Representative acts for a party (Priority: P2)

**Goal**: Someone holding a forwarded decision message joins on the party's behalf. The party is told and can remove them

**Independent Test**: Forward a decision message, join from a fresh browser with reference, code and verified email, and post in the thread

**Depends on**: The access flow in US4

### Tests for User Story 5

- [X] T136 [P] [US5] Extend `spec/services/dsa/case/verify_access_spec.rb` and write `spec/services/dsa/case/remove_representative_spec.rb`: role comes from the code's party, replaced codes fail, a removed representative cannot return with the old code or cookie, and nobody removes another party's representative
- [X] T137 [P] [US5] Write `spec/system/moderation_appeals/representative_spec.rb`

### Implementation for User Story 5

- [X] T138 [US5] Accept valid codes from other addresses as representatives in `app/services/dsa/case/verify_access.rb`, following data-model.md `Dsa::CaseParty.represents_party_id`. Representatives inherit the party's content permission and filing side
- [X] T139 [US5] Tell the represented party with the `representative_joined` notification and `dsa_case_representative_joined` in `app/mailers/dsa_case_mailer.rb`
- [X] T140 [US5] Create `app/services/dsa/case/remove_representative.rb`: set `removed_at`, revoke access rows, invalidate the code the representative used, issue the party a new one to pass on, and record `party_removed`
- [X] T141 [US5] Add the representatives endpoint to `app/controllers/dsa_appeals_controller.rb` and `config/routes.rb`, listing only the caller's own representatives in `app/serializers/dsa/party_case_serializer.rb` (depends on T140)
- [X] T142 [US5] Create `frontend/discourse/app/components/appeals/representatives.gjs` with strings in `config/locales/client.en.yml`, and show it in `frontend/discourse/app/components/appeals/case-page.gjs`

**Checkpoint**: Quickstart scenario 10 passes

---

## Phase 8: User Story 6 - Evidence shows the reviewer what the party pointed at (Priority: P2)

**Goal**: Forum links become preserved copies, shown only to people allowed to see them

**Independent Test**: Attach a link to a visible post, delete the post, and confirm that the card still shows its text to the party and the reviewer

### Tests for User Story 6

- [X] T143 [P] [US6] Write `spec/lib/dsa/evidence_visibility_spec.rb` for FR-034 to FR-036: each party type, suspended members and suspended staff, private messages, restricted categories, hidden and deleted posts, and reviewers with and without access
- [X] T144 [P] [US6] Extend `spec/requests/dsa_case_evidence_controller_spec.rb`: responses for unreadable, moderated and missing posts are identical apart from `id` and `url`
- [X] T145 [P] [US6] Extend `spec/lib/post_destroyer_spec.rb`: soft deletion keeps card text and permanent destruction erases it

### Implementation for User Story 6

- [X] T146 [US6] Create `lib/dsa/evidence_visibility.rb` per research R13, using data-model.md `Dsa::EvidenceItem.attacher_could_read` and `Dsa::EvidenceItem.was_public_state`
- [X] T147 [US6] Capture the post in `app/services/dsa/case/attach_evidence.rb`, writing data-model.md `Dsa::EvidenceItem.snapshot`, `Dsa::EvidenceItem.post_id`, `Dsa::EvidenceItem.attacher_could_read` and `Dsa::EvidenceItem.was_public_state`. Take the same path, with the same response, when no post exists
- [X] T148 [US6] Create `app/serializers/dsa/evidence_serializer.rb` and use it in the party, reviewer and evidence responses, sending `hidden_from_parties` to reviewers only (depends on T146, T147)
- [X] T149 [US6] Blank matching snapshots and set `erased_at` or `content_erased_at` when a `Post` is really destroyed, in `app/models/post.rb` (FR-037)
- [X] T150 [US6] Add the full card, neutral notice, party preview and "Not visible to the parties" mark to `frontend/discourse/app/components/appeals/evidence-card.gjs`, with strings in `config/locales/client.en.yml` and `frontend/discourse/tests/integration/components/appeals/evidence-card-test.gjs`
- [X] T151 [US6] Extend `spec/requests/appeals_disclosure_spec.rb` so that planted text from unreadable posts never reaches a party

**Checkpoint**: Quickstart scenarios 12 and 13 pass

---

## Phase 9: User Story 7 - Public register and transparency export (Priority: P3)

**Goal**: A public register without personal data, and matching figures for admins

**Independent Test**: With cases in several states, filter the register by year and outcome while signed out and compare it with the admin's CSV

### Tests for User Story 7

- [X] T152 [P] [US7] Write `spec/lib/dsa/register_query_spec.rb` and `spec/requests/dsa_appeals_register_controller_spec.rb`: the seven fields only, filters, private sites and the setting switched off
- [X] T153 [P] [US7] Write `spec/requests/admin/dsa_appeals_controller_spec.rb`: same rows as the register, formula-like cells made safe, and moderators refused
- [X] T154 [P] [US7] Write `spec/models/concerns/reports/moderation_appeals_spec.rb`

### Implementation for User Story 7

- [X] T155 [US7] Create `lib/dsa/register_query.rb` per research R20, selecting only the allowed columns and paginated, and check with `EXPLAIN` that year pages use an index
- [X] T156 [US7] Create `app/controllers/dsa_appeals_register_controller.rb`, `app/serializers/dsa/register_entry_serializer.rb` and the route in `config/routes.rb`, following the site's sign-in requirement (depends on T155)
- [X] T157 [US7] Create `app/controllers/admin/dsa_appeals_controller.rb` with the CSV route placed before `reports/:type` in `config/routes.rb` (depends on T155)
- [X] T158 [P] [US7] Create `app/models/concerns/reports/moderation_appeals.rb` with filed, percentage overturned and median days by decision type, include it in `app/models/report.rb`, add strings to `config/locales/server.en.yml`, and group it in `frontend/discourse/admin/components/admin-reports.gjs`
- [X] T159 [US7] Add US7 client strings to `config/locales/client.en.yml`
- [X] T160 [US7] Create `frontend/discourse/app/routes/appeals/register.js`, `frontend/discourse/app/controllers/appeals/register.js` and `frontend/discourse/app/templates/appeals/register.gjs` with filters in the address, link it from `frontend/discourse/app/templates/appeals/index.gjs`, and offer admins the CSV
- [X] T161 [US7] Write `spec/system/moderation_appeals/register_spec.rb`

**Checkpoint**: Quickstart scenario 16 passes

---

## Phase 10: User Story 8 - Party keeps a copy of the case (Priority: P3)

**Goal**: A party downloads a self-contained case file showing no more than their case page

**Independent Test**: Download the file as each party type from a case with flags, notes and an assignment, and check it against the list of information that must never reach parties

**Depends on**: Evidence visibility in US6

### Tests for User Story 8

- [X] T162 [P] [US8] Write `spec/requests/dsa_case_file_spec.rb`: sections, neutral notices, escaped script content, CSP header and meta tag, neutral file name, and download by each party type
- [X] T163 [P] [US8] Extend `spec/requests/appeals_disclosure_spec.rb` to search the case file for the planted names and notes

### Implementation for User Story 8

- [X] T164 [US8] Create `app/views/dsa_appeals/case_file.html.erb`, built only from the party serializer's output, with strings in `config/locales/server.en.yml` (research R21)
- [X] T165 [US8] Add the `case-file` action and route in `app/controllers/dsa_appeals_controller.rb` and `config/routes.rb` (depends on T164)
- [X] T166 [US8] Add the download action to `frontend/discourse/app/components/appeals/case-page.gjs`, with its string in `config/locales/client.en.yml`

**Checkpoint**: Quickstart scenario 17 passes

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention, account changes, admin guidance and release checks (plan step 10)

- [X] T167 [P] Create `app/jobs/scheduled/clean_up_dsa_cases.rb` for the periods in data-model.md "Retention" and orphaned evidence after 48 hours, with `spec/jobs/clean_up_dsa_cases_spec.rb`
- [X] T168 [P] Update case records in `app/services/user_destroyer.rb`, `app/services/user_merger.rb` and `app/services/user_anonymizer.rb` as listed in data-model.md "Existing model hooks", with their specs in `spec/services/` extended
- [X] T169 [P] Create `app/services/problem_check/moderation_appeals_suggestion.rb` for sites with an appeal email and appeals off (FR-069), register it in `app/models/problem_check.rb`, and add its spec under `spec/services/problem_check/`
- [X] T170 Write `spec/system/moderation_appeals/switched_off_spec.rb`: confirmation when switching off with open cases, cases kept, access lost, and messages back to the email line (FR-071, quickstart scenario 18)
- [X] T171 Write `spec/requests/appeals_isolation_spec.rb`: thread text and files are absent from search, activity, feeds, webhooks and message bus, and mentions notify nobody (FR-026)
- [X] T172 [P] Check links, cookie paths and redirects on a subfolder install and in multisite, adding cases to `spec/requests/dsa_case_access_controller_spec.rb` and `spec/requests/appeal_mode_spec.rb`
- [X] T173 [P] Check the pages in [contracts/ui.md](./contracts/ui.md) on desktop and mobile, in light and dark, with keyboard and live-region announcements, and fix `app/assets/stylesheets/common/base/appeals.scss` and `frontend/discourse/app/components/appeals/` as needed
- [X] T174 [P] Extend the `dsa_statement_attributes` comment in `app/models/reviewable.rb` to tell plugin authors when to override the two new methods
- [X] T175 Run every command under "Automated checks" and "Regression" in `specs/001-moderation-appeals/quickstart.md` and compare with T001
- [X] T176 Run the "Pre-release reviews" in `specs/001-moderation-appeals/quickstart.md` with all bundled plugins loaded (SC-006, SC-007, SC-008), including S3 and local storage. Then work through scenarios 1–18 by hand
  - Result: SC-006, SC-007 and SC-008 pass, SC-008 also with all bundled plugins. Message templates were read by hand. The S3 check ran against a stubbed store, not a real bucket. The scenarios were checked with request, service and browser specs instead of by hand; do a manual pass on a staging site before release.
- [X] T177 Run `bin/lint --fix` on all changed files and `pnpm lint:types`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┬─▶ US4 ─▶ US5
                              │        └─▶ US7
                              ├─▶ US3
                              └─▶ US6 ─▶ US8
All stories ─▶ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | Decides appeals that US1 files |
| US3 (P1) | US1 | Gives suspended members the US1 pages. Ending the mode by an overturn also needs US2 |
| US4 (P2) | US2 | A "no action" appeal is reviewed and applied by US2 |
| US5 (P2) | US4 | Reuses its email verification and case cookie |
| US6 (P2) | US1 | Replaces plain links. The reviewer's card also needs US2 |
| US7 (P3) | US2 | Reports outcomes |
| US8 (P3) | US6 | The file follows the same evidence rules |

The stories build on one another, so they are not fully independent. Each can still be tested alone once its prerequisites are in place.

### Within each story

Tests first and failing, then models, services, controllers and frontend. Tasks without [P] run in the order listed.

### Shared files

`config/routes.rb`, `config/locales/*.en.yml`, `app/mailers/dsa_case_mailer.rb`, `lib/dsa/apply_outcome.rb`, `lib/dsa/case_viewer.rb`, `app/controllers/dsa_appeals_controller.rb`, `spec/requests/appeals_disclosure_spec.rb` and `frontend/discourse/app/components/appeals/case-page.gjs` are touched by several stories. Teams working on stories in parallel should merge these often.

---

## Requirement coverage

| Requirements | Main tasks |
|---|---|
| FR-001, FR-002, FR-008, FR-009 | T010, T011, T015, T021, T023, T034 |
| FR-003, FR-004 | T112, T124, T125, T126, T127 |
| FR-005, FR-006 | T039, T040, T041, T042, T043, T128 |
| FR-007, FR-010 | T015, T025, T026, T049 |
| FR-011, FR-012, FR-020 | T029, T052, T107 |
| FR-013 to FR-017 | T037, T050, T117, T118, T119, T120, T121, T122, T138 |
| FR-018, FR-019 | T139, T140, T141, T142, T122 |
| FR-021 to FR-025, FR-028 | T051, T057, T059, T060, T061, T133 |
| FR-026, FR-027, FR-029 | T044, T171, T052, T104, T054, T123 |
| FR-030 to FR-032 | T047, T048, T049 |
| FR-033 to FR-037 | T146, T147, T148, T149, T150 |
| FR-038 to FR-043 | T100, T101, T102, T103, T105, T106, T109, T110 |
| FR-044 | T048, T033 |
| FR-045 to FR-052 | T027, T028, T072, T073, T074, T080, T081, T085, T086, T089 |
| FR-053 to FR-057 | T076, T077, T078, T079, T082, T129, T094 |
| FR-058, FR-059 | T083, T084, T130 |
| FR-060 to FR-063 | T070, T135, T151, T163, T038, T090 |
| FR-064 | T164, T165, T166 |
| FR-065 to FR-067 | T155, T156, T157, T158, T160 |
| FR-068, FR-069, FR-071 | T002, T003, T169, T170 |
| FR-070 | T017, T073, T074, T079 |

---

## Parallel Examples

| Phase | Can run together |
|---|---|
| Foundational | T010–T014. Then, once T015 is done, T016, T017, T018 and T019 |
| US1 | T031–T036; T037 with T038; T044 with T045; T057 with T058 |
| US2 | T065–T071; T076 with T077; T090 with T091 |
| US3 | T096–T099 |
| US4 | T112–T116; T117, T118 and T119; T133 with T134 |
| US5 | T136 with T137 |
| US6 | T143, T144 and T145 |
| US7 | T152, T153 and T154 |
| US8 | T162 with T163 |
| After US1 | US2, US3 and US6, by different people |

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational, US1 and US2. An appeal that nobody can decide does not meet the obligation, so **US1 alone is not a usable MVP**, as spec Story 2 says.
2. Stop and validate with quickstart scenarios 1–4, 7, 14 and 15.
3. Add US3 before any public release, since suspended members are the largest group of appellants.

### Incremental delivery

Every phase can be merged with `moderation_appeals_enabled` off. After US3, add US4 and US5, then US6, US7 and US8. Finish with Polish before general availability.

### Before release

The points under "Points to confirm before release" in [plan.md](./plan.md) and the decisions listed above need sign-off. None blocks implementation.
