# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's Testing section names the specs that guard the main risks, and `CLAUDE.md` expects tests with every change.

**Organization**: Tasks are grouped by user story. Phases follow the plan's delivery order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US8)

## Conventions for every task

- "Fields per data-model.md" cites the canonical definition of each `table.field` listed. Read the rule there; it is not repeated here.
- Short names: *access* = contracts/access-control.md, *http* = contracts/http-api.md, *messages* = contracts/messages.md. `R1` to `R20` are sections of research.md.
- Load the matching skill in `.skills/` first: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui`.
- Create migrations with `bin/rails g migration <Name>`. Never type a timestamp by hand.
- Do not change `ui-kit`, `form-kit` or the JSON:API Kit.
- Start QUnit module names with "Dsa appeal", so that the filter in quickstart.md finds them.

## Decisions made while writing these tasks

Nobody was available to confirm these.

| Decision | Reason |
|---|---|
| The appeal suffix is switched on per decision kind: posts, silences and other decisions in US1, suspensions in US3, deleted accounts in US4 | A message must not link to a page its reader cannot use yet. Until then those messages keep today's fallback line |
| The `dsa_notices` columns, and resolving the reported URL, are in Phase 2 although US4 uses them | Whether a submitter could read the content can only be recorded when they submit. Notices sent during the beta would otherwise lose it |
| Until routing exists (US2), a filed case goes to the appeals group | US1 can be merged alone; the router then re-routes open cases |
| `dsa_appeal_without_reviewer` is built in US2, not in the plan's step 9 | FR-038 needs the warning as soon as cases can be routed |
| `current_user` gains `can_review_dsa_appeals` | Members of an appeals group who are not staff need the Appeals tab, and `can_review` does not cover them |
| The register is an action of `DsaAppealsController` | The API contract names no controller for it |

---

## Phase 1: Setup

**Purpose**: A known baseline, and the settings everything else checks

- [X] T001 Set up the environment as in specs/001-moderation-appeals/quickstart.md and run the existing specs listed there for reviewables, sessions, silencer, suspender, post destroyer and DSA. Note failures that exist before any change
- [X] T002 Add the six settings from the *messages* "Site settings" table to config/site_settings.yml, and their descriptions to config/locales/server.en.yml. The `dsa_appeals_group` description says that non-staff members cannot decide account appeals
- [X] T003 Add validations to lib/site_settings/validations.rb: `dsa_appeals_enabled` requires `dsa_reporting_enabled`; reporting cannot be switched off while appeals are on; dispute body URLs must be https. Add the error text to config/locales/server.en.yml and cover each rule in spec/lib/site_settings/validations_spec.rb (depends on T002)
- [X] T004 [P] Create app/assets/stylesheets/common/base/dsa-appeals.scss with a BEM root block, and import it in app/assets/stylesheets/common/base/_index.scss

---

## Phase 2: Foundational (Recording Decisions)

**Purpose**: Every decision records who took it, whom it affects, what the content was and what changed. Every story depends on this. It should ship early: older decisions only get an approximate snapshot.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T005 Generate a migration in db/migrate/ that extends `dsa_statement_of_records` and creates `dsa_case_counters`, with the indexes in data-model.md. Fields per data-model.md: `dsa_statement_of_records.reviewable_id`, `dsa_statement_of_records.case_year`, `dsa_statement_of_records.case_number`, `dsa_statement_of_records.decision_kind`, `dsa_statement_of_records.decision_maker_ids`, `dsa_statement_of_records.automatic`, `dsa_statement_of_records.affected_user_id`, `dsa_statement_of_records.affected_email`, `dsa_statement_of_records.category_id`, `dsa_statement_of_records.content_snapshot`, `dsa_statement_of_records.effect`, `dsa_statement_of_records.restriction_ends_at`, `dsa_statement_of_records.appeal_deadline_at`, `dsa_statement_of_records.details_captured_at`, `dsa_statement_of_records.notified_at`, `dsa_case_counters.year`, `dsa_case_counters.last_number`
- [X] T006 Generate a migration in db/migrate/ that adds the notice columns. Fields per data-model.md: `dsa_notices.user_id`, `dsa_notices.reported_post_id`, `dsa_notices.reported_user_id`, `dsa_notices.submitter_could_read`, `dsa_notices.result`, `dsa_notices.locale`
- [X] T007 Extend app/models/dsa_statement_of_record.rb with the `decision_kind` enum, an optional reviewable, `case_reference`, `appealable?`, and a guard that rejects changes to captured columns after creation. Enforce the "Rules" under Decision. Fields per data-model.md: `dsa_statement_of_records.decision_kind`, `dsa_statement_of_records.reviewable_id`, `dsa_statement_of_records.appeal_deadline_at`. Update spec/fabricators/dsa_statement_of_record_fabricator.rb and add spec/models/dsa_statement_of_record_spec.rb (depends on T005)
- [X] T008 [P] Add the `result` enum and new associations to app/models/dsa/notice.rb, with cases in spec/models/dsa/notice_spec.rb. Fields per data-model.md: `dsa_notices.result`, `dsa_notices.submitter_could_read` (depends on T006)

### Building blocks

- [X] T009 [P] Implement `Dsa::CaseReference` in lib/dsa/case_reference.rb: format, parse, and `assign_missing!` under the per-year counter lock (R4), with `case_reference!` as the on-demand caller. Fields per data-model.md: `dsa_statement_of_records.case_year`, `dsa_statement_of_records.case_number`, `dsa_case_counters.last_number`. In spec/lib/dsa/case_reference_spec.rb cover order, UTC year change, concurrent calls and repeat calls (depends on T007)
- [X] T010 [P] Implement `Dsa::ContentSnapshot` in lib/dsa/content_snapshot.rb, including the two `PostRevision` exceptions in R2. Field per data-model.md: `dsa_statement_of_records.content_snapshot`. Cover the edit-first, author-deleted and no-post cases in spec/lib/dsa/content_snapshot_spec.rb (depends on T007)
- [X] T011 [P] Implement `Dsa::DecisionEffect` in lib/dsa/decision_effect.rb: map an action result to a decision kind, and build and compare the fingerprint in R3. Fields per data-model.md: `dsa_statement_of_records.effect`, `dsa_statement_of_records.decision_kind`, `dsa_statement_of_records.restriction_ends_at`. In spec/lib/dsa/decision_effect_spec.rb cover every kind as unchanged, ended and replaced, and the 30-day hidden-post cleanup (depends on T007)

### Capture

- [X] T012 Capture decisions in `Reviewable#perform` in app/models/reviewable.rb and in `DsaStatementOfRecord.record!` whenever `dsa_reporting_enabled` is on, even with appeals off (R1). Generate the statement UUID before the action and snapshot the content first. Record the decision-maker, affected account, category, deadline and effect in the transaction. Number the case after commit. Add the overridable `dsa_decision_subject(result:)` and document it beside `dsa_statement_attributes`. Fields per data-model.md: `dsa_statement_of_records.decision_maker_ids`, `dsa_statement_of_records.automatic`, `dsa_statement_of_records.affected_user_id`, `dsa_statement_of_records.affected_email`, `dsa_statement_of_records.category_id`, `dsa_statement_of_records.appeal_deadline_at`, `dsa_statement_of_records.details_captured_at` (depends on T009, T010, T011)
- [X] T013 Record in the effect which screened emails and IP addresses an account deletion created, and which posts a silence also hid, by returning them from app/services/user_destroyer.rb and app/services/user_silencer.rb to app/models/concerns/reviewable_action_builder.rb. Blocks that existed before are not recorded as ours (depends on T012)
- [X] T014 [P] Override `dsa_decision_subject` in plugins/discourse-ai/app/models/reviewable_ai_tool_action.rb, and mark content decisions as `chat` in plugins/chat/app/models/chat/reviewable_message.rb and plugins/discourse-ai/app/models/reviewable_ai_chat_message.rb. An account penalty that began with a chat message stays `silenced` or `suspended`. Add cases to plugins/chat/spec/models/chat/reviewable_chat_message_spec.rb and the discourse-ai model specs (depends on T012)
- [X] T015 Cover capture in spec/models/reviewable_spec.rb: every core reviewable type and action that records a statement, automatic decisions, nested `perform` from a user deletion, rollback, and reporting off (depends on T013)
- [X] T016 [P] Resolve the reported URL with `Discourse.route_for` when a notice is submitted, in app/services/dsa/submit_notice.rb, and store the target, the submitter's account and locale, and whether they could read the content (R12). Fields per data-model.md: `dsa_notices.reported_post_id`, `dsa_notices.reported_user_id`, `dsa_notices.submitter_could_read`, `dsa_notices.user_id`, `dsa_notices.locale`. Cover public, private, deleted, profile and external URLs in spec/services/dsa/submit_notice_spec.rb (depends on T008)

### Existing decisions

- [X] T017 Implement the idempotent `Dsa::Decisions::Backfill` in lib/dsa/decisions/backfill.rb and run it in batches from app/jobs/onceoff/backfill_dsa_decisions.rb (R19). If the decision-maker is unclear, store everyone who acted on the review item. Mark late snapshots approximate. Fields per data-model.md: `dsa_statement_of_records.details_captured_at`, `dsa_statement_of_records.decision_maker_ids`. Cover date-ordered numbering, running twice, unclear decision-makers and missing content in spec/lib/dsa/decisions/backfill_spec.rb (depends on T012)

**Checkpoint**: New and existing decisions have a reference, a deadline and full details. Members and staff see no change.

---

## Phase 3: User Story 1 - Member appeals a decision about their content or account (Priority: P1) 🎯 MVP

**Goal**: A member follows the link in the decision message, sees what was decided and why, files an appeal and follows the conversation.

**Independent Test**: Hide a member's post from the review queue. As that member, follow the link in the message and file an appeal. Confirm that a case exists for exactly that decision, holding the appeal text and routed to the appeals group. Reviewers see it on screen once US2 is done.

### Tests for User Story 1

> Write these first and confirm that they fail. They pass once the story is complete.

- [X] T018 [P] [US1] Request specs in spec/requests/dsa_appeals_controller_spec.rb and spec/requests/dsa_my_appeals_controller_spec.rb: the *http* party routes used here (`/my/appeals`, case, appeal, messages, status), identical 404 for another member's case and an unknown reference, 409 after the deadline, silenced author accepted, and 404 with appeals off
- [X] T019 [P] [US1] Identity-leak spec in spec/requests/dsa_appeals_identity_spec.rb. Build one case with distinctive names for the moderator, reviewer, flagger and reporter, then search every party response for them. Put the case builder in spec/support/dsa_appeals_helper.rb so that later stories can add to it
- [X] T020 [P] [US1] Message specs in spec/lib/dsa/appeal_instructions_spec.rb, spec/lib/system_message_spec.rb and spec/jobs/regular/notify_dsa_decision_spec.rb: the appeal suffix replaces the fallback line, chat decisions keep the fallback, overridden templates still get the suffix, and the generic message goes out only when no other message did
- [X] T021 [P] [US1] System spec in spec/system/dsa_appeals/member_appeal_spec.rb with page object spec/system/page_objects/pages/dsa_appeal_case.rb: message to filed appeal, the 50-character limit with text kept, and the post shown as it was when decided

### Data for User Story 1

- [X] T022 [US1] Generate migrations in db/migrate/ for `dsa_appeal_sides`, `dsa_appeal_parties`, `dsa_appeal_cases`, `dsa_appeal_messages` and `dsa_appeal_events`, with every index, partial unique index and check constraint in data-model.md. Fields per data-model.md: `dsa_appeal_sides.statement_id`, `dsa_appeal_sides.kind`, `dsa_appeal_sides.submitter_email`, `dsa_appeal_sides.access_code`, `dsa_appeal_sides.filed_at`, `dsa_appeal_parties.side_id`, `dsa_appeal_parties.role`, `dsa_appeal_parties.user_id`, `dsa_appeal_parties.email`, `dsa_appeal_parties.name`, `dsa_appeal_parties.locale`, `dsa_appeal_parties.last_reply_email_at`, `dsa_appeal_parties.joined_at`, `dsa_appeal_parties.removed_at`, `dsa_appeal_parties.removed_by_party_id`, `dsa_appeal_cases.statement_id`, `dsa_appeal_cases.status`, `dsa_appeal_cases.routed_to`, `dsa_appeal_cases.routed_category_id`, `dsa_appeal_cases.assignee_id`, `dsa_appeal_cases.first_filed_at`, `dsa_appeal_cases.outcome`, `dsa_appeal_cases.outcome_reason`, `dsa_appeal_cases.outcome_reason_cooked`, `dsa_appeal_cases.modified_ends_at`, `dsa_appeal_cases.decided_by_id`, `dsa_appeal_cases.decided_at`, `dsa_appeal_cases.application`, `dsa_appeal_cases.application_note`, `dsa_appeal_cases.application_attempts`, `dsa_appeal_cases.applied_at`, `dsa_appeal_messages.side_id`, `dsa_appeal_messages.kind`, `dsa_appeal_messages.party_id`, `dsa_appeal_messages.staff_user_id`, `dsa_appeal_messages.raw`, `dsa_appeal_messages.cooked`, `dsa_appeal_messages.signature_category_id`, `dsa_appeal_messages.broadcast_id`, `dsa_appeal_events.case_id`, `dsa_appeal_events.kind`, `dsa_appeal_events.actor_user_id`, `dsa_appeal_events.party_id`, `dsa_appeal_events.side_id`, `dsa_appeal_events.data`
- [X] T023 [P] [US1] Create app/models/dsa/appeal_side.rb with find-or-create and a 16-character Crockford base32 access code (R10), a fabricator, and spec/models/dsa/appeal_side_spec.rb. Fields per data-model.md: `dsa_appeal_sides.kind`, `dsa_appeal_sides.access_code`, `dsa_appeal_sides.submitter_email` (depends on T022)
- [X] T024 [P] [US1] Create app/models/dsa/appeal_party.rb with an `active` scope, a fabricator, and spec/models/dsa/appeal_party_spec.rb. Fields per data-model.md: `dsa_appeal_parties.role`, `dsa_appeal_parties.user_id`, `dsa_appeal_parties.email`, `dsa_appeal_parties.name`, `dsa_appeal_parties.removed_at` (depends on T022)
- [X] T025 [P] [US1] Create app/models/dsa/appeal_case.rb with its enums and allowed transitions, a fabricator, and spec/models/dsa/appeal_case_spec.rb. Fields per data-model.md: `dsa_appeal_cases.status`, `dsa_appeal_cases.routed_to`, `dsa_appeal_cases.outcome`, `dsa_appeal_cases.outcome_reason`, `dsa_appeal_cases.application` (depends on T022)
- [X] T026 [P] [US1] Create app/models/dsa/appeal_message.rb, a fabricator, and spec/models/dsa/appeal_message_spec.rb. Fields per data-model.md: `dsa_appeal_messages.kind`, `dsa_appeal_messages.raw`, `dsa_appeal_messages.party_id`, `dsa_appeal_messages.staff_user_id` (depends on T022)
- [X] T027 [P] [US1] Create app/models/dsa/appeal_event.rb with an explicit party-safe list, so that a new kind is internal unless listed, and spec/models/dsa/appeal_event_spec.rb. Field per data-model.md: `dsa_appeal_events.kind` (depends on T022)

### Decision messages for User Story 1

- [X] T028 [US1] Resolve the appeal suffix when a message is rendered. Let lib/dsa/appeal_instructions.rb take a `dsa_statement_id`, and pass it through lib/system_message.rb, lib/moderation_notice.rb and lib/email/message_builder.rb. Use the appeal text when the conditions in *messages* hold and today's fallback otherwise. Rendering creates the affected member's side. Fields per data-model.md: `dsa_statement_of_records.notified_at`, `dsa_appeal_sides.access_code`. Add `system_messages.dsa_appeal_instructions` to config/locales/server.en.yml (depends on T023)
- [X] T029 [US1] Pass the statement id from every post, silence and other decision: lib/reviewable_moderation_actions.rb, app/models/post.rb, lib/post_destroyer.rb, app/models/reviewable_queued_post.rb, app/models/reviewable_flagged_post.rb and app/services/user_silencer.rb. The silence message moves to `DB.after_commit` when an id is present. People who replied to a removed post keep the fallback line (depends on T028)
- [X] T030 [US1] Add app/jobs/regular/notify_dsa_decision.rb, queued from app/models/reviewable.rb with a 5-minute delay. It sends `system_messages.dsa_decision_recorded` when no message was sent (R5). It skips suspensions, deleted accounts, chat and "no action". Field per data-model.md: `dsa_statement_of_records.notified_at` (depends on T029)

### Server for User Story 1

- [X] T031 [P] [US1] Implement `Dsa::Appeals::MessageCooker` in lib/dsa/appeals/message_cooker.rb with the restricted feature list in R7: no mentions, hashtags, oneboxes, upload protocol, quote lookups or iframes. In spec/lib/dsa/appeals/message_cooker_spec.rb check that quotes, links and uploads naming private content reveal nothing (FR-047)
- [X] T032 [P] [US1] Implement `Dsa::AppealRateLimiter` in lib/dsa/appeal_rate_limiter.rb with the per-side reply and submission limits in *access* "Limits". Its keys are separate from notice limits. Spec in spec/lib/dsa/appeal_rate_limiter_spec.rb
- [X] T033 [US1] Implement `Dsa::Appeals::SubmitAppeal` in app/services/dsa/appeals/submit_appeal.rb. Lock the statement, re-check the deadline and that no case is decided, create or reuse the case, and record the `filed` event. Fields per data-model.md: `dsa_appeal_messages.raw`, `dsa_appeal_cases.statement_id`, `dsa_appeal_sides.filed_at`. Cover both ends of the length rule, the deadline race, an expired silence and a second side filing in spec/services/dsa/appeals/submit_appeal_spec.rb (depends on T023, T024, T025, T026, T027, T031)
- [X] T034 [US1] Implement `Dsa::Appeals::Reply` in app/services/dsa/appeals/reply.rb: accepted until the case is decided, whatever the author's silence or trust level. Field per data-model.md: `dsa_appeal_messages.raw`. Spec in spec/services/dsa/appeals/reply_spec.rb (depends on T033)
- [X] T035 [US1] Create the party serializers in app/serializers/dsa/party/ (case, decision, message, list item) with the shape in *http* "Case for a party" and the audience table in *access*. They never receive a staff `User`. Decision facts are translated text per kind, not the stored English (depends on T033)
- [X] T036 [US1] Create app/controllers/dsa_appeals_controller.rb and app/controllers/dsa_my_appeals_controller.rb with the page, case, appeal, messages and status actions. Resolve the current party on every request, use the error table in *http*, and always consider `Accept-Language` (R18). Add the routes to config/routes.rb, with `/my/appeals` before `my/*path` (depends on T034, T035, T032)

### Client for User Story 1

- [X] T037 [US1] Add the text for case pages and My appeals to config/locales/client.en.yml and config/locales/server.en.yml, in sentence case with placeholders
- [X] T038 [US1] Add the appeal routes to frontend/discourse/app/routes/app-route-map.js, with route files frontend/discourse/app/routes/appeals/case.js and frontend/discourse/app/routes/my-appeals.js. They work without `currentUser`; a signed-out visitor is offered sign-in (depends on T036)
- [X] T039 [P] [US1] Create frontend/discourse/app/components/dsa-appeals/decision-panel.gjs: kind, rule or "not recorded yet", facts, dates, content with an approximate label, access code and dispute settlement links (depends on T037)
- [X] T040 [P] [US1] Create frontend/discourse/app/components/dsa-appeals/conversation.gjs, which polls `status` every 30 seconds while the page is visible (R15) (depends on T037)
- [X] T041 [P] [US1] Create frontend/discourse/app/components/dsa-appeals/message-form.gjs with FormKit and `DEditor` in forced Markdown mode (R7). Keep the draft in `KeyValueStore`, keyed by reference and side. Keep the text after 409 and 422, and clear it on success (depends on T037)
- [X] T042 [US1] Create frontend/discourse/app/components/dsa-appeals/case-page.gjs and the templates frontend/discourse/app/templates/appeals/case.gjs and frontend/discourse/app/templates/my-appeals.gjs. Style them in app/assets/stylesheets/common/base/dsa-appeals.scss for desktop and mobile (depends on T038, T039, T040, T041)
- [X] T043 [P] [US1] Component tests in frontend/discourse/tests/integration/components/dsa-appeals/ for the decision panel, conversation and message form, including no `currentUser`, draft kept and draft cleared (depends on T042)

**Checkpoint**: Members can find and appeal each post and silence decision, and see their cases. T018 to T021 pass.

---

## Phase 4: User Story 2 - Reviewer decides an appeal and the outcome is applied (Priority: P1)

**Goal**: An independent reviewer finds the case, decides it, and Discourse undoes only what that decision did.

**Independent Test**: With a filed appeal on a hidden post, overturn it as an eligible reviewer. The post is visible again, the member is notified and the action is logged.

### Tests for User Story 2

- [X] T044 [P] [US2] Request specs in spec/requests/dsa_appeal_reviews_controller_spec.rb: every reviewer route in *http*, each exclusion reason in *access* for moderators and admins, 404 rather than 403 for excluded people, access lost with group membership, and 403, 409 and 422 when deciding
- [X] T045 [P] [US2] Outcome specs in spec/lib/dsa/appeals/outcome_applier_spec.rb. For hidden, removed, silenced, suspended and other decisions cover: unchanged, already ended, replaced by a newer decision, moderated again, applied twice, and both outcomes where Modify exists (FR-058)
- [X] T046 [P] [US2] System spec in spec/system/dsa_appeals/reviewer_decision_spec.rb with page object spec/system/page_objects/pages/dsa_appeal_review.rb: find, pick up, reply, overturn, "Outcome applied"

### Access and routing for User Story 2

- [X] T047 [US2] Implement `Dsa::Appeals::Eligibility` in lib/dsa/appeals/eligibility.rb with the "Reviewer access" and "Excluded" rules in *access*, computed live. Fields per data-model.md: `dsa_statement_of_records.decision_maker_ids`, `dsa_appeal_cases.routed_to`. Someone who reported the content is found through `dsa_notices.reported_post_id` and `dsa_notices.reported_user_id`, by account or confirmed email. Cover each rule, admins included, in spec/lib/dsa/appeals/eligibility_spec.rb
- [X] T048 [US2] Add lib/guardian/dsa_appeal_guardian.rb with see, assign and per-outcome checks from the "Outcome permissions" table in *access*, and include it in lib/guardian.rb. One method supplies both the options offered and the check on deciding. Spec in spec/lib/guardian/dsa_appeal_guardian_spec.rb (depends on T047)
- [X] T049 [US2] Implement `Dsa::Appeals::Router` in lib/dsa/appeals/router.rb: category team, then appeals group, then admins, then nobody. Account decisions start at the appeals group. Call it from app/services/dsa/appeals/submit_appeal.rb. Fields per data-model.md: `dsa_appeal_cases.routed_to`, `dsa_appeal_cases.routed_category_id`. Spec in spec/lib/dsa/appeals/router_spec.rb (depends on T047)
- [X] T050 [US2] Add app/jobs/regular/reroute_dsa_appeals.rb, triggered when group membership, category moderation groups or staff roles change. It also releases a case whose assignee lost access. Spec in spec/jobs/regular/reroute_dsa_appeals_spec.rb (depends on T049)
- [X] T051 [P] [US2] Add app/services/problem_check/dsa_appeal_without_reviewer.rb, showing the reference only, and register it in app/models/problem_check.rb. Text in config/locales/server.en.yml, spec in spec/services/problem_check/dsa_appeal_without_reviewer_spec.rb (depends on T049)

### Handling a case

- [X] T052 [P] [US2] Implement `Assign` and `Release` in app/services/dsa/appeals/assign.rb and app/services/dsa/appeals/release.rb. Reassigning is for admins and the appeals group, and the new assignee must be eligible. Fields per data-model.md: `dsa_appeal_cases.assignee_id`, `dsa_appeal_cases.status`. Specs in spec/services/dsa/appeals/ (depends on T048)
- [X] T053 [P] [US2] Implement `Dsa::Appeals::TeamSignature` in lib/dsa/appeals/team_signature.rb with the site-name fallback in *access*. Field per data-model.md: `dsa_appeal_messages.signature_category_id`. In spec/lib/dsa/appeals/team_signature_spec.rb cover small teams and private categories
- [X] T054 [US2] Implement `Dsa::Appeals::SendTeamReply` in app/services/dsa/appeals/send_team_reply.rb, to one or several sides. Fields per data-model.md: `dsa_appeal_messages.staff_user_id`, `dsa_appeal_messages.broadcast_id`, `dsa_appeal_messages.raw`. Spec in spec/services/dsa/appeals/send_team_reply_spec.rb (depends on T048, T053)
- [X] T055 [P] [US2] Add notification type `dsa_appeal` to app/models/notification.rb and send the events in *messages* "Notifications" from lib/dsa/appeals/notifier.rb. Party events name no acting user, and none go to webhooks. Update frontend/discourse/app/lib/notification-types-manager.js, frontend/discourse/app/lib/notification-types/dsa-appeal.js, frontend/discourse/tests/fixtures/concerns/notification-types.js, spec/requests/api/schemas/json/site_response.json and config/locales/client.en.yml. Specs in spec/lib/dsa/appeals/notifier_spec.rb and frontend/discourse/tests/unit/lib/notification-types/dsa-appeal-test.js
- [X] T056 [P] [US2] Add the staff actions in *messages* "Staff action log" to app/models/user_history.rb after checking that the numbers are free. Add methods to app/services/staff_action_logger.rb and labels to config/locales/client.en.yml, with cases in spec/services/staff_action_logger_spec.rb

### Deciding and applying

- [X] T057 [P] [US2] Add `UserSuspender.shorten` and `UserSilencer.shorten` in app/services/user_suspender.rb and app/services/user_silencer.rb. They hide no posts, sign nobody out, send no message, record no decision and fire no sanction event. They also avoid the shadow-account sign-out callback in app/models/user.rb (R14). Reschedule the suspension-expired job. Cases in spec/services/user_suspender_spec.rb and spec/services/user_silencer_spec.rb
- [X] T058 [P] [US2] Add a `notify: false` option to `Post#hide!` in app/models/post.rb, with a case in spec/models/post_spec.rb
- [X] T059 [US2] Implement `Dsa::Appeals::Decide` in app/services/dsa/appeals/decide.rb. Under the case lock, re-check exclusion, permission and status, then store the outcome, send it to every side and enqueue the application. Fields per data-model.md: `dsa_appeal_cases.outcome`, `dsa_appeal_cases.outcome_reason`, `dsa_appeal_cases.modified_ends_at`, `dsa_appeal_cases.decided_by_id`, `dsa_appeal_cases.application`. Cover two simultaneous decisions, invalid dates and every refused permission in spec/services/dsa/appeals/decide_spec.rb (depends on T048, T053, T055, T056)
- [X] T060 [US2] Implement `Dsa::Appeals::OutcomeApplier` in lib/dsa/appeals/outcome_applier.rb, with one strategy per kind in lib/dsa/appeals/outcome_strategies/ for hidden, removed, silenced, suspended and other. Compare the fingerprint under a row lock, keep any effect that another standing decision also has, and act as the system user. Fields per data-model.md: `dsa_appeal_cases.application`, `dsa_appeal_cases.application_note`, `dsa_appeal_cases.applied_at`, `dsa_appeal_cases.modified_ends_at` (depends on T059, T057, T058)
- [X] T061 [US2] Add app/jobs/regular/apply_dsa_appeal_outcome.rb, which retries with growing delay for 24 hours, then marks the case failed and alerts the team. Add app/jobs/scheduled/dsa_appeals_sweep.rb for lost jobs (every 10 minutes) and hourly re-routing. Field per data-model.md: `dsa_appeal_cases.application_attempts`. Specs in spec/jobs/regular/apply_dsa_appeal_outcome_spec.rb and spec/jobs/scheduled/dsa_appeals_sweep_spec.rb (depends on T060, T050)
- [X] T062 [P] [US2] Implement `RetryOutcome` and `CompleteFollowUp` in app/services/dsa/appeals/retry_outcome.rb and app/services/dsa/appeals/complete_follow_up.rb. Field per data-model.md: `dsa_appeal_cases.application`. Specs in spec/services/dsa/appeals/ (depends on T061)

### Reviewer API and pages

- [X] T063 [US2] Create the reviewer serializers in app/serializers/dsa/reviewer/ and lib/dsa/appeals/timeline.rb, which merges case events with flags, review notes and staff log entries the reviewer may already see. Include every field listed under "Reviewer endpoints" in *http*, but never the access code (depends on T048)
- [X] T064 [US2] Create app/controllers/dsa_appeal_reviews_controller.rb with the list, case, assignee, messages, decision, retry and follow-up actions. The list has filters and preloading, with no N+1 queries. Add the routes to config/routes.rb before `review/:reviewable_id` (depends on T052, T054, T062, T063)
- [X] T065 [US2] Add `can_review_dsa_appeals` to app/serializers/current_user_serializer.rb, frontend/discourse/app/models/user.ts and its type test, and show an **Appeals** tab in frontend/discourse/app/components/reviewable/nav.gjs when it is true. With appeals off the attribute runs no query (depends on T048)
- [X] T066 [US2] Add `review.appeals` routes before `review.show` in frontend/discourse/app/routes/app-route-map.js, with files in frontend/discourse/app/routes/review/appeals/, and the reviewer text in config/locales/client.en.yml (depends on T064)
- [X] T067 [P] [US2] Create the list in frontend/discourse/app/templates/review/appeals/index.gjs with a controller in frontend/discourse/app/controllers/review/appeals/index.js: status, kind and age filters, reference search and the over-14-days marker (depends on T066)
- [X] T068 [P] [US2] Create frontend/discourse/app/components/dsa-appeals/outcome-form.gjs with FormKit. It offers only allowed outcomes, takes an end date for Modify, and warns that every party receives the reason before confirming (depends on T066)
- [X] T069 [P] [US2] Create frontend/discourse/app/components/dsa-appeals/timeline.gjs for the internal history (depends on T066)
- [X] T070 [US2] Create frontend/discourse/app/templates/review/appeals/show.gjs with all conversations, a reply to one or all sides, assignment, side effects and application state. Show the outcome to parties in frontend/discourse/app/components/dsa-appeals/case-page.gjs (depends on T068, T069)
- [X] T071 [P] [US2] Component tests for the outcome form and timeline in frontend/discourse/tests/integration/components/dsa-appeals/ (depends on T070)

### Account lifecycle

- [X] T072 [P] [US2] Apply the "Account lifecycle" table in data-model.md in app/services/user_destroyer.rb, app/services/user_anonymizer.rb and app/services/user_merger.rb, so that an open case can still be decided. Fields per data-model.md: `dsa_statement_of_records.affected_user_id`, `dsa_statement_of_records.decision_maker_ids`, `dsa_statement_of_records.content_snapshot`, `dsa_appeal_parties.user_id`, `dsa_appeal_parties.email`, `dsa_appeal_parties.name`, `dsa_notices.user_id`. Cases in spec/services/user_destroyer_spec.rb, spec/services/user_anonymizer_spec.rb and spec/services/user_merger_spec.rb

**Checkpoint**: Appeals are filed, routed, decided and applied. US1 and US2 together are the first usable product.

---

## Phase 5: User Story 3 - Suspended member appeals (Priority: P1)

**Goal**: A suspended member signs in as usual, reaches only the appeals area, and returns to normal access when the suspension ends.

**Independent Test**: Suspend a member from the review queue, sign in as them and file an appeal. Every other request is refused, including requests made outside the interface.

### Tests for User Story 3

- [X] T073 [P] [US3] Allowlist spec in spec/requests/dsa_appeal_mode_spec.rb. It iterates over all routes, plugins included, and fails for any reachable route outside "Allowed controller actions" in *access*. Also cover 403 for data, redirect for pages, MessageBus, a suspended moderator, impersonation, API keys and the end of eligibility
- [X] T074 [P] [US3] Sign-in specs in spec/requests/session_controller_spec.rb and spec/requests/omniauth_callbacks_controller_spec.rb: password, passkey, email link, login code, DiscourseConnect and OAuth, with second factor and IP checks. Without an appealable decision or open case, the response is today's
- [X] T075 [P] [US3] System spec in spec/system/dsa_appeals/appeal_mode_spec.rb: sign in, appeal, be refused elsewhere, and regain access after an overturn without signing in again

### Implementation for User Story 3

- [X] T076 [US3] Implement `Dsa::AppealMode` in lib/dsa/appeal_mode.rb with `eligible?(user)` and the allowlist, as in *access* "Appeal mode". Spec in spec/lib/dsa/appeal_mode_spec.rb
- [X] T077 [US3] Add `appeal_mode_user` to lib/auth/default_current_user_provider.rb and lib/current_user.rb. `current_user` stays nil. Rotate the token in `refresh_session`, and skip developer-admin promotion, first-admin bootstrap and the logged-in event on sign-in (R9). A provider without the method has no appeal mode. No extra query for members who are not suspended. Cases in spec/lib/auth/default_current_user_provider_spec.rb (depends on T076)
- [X] T078 [US3] Add the gate as the first `before_action` in app/controllers/application_controller.rb, and refuse MessageBus in config/initializers/004-message_bus.rb. Anything not on the allowlist is refused (depends on T077)
- [X] T079 [US3] Let eligible suspended members through every sign-in path in app/controllers/session_controller.rb, app/controllers/users/omniauth_callbacks_controller.rb and lib/auth/result.rb, returning the response under "Changed endpoints" in *http*. Do not perform the DiscourseConnect provider handoff (depends on T078)
- [X] T080 [US3] Accept `appeal_mode_user` as the affected member in app/controllers/dsa_appeals_controller.rb and app/controllers/dsa_my_appeals_controller.rb, and return unread notification markers in My appeals (depends on T078)
- [X] T081 [US3] Switch on the appeal suffix for suspensions. Pass the statement id through app/services/user_suspender.rb and app/jobs/regular/user_email.rb to `account_suspended` in app/mailers/user_notifications.rb. Cases in spec/mailers/user_notifications_spec.rb and spec/services/user_suspender_spec.rb
- [X] T082 [US3] Create app/mailers/dsa_appeal_mailer.rb with `new_reply`, sent by app/jobs/regular/dsa_appeal_emails.rb at most once an hour per party, without message text or access code. In this story it serves suspended members. Fields per data-model.md: `dsa_appeal_parties.last_reply_email_at`, `dsa_appeal_parties.locale`. Text in config/locales/server.en.yml, specs in spec/mailers/dsa_appeal_mailer_spec.rb and spec/jobs/regular/dsa_appeal_emails_spec.rb
- [X] T083 [US3] Add `appealMode` to the boot data in lib/application_layout_preloader.rb, with a case in spec/lib/application_layout_preloader_spec.rb (depends on T077)
- [X] T084 [US3] In appeal mode, show only a small header with the site name, My appeals and Sign out. Change frontend/discourse/app/templates/application.gjs and frontend/discourse/app/controllers/application.js and add frontend/discourse/app/components/dsa-appeals/appeal-mode-header.gjs. Hide sidebar, search, composer and plugin outlets, start no MessageBus client, and follow `redirect_url` after sign-in in the login controller and modal (depends on T083, T079, T080)

**Checkpoint**: All P1 stories work. This is the scope planned for the beta of 8 February 2027.

---

## Phase 6: User Story 4 - Person who reported content contests the result (Priority: P2)

**Goal**: A notice submitter, with or without an account, gets the outcome by email, verifies their address and appeals. Members whose account was deleted use the same way in.

**Independent Test**: Submit a notice without an account, close it with **No action**, open the emailed link, verify, appeal and overturn. The content is back in the review queue.

### Tests for User Story 4

- [X] T085 [P] [US4] Access specs in spec/requests/dsa_appeals_controller_spec.rb: compare complete responses for unknown references and unmatched emails, codes from another case or from the notice form, expiry after 30 days, limits, a login-required site, and an old `DSA-12` reference
- [X] T086 [P] [US4] Request specs in spec/requests/dsa_notice_decisions_controller_spec.rb for the "Notice endpoints" in *http*, including staff who cannot see the notice message and a link changed after the email was sent
- [X] T087 [P] [US4] System spec in spec/system/dsa_appeals/notice_submitter_spec.rb: no action, email, code, appeal, overturn. The author of the reported content is told nothing

### Email verification and access

- [X] T088 [US4] Generate migrations in db/migrate/ for `dsa_appeal_accesses` and `dsa_decision_notices`. Fields per data-model.md: `dsa_appeal_accesses.party_id`, `dsa_appeal_accesses.token_hash`, `dsa_appeal_accesses.expires_at`, `dsa_appeal_accesses.revoked_at`, `dsa_decision_notices.statement_id`, `dsa_decision_notices.notice_id`, `dsa_decision_notices.side_id`, `dsa_decision_notices.linked_by_id`, `dsa_decision_notices.email_due_at`, `dsa_decision_notices.email_sent_at`
- [X] T089 [P] [US4] Create app/models/dsa/appeal_access.rb, storing only a hash of the token, and spec/models/dsa/appeal_access_spec.rb. Fields per data-model.md: `dsa_appeal_accesses.token_hash`, `dsa_appeal_accesses.expires_at`, `dsa_appeal_accesses.revoked_at` (depends on T088)
- [X] T090 [P] [US4] Create app/models/dsa/decision_notice.rb and spec/models/dsa/decision_notice_spec.rb. Fields per data-model.md: `dsa_decision_notices.statement_id`, `dsa_decision_notices.notice_id`, `dsa_decision_notices.email_sent_at` (depends on T088)
- [X] T091 [P] [US4] Implement `Dsa::AppealVerification` in lib/dsa/appeal_verification.rb: own Redis prefix, bound to one case reference, 5 attempts, 30 minutes (R10). Spec in spec/lib/dsa/appeal_verification_spec.rb
- [X] T092 [P] [US4] Add the code-request, code-entry and join limits in *access* "Limits" to lib/dsa/appeal_rate_limiter.rb. Limits per case also count unknown references. Cases in spec/lib/dsa/appeal_rate_limiter_spec.rb
- [X] T093 [US4] Implement `Dsa::Appeals::RequestVerification` in app/services/dsa/appeals/request_verification.rb and the `verification` email in app/mailers/dsa_appeal_mailer.rb. The email goes to any valid address, whether or not the case exists. Input rule per data-model.md: `dsa_appeal_parties.email`. Spec in spec/services/dsa/appeals/request_verification_spec.rb (depends on T091, T092)
- [X] T094 [US4] Implement `Dsa::Appeals::JoinCase` in app/services/dsa/appeals/join_case.rb for notice submitters and deleted accounts; everyone else gets one identical refusal. Implement `EndAccess` in app/services/dsa/appeals/end_access.rb. Fields per data-model.md: `dsa_appeal_parties.role`, `dsa_appeal_parties.locale`, `dsa_statement_of_records.affected_email`, `dsa_appeal_sides.submitter_email`. Specs in spec/services/dsa/appeals/ (depends on T089, T090, T093)
- [X] T095 [US4] Add the entry page, verify-email, join and end-access actions to app/controllers/dsa_appeals_controller.rb and config/routes.rb. Use one encrypted `HttpOnly` cookie per case and re-check the party on every request. Keep the case pages reachable on login-required sites. Filter `access_code` in config/initializers/filter_parameter_logging.rb (depends on T094)
- [X] T096 [US4] Create frontend/discourse/app/components/dsa-appeals/verification.gjs with `DOtp`, and the page frontend/discourse/app/templates/appeals/index.gjs with its route. Read the code from the URL fragment and remove it from the address bar. Explain old notice references. Add **End access on this browser**, which also clears drafts. Text in config/locales/client.en.yml, tests in frontend/discourse/tests/integration/components/dsa-appeals/verification-test.gjs (depends on T095)

### Notices and outcome emails

- [X] T097 [US4] Implement `CloseWithNoAction` in app/services/dsa/notice/close_with_no_action.rb. It records a `no_action` decision about the reported content and writes the staff log. Fields per data-model.md: `dsa_notices.result`, `dsa_statement_of_records.decision_kind`, `dsa_statement_of_records.affected_user_id`, `dsa_statement_of_records.reviewable_id`. Cover URLs that are not posts in spec/services/dsa/notice/close_with_no_action_spec.rb (depends on T090)
- [X] T098 [US4] Link matching open notices to a new decision after commit in app/models/reviewable.rb, creating one side per submitter email (R11). Implement `LinkDecision` in app/services/dsa/notice/link_decision.rb for corrections by staff. Exclude submitters of linked notices in lib/dsa/appeals/eligibility.rb, because staff may link a notice whose URL did not match. Fields per data-model.md: `dsa_decision_notices.side_id`, `dsa_decision_notices.linked_by_id`, `dsa_decision_notices.email_due_at`, `dsa_appeal_sides.submitter_email`. Spec in spec/services/dsa/notice/link_decision_spec.rb (depends on T090)
- [X] T099 [US4] Implement `SendOutcome` in app/services/dsa/notice/send_outcome.rb and the `notice_outcome` email in app/mailers/dsa_appeal_mailer.rb. It is sent one hour after linking by app/jobs/scheduled/dsa_appeals_sweep.rb, or at once by staff, and never twice. Fields per data-model.md: `dsa_decision_notices.email_due_at`, `dsa_decision_notices.email_sent_at`. Specs in spec/services/dsa/notice/send_outcome_spec.rb and spec/mailers/dsa_appeal_mailer_spec.rb (depends on T097, T098)
- [X] T100 [US4] Create app/controllers/dsa_notice_decisions_controller.rb with its routes in config/routes.rb. Add `dsa_notice` for staff to app/serializers/topic_view_serializer.rb, without a query on other topics (depends on T099)
- [X] T101 [US4] Create the staff panel frontend/discourse/app/components/dsa-appeals/notice-panel.gjs with **No action**, the linked decision and **Send now**, and show it on the notice message in frontend/discourse/app/templates/topic.gjs. Test in frontend/discourse/tests/integration/components/dsa-appeals/notice-panel-test.gjs (depends on T100)

### Completing the case for submitters and deleted accounts

- [X] T102 [US4] Extend app/serializers/dsa/party/ for the submitter's side: their own notice, and content and account only where allowed (FR-026). Field per data-model.md: `dsa_notices.submitter_could_read`. Extend spec/requests/dsa_appeals_identity_spec.rb to prove that neither side can detect the other (depends on T094)
- [X] T103 [US4] Add strategies for `no_action` and `account_deleted` in lib/dsa/appeals/outcome_strategies/. The first returns content to the review queue with the appeal in a review note, or reopens the notice if there is no post. The second lifts only the blocks that deletion created. Cases in spec/lib/dsa/appeals/outcome_applier_spec.rb (depends on T097)
- [X] T104 [US4] Add `outcome` and `registration_invited` to app/mailers/dsa_appeal_mailer.rb, and send `new_reply` to parties without an account from app/jobs/regular/dsa_appeal_emails.rb, in each party's stored language. Field per data-model.md: `dsa_appeal_parties.locale`. Cases in spec/mailers/dsa_appeal_mailer_spec.rb (depends on T094)
- [X] T105 [US4] Switch on the appeal suffix for deleted accounts and rejected sign-ups in app/mailers/user_notifications.rb, app/models/concerns/reviewable_action_builder.rb and app/models/reviewable_user.rb. Send after commit with the email and locale captured first. Field per data-model.md: `dsa_statement_of_records.affected_email`. Cases in spec/mailers/user_notifications_spec.rb (depends on T094)
- [X] T106 [US4] Add app/jobs/scheduled/clean_up_dsa_appeals.rb. It clears a deleted account's email once the case can no longer be appealed or is closed, and deletes expired accesses. Fields per data-model.md: `dsa_statement_of_records.affected_email`, `dsa_appeal_accesses.expires_at`. Spec in spec/jobs/scheduled/clean_up_dsa_appeals_spec.rb (depends on T089)

**Checkpoint**: Submitters and members with deleted accounts can appeal without signing in, and no side can detect another.

---

## Phase 7: User Story 5 - Representative acts for a party (Priority: P2)

**Goal**: Someone with a forwarded decision message joins that party's side with their own verified email. The party sees them and can remove them.

**Independent Test**: Join as a representative from a browser with no account and file the appeal. The member sees it and removes the representative, who loses access at once.

- [X] T107 [P] [US5] Request specs in spec/requests/dsa_appeals_representatives_spec.rb: identical refusals for a missing code, a wrong code and an unknown reference (SC-009), a code for another side, and removal between two requests
- [X] T108 [P] [US5] System spec in spec/system/dsa_appeals/representative_spec.rb: open the forwarded link, join, file, and be removed by the member
- [X] T109 [US5] Extend `JoinCase` in app/services/dsa/appeals/join_case.rb to accept an access code and name, compared in constant time, on the side the code belongs to. Notify the represented party. Fields per data-model.md: `dsa_appeal_parties.name`, `dsa_appeal_parties.role`, `dsa_appeal_sides.access_code`. Cases in spec/services/dsa/appeals/join_case_spec.rb
- [X] T110 [P] [US5] Add `representative_joined` to app/mailers/dsa_appeal_mailer.rb for represented parties without an account, with text in config/locales/server.en.yml and a case in spec/mailers/dsa_appeal_mailer_spec.rb
- [X] T111 [US5] Implement `RemoveRepresentative` in app/services/dsa/appeals/remove_representative.rb: in one transaction end their access and replace the code. Representatives cannot remove anyone. Fields per data-model.md: `dsa_appeal_parties.removed_at`, `dsa_appeal_parties.removed_by_party_id`, `dsa_appeal_accesses.revoked_at`, `dsa_appeal_sides.access_code`. Add the route and action to config/routes.rb and app/controllers/dsa_appeals_controller.rb. Spec in spec/services/dsa/appeals/remove_representative_spec.rb (depends on T109)
- [X] T112 [US5] Add the name and access code fields to frontend/discourse/app/components/dsa-appeals/verification.gjs. Create frontend/discourse/app/components/dsa-appeals/representatives.gjs with each name, email and **Remove**, and show the new code after removal. Text in config/locales/client.en.yml, test in frontend/discourse/tests/integration/components/dsa-appeals/representatives-test.gjs (depends on T111)

**Checkpoint**: A forwarded message is enough to act for someone. A reference alone is not.

---

## Phase 8: User Story 6 - Evidence with the right visibility (Priority: P2)

**Goal**: Parties attach files, links and forum posts. Reviewers see what they need, and no party sees content they could not already read.

**Independent Test**: As one party, attach a public post, a restricted post, a deleted post and an address that does not exist. Compare what the party and the reviewer see.

### Tests for User Story 6

- [X] T113 [P] [US6] Visibility specs in spec/requests/dsa_appeals_evidence_spec.rb. For a party, cards for deleted, private, restricted and missing posts differ only in id and `url`. For reviewers, use the "Card visibility" rules in data-model.md. Files are refused to the other side, strangers and signed-out visitors
- [X] T114 [P] [US6] System spec in spec/system/dsa_appeals/evidence_spec.rb: attach a file, an external link and a post, then view them as party and reviewer

### Implementation for User Story 6

- [X] T115 [US6] Generate migrations in db/migrate/ for `dsa_appeal_evidence` and `dsa_appeal_file_contents`. Fields per data-model.md: `dsa_appeal_evidence.side_id`, `dsa_appeal_evidence.message_id`, `dsa_appeal_evidence.added_by_party_id`, `dsa_appeal_evidence.position`, `dsa_appeal_evidence.kind`, `dsa_appeal_evidence.url`, `dsa_appeal_evidence.card`, `dsa_appeal_evidence.readable_by_party_ids`, `dsa_appeal_evidence.readable_by_public`, `dsa_appeal_evidence.filename`, `dsa_appeal_evidence.content_type`, `dsa_appeal_evidence.filesize`, `dsa_appeal_evidence.sha256`, `dsa_appeal_evidence.preview`, `dsa_appeal_evidence.removed_at`, `dsa_appeal_evidence.removed_by_id`, `dsa_appeal_file_contents.evidence_id`, `dsa_appeal_file_contents.data`
- [X] T116 [US6] Create app/models/dsa/appeal_evidence.rb and app/models/dsa/appeal_file_content.rb, with spec/models/dsa/appeal_evidence_spec.rb. File bytes are never loaded in lists. Fields per data-model.md: `dsa_appeal_evidence.kind`, `dsa_appeal_evidence.url`, `dsa_appeal_evidence.filesize`, `dsa_appeal_file_contents.data` (depends on T115)
- [X] T117 [US6] Implement `Dsa::Appeals::EvidenceCard` in lib/dsa/appeals/evidence_card.rb: resolve posts and topics on this site, capture the card, and record who could read it. Accountless parties and suspended staff count as anonymous visitors; other suspended members are judged as if they were not suspended. Fields per data-model.md: `dsa_appeal_evidence.card`, `dsa_appeal_evidence.readable_by_party_ids`, `dsa_appeal_evidence.readable_by_public`. Spec in spec/lib/dsa/appeals/evidence_card_spec.rb (depends on T116)
- [X] T118 [P] [US6] Implement `UploadEvidence` and `DiscardEvidence` in app/services/dsa/appeals/upload_evidence.rb and app/services/dsa/appeals/discard_evidence.rb with the site's file type, size and image metadata rules, the side limits (R8) and the upload rate limit in lib/dsa/appeal_rate_limiter.rb. Fields per data-model.md: `dsa_appeal_evidence.filesize`, `dsa_appeal_evidence.content_type`, `dsa_appeal_evidence.sha256`, `dsa_appeal_evidence.message_id`. Specs in spec/services/dsa/appeals/ (depends on T116)
- [X] T119 [US6] Accept `evidence` in app/services/dsa/appeals/submit_appeal.rb and app/services/dsa/appeals/reply.rb. The server decides whether a URL is a forum post, and a file must belong to the same side and be unused. Fields per data-model.md: `dsa_appeal_evidence.position`, `dsa_appeal_evidence.message_id`, `dsa_appeal_evidence.url`. Extend both service specs (depends on T117, T118)
- [X] T120 [P] [US6] Add app/jobs/regular/preview_dsa_appeal_link.rb, which fetches previews of external links through `Oneboxer`, never for URLs on this site, and stores sanitised HTML. Field per data-model.md: `dsa_appeal_evidence.preview`. Spec in spec/jobs/regular/preview_dsa_appeal_link_spec.rb (depends on T116)
- [X] T121 [P] [US6] Implement `RemoveEvidence` for admins in app/services/dsa/appeals/remove_evidence.rb: delete the content and keep the row as a note. Fields per data-model.md: `dsa_appeal_evidence.removed_at`, `dsa_appeal_evidence.removed_by_id`. Spec in spec/services/dsa/appeals/remove_evidence_spec.rb (depends on T116)
- [X] T122 [US6] Add the file and evidence routes in *http* to app/controllers/dsa_appeals_controller.rb, app/controllers/dsa_appeal_reviews_controller.rb and config/routes.rb with the headers under "File responses". Add evidence to app/serializers/dsa/party/ and app/serializers/dsa/reviewer/, each with its own visibility rule (depends on T119, T121)
- [X] T123 [US6] Delete unsubmitted files after 24 hours in app/jobs/scheduled/clean_up_dsa_appeals.rb. Field per data-model.md: `dsa_appeal_evidence.message_id`. Case in spec/jobs/scheduled/clean_up_dsa_appeals_spec.rb (depends on T116)
- [X] T124 [US6] Create frontend/discourse/app/components/dsa-appeals/evidence-list.gjs and frontend/discourse/app/components/dsa-appeals/evidence-picker.gjs. Use them in message-form.gjs, conversation.gjs and the reviewer page, with **Remove** for admins. Text in config/locales/client.en.yml, tests in frontend/discourse/tests/integration/components/dsa-appeals/evidence-test.gjs (depends on T122)

**Checkpoint**: Evidence works for every party without revealing anything new to them.

---

## Phase 9: User Story 7 - Case file for a party's records (Priority: P3)

**Goal**: A party downloads one offline file with the decision, their conversation, their evidence and the outcome.

**Independent Test**: Download the file as each kind of party and compare it with that party's case page.

- [X] T125 [P] [US7] Specs in spec/lib/dsa/appeals/case_file_spec.rb: no staff, flagger or other-side data, no scripts or remote content whatever the parties wrote, and one file per side. Add the file to spec/requests/dsa_appeals_identity_spec.rb
- [X] T126 [US7] Implement `Dsa::Appeals::CaseFile` in lib/dsa/appeals/case_file.rb and app/views/dsa_appeals/case_file.html.erb, built from the party serializers and party-safe events only. Sanitise again, replace images with file names, and embed `default-src 'none'` (R16). Field per data-model.md: `dsa_appeal_events.kind`. Text in config/locales/server.en.yml
- [X] T127 [US7] Add the `case-file` action as an attachment to app/controllers/dsa_appeals_controller.rb and config/routes.rb, and a **Download case file** button to frontend/discourse/app/components/dsa-appeals/case-page.gjs, with its text in config/locales/client.en.yml (depends on T126)

**Checkpoint**: Parties can keep a complete, safe record of their own side.

---

## Phase 10: User Story 8 - Public register and transparency figures (Priority: P3)

**Goal**: Anyone who can view the site can browse a register without personal data. Admins see figures and export the same rows.

**Independent Test**: With decisions in several states, open the register signed out, filter it, and compare the rows with an admin's CSV.

- [X] T128 [P] [US8] Request specs in spec/requests/dsa_appeals_register_spec.rb and spec/requests/admin/dsa_appeals_controller_spec.rb: exactly the fields in *http*, filters, the switch, a login-required site, moderators refused the export, equal rows in both, and escaped formula cells
- [X] T129 [US8] Implement `Dsa::Appeals::RegisterQuery` in lib/dsa/appeals/register_query.rb as the only source for the page, the CSV and the figures. Exclude chat decisions. Fields per data-model.md: `dsa_statement_of_records.decision_kind`, `dsa_appeal_cases.outcome`. Spec in spec/lib/dsa/appeals/register_query_spec.rb
- [X] T130 [US8] Add the `register` action to app/controllers/dsa_appeals_controller.rb and config/routes.rb. Unlike the case pages, it follows the site's login requirement (depends on T129)
- [X] T131 [US8] Create frontend/discourse/app/routes/appeals/register.js and frontend/discourse/app/templates/appeals/register.gjs with `DResponsiveTable`, year and outcome filters and paging. Text in config/locales/client.en.yml, system spec in spec/system/dsa_appeals/register_spec.rb (depends on T130)
- [X] T132 [P] [US8] Create app/controllers/admin/dsa_appeals_controller.rb with the CSV export for admins only, and its route in config/routes.rb (depends on T129)
- [X] T133 [P] [US8] Create app/services/admin_dashboard_appeals.rb with appeals filed, percentage overturned and median days to decision by kind. Add the section to app/services/admin_dashboard_section_configuration.rb, app/services/admin_dashboard_section_loader.rb and app/controllers/admin/dashboard_controller.rb, only while appeals are on. Spec in spec/services/admin_dashboard_appeals_spec.rb (depends on T129)
- [X] T134 [US8] Create frontend/discourse/admin/components/dashboard/appeals.gjs with the figures and an export link, and register it in frontend/discourse/admin/lib/admin-dashboard-sections.js and frontend/discourse/admin/components/redesigned-admin-dashboard.gjs. Text in config/locales/client.en.yml, test in frontend/discourse/tests/integration/components/dsa-appeals/dashboard-test.gjs (depends on T133, T132)

**Checkpoint**: All eight stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T135 [P] Add app/services/problem_check/dsa_appeals_suggested.rb (FR-068) and register it in app/models/problem_check.rb. Text in config/locales/server.en.yml, spec in spec/services/problem_check/dsa_appeals_suggested_spec.rb
- [X] T136 [P] Write docs/developer-guides/docs/03-code-internals/34-moderation-appeals.md: capturing decisions, `dsa_decision_subject` for plugins, the appeal mode allowlist, and custom user providers having no appeal mode. Add it to docs/developer-guides/docs/03-code-internals/index.md if that page lists guides
- [X] T137 Complete spec/requests/dsa_appeals_identity_spec.rb over everything a party can receive: all JSON and HTML, each email, notifications and the case file, for each kind of party (SC-007)
- [X] T138 Add spec/requests/dsa_appeals_disabled_spec.rb: with appeals off every route returns 404, messages carry the fallback line and suspended sign-in is unchanged. Switching back on resumes open cases (FR-066)
- [X] T139 Check query counts for the reviewer list, case page, My appeals and register with several cases, in spec/requests/dsa_appeals_query_count_spec.rb. Confirm no added queries for signed-in members who are not suspended
- [X] T140 [P] Check keyboard use, focus, labels and narrow screens on every new page, in light and dark mode, and fix problems in app/assets/stylesheets/common/base/dsa-appeals.scss and frontend/discourse/app/components/dsa-appeals/
- [X] T141 Run the reviewable specs of the plugins that record statements with `LOAD_PLUGINS=1`: plugins/chat, plugins/discourse-ai, plugins/discourse-post-voting and plugins/live
- [X] T142 Run `bin/lint --fix` on the changed files and `pnpm lint:types` from the repository root
- [X] T143 Run every automated check and all nine scenarios in specs/001-moderation-appeals/quickstart.md, and fix what fails (depends on all tasks above)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─┬─▶ US3
                                     ├─▶ US4 ─┬─▶ US5
                                     │        └─▶ US6 ─▶ US7
                                     └─▶ US8
                                                 all ─▶ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | Appeals refer to a captured decision |
| US2 | US1 | There must be a case to decide |
| US3 | US1, US2 | Reuses the case pages; its test overturns a suspension |
| US4 | US1, US2, and T082 from US3 | Adds emails to the mailer created there. If US4 goes first, move that task into it |
| US5 | US4 | Representatives join through email verification |
| US6 | US1, US2, US4 | Visibility rules cover accountless parties, and it extends the cleanup job T106 |
| US7 | US1, US2, US6 | The file lists evidence |
| US8 | US1, US2 | "No action" rows appear once US4 is done |

### Within each story

- Write the tests first and see them fail. Then: migrations, models, services, controllers, client.
- Each phase can be merged on its own and stays inactive until the setting is on.

### Shared files

Several stories change these, so never edit one in two tasks at the same time, even when both are marked [P]: config/routes.rb, config/locales/server.en.yml, config/locales/client.en.yml, app/controllers/dsa_appeals_controller.rb, app/mailers/dsa_appeal_mailer.rb and frontend/discourse/app/routes/app-route-map.js.

---

## Parallel Examples

These groups can run together once the tasks they depend on are done.

| Phase | Together |
|---|---|
| Foundational | T009, T010, T011 |
| US1 | T023, T024, T025, T026, T027; later T039, T040, T041 |
| US2 | T053, T057, T058, T056; later T067, T068, T069 |
| US3 | T073, T074, T075; T081 beside T076 |
| US4 | T089, T090, T091, T092 |
| US5 | T107, T108, T110 |
| US6 | T118, T120, T121 |
| US7 | T125 beside T126 |
| US8 | T132, T133 |

Example for User Story 1:

```bash
Task: "Create app/models/dsa/appeal_side.rb"
Task: "Create app/models/dsa/appeal_party.rb"
Task: "Create app/models/dsa/appeal_case.rb"
Task: "Create app/models/dsa/appeal_message.rb"
Task: "Create app/models/dsa/appeal_event.rb"
```

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational, and ship them early.
2. Complete US1 and US2. US1 alone lets members file, but nobody can decide, so validate them together with quickstart scenarios 1, 2 and 4.
3. Complete US3 and validate with scenario 3. US1 to US3 are the beta scope.

### Incremental delivery

| Step | Adds | Quickstart scenarios |
|---|---|---|
| 1 | US1 + US2 | 1, 2, 4 |
| 2 | US3 (beta) | 3 |
| 3 | US4 | 5 |
| 4 | US5 | 6 |
| 5 | US6 | 7 |
| 6 | US7, US8 | 8 |
| 7 | Polish (GA) | 9, then all |

### Before starting

- Departures D1 to D8 in spec.md need product sign-off before US1. D2 and D6 are costly to reverse.
- Review the files under "Changes to existing behaviour" in plan.md most closely. They carry the regression risk.
