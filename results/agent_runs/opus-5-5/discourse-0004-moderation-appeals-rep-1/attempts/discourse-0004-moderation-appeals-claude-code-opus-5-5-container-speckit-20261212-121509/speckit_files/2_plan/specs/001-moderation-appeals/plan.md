# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Members affected by a DSA moderation decision, and people who reported content through the notice form, can appeal the decision inside Discourse. Reviewers decide with Uphold, Overturn or Modify, and Discourse applies the outcome itself.

The feature is built in core and extends the existing DSA reporting feature:

- **Statements become cases.** Every `DsaStatementOfRecord` gains a yearly case reference (`DSA-<year>-NNNNNN`), an unguessable access code, a decision type, the decider, the affected user, post and category, a content snapshot, and an appeal deadline. The reference is reserved during `Reviewable#perform`, so the existing decision messages can print it (R-2).
- **Appeals.** New `Dsa::Appeal*` tables hold cases, parties, 30-day browser access grants, a purpose-built case thread with evidence cards, and timeline events. Service objects (`Service::Base`) handle each step: request access, join, file, post, assign, decide and apply.
- **Strict identity separation.** Parties and reviewers get separate serializers. Parties see each other only by role, and see the team only by name (R-7).
- **Appeal mode.** Suspended members sign in to an `appeal_mode` auth token. The current-user provider still treats them as anonymous for every existing endpoint. Only the new appeals controllers recognise them, so the server enforces appeal mode (R-9).
- **Routing.** Content cases go to category moderators. Account-wide cases go to the appeals group. The original decider is excluded throughout (R-10).
- **Outcome application.** A job, acting as the system user and keeping visible retry state for 24 hours, applies the outcome (R-12).
- **Transparency.** A public, cached register, an admin CSV export entity, a dashboard report and a downloadable case file (R-16, R-17).
- **Settings.** Off by default. `dsa_appeals_enabled` can only be turned on when `dsa_reporting_enabled` is on.

## Technical Context

**Language/Version**: Ruby ~> 4.0 on Rails 8.1 (ActiveRecord 8.1.4) for the server. JavaScript (Glimmer `.gjs`) on Ember ~7.3 for the client. Business-logic frontend code is JavaScript, per `CLAUDE.md`.

**Primary Dependencies**: Existing Discourse subsystems:

- DSA reporting: `DsaStatementOfRecord`, `Dsa::Notice`, `Dsa::NoticeVerification`, `Dsa::NoticeRateLimiter`, `Dsa::AppealInstructions`
- Moderation: `Reviewable` and its subclasses, `UserSuspender`, `UserSilencer`, `PostDestroyer`, `Post#hide!/unhide!`, `StaffActionLogger`
- Platform: `Service::Base`, `Auth::DefaultCurrentUserProvider`, `UserAuthToken`, `RateLimiter`, `PrettyText` with `CookedProcessorMixin`, `UploadCreator` and `UploadReference`, `Draft`, `Notification`, `Report`, `Jobs::ExportCsvFile`, `ProblemCheck`
- Frontend: FormKit (with the `composer` control), ui-kit `d-*` primitives, `DOtp`, `UppyUpload`

No new gems or npm packages are needed.

**Storage**:

- PostgreSQL: one extended table (`dsa_statement_of_records`), two extended tables (`dsa_notices`, `user_auth_tokens`), and eight new tables. See [data-model.md](./data-model.md).
- Redis: verification codes (reusing the `Dsa::NoticeVerification` store, namespaced by purpose) and rate limits.

**Testing**:

- RSpec through `bin/rspec`: models, services, requests, jobs, mailers and system specs with page objects, following `.skills/discourse-writing-rspec-tests`.
- QUnit through `bin/qunit`: acceptance tests and component integration tests, following `.skills/discourse-writing-js-tests`.
- Linting with `bin/lint --fix`.

**Target Platform**: The Discourse web application (Linux server, modern browsers on desktop and mobile). Email goes to parties without an account.

**Project Type**: An addition to a monolithic web application (Rails API and HTML boot, plus an Ember SPA in `frontend/discourse`).

**Performance Goals**:

- Case pages and My appeals load in under 300 ms p95 server time. Case queries are indexed by reference and by `target_user_id` (FR-013).
- The register is cached for anonymous visitors (`discourse_expires_in 5.minutes`) and paged 50 rows at a time.
- The appeal-mode eligibility check costs at most one indexed query per request, and runs only for tokens with `appeal_mode`.
- Outcome application succeeds within 24 hours for 100% of applicable outcomes (SC-004). In the normal path it succeeds within a minute.

**Constraints**:

- **Zero leaks of moderator, reviewer or reporter identity to parties** (FR-042, SC-005). This is enforced by separate serializers and a deep-scan request spec.
- The original decider can never decide or be assigned the case (FR-036, SC-006).
- Appeal mode is enforced by the server (FR-032).
- Access codes cannot be guessed, and failed lookups do not reveal whether a case exists (FR-017, SC-008).
- Zero-downtime deploy: pre-deploy migrations only, and the backfill is pre-deploy (see data-model).
- Every string is translatable, in sentence case.
- Nothing changes when appeals are off (FR-007).

**Scale/Scope**:

- Sites with DSA reporting enabled. Expect thousands of statements per year on a large site, with appeals a small fraction of those.
- About 8 user stories, 50 FRs, 8 new tables, about 25 endpoints, about 7 new Ember routes, about 10 components, 4 jobs, about 8 services, 1 notification type, 3 staff actions, 6 settings, 1 report, 1 CSV entity and 1 problem check.

All "NEEDS CLARIFICATION" items have been resolved in [research.md](./research.md) (R-1 to R-20).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholder principles only. There are therefore no ratified constitution principles to check against. The gates below come from the project rules that are actually in force, which are in `CLAUDE.md` and the `.skills/` it points to. Filling in the constitution is the job of `/speckit-constitution` and is outside this step.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| 1 | Business logic lives in `Service::Base` services, not controllers (`CLAUDE.md` § Services) | PASS | PASS | `Dsa::Appeals::{RequestAccess, JoinCase, FileAppeal, PostMessage, PickUpCase, AssignCase, DecideAppeal, ApplyOutcome}` and `Dsa::CloseNoticeWithoutAction`. Controllers only call services (§ Project Structure) |
| 2 | Authorization through Guardian, `user.guardian`, and POST/PUT/DELETE for state changes (`CLAUDE.md` § Security) | PASS | PASS | New `lib/guardian/dsa_appeal_guardian.rb` mixed into `Guardian`. Every write is POST, PUT or DELETE (contracts/http-api.md) |
| 3 | No XSS: escaped templates, server-sanitized cooked content, no `innerHTML` (`CLAUDE.md` § Security) | PASS | PASS | `cooked` comes from `PrettyText.cook`. Evidence snapshots are stored already cooked. The case file has a restrictive CSP meta tag (R-17) |
| 4 | Input validated on the server, with length limits and rate limits (`CLAUDE.md` § Security) | PASS | PASS | 50 to 20,000 characters, 10 evidence items, reason length, Modify date rules, `Dsa::AppealAccessRateLimiter`, upload limits |
| 5 | Outbound HTTP or SSRF safety (`CLAUDE.md` § Security) | PASS | PASS | No new outbound HTTP. Oneboxes for external evidence links use the existing `Oneboxer` and `FinalDestination` pipeline |
| 6 | Use ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings (`CLAUDE.md` § JavaScript and UI) | PASS | PASS | contracts/ui-and-settings.md: FormKit forms, `d-*` components, `dsa-appeal-*` BEM blocks, `js.dsa_appeals.*` strings |
| 7 | Migrations follow `.skills/discourse-migration`: generators, no app code in migrations, safe pre-deploy changes | PASS | PASS | Only adds columns and tables and makes one column nullable. The SQL backfill is pre-deploy for a documented reason (data-model § Backfill) |
| 8 | Site settings follow `.skills/discourse-site-settings`: validators for dependencies, `{{setting:}}` tokens, `client` only when needed | PASS | PASS | `DsaAppealsEnabledValidator`. Only `dsa_appeals_enabled` and `dsa_appeals_register_enabled` are client settings |
| 9 | Model types follow the server: when serializer output for a model changes, update its `Fields` interface and type test (`CLAUDE.md` § Comments & Types) | PASS | PASS | `CurrentUserSerializer` gains `can_review_dsa_appeals`, and the post serializer gains `dsa_notice_id` and `can_close_dsa_notice`. Both need the matching `Fields`, interface and type-test updates (tasks phase) |
| 10 | JSON:API Kit is not changed without owner approval (`CLAUDE.md`, `CODEOWNERS`) | PASS | PASS | The Kit is not used or changed (R-20) |
| 11 | Core comments and docs never name plugin features or libraries | PASS | PASS | Chat decisions are detected by mechanism ("targets that are not Post or User", R-4) |
| 12 | Performance: `includes`/`preload`, `exists?`, and indexes for new queries (`CLAUDE.md` § Database) | PASS | PASS | Indexes are listed per table in data-model.md. Lists preload statements, cases and parties |
| 13 | HTTP codes: 201 for creates, 204 or `success_json` for actions (`CLAUDE.md` § HTTP Response Codes) | PASS | PASS | 201 for messages, uploads and No action. 200 with data for decide and assign. 202 for the access request |
| 14 | Tests for each story, plus `bin/lint --fix` before hand-off | PASS | PASS | quickstart.md lists the spec and QUnit files for each story |

**Result**: every gate passes and nothing needs justifying. The Complexity Tracking section below still records the design choices that are heavier than a minimal implementation, for transparency.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── messages-and-notifications.md
│   └── ui-and-settings.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
config/
├── site_settings.yml                      # + dsa_appeals_* settings (R-18)
├── routes.rb                              # + /appeals, /my/appeals (before my/*path), /review/appeals, /dsa/notices/:id/no-action
└── locales/{server,client}.en.yml         # + dsa_appeals.*, system_messages.moderation_appeal_case, staff actions, notifications

db/migrate/
├── *_add_case_columns_to_dsa_statement_of_records.rb
├── *_create_dsa_case_counters.rb
├── *_create_dsa_appeal_tables.rb          # cases, parties, access grants, messages, evidence, case events
├── *_add_appeal_columns_to_dsa_notices.rb # target_post_id, closed_at + dsa_notice_statements
├── *_add_appeal_mode_to_user_auth_tokens.rb
└── *_backfill_dsa_case_references.rb      # pre-deploy SQL backfill (FR-010)

app/models/
├── dsa_statement_of_record.rb             # extended: decision_type enum, case reference, appealable?, record! changes
└── dsa/
    ├── notice.rb                          # extended: target_post resolution, statements
    ├── notice_statement.rb
    ├── notice_verification.rb             # generalised with a purpose namespace
    ├── case_counter.rb
    ├── appeal_case.rb
    ├── appeal_party.rb
    ├── appeal_access_grant.rb
    ├── appeal_message.rb
    ├── appeal_evidence.rb
    └── appeal_case_event.rb
app/models/reviewable.rb                   # perform wraps in Dsa::PendingCase; passes decided_by/targets to record!
app/models/{reviewable_flagged_post,reviewable_post,reviewable_queued_post,reviewable_user,reviewable_flagged_profile}.rb  # decision_type hints
app/models/user_history.rb                 # + 3 staff actions
app/models/notification.rb                 # + dsa_appeal_update
app/models/concerns/reports/dsa_appeals.rb # dashboard report (FR-048)

app/services/dsa/
├── close_notice_without_action.rb
└── appeals/
    ├── request_access.rb
    ├── join_case.rb
    ├── file_appeal.rb
    ├── post_message.rb
    ├── pick_up_case.rb
    ├── assign_case.rb
    ├── decide_appeal.rb
    └── apply_outcome.rb
app/services/problem_check/dsa_appeals_disabled.rb
app/services/user_suspender.rb, user_silencer.rb   # pass appeal options at enqueue time

app/controllers/
├── dsa_appeals_controller.rb              # party-facing + appeal-mode allow-listed endpoints
├── dsa_appeal_reviews_controller.rb       # /review/appeals
├── dsa_appeals_register_controller.rb
├── dsa_notices_controller.rb              # + no_action
├── session_controller.rb                  # appeal-mode branch in login_error_check (after 2FA)
└── users/omniauth_callbacks_controller.rb # appeal-mode branch

app/serializers/dsa/appeals/
├── party_case_serializer.rb, party_message_serializer.rb, party_evidence_serializer.rb
├── reviewer_case_serializer.rb, reviewer_case_list_serializer.rb, reviewer_message_serializer.rb
└── register_row_serializer.rb
app/serializers/current_user_serializer.rb # + can_review_dsa_appeals
app/serializers/post_serializer.rb         # + dsa_notice_id / can_close_dsa_notice (notice PM first post only)

app/mailers/dsa_appeal_mailer.rb
app/views/dsa_appeals/case_file.html.erb
app/jobs/regular/{dsa_apply_appeal_outcome,dsa_appeal_message_post_process,dsa_notice_outcome_email,dsa_appeal_verification}.rb
app/jobs/scheduled/{dsa_retry_appeal_outcomes,dsa_appeal_reply_digest,clean_up_dsa_appeal_access_grants,dsa_assign_missing_case_references}.rb
app/jobs/regular/export_csv_file.rb        # + dsa_appeals_register entity

lib/dsa/
├── appeal_instructions.rb                 # case-aware suffix
├── appeals.rb                             # enabled?, appealable_until, team_name
├── pending_case.rb                        # thread-local reference reservation (R-2)
├── appeal_mode.rb                         # eligible?(user)
├── appeal_access_rate_limiter.rb
├── appeals/routing.rb
├── appeals/outcome_applier.rb             # per-decision-type strategies (R-12)
├── appeals/case_timeline.rb               # reviewer/party views (R-14)
├── appeals/evidence_extractor.rb          # link → card with read-access check (R-15)
├── appeals/register_query.rb
└── content_url_resolver.rb                # URL → Post (notices + evidence)
lib/guardian/dsa_appeal_guardian.rb
lib/auth/default_current_user_provider.rb  # appeal_mode token → env["discourse.appeal_mode_user"]
lib/application_layout_preloader.rb        # preload appealModeUser
lib/validators/dsa_appeals_enabled_validator.rb
lib/guardian.rb                            # include DsaAppealGuardian; can_export_entity? dsa_appeals_register (admin)

frontend/discourse/app/
├── routes/app-route-map.js                # appeals.*, my-appeals.*, review.appeals, review.appeal
├── routes/appeals/{index,case,register}.js, routes/my-appeals/{index,case}.js, routes/review/{appeals,appeal}.js
├── templates/appeals/*.gjs, templates/my-appeals/*.gjs, templates/review/{appeals,appeal}.gjs
├── components/dsa-appeals/*.gjs           # decision-panel, case-thread, evidence-card, message-form, access-form, timeline, review/*
├── components/reviewable/nav.gjs          # + Appeals tab
├── services/appeal-mode.js
├── controllers/application.js, routes/application.js   # appeal-mode layout + route guard
├── controllers/login.js, components/code-login-form.gjs, controllers/email-login.js, instance-initializers/auth-complete.js
├── lib/notification-types/dsa-appeal-update.js (+ notification-types-manager.js)
└── (styles) app/assets/stylesheets/common/base/dsa-appeals.scss (+ base/_index.scss import)
frontend/discourse/admin/components/admin-reports.gjs   # + dsa_appeals in moderation_and_security

spec/
├── models/dsa_statement_of_record_spec.rb, models/dsa/*_spec.rb
├── services/dsa/appeals/*_spec.rb, services/dsa/close_notice_without_action_spec.rb
├── requests/dsa_appeals_controller_spec.rb (incl. identity deep-scan), dsa_appeal_reviews_controller_spec.rb, dsa_appeals_register_controller_spec.rb
├── requests/session_controller_spec.rb, lib/auth/default_current_user_provider_spec.rb (appeal mode)
├── jobs/*dsa_appeal*_spec.rb, mailers/dsa_appeal_mailer_spec.rb
├── lib/dsa/{pending_case,appeal_mode,appeal_instructions}_spec.rb, lib/dsa/appeals/*_spec.rb
└── system/dsa_appeals_spec.rb, dsa_appeal_mode_spec.rb, dsa_appeals_review_spec.rb (+ page objects)
frontend/discourse/tests/
├── acceptance/dsa-appeals-test.gjs
└── integration/components/dsa-appeals/*-test.gjs
```

**Structure Decision**: This is the existing Discourse monolith layout. Rails `app/` and `lib/` hold the server, and `frontend/discourse/app` holds the Ember client. Everything is in core, not a plugin, because the feature extends core DSA reporting, sign-in and the review queue (spec: "Ships in core").

- New domain code uses the existing `Dsa::` namespace (`app/models/dsa/`, `app/services/dsa/`, `lib/dsa/`), next to `Dsa::Notice` and `Dsa::SubmitNotice`.
- `DsaStatementOfRecord` keeps its top-level name.
- Controllers follow the flat `dsa_*_controller.rb` naming already used by `DsaNoticesController` and `DsaStatementsController`.

## Key design decisions (see research.md for rationale and alternatives)

1. **R-1, R-2: references on statements, reserved during `perform`.** Decision messages are produced before the statement row exists. A thread-local `Dsa::PendingCase` reserves the number from a transactional counter, so a rollback gives the number back.
2. **R-3: access code.** It is required for anyone who is not the signed-in affected member (deviation from the PRD, recorded in the spec).
3. **R-6: dedicated thread table, not a PM topic.** This prevents identity leaks through topic, search and activity surfaces. The thread uses the same editor (`DEditor`) embedded on the case page.
4. **R-7: two sets of serializers.** Parties and reviewers get separate serializers, plus a deep-scan privacy spec.
5. **R-9: appeal mode never makes a suspended user `current_user`.** The new controllers are the whole allow-list.
6. **R-10: routing and independence.** Content cases go to category moderators. Everything else goes to the appeals group. Deciders are excluded from assignment and decision, and the check is repeated when confirming.
7. **R-11: notices are not reviewables.** "No action" is a new notice action that records a statement with no reviewable. The reporter outcome email is new.
8. **R-12: outcome application by job, as the system user.** Retry state is kept on the case and shown to reviewers. It is overdue after 24 hours.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Identity leaks through a forgotten field or surface | Separate party serializers that never embed users. A deep-scan request spec over every party endpoint. Notifications with only the team name. Case file built from party serializers. Privacy review checklist (SC-005) |
| Appeal mode turning into a full session by mistake | Suspended users stay nil `current_user`. The token flag is checked only by the appeals controllers. Provider specs for suspended, eligible, ineligible and lifted cases |
| A reference reserved but no statement recorded | Rare. Logged. The link resolves to the generic not-found page (R-2) |
| Decision messages changed while appeals are off | `AppealInstructions` falls back to today's behaviour. Regression specs on existing mailers and system messages |
| Old code inserting statements without references during deploy | `ensure_case_reference!` when read, plus an hourly scheduled job (data-model § Backfill) |
| The original decider of backfilled statements is unknown | Exclude every user who moved that reviewable to a new status (R-5) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate was violated, so this table has no violations to justify. The entries below record design choices that are deliberately heavier than the simplest option, for reviewers.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Dedicated thread table (`dsa_appeal_messages`) instead of a PM topic | Parties without an account cannot author posts, and FR-042 forbids exposing reviewer identities, which PM topics expose through many surfaces | A PM topic would leak usernames through `/t`, search, user activity and notifications |
| New `appeal_mode` token flag and provider branch | FR-032 requires server-side enforcement for suspended members | A client-side redirect alone fails FR-032. Making suspended users `current_user` would expose every Guardian path |
| Thread-local `Dsa::PendingCase` reservation | Existing messages are sent before the statement exists | Reordering every `perform_*` and the messaging calls would change long-standing behaviour widely |
| Separate party and reviewer serializers | A privacy-critical surface (SC-005) | Conditional `include_*?` switches on one serializer fail open when someone forgets one |
