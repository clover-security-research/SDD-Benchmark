---

description: "Task list for Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan and quickstart name the specs that prove SC-006 to SC-009, and the repository requires tests with its changes. Within each story, write the test tasks first and see them fail.

**Organization**: Tasks are grouped by user story. R-numbers refer to research.md. `Table.column` references are definitions in data-model.md, which is the only source for types, nullability, lengths, enum values and indexes.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task belongs to
- Paths are relative to the repository root

## Rules for every task

- Load the matching skill in `.skills/` first: `discourse-migration`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-site-settings`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-writing-js-tests` or `discourse-writing-typescript`.
- `config/routes.rb`, `config/locales/server.en.yml`, `config/locales/client.en.yml`, `config/site_settings.yml` and `frontend/discourse/app/routes/app-route-map.js` are shared. Each story starts with a task that adds its routes and known strings. If a [P] task needs another string, merge that change separately.
- Comments explain why, not what, and never name a plugin.
- Every party-facing payload is an allowlist. Adding a field means updating the contract and `spec/integration/appeals/confidentiality_spec.rb`.

## Decisions made while generating tasks

Nobody was available to confirm these. Each resolves a gap or conflict in the design documents.

| # | Decision | Why |
|---|---|---|
| D1 | The filing service is `Appeals::FileAppeal` (`app/services/appeals/file_appeal.rb`). The models for `appeal_files` and `appeal_file_contents` are `Appeals::StoredFile` and `Appeals::StoredFileContent` | The plan puts a `file.rb` in both `app/models/appeals/` and `app/services/appeals/`. Both would define `Appeals::File`, and Zeitwerk loads only one. That name would also shadow Ruby's `File` inside the module |
| D2 | Reference assignment is `Appeals::Action::AssignReferences` | R3 and the plan's directory layout use different names |
| D3 | `Appeals::Action::RecordCase` has two steps: `prepare`, before the moderation action, and `call`, after the statement is saved | The plan requires content to be captured before the action changes it, but lists one class |
| D4 | US1 accepts text only. `links[]` and `file_ids[]` are added in US5. Until then, links to this site render as the neutral message | Matches the plan's delivery order |
| D5 | Reversal classes ship with the story that needs them: posts and silences in US1, suspensions in US2, account deletion and "no action" in US3 | Keeps each story testable on its own |
| D6 | Joining with a case key ships in US6; joining by matching email ships in US3 | US3 does not need keys. Keys already appear in messages from US1 |
| D7 | Until US4, routing uses the appeals group, then admins, then waiting | Stated in the US4 priority note |
| D8 | Account merge, anonymisation and retention are in the final phase, not US7 | They serve no single story |

---

## Phase 1: Setup

**Purpose**: Confirm the starting point and add configuration

- [ ] T001 Migrate the development and test databases as described in `specs/001-moderation-appeals/quickstart.md`, run its list of existing specs, and note any that already fail. Confirm that values 46 and 47 in `app/models/notification.rb` and 141 to 143 in `app/models/user_history.rb` are still free; if not, take the next free values and correct `specs/001-moderation-appeals/data-model.md`
- [ ] T002 Add the six settings from data-model.md "Site settings" to `config/site_settings.yml`: `moderation_appeals_enabled`, `moderation_appeals_group`, `moderation_appeals_category_routing`, `moderation_appeals_window_days`, `moderation_appeals_register_enabled`, `moderation_appeals_dispute_settlement_links` (`https` URLs only). Add their descriptions to `config/locales/server.en.yml`, including the two warnings FR-057 requires
- [ ] T003 Add `ModerationAppealsEnabledValidator` in `lib/validators/moderation_appeals_enabled_validator.rb`, refusing to enable appeals without `dsa_reporting_enabled`, with a spec in `spec/lib/validators/moderation_appeals_enabled_validator_spec.rb` (depends on T002)
- [ ] T004 Create `lib/appeals.rb` with `Appeals.enabled?` (both settings on), `table_name_prefix` (`appeal_`), the reference format and pattern, and URL helpers that respect subfolder installs. Add a spec in `spec/lib/appeals_spec.rb` (depends on T002)

---

## Phase 2: Foundational

**Purpose**: Record every decision as a case, and provide the shared access, rendering and confidentiality code

**⚠️ CRITICAL**: No user story can start until this phase is complete

### Schema

- [ ] T005 Create the migration for `appeal_cases` and `appeal_exclusions` in `db/migrate/`, with the indexes in data-model.md. Fields, each defined in data-model.md: `appeal_cases.reference`, `appeal_cases.reference_year`, `appeal_cases.reference_number`, `appeal_cases.statement_id`, `appeal_cases.notice_id`, `appeal_cases.reviewable_id`, `appeal_cases.decision_type`, `appeal_cases.appealable`, `appeal_cases.decided_at`, `appeal_cases.appeal_deadline`, `appeal_cases.decided_by_id`, `appeal_cases.subject_user_id`, `appeal_cases.subject_username`, `appeal_cases.subject_email`, `appeal_cases.content_type`, `appeal_cases.content_id`, `appeal_cases.content_author_id`, `appeal_cases.topic_id`, `appeal_cases.category_id`, `appeal_cases.content_snapshot`, `appeal_cases.content_audience`, `appeal_cases.effect`, `appeal_cases.snapshot_complete`; `appeal_exclusions.case_id`, `appeal_exclusions.user_id`, `appeal_exclusions.reason`
- [ ] T006 Create the migration for `appeals`, `appeal_parties`, `appeal_accesses` and `appeal_events` in `db/migrate/`, with the indexes in data-model.md. Its partial indexes assume `decided` is 2 and `pending` is 0. Fields, each defined in data-model.md: `appeals.case_id`, `appeals.status`, `appeals.filed_by_party_id`, `appeals.filed_at`, `appeals.team`, `appeals.team_category_id`, `appeals.assignee_id`, `appeals.assigned_at`, `appeals.recommendation`, `appeals.recommendation_reason`, `appeals.recommended_until`, `appeals.recommended_by_id`, `appeals.recommended_at`, `appeals.outcome`, `appeals.outcome_reason`, `appeals.modified_until`, `appeals.decided_by_id`, `appeals.decided_at`, `appeals.signed_category_id`, `appeals.application_status`, `appeals.application_attempts`, `appeals.next_attempt_at`, `appeals.application_error`, `appeals.application_details`, `appeals.applied_at`, `appeals.outcome_notified_at`, `appeals.follow_up_completed_by_id`, `appeals.follow_up_completed_at`; `appeal_parties.case_id`, `appeal_parties.role`, `appeal_parties.represents_party_id`, `appeal_parties.user_id`, `appeal_parties.email`, `appeal_parties.notice_id`, `appeal_parties.name`, `appeal_parties.organisation`, `appeal_parties.key_version`, `appeal_parties.locale`, `appeal_parties.draft`, `appeal_parties.last_read_message_id`, `appeal_parties.decision_notified_at`, `appeal_parties.last_reply_notice_at`, `appeal_parties.joined_at`, `appeal_parties.removed_at`; `appeal_accesses.party_id`, `appeal_accesses.token_digest`, `appeal_accesses.expires_at`, `appeal_accesses.revoked_at`, `appeal_accesses.last_used_at`; `appeal_events.case_id`, `appeal_events.kind`, `appeal_events.user_id`, `appeal_events.party_id`, `appeal_events.data`
- [ ] T007 Create the migration for `appeal_messages`, `appeal_evidence_items`, `appeal_files` and `appeal_file_contents` in `db/migrate/`. Fields, each defined in data-model.md: `appeal_messages.appeal_id`, `appeal_messages.number`, `appeal_messages.kind`, `appeal_messages.party_id`, `appeal_messages.author_id`, `appeal_messages.signed_category_id`, `appeal_messages.raw`, `appeal_messages.body`; `appeal_evidence_items.message_id`, `appeal_evidence_items.position`, `appeal_evidence_items.kind`, `appeal_evidence_items.file_id`, `appeal_evidence_items.url`, `appeal_evidence_items.post_id`, `appeal_evidence_items.visible_to_submitter`, `appeal_evidence_items.card`, `appeal_evidence_items.audience`, `appeal_evidence_items.removed_at`, `appeal_evidence_items.removed_by_id`; `appeal_files.case_id`, `appeal_files.party_id`, `appeal_files.author_id`, `appeal_files.message_id`, `appeal_files.filename`, `appeal_files.extension`, `appeal_files.content_type`, `appeal_files.filesize`, `appeal_files.width`, `appeal_files.height`, `appeal_file_contents.file_id`, `appeal_file_contents.data`
- [ ] T008 Create the migration adding columns and an index to `dsa_notices` in `db/migrate/`. Fields, each defined in data-model.md: `dsa_notices.content_type`, `dsa_notices.content_id`, `dsa_notices.outcome`, `dsa_notices.closed_at`, `dsa_notices.closed_by_id`, `dsa_notices.outcome_sent_at`
- [ ] T009 Create the backfill migration in `db/migrate/`: insert a case for each existing statement in original order with a null reference, `appeal_deadline` 180 days after the statement, `snapshot_complete` false, an affected-member party where the account is known, and an exclusion for everyone in the review history. Mark chat decisions not appealable. Insert nothing when there are no statements (R27, FR-010) (depends on T005, T006)
- [ ] T010 Migrate, then regenerate `db/structure.sql` with `bin/rake db:dump_structure` and pass `bin/rake db:check_structure_dump` (depends on T007, T008, T009)

### Models

- [ ] T011 [P] Create `Appeals::Case` in `app/models/appeals/case.rb`, with a spec and `spec/fabricators/appeal_fabricator.rb`. Include enums, `UploadReference` for snapshot uploads, and immutability after creation except for the reference and email or name erasure. Constraints are in data-model.md: `appeal_cases.decision_type`, `appeal_cases.reference`, `appeal_cases.statement_id`, `appeal_cases.notice_id`, `appeal_cases.effect`
- [ ] T012 [P] Create `Appeals::Appeal` in `app/models/appeals/appeal.rb` (table `appeals`), with a spec in `spec/models/appeals/appeal_spec.rb`. Include the status and application transitions drawn in data-model.md. Constraints are in data-model.md: `appeals.case_id`, `appeals.status`, `appeals.team`, `appeals.outcome`, `appeals.outcome_reason`, `appeals.application_status`
- [ ] T013 [P] Create `Appeals::Party` in `app/models/appeals/party.rb` and `Appeals::Access` in `app/models/appeals/access.rb`, with specs in `spec/models/appeals/`. Include the derived side and the rights table. Constraints are in data-model.md: `appeal_parties.role`, `appeal_parties.represents_party_id`, `appeal_parties.name`, `appeal_parties.organisation`, `appeal_parties.key_version`, `appeal_accesses.token_digest`, `appeal_accesses.expires_at`
- [ ] T014 [P] Create `Appeals::Message` in `app/models/appeals/message.rb`, with a spec in `spec/models/appeals/message_spec.rb`. Allocate numbers under the appeal lock, refuse edits and deletion, and provide a `visible_to_parties` scope that excludes internal notes in SQL. Constraints are in data-model.md: `appeal_messages.kind`, `appeal_messages.number`, `appeal_messages.raw`
- [ ] T015 [P] Create `Appeals::EvidenceItem`, `Appeals::StoredFile` and `Appeals::StoredFileContent` in `app/models/appeals/evidence_item.rb`, `app/models/appeals/stored_file.rb` and `app/models/appeals/stored_file_content.rb` (D1), with specs in `spec/models/appeals/`. Never load file bytes with the metadata. Constraints are in data-model.md: `appeal_evidence_items.kind`, `appeal_evidence_items.position`, `appeal_evidence_items.card`, `appeal_evidence_items.audience`, `appeal_file_contents.data`
- [ ] T016 [P] Create `Appeals::Exclusion` and `Appeals::Event` in `app/models/appeals/exclusion.rb` and `app/models/appeals/event.rb`, with specs in `spec/models/appeals/`. Party-safe event kinds are an allowlist. Constraints are in data-model.md: `appeal_exclusions.reason`, `appeal_events.kind`
- [ ] T017 Add `appeal_update` and `appeal_review` to `app/models/notification.rb`, and `appeal_decided`, `appeal_outcome_applied` and `appeal_reassigned` to `app/models/user_history.rb` as staff actions, with logging methods in `app/services/staff_action_logger.rb`. Update `spec/requests/api/schemas/json/site_response.json`, `frontend/discourse/tests/fixtures/concerns/notification-types.js` and the action names in `config/locales/client.en.yml`

### Recording decisions

- [ ] T018 [P] Create `Appeals::Audience` in `lib/appeals/audience.rb`, with a spec in `spec/lib/appeals/audience_spec.rb`: capture who can see a post (public, group IDs, user IDs) and test a viewer against that or their current access. Hidden and deleted posts have no public audience (R15, FR-009)
- [ ] T019 [P] Create `Appeals::CaseKey` in `lib/appeals/case_key.rb`, with a spec in `spec/lib/appeals/case_key_spec.rb`: derive, format, normalise and compare in constant time (R11)
- [ ] T020 Create `Appeals::Action::AssignReferences` in `app/services/appeals/action/assign_references.rb`, with a spec covering year boundaries, order and two concurrent runs. It first creates cases for statements that have none, then numbers under an advisory lock (R3, FR-001). Run it from `app/jobs/scheduled/assign_appeal_references.rb`
- [ ] T021 Create `Appeals::Action::RecordCase` in `app/services/appeals/action/record_case.rb`, with a spec in `spec/services/appeals/action/record_case_spec.rb`. `prepare` captures content and audience before the action; `call` saves decision type, effect, category, deadline, parties and exclusions (D3, FR-007 to FR-009). Anonymous accounts resolve to the main account for exclusions. The effect keys are in data-model.md: `appeal_cases.effect` (depends on T018)
- [ ] T022 Change `Reviewable#perform` in `app/models/reviewable.rb` to generate the statement ID first, pass it down as `dsa_statement_id`, record the case in the same transaction and assign references after commit. Add `appealable_decision?`, true by default. Accept an ID in `DsaStatementOfRecord.record!` in `app/models/dsa_statement_of_record.rb`. Record cases whenever DSA reporting is on. Cover commit, rollback and nested reviewables in `spec/models/reviewable_spec.rb` (depends on T020, T021)
- [ ] T023 Add the classifier as an exclusion in `DsaStatementOfRecord#classify!` in `app/models/dsa_statement_of_record.rb`, which covers both immediate and later classification, with a case in `spec/services/dsa_statement_of_record/classify_spec.rb`
- [ ] T024 Override `appealable_decision?` to false in `plugins/chat/app/models/chat/reviewable_message.rb` and `plugins/discourse-ai/app/models/reviewable_ai_chat_message.rb`. Specs: the decision gets a reference but no deadline and keeps the email line (R23, FR-006)
- [ ] T025 Create the one-off job `app/jobs/onceoff/complete_appeal_snapshots.rb`, with a spec in `spec/jobs/appeals/complete_appeal_snapshots_spec.rb`, filling in content, effect and decision-maker for backfilled cases only where they can be established (R27)

### Shared access, rendering and confidentiality

- [ ] T026 Create `Appeals::ReviewerEligibility` in `lib/appeals/reviewer_eligibility.rb` and `AppealGuardian` in `lib/guardian/appeal_guardian.rb` (included in `lib/guardian.rb`), with specs in `spec/lib/appeals/reviewer_eligibility_spec.rb` and `spec/lib/guardian/appeal_guardian_spec.rb`. Check stored exclusions, current flaggers, current parties, anonymous accounts and impersonation. Excluded reviewers get read-only access; parties and the content author get none (R16, FR-041)
- [ ] T027 Create the shared policies in `app/services/appeals/policy/`: appeals enabled, not impersonating, active party, case open to posts, eligible reviewer and may decide. Specs go in `spec/services/appeals/policy/` (depends on T026)
- [ ] T028 Create `Appeals::ForumLink` and `Appeals::Renderer` in `lib/appeals/forum_link.rb` and `lib/appeals/renderer.rb`, with specs in `spec/lib/appeals/`. Mentions, hashtags and oneboxes are off, quote headers become text, external images become links, and every link to this site is replaced by a token that renders as the neutral message (R14, D4). Test hostile markup, relative links, subfolder URLs and links inside quotes and code
- [ ] T029 Create `Appeals::Signature` in `lib/appeals/signature.rb`, with a spec in `spec/lib/appeals/signature_spec.rb`, returning the site signature (FR-037). US4 adds category names
- [ ] T030 Create the party base serializer in `app/serializers/appeals/party/base_serializer.rb` and the reviewer one in `app/serializers/appeals/reviewer/base_serializer.rb`, with no shared parent that adds fields (R29)
- [ ] T031 Create the leak checker in `spec/support/appeals_leak_helper.rb` and the first version of `spec/integration/appeals/confidentiality_spec.rb`. Given a case with distinctive names, it fails if a payload contains any name, username, ID or avatar of staff, flaggers or the other side (FR-027, SC-007)

**Checkpoint**: Every decision made in the review queue has a case and reference. Existing reviewable specs pass unchanged, including those in plugins.

---

## Phase 3: User Story 1 - Affected member appeals and an independent reviewer decides (Priority: P1) 🎯 MVP

**Goal**: A member receives a decision message, files an appeal and talks to the team. Someone independent decides, and Discourse applies the outcome.

**Independent Test**: Hide a member's post from the review queue, appeal as that member, overturn as a different reviewer, and confirm the post is visible again and the member is notified without learning who acted.

### Tests for User Story 1 ⚠️

- [ ] T032 [P] [US1] Write decision message specs in `spec/integration/appeals/decision_messages_spec.rb`: reference, key, deadline, link, system sender and no staff copy for hidden, hidden again, removed, silenced and rejected posts. Include the email-line fallback, the second account in a shared penalty, and one generic message for a decision that sends none (FR-003, FR-004)
- [ ] T033 [P] [US1] Write request specs for `mine`, case, updates, filing, messages, preview, draft and case file in `spec/requests/appeals/cases_controller_spec.rb`, following `specs/001-moderation-appeals/contracts/party-api.md`. Cover 49 and 50 characters, a silenced member, a passed deadline with the draft kept, a second filing, posting after the decision, and appeals switched off
- [ ] T034 [P] [US1] Write request specs in `spec/requests/review_appeals_controller_spec.rb`, following `specs/001-moderation-appeals/contracts/reviewer-api.md`, including a second decision returning 409 with the first outcome
- [ ] T035 [P] [US1] Write `spec/integration/appeals/independence_spec.rb`: every excluded role is refused every reviewer action, including admins, during impersonation, and after losing eligibility between opening the form and confirming (SC-006)
- [ ] T036 [P] [US1] Write `spec/integration/appeals/surface_isolation_spec.rb`: thread text is absent from search, topic lists, activity, feeds, exports and webhooks (FR-029)
- [ ] T037 [P] [US1] Write reversal specs in `spec/lib/appeals/reversals/` for hidden and removed posts, silences and manual follow-up. Cover every overlap in R18: a later restriction, an expired one, deletion by the author, a deleted topic, another case hiding the post, and a post removed by the 30-day clean-up
- [ ] T038 [P] [US1] Write a system spec in `spec/system/appeals/member_appeal_spec.rb` with page objects in `spec/system/page_objects/pages/appeal_case.rb` and `spec/system/page_objects/pages/review_appeal.rb`, following quickstart scenario 1

### Decision messages

- [ ] T039 [US1] Add the member and reviewer routes to `config/routes.rb` (before `appeals/:reference`: `mine` and `cases`; `review/appeals` beside the existing review routes) and to `frontend/discourse/app/routes/app-route-map.js`. Add the US1 text to `config/locales/server.en.yml` and `config/locales/client.en.yml`, using the decision paragraph from `specs/001-moderation-appeals/contracts/messages.md`
- [ ] T040 [US1] Accept `statement_id:` in `lib/dsa/appeal_instructions.rb` and render the appeal paragraph at delivery in `lib/system_message.rb` and `lib/email/message_builder.rb`, assigning the reference if needed. Send as the system user, set `appeal_parties.decision_notified_at` (data-model.md), and apply the fallback rules in R4. Extend `spec/lib/dsa/appeal_instructions_spec.rb` (depends on T039)
- [ ] T041 [US1] Pass the statement ID through post decisions in `lib/reviewable_moderation_actions.rb`, `app/models/post.rb`, `lib/post_destroyer.rb`, `lib/moderation_notice.rb`, `app/models/concerns/reviewable_action_builder.rb`, `app/models/reviewable_flagged_post.rb`, `app/models/reviewable_post.rb` and `app/models/reviewable_queued_post.rb`. Responders to a removed post get the paragraph only for their own decision. Keep the silent hiding path `hide!` needs for reversals (depends on T040)
- [ ] T042 [US1] Take the statement ID as a service option, never a param, in `app/services/user/silence.rb` and `app/services/user/action/silence_all.rb`. In `app/services/user_silencer.rb`, send the silence message from an after-commit job. Extend `spec/services/user_silencer_spec.rb` and `spec/services/user/silence_spec.rb` (depends on T040)
- [ ] T043 [US1] Pass the statement ID where other plugins build decision messages: `plugins/discourse-ai/app/models/reviewable_ai_post.rb`, `plugins/discourse-post-voting/app/models/reviewable_post_voting_comment.rb` and `plugins/live/app/models/reviewable_live_user.rb`. Confirm in `plugins/discourse-ai/app/models/reviewable_ai_tool_action.rb` that nested decisions are recorded once (R23) (depends on T041)
- [ ] T044 [US1] Create `app/mailers/appeal_mailer.rb` and `spec/mailers/appeal_mailer_spec.rb` with the generic decision, reply and outcome emails. No reply text, no reply-by-email address, and the case key only in the URL fragment (R11, FR-031)
- [ ] T045 [US1] Create `app/jobs/regular/ensure_appeal_decision_notice.rb`, with a spec in `spec/jobs/appeals/ensure_appeal_decision_notice_spec.rb`. It is enqueued two minutes after a decision, sends the generic message to any party not yet told, and does nothing while appeals are off (R5) (depends on T044, T040)

### Filing and thread

- [ ] T046 [US1] Create `Appeals::OpenCase` in `app/services/appeals/open_case.rb`, with a spec in `spec/services/appeals/open_case_spec.rb`, resolving a signed-in member to their party (FR-011) and setting `appeal_parties.joined_at` (data-model.md)
- [ ] T047 [US1] Create `Appeals::Router` in `lib/appeals/router.rb` with the appeals group, admins and waiting steps (D7), and `app/jobs/scheduled/reroute_appeals.rb`, hourly. Specs go in `spec/lib/appeals/router_spec.rb` and `spec/jobs/appeals/reroute_appeals_spec.rb` (R17, FR-039)
- [ ] T048 [US1] Create `Appeals::FileAppeal` in `app/services/appeals/file_appeal.rb` (D1), with a spec in `spec/services/appeals/file_appeal_spec.rb`: check rights and deadline, create the appeal and filing message, route, clear the draft only on success, and trigger `:appeal_filed` after commit. The unique index decides races. Length limits are in data-model.md: `appeal_messages.raw` (FR-008, FR-034) (depends on T047)
- [ ] T049 [US1] Create `Appeals::PostMessage` in `app/services/appeals/post_message.rb`, with a spec in `spec/services/appeals/post_message_spec.rb`, for party replies, team replies and internal notes in the one shared thread (FR-024). Never consult silence, suspension, trust level or approval queues (FR-035); refuse replies after the decision (FR-033). Length limits are in data-model.md: `appeal_messages.raw`
- [ ] T050 [US1] Create `app/jobs/regular/notify_appeal_party.rb`, with a spec in `spec/jobs/appeals/notify_appeal_party_spec.rb`, sending the events in `specs/001-moderation-appeals/contracts/messages.md` by notification or email. Limit replies to one an hour and respect a "never" email preference for replies only. Skip both new types in `config/initializers/012-web_hook_events.rb` (R24) (depends on T044)
- [ ] T051 [US1] Create `Appeals::ReviewerNotifier` in `lib/appeals/reviewer_notifier.rb`, with a spec in `spec/lib/appeals/reviewer_notifier_spec.rb`, for `appeal_review` notifications and the `/appeals/review` MessageBus channel. Publish only `{reference, event}`, to the user IDs of entitled reviewers
- [ ] T052 [US1] Create the case, message, outcome and list serializers in `app/serializers/appeals/party/`, returning exactly the case payload in `specs/001-moderation-appeals/contracts/party-api.md`. Report `failed` as `pending`, and translate the facts by decision type (R26, FR-022, FR-028)
- [ ] T053 [US1] Create `Appeals::CaseFile` in `lib/appeals/case_file.rb`, with a spec in `spec/lib/appeals/case_file_spec.rb`: a self-contained HTML file built only from the party serializers and party-safe events (FR-030) (depends on T052)
- [ ] T054 [US1] Create `app/controllers/appeals_controller.rb` and `app/controllers/appeals/base_controller.rb`, `app/controllers/appeals/cases_controller.rb` and `app/controllers/appeals/messages_controller.rb`, with the US1 party endpoints, the uniform refusal, the contract's rate limits and `private, no-store`. The page shell must be the same whether or not the case exists, and case loading must stay within 25 queries (depends on T046, T048, T049, T053)

### Review and outcomes

- [ ] T055 [US1] Create `base.rb`, `post_hidden.rb`, `post_removed.rb`, `silenced.rb` and `manual.rb` in `lib/appeals/reversals/`, each with `plan` and `apply!` using the same checks, acting as the system user with the reference as context (R18, FR-046 to FR-049). Modifying a removal restores the post but keeps it hidden, without a new message. A silence that also removed profile content ends, then needs manual follow-up
- [ ] T056 [US1] Add `UserSilencer.shorten` and an option to suppress the unsilence message in `app/services/user_silencer.rb`, with cases in `spec/services/user_silencer_spec.rb`. Shortening only changes the date and logs it (FR-048) (depends on T042)
- [ ] T057 [US1] Create `Appeals::Assign` in `app/services/appeals/assign.rb`, with a spec in `spec/services/appeals/assign_spec.rb`, for picking up, releasing and reassigning. Reassignment refuses excluded people and is recorded in the staff log (FR-044)
- [ ] T058 [US1] Create `Appeals::Decide` in `app/services/appeals/decide.rb`, with a spec in `spec/services/appeals/decide_spec.rb`. Lock the appeal; recheck that it is undecided, that the reviewer is eligible and that the outcome is available; save; log; and enqueue application after commit. Limits are in data-model.md: `appeals.outcome_reason`, `appeals.modified_until` (FR-045) (depends on T055, T056)
- [ ] T059 [US1] Create `app/jobs/regular/apply_appeal_outcome.rb` and `app/jobs/scheduled/retry_appeal_outcomes.rb`, with specs in `spec/jobs/appeals/`. Cover one application under concurrent jobs, backoff, failure after 24 hours, admin retry, and outcome messages sent on settlement or after two minutes with truthful wording and a later follow-up (R19, FR-051, FR-052) (depends on T058, T050)
- [ ] T060 [US1] Create `Appeals::CompleteFollowUp` in `app/services/appeals/complete_follow_up.rb`, with a spec in `spec/services/appeals/complete_follow_up_spec.rb`, for outcomes with no automatic reversal
- [ ] T061 [US1] Create `Appeals::OverturnedPenalties` in `lib/appeals/overturned_penalties.rb`, with a spec, and use it in `app/models/trust_level3_requirements.rb`, `app/models/user.rb` and `lib/reviewable/author_penalty.rb`. Prove in `spec/models/trust_level3_requirements_spec.rb` that a reversal is not subtracted twice (R20, FR-050)
- [ ] T062 [US1] Create the queue, case, timeline and plan serializers in `app/serializers/appeals/reviewer/`, including the merged timeline, `side_effects`, `snapshot_complete` and the payload additions in `specs/001-moderation-appeals/contracts/reviewer-api.md`. Notice names and emails go only to admins and the notice team (FR-043)
- [ ] T063 [US1] Create `app/controllers/review_appeals_controller.rb` with every reviewer endpoint except recommendation, parties, evidence and files. Refuse API keys and impersonation on writes. Include filters by status, type and age (FR-042) (depends on T057, T058, T060, T062)
- [ ] T064 [US1] Create `app/services/problem_check/appeal_without_reviewer.rb` and `app/services/problem_check/appeal_outcome_failed.rb`, register them in `app/models/problem_check.rb`, and add specs in `spec/services/problem_check/`
- [ ] T065 [US1] Add `can_review_appeals` and `open_appeals_count` to `app/serializers/current_user_serializer.rb`, without changing `can_review`. Update `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts` in the same change

### Interface

- [ ] T066 [US1] Add an option to `frontend/discourse/app/ui-kit/d-editor.gjs` that turns off mention and hashtag autocomplete, with an integration test in `frontend/discourse/tests/integration/ui-kit/d-editor-test.gjs`
- [ ] T067 [US1] Create the decision panel, thread, editor and outcome components in `frontend/discourse/app/components/appeals/`. The editor uses `DEditor` with the server preview, saves drafts, keeps text after a refusal and shows the FR-026 warning before posting (depends on T066)
- [ ] T068 [US1] Create the My appeals and case pages in `frontend/discourse/app/routes/appeals/` and `frontend/discourse/app/templates/appeals/`. Poll for updates every 20 seconds while visible and do not start MessageBus (R10) (depends on T067)
- [ ] T069 [US1] Create the queue and case pages in `frontend/discourse/app/routes/review/` and `frontend/discourse/app/templates/review/`, with the reviewer panel and timeline in `frontend/discourse/app/components/appeals/`. Mark internal content, highlight cases over 14 days, show the plan, and say before confirming that the reason goes to all parties (depends on T067)
- [ ] T070 [US1] Add the Appeals tab to `frontend/discourse/app/components/reviewable/nav.gjs`, and let people who can review only appeals reach it without the rest of the queue (FR-042)
- [ ] T071 [P] [US1] Add `appeal-update.js` and `appeal-review.js` in `frontend/discourse/app/lib/notification-types/`, register them in `frontend/discourse/app/lib/notification-types-manager.js`, and add tests in `frontend/discourse/tests/unit/lib/notification-types/`
- [ ] T072 [P] [US1] Create `app/assets/stylesheets/common/base/appeals.scss` and import it in `app/assets/stylesheets/common/base/_index.scss`, using BEM and working on narrow screens
- [ ] T073 [US1] Write `frontend/discourse/tests/acceptance/appeals-test.js` for filing, a refused filing that keeps its text, polling, and deciding a case someone else has just decided (depends on T068, T069)
- [ ] T074 [US1] Extend `spec/integration/appeals/confidentiality_spec.rb` to cover the member's case, updates, notifications, emails, page data and case file (depends on T054, T059)

**Checkpoint**: Quickstart scenario 1 passes. Do not enable the feature on a live site yet; see "Delivery".

---

## Phase 4: User Story 2 - Suspended member appeals a suspension (Priority: P1)

**Goal**: A suspended member signs in, reaches only their own cases, and appeals.

**Independent Test**: Suspend a member from the review queue, sign in as them, file an appeal, and confirm that every attempt to read or act outside the appeal is refused, including requests that bypass the appeals pages.

**Review note**: This phase changes authentication. Submit it for review separately.

### Tests for User Story 2 ⚠️

- [ ] T075 [P] [US2] Write `spec/integration/appeals/route_lockdown_spec.rb`: walk the whole route table, plugins included, as an appellant and compare with the allowed list in `specs/001-moderation-appeals/contracts/appeal-mode.md`. Include MessageBus and Rack-level endpoints (SC-009)
- [ ] T076 [P] [US2] Extend `spec/lib/auth/default_current_user_provider_spec.rb` with every row of the contract's server state table, cookie rotation, and the suspension ending with the same cookie
- [ ] T077 [P] [US2] Extend `spec/requests/session_controller_spec.rb`, `spec/requests/omniauth_callbacks_controller_spec.rb`, `spec/requests/users_controller_spec.rb` and `spec/requests/invites_controller_spec.rb` with every row of the contract's sign-in table, entitled and not. Include two-factor, IP and approval checks (FR-053)
- [ ] T078 [P] [US2] Write `spec/system/appeals/suspended_member_spec.rb`, following quickstart scenario 2

### Implementation for User Story 2

- [ ] T079 [US2] Create `Appeals::Entitlement` in `lib/appeals/entitlement.rb`, with a spec in `spec/lib/appeals/entitlement_spec.rb`: an undecided filed appeal, or an appealable, unfiled decision whose deadline has not passed
- [ ] T080 [US2] Add `appellant` to `lib/auth/current_user_provider.rb` and `lib/auth/default_current_user_provider.rb`. `current_user` stays nil. Check entitlement on every request, and keep and rotate the cookie for an appellant in `refresh_session` (R8) (depends on T079)
- [ ] T081 [US2] Make `log_on_user` in `lib/current_user.rb` and `lib/auth/default_current_user_provider.rb` the single choke point: refuse suspended members who are not entitled, and otherwise start appeal mode without `user_logged_in` events, anonymous action replay or a fresh-login mark (R9) (depends on T080)
- [ ] T082 [US2] Add the prepended refusal filter and `allow_in_appeal_mode`, which takes explicit action names, to `app/controllers/application_controller.rb`. Declare only the actions in the contract's allowed table, including those in `app/controllers/session_controller.rb`, `app/controllers/stylesheets_controller.rb` and `app/controllers/appeals_controller.rb` (FR-054) (depends on T080)
- [ ] T083 [US2] Return the appeal-mode result from password, passkey, email code, email link and DiscourseConnect sign-in in `app/controllers/session_controller.rb`, after all other checks. Delete a pending `sso_payload` cookie without answering it. Keep one-time password sign-in refused (depends on T081)
- [ ] T084 [US2] Apply the same rule in `app/controllers/users/omniauth_callbacks_controller.rb`, `lib/auth/result.rb`, `app/controllers/users_controller.rb` and `app/controllers/invites_controller.rb`, and skip OAuth attribute sync for appellants (depends on T081)
- [ ] T085 [US2] Refuse appellants with 403 before channel processing in `config/initializers/004-message_bus.rb` (R10) (depends on T080)
- [ ] T086 [US2] Limit page data for appellants to `appealMode` in `lib/application_layout_preloader.rb` and the layout views in `app/views/layouts/`, with no categories, banner, custom HTML or tracking state (depends on T080)
- [ ] T087 [US2] Resolve an appellant to their own parties in `app/services/appeals/open_case.rb` and `app/controllers/appeals/base_controller.rb`. Add `app/controllers/appeals/notifications_controller.rb` for their appeal notifications only, with its routes in `config/routes.rb` and a request spec in `spec/requests/appeals/notifications_controller_spec.rb` (depends on T082)
- [ ] T088 [US2] Pass the statement ID as a service option in `app/services/user/suspend.rb`, `app/services/user/action/suspend_all.rb` and `app/services/user_suspender.rb`, and add the appeal paragraph to the suspension emails in `app/mailers/user_notifications.rb`. Extend `spec/services/user_suspender_spec.rb` and `spec/mailers/user_notifications_spec.rb`
- [ ] T089 [US2] Add `UserSuspender.shorten` in `app/services/user_suspender.rb`: change the date, reschedule expiry and log, without a message or signing the member out (FR-048) (depends on T088)
- [ ] T090 [US2] Create `lib/appeals/reversals/suspended.rb`, with a spec in `spec/lib/appeals/reversals/suspended_spec.rb` covering overturn, modify, a later suspension, an expired suspension and removed profile content (depends on T089)
- [ ] T091 [US2] Send suspended members both the notification and an `AppealMailer` email in `app/jobs/regular/notify_appeal_party.rb`, extending `spec/jobs/appeals/notify_appeal_party_spec.rb`
- [ ] T092 [US2] Create `frontend/discourse/app/services/appeal-mode.js` and the appeals layout in `frontend/discourse/app/components/appeals/layout.gjs`, and use them in `frontend/discourse/app/templates/application.gjs`: no header, sidebar, composer or plugin outlets, a sign-out button, and other routes redirected to `/appeals` (depends on T086)
- [ ] T093 [US2] Follow `redirect_url` after an appeal-mode sign-in in `frontend/discourse/app/controllers/login.js` and the other sign-in callers of the session endpoints, with cases in `frontend/discourse/tests/acceptance/appeals-test.js` (depends on T083, T092)

**Checkpoint**: Quickstart scenario 2 passes and `route_lockdown_spec` is green with all plugins loaded.

---

## Phase 5: User Story 3 - Notice submitter contests a "no action" outcome (Priority: P1)

**Goal**: Someone who reported content, with or without an account, learns the outcome and can contest "no action". People without an account can open their case.

**Independent Test**: Submit a notice without an account, close it with "No action", open the case from the email, appeal, overturn, and confirm the reported content returns to the review queue.

### Tests for User Story 3 ⚠️

- [ ] T094 [P] [US3] Write `spec/requests/appeals/access_controller_spec.rb` and `spec/integration/appeals/access_refusal_spec.rb`: refusals are byte-identical for every cause, limits are the same for real and invented references, codes work for one case and purpose, and notice and appeal limits are independent (FR-012, FR-013, FR-017, FR-018, SC-008)
- [ ] T095 [P] [US3] Write `spec/services/dsa/close_notice_spec.rb`, and request specs for closing in `spec/requests/dsa_notices_controller_spec.rb`, covering both outcomes, a closed notice, missing content and permissions
- [ ] T096 [P] [US3] Write `spec/system/appeals/notice_submitter_spec.rb`, following quickstart scenario 3, including the private-category case

### Notices

- [ ] T097 [US3] Add the access, notice-closing and forget-browser routes to `config/routes.rb`, and the US3 text to `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [ ] T098 [US3] Create `Dsa::ContentResolver` in `lib/dsa/content_resolver.rb`, with a spec in `spec/lib/dsa/content_resolver_spec.rb`, mapping a URL to a post, topic or user. Call it from `app/services/dsa/submit_notice.rb` without revealing the result (R22). It must never resolve to the message carrying the notice (FR-002)
- [ ] T099 [US3] Create `Dsa::CloseNotice` in `app/services/dsa/close_notice.rb` and its endpoint in `app/controllers/dsa_notices_controller.rb`. "No action" records a case with the submitter as party; "Action taken" records none. Extend `app/models/dsa/notice.rb`; constraints are in data-model.md: `dsa_notices.outcome`, `appeal_cases.notice_id` (depends on T097, T098)
- [ ] T100 [US3] After a decision commits, close open notices about the same content received earlier and add their submitters as parties, in `app/services/appeals/action/close_matching_notices.rb`, called from `app/models/reviewable.rb`. A notice sent after the decision must not match (FR-013) (depends on T099)
- [ ] T101 [US3] Add the notice outcome email to `app/mailers/appeal_mailer.rb` and record `dsa_notices.outcome_sent_at` (data-model.md). Invite the submitter to file only for "no action" (FR-005, FR-020). Never notify the author of content left up (FR-021) (depends on T099)
- [ ] T102 [US3] Add `dsa_notice` to `app/serializers/topic_view_serializer.rb` for the notice team, update the topic type in `frontend/discourse/app/models/topic.ts` and `frontend/discourse/type-tests/models/topic-test.ts`, and add the closing panel in `frontend/discourse/app/components/dsa-notice-outcome.gjs`, shown in `frontend/discourse/app/templates/topic.gjs` (depends on T099)

### Access without an account

- [ ] T103 [US3] Create `Appeals::EmailVerification` in `lib/appeals/email_verification.rb`, with a spec in `spec/lib/appeals/email_verification_spec.rb`, including the limits and equal work for missing cases (R12)
- [ ] T104 [US3] Create `Appeals::AccessCookie` in `lib/appeals/access_cookie.rb`, with a spec in `spec/lib/appeals/access_cookie_spec.rb`. The database row is authoritative (R13). Constraints are in data-model.md: `appeal_accesses.token_digest`, `appeal_accesses.expires_at`, `appeal_accesses.revoked_at` (FR-019)
- [ ] T105 [US3] Create `Appeals::RequestCode` in `app/services/appeals/request_code.rb` and `app/jobs/regular/appeal_access_code.rb`, with a spec in `spec/services/appeals/request_code_spec.rb`. Always return a token and send a code (depends on T097, T103)
- [ ] T106 [US3] Admit people by matching email in `app/services/appeals/open_case.rb`: notice submitters, deleted account holders, and signed-in members with a verified account email. Someone who matches both roles joins as the affected member (FR-014) (depends on T103, T104)
- [ ] T107 [US3] Create `app/controllers/appeals/access_controller.rb` with code, verify, join and forget-browser. Recognise a notice reference such as `DSA-412` by format. Accept guests in `app/controllers/appeals/base_controller.rb`, and allow these pages on login-required sites (depends on T105, T106)
- [ ] T108 [US3] Apply the notice side's rights in `app/models/appeals/party.rb` and `app/serializers/appeals/party/case_serializer.rb`: who may file, who may post once an appeal exists, content withheld under FR-023 with the submitter's own report still shown, and roles only across sides (FR-020, FR-025)
- [ ] T109 [US3] Resolve the browser language for guest pages in `app/controllers/appeals/base_controller.rb` and `app/controllers/appeals_controller.rb`, and store it in `appeal_parties.locale` (data-model.md) for email (R26, FR-032) (depends on T107)

### Outcomes

- [ ] T110 [US3] Create `Appeals::Action::RequeueContent` in `app/services/appeals/action/requeue_content.rb`, with a spec in `spec/services/appeals/action/requeue_content_spec.rb`, for posts, topics and profiles. The content stays visible, the item has an active flag so it can be actioned, and an internal note links the case (R21)
- [ ] T111 [US3] Create `lib/appeals/reversals/no_action.rb`, with a spec in `spec/lib/appeals/reversals/no_action_spec.rb`. Missing content becomes manual follow-up (depends on T110)
- [ ] T112 [US3] In `app/services/user_destroyer.rb`, record the screening rows this deletion created and copy the member's email to their parties first. In `app/models/concerns/reviewable_action_builder.rb`, send the deletion email after commit with the appeal paragraph, using `app/mailers/user_notifications.rb`. Do the same in `plugins/discourse-ai/app/models/reviewable_ai_post.rb`, and extend `spec/services/user_destroyer_spec.rb` (R28)
- [ ] T113 [US3] Create `lib/appeals/reversals/account_deleted.rb`, with a spec in `spec/lib/appeals/reversals/account_deleted_spec.rb`: lift only the recorded screening rows, and invite the person to register again in the outcome email (depends on T112)
- [ ] T114 [US3] Create the join form in `frontend/discourse/app/components/appeals/join-form.gjs`, using FormKit, and show it on `/appeals` and on a case page the visitor cannot open. Read the reference from the URL, offer to forget this browser, and add tests to `frontend/discourse/tests/acceptance/appeals-test.js` (depends on T107)
- [ ] T115 [US3] Extend `spec/integration/appeals/confidentiality_spec.rb` with the notice submitter, in cases that restricted a member and in "no action" cases, in both directions (depends on T108, T101)

**Checkpoint**: Quickstart scenario 3 passes. All P1 stories are complete, which is the earliest point the feature can be enabled on a live site.

---

## Phase 6: User Story 4 - Category team hears appeals about its category (Priority: P2)

**Goal**: Category teams hear cases from their categories. They decide post cases and recommend on account restrictions.

**Independent Test**: On a site with category moderation, appeal a hidden post in a moderated category and confirm the category team receives and decides it. Then appeal a suspension arising there and confirm the team can recommend but not lift it.

### Tests for User Story 4 ⚠️

- [ ] T116 [P] [US4] Extend `spec/lib/appeals/router_spec.rb` with category teams, the only member being the decision-maker, a category changed after routing, a removed team, and each setting turned off
- [ ] T117 [P] [US4] Write `spec/system/appeals/category_team_spec.rb`, following quickstart scenario 4

### Implementation for User Story 4

- [ ] T118 [US4] Add the category step to `lib/appeals/router.rb` and category rights to `lib/appeals/reviewer_eligibility.rb` and `lib/guardian/appeal_guardian.rb`, always using current membership and current moderation rights (R17, FR-039, FR-040)
- [ ] T119 [US4] Create `Appeals::Recommend` in `app/services/appeals/recommend.rb`, with a spec in `spec/services/appeals/recommend_spec.rb`, and its route and endpoint in `config/routes.rb` and `app/controllers/review_appeals_controller.rb`. It notifies the appeals group. Constraints are in data-model.md: `appeals.recommendation`, `appeals.recommendation_reason`, `appeals.recommended_until` (depends on T118)
- [ ] T120 [US4] Refuse category teams deciding account restrictions in `app/services/appeals/policy/may_decide.rb` and `app/services/appeals/decide.rb`, checked again under the lock (depends on T118)
- [ ] T121 [US4] Sign with the category name in `lib/appeals/signature.rb`, resolved per recipient. Use the site name when the team has fewer than three members or the recipient may not see the category (FR-037)
- [ ] T122 [US4] Add the recommendation form, the "awaiting final decision" filter and the category label to `frontend/discourse/app/components/appeals/reviewer-panel.gjs` and `frontend/discourse/app/templates/review/appeals.gjs`, with strings in `config/locales/client.en.yml` (depends on T119, T120)
- [ ] T123 [US4] Extend `spec/integration/appeals/confidentiality_spec.rb` and `spec/integration/appeals/independence_spec.rb` with category teams: no party sees a recommendation, or the name of a category they cannot access (depends on T119, T121)

**Checkpoint**: Quickstart scenario 4 passes.

---

## Phase 7: User Story 5 - Party supports the appeal with evidence (Priority: P2)

**Goal**: Parties and reviewers attach files, external links and forum links, without giving anyone access to content they may not see.

**Independent Test**: Attach links to a public post, a deleted post, a private message between others and a nonexistent post. Confirm that only the public post's text is shown to the party, and that the other three look identical to them.

### Tests for User Story 5 ⚠️

- [ ] T124 [P] [US5] Write `spec/services/appeals/action/capture_evidence_spec.rb` covering each viewer type in FR-036, later edits and deletion, a party who joins later, identical neutral items in preview and after filing, and the eleventh item
- [ ] T125 [P] [US5] Write `spec/requests/appeals/files_controller_spec.rb`: size, type and case limits, metadata removal, SVG as a download, response headers, refusal over XHR, and refusal for other cases, signed-out visitors and withdrawn access
- [ ] T126 [P] [US5] Write `spec/system/appeals/evidence_spec.rb`, following quickstart scenario 5

### Implementation for User Story 5

- [ ] T127 [US5] Add the file, media and evidence routes to `config/routes.rb`, and the US5 text to `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [ ] T128 [US5] Create `Appeals::Action::CaptureEvidence` in `app/services/appeals/action/capture_evidence.rb`: external links, and forum links captured with an audience. Constraints are in data-model.md: `appeal_evidence_items.kind`, `appeal_evidence_items.url`, `appeal_evidence_items.visible_to_submitter`, `appeal_evidence_items.card`, `appeal_evidence_items.audience` (R15)
- [ ] T129 [US5] Create `Appeals::StoreFile` in `app/services/appeals/store_file.rb`, with a spec in `spec/services/appeals/store_file_spec.rb`, enforcing site rules and the caps in R7 and re-encoding images. Constraints are in data-model.md: `appeal_files.filename`, `appeal_files.extension`, `appeal_files.filesize`
- [ ] T130 [US5] Create `app/controllers/appeals/files_controller.rb` for party files and snapshot media, and add the reviewer file endpoint to `app/controllers/review_appeals_controller.rb`. Snapshot media is served only to viewers who may see that content (depends on T127, T129)
- [ ] T131 [US5] Accept `links[]` and `file_ids[]` in `app/services/appeals/file_appeal.rb`, `app/services/appeals/post_message.rb` and the preview and draft actions. Count files and distinct links together, up to 10, and accept only the party's own unsent files (depends on T128, T129)
- [ ] T132 [US5] Resolve evidence tokens per viewer in `lib/appeals/renderer.rb`, and create `app/serializers/appeals/party/evidence_item_serializer.rb` and `app/serializers/appeals/reviewer/evidence_item_serializer.rb` with the contract's shapes. Include evidence in `lib/appeals/case_file.rb` (depends on T128)
- [ ] T133 [US5] Create `Appeals::RemoveEvidence` in `app/services/appeals/remove_evidence.rb`, with a spec in `spec/services/appeals/remove_evidence_spec.rb` and an admin-only endpoint in `app/controllers/review_appeals_controller.rb`. It erases the card, URL and file and leaves a marker (FR-038) (depends on T127)
- [ ] T134 [US5] Create `app/jobs/scheduled/purge_unsent_appeal_files.rb`, with a spec in `spec/jobs/appeals/purge_unsent_appeal_files_spec.rb`. Delete files unsent for 24 hours unless a draft refers to them
- [ ] T135 [US5] Add the evidence list and cards in `frontend/discourse/app/components/appeals/evidence.gjs`, and uploads through Uppy and link entry in `frontend/discourse/app/components/appeals/editor.gjs`, for parties and reviewers. Add tests to `frontend/discourse/tests/acceptance/appeals-test.js` (depends on T131, T132, T130)
- [ ] T136 [US5] Extend `spec/integration/appeals/confidentiality_spec.rb` and `spec/integration/appeals/surface_isolation_spec.rb` with cards, file details and file URLs, and add the upload route to `spec/integration/appeals/route_lockdown_spec.rb` (depends on T130, T132)

**Checkpoint**: Quickstart scenario 5 passes.

---

## Phase 8: User Story 6 - Representative acts for a party (Priority: P2)

**Goal**: Someone given the reference and case key can act for a party, who can end that access.

**Independent Test**: Join with a forwarded reference and key and post. Then confirm that a correct reference without the key does not open the case.

### Tests for User Story 6 ⚠️

- [ ] T137 [P] [US6] Extend `spec/requests/appeals/access_controller_spec.rb` and `spec/integration/appeals/access_refusal_spec.rb` with a valid key, a wrong key, a replaced key, a reference alone, a key with the party's own email, and refusal in appeal mode
- [ ] T138 [P] [US6] Write `spec/system/appeals/representative_spec.rb`, following quickstart scenario 6

### Implementation for User Story 6

- [ ] T139 [US6] Add the representative and key routes to `config/routes.rb`, and the US6 text to `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [ ] T140 [US6] Admit people by case key in `app/services/appeals/open_case.rb`: as a representative of the party whose key it is, or as that party if the email is their own (R12). Notify the represented party. Constraints are in data-model.md: `appeal_parties.represents_party_id`, `appeal_parties.name`, `appeal_parties.organisation` (FR-013 to FR-016)
- [ ] T141 [US6] Create `Appeals::EndAccess` in `app/services/appeals/end_access.rb`, with a spec in `spec/services/appeals/end_access_spec.rb`, revoking browser access at once. Add endpoints for the represented party in `app/controllers/appeals/representatives_controller.rb` and for admins and the appeals group in `app/controllers/review_appeals_controller.rb` (depends on T139)
- [ ] T142 [US6] Create `Appeals::ReplaceKey` in `app/services/appeals/replace_key.rb`, with a spec in `spec/services/appeals/replace_key_spec.rb`, and its endpoint in `app/controllers/appeals/representatives_controller.rb` (depends on T139)
- [ ] T143 [US6] Give representatives no more than the represented party's rights in `app/models/appeals/party.rb` and `app/serializers/appeals/party/case_serializer.rb`. Omit the key, and show a representative's name and organisation only to that party and the reviewing team
- [ ] T144 [US6] Add the key, name and organisation fields to `frontend/discourse/app/components/appeals/join-form.gjs`, reading the key from the URL fragment and then removing it. Add a representatives list with "End access" and "Replace key" in `frontend/discourse/app/components/appeals/representatives.gjs`, with tests in `frontend/discourse/tests/acceptance/appeals-test.js` (depends on T140, T141, T142)
- [ ] T145 [US6] Extend `spec/integration/appeals/confidentiality_spec.rb` with representatives of each side (depends on T140, T143)

**Checkpoint**: Quickstart scenario 6 passes.

---

## Phase 9: User Story 7 - Transparency register and reporting (Priority: P3)

**Goal**: The public can see that decisions are appealed and reviewed, and admins can export the figures.

**Independent Test**: With a mix of decided, open and unappealed cases, view the register signed out, filter it, and compare it with the admin export.

### Tests for User Story 7 ⚠️

- [ ] T146 [P] [US7] Write `spec/requests/appeals/register_controller_spec.rb` and `spec/lib/appeals/register_query_spec.rb`: only the seven contract fields, filters, paging, a login-required site, the register turned off, refusal in appeal mode, and rows equal to the CSV
- [ ] T147 [P] [US7] Write `spec/system/appeals/register_spec.rb`, following quickstart scenario 7

### Implementation for User Story 7

- [ ] T148 [US7] Add the register route to `config/routes.rb`, before `appeals/:reference`, and the US7 text to `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [ ] T149 [US7] Create `Appeals::RegisterQuery` in `lib/appeals/register_query.rb` (FR-055)
- [ ] T150 [US7] Create `app/controllers/appeals/register_controller.rb` and `app/serializers/appeals/register_entry_serializer.rb`, open to signed-out visitors on login-required sites (depends on T148, T149)
- [ ] T151 [US7] Add the admin-only `appeal_register` export to `app/jobs/regular/export_csv_file.rb`, using the same query, with a case in `spec/jobs/export_csv_file_spec.rb` (R25) (depends on T149)
- [ ] T152 [P] [US7] Create `app/models/concerns/reports/appeals.rb` and include it in `app/models/report.rb`: filed, percentage overturned and median days by decision type, with a spec in `spec/models/reports/appeals_spec.rb` (FR-056, SC-010)
- [ ] T153 [P] [US7] Create `app/services/problem_check/appeals_available.rb`, register it in `app/models/problem_check.rb`, and add a spec in `spec/services/problem_check/appeals_available_spec.rb` (FR-058)
- [ ] T154 [US7] Create the register page in `frontend/discourse/app/routes/appeals/register.js` and `frontend/discourse/app/templates/appeals/register.gjs`, with filters in the URL and an export button for admins (depends on T150, T151)

**Checkpoint**: Quickstart scenario 7 passes.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Account changes, retention and final checks

- [ ] T155 [P] Move parties, exclusions and message authorship in `app/services/user_merger.rb`, with cases in `spec/services/user_merger_spec.rb`. Handle a target who is already a party (R28)
- [ ] T156 [P] Replace stored usernames and names in `app/services/user_anonymizer.rb`, with cases in `spec/services/user_anonymizer_spec.rb` (R28)
- [ ] T157 [P] Create `app/jobs/scheduled/purge_appeal_emails.rb`, with a spec in `spec/jobs/appeals/purge_appeal_emails_spec.rb`, clearing emails 12 months after the decision, or at the deadline if nothing was filed, and revoking access that relied on them. Fields are in data-model.md: `appeal_cases.subject_email`, `appeal_parties.email` (FR-060)
- [ ] T158 [P] Write `spec/integration/appeals/audit_spec.rb`: the staff log records decisions, applied outcomes and reassignments, and the timeline records every event FR-059 lists
- [ ] T159 [P] Write `spec/integration/appeals/feature_toggle_spec.rb`: switching appeals off with a case open stops party access and appeal mode at once and returns 404 on every path; switching it on resumes with data intact. Shortening the window changes no existing deadline
- [ ] T160 [P] Write `spec/migrations/backfill_appeal_cases_spec.rb`: references in original order, an expired deadline, a deleted review item, and no rows on an empty database
- [ ] T161 [P] Write `spec/integration/appeals/query_count_spec.rb`: a case page stays within 25 queries for short and long threads, and ordinary signed-in requests run no extra queries
- [ ] T162 Check the pages in `frontend/discourse/app/templates/appeals/` and `frontend/discourse/app/templates/review/` by keyboard, on a narrow screen, right to left, and in light and dark in both core themes. Fix what fails
- [ ] T163 Run every suite listed in `specs/001-moderation-appeals/quickstart.md`, the plugin reviewable specs with `LOAD_PLUGINS=1`, and `pnpm lint:types`. Compare with the results noted in T001
- [ ] T164 Work through every scenario in `specs/001-moderation-appeals/quickstart.md`, including "Failures and rollout", and time filing an appeal from a decision message (SC-004) and applying an outcome (SC-005)
- [ ] T165 Run `bin/lint --fix` on the changed files, and confirm `db/structure.sql` and the model annotations are current

---

## Dependencies & Execution Order

```text
Setup → Foundational → US1 ─┬→ US2 ──────────┐
                            ├→ US3 ─→ US6 ───┤
                            ├→ US4 ──────────┼→ Polish
                            ├→ US5 ──────────┤
                            └→ US7 ──────────┘
```

| Story | Depends on | Why |
|---|---|---|
| US1 | Foundational | Needs cases, eligibility and the renderer |
| US2 | US1 | Uses the case page, filing and outcome application |
| US3 | US1 | Same, and adds guests |
| US4 | US1 | Extends routing, eligibility and signatures |
| US5 | US1 | Extends the editor and renderer. The guest checks in T125 also need US3 |
| US6 | US1, US3 | Reuses email codes and browser access |
| US7 | US1 | Reads outcomes. The appeal-mode check in T146 also needs US2 |

US2, US3, US4, US5 and US7 can proceed at the same time after US1. If they do, expect conflicts in `config/routes.rb`, the locale files, `app/services/appeals/open_case.rb`, `app/controllers/appeals/base_controller.rb`, `app/controllers/review_appeals_controller.rb` and `spec/integration/appeals/confidentiality_spec.rb`.

### Within each story

Tests, then routes and strings, then services, then controllers, then interface, then the confidentiality check. "Depends on" names direct dependencies only. Tasks without [P] run in the order listed.

## Parallel Examples

| Story | Tasks that can run together |
|---|---|
| Foundational | Models: T011 to T016. Then T018 and T019 |
| US1 | Tests: T032 to T038. Later, T071 and T072 |
| US2 | Tests: T075 to T078 |
| US3 | Tests: T094 to T096. With two people, "Notices" and "Access without an account" can proceed side by side after T097 |
| US4 | Tests: T116 and T117 |
| US5 | Tests: T124 to T126 |
| US6 | Tests: T137 and T138 |
| US7 | Tests: T146 and T147. Then T152 and T153 |
| Polish | T155 to T161 |

## Implementation Strategy

### MVP

Setup, Foundational and US1. This is a complete loop for members who can still sign in, and it can be demonstrated on a test site.

### Delivery

1. **Merge in phases** behind `moderation_appeals_enabled`, which is off by default. Case recording starts with the Foundational phase wherever DSA reporting is on.
2. **Enable on a live site only after US3.** Before US2, suspended members get a link they cannot use. Before US3, so do people whose account was deleted.
3. **Enable for the beta after US6.** Decision messages invite members to share their key with a representative, which does nothing until then.
4. **Confirm the open decisions first**: "Decisions to Confirm Before the Beta" in plan.md, "Departures from the PRD" in spec.md, and D1 to D8 above.

### Not covered by tasks

SC-001 follows from the schema. SC-002, SC-003 and SC-011 can be measured only on live sites after release.
