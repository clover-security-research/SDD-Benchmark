# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn every recorded DSA statement of reasons into an appealable **case** with a per-year reference (`DSA-<year>-<6 digits>`), and add an in-product complaint-handling flow (DSA Art. 20): affected members, notice submitters and representatives open the case, file an appeal with evidence and talk to the moderation team in one case thread; eligible reviewers (never the decision-maker, a party or a flagger) uphold, overturn or modify, and Discourse applies the outcome, scoped to the restriction the decision created. Suspended members can appeal through a restricted **appeal mode**. A public register, admin CSV and dashboard report support transparency reporting.

Technical approach (details in [research.md](./research.md)):

- **Decision = existing `dsa_statement_of_records`**, extended with reference, decision type, actor, targets, category at decision time, appeal window, access-code digest and restriction snapshot; references come from a gap-free per-year counter row locked in the decision transaction (R2–R5).
- **Decision messages** get the reference, deadline, access code and link through a block-scoped `Dsa::DecisionContext` opened in `Reviewable#perform` before the action runs, so all existing message paths keep working (R4).
- **Case thread is a dedicated model** (`dsa_appeal_messages`), not a PM topic, so reviewer/reporter identities cannot leak through existing post/topic surfaces; all party output goes through one author presenter (R10, R15).
- **Accountless access** requires the case access code *and* a verified email; grants are DB-backed 30-day cookie grants, revocable immediately (R6–R9).
- **Appeal mode is a separate restricted session**: `current_user` stays `nil`, a deny-by-default allow-list in `ApplicationController` refuses everything except the member's own cases (R12).
- **Outcomes** are applied by a retried job as the system user on the deciding reviewer's recorded authority, only if the current restriction is the one snapshotted at decision time (R17).
- **Transparency**: one `RegisterQuery` feeds the public register, CSV export and dashboard (R20).

## Technical Context

**Language/Version**: Ruby ~> 4.0 on Rails (ActiveRecord 8.1); JavaScript/Glimmer (`.gjs`) on Ember ~7.3 for business-logic UI; SQL (PostgreSQL) for migrations/backfill

**Primary Dependencies**: Existing Discourse core only – `Service::Base`, `Guardian`, `Reviewable`, `DsaStatementOfRecord`, `Dsa::Notice` + verification, `UserSuspender`/`UserSilencer`, `PostDestroyer`, `UploadCreator`/`UploadReference`, `PrettyText`, `MessageBus`, Sidekiq `Jobs`, `ProblemCheck`, `Reports`, `Jobs::ExportCsvFile`; frontend FormKit (`composer` control → `DEditor`), ui-kit `d-*` primitives, DModal. No new gems or npm packages. JSON:API Kit not used or changed.

**Storage**: PostgreSQL (3 extended tables, 9 new tables – see [data-model.md](./data-model.md)); Redis for email verification codes and rate limits; existing upload store (local/S3) for evidence

**Testing**: RSpec (`bin/rspec`: models, services, requests, jobs, system specs with page objects), QUnit (`bin/qunit`: component/acceptance), `bin/lint`

**Target Platform**: Discourse web application (Linux server; desktop and mobile browsers)

**Project Type**: Web application – Rails monolith with Ember frontend in `frontend/discourse`

**Performance Goals**: Case page and My appeals ≤ 3 queries per collection (no N+1, `includes`/`preload`); register page served from 5-min cache, < 200 ms p95 uncached on 1M decisions/year (indexed by `reference_year`, `decision_type`); reference allocation adds one row lock held only until commit; outcome applied within minutes, guaranteed or flagged within 24 h (SC-005)

**Constraints**: Zero reviewer/moderator/flagger identity in any party-delivered output (FR-021, SC-006); appeal mode deny-by-default server-side (FR-030, SC-007); access never granted by reference alone (FR-011); all strings translatable, sentence case; no change to suspended-user behaviour when appeals are disabled; feature off by default

**Scale/Scope**: Up to ~10⁶ decisions/year per site (7-digit references supported), thousands of cases; 8 user stories, 54 FRs; ~6 Ember routes, ~15 components/modals, ~6 controllers, ~12 services, ~5 jobs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding guidance (`CLAUDE.md` and the skills it mandates).

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Business logic in `Service::Base` services, not controllers (CLAUDE.md "Services") | PASS – planned | PASS – `Dsa::Appeals::{FileAppeal, PostMessage, JoinCase, Decide, ApplyOutcome, Reassign, PickUp, RemoveParty, RotateAccessCode, CaptureEvidence}`, `Dsa::CloseNoticeWithNoAction`, `Dsa::AppealMode::StartSession` |
| G2 | Authorization via Guardian; `user.guardian`; POST/PUT/DELETE for state changes; CSRF (CLAUDE.md "Security") | PASS | PASS – `lib/guardian/dsa_appeal_guardian.rb` for reviewers; `Dsa::AppealGuardian` for non-`User` actors (accountless/appeal mode) because `Guardian` is user-based; all mutations non-GET with CSRF |
| G3 | XSS: escaped output, sanitized cooked HTML (CLAUDE.md "Security") | PASS | PASS – messages and snapshots cooked by `PrettyText` sanitizer; case file ERB escapes everything except sanitised cooked HTML |
| G4 | Input validation server-side, length limits, rate limits (CLAUDE.md "Security", FR-054) | PASS | PASS – contracts in services; `Dsa::AppealRateLimiter` |
| G5 | Migrations follow `.skills/discourse-migration` | PASS – planned | PASS – schema in `db/migrate`, backfill in `db/post_migrate`, nullable change on `reviewable_id` |
| G6 | Site settings follow `.skills/discourse-site-settings` | PASS | PASS – 6 settings, area `experimental` |
| G7 | UI from ui-kit primitives, FormKit forms, BEM CSS, no empty backing classes, frontend conventions skill (CLAUDE.md "JavaScript and UI") | PASS | PASS – see [contracts/messages-and-ui.md](./contracts/messages-and-ui.md) |
| G8 | Translatable, sentence-case strings with placeholders | PASS | PASS |
| G9 | Serializer changes update model `Fields` interface + type test (CLAUDE.md "Comments & Types") | PASS | PASS – `CurrentUserSerializer#can_see_dsa_appeals_queue`, `TopicViewSerializer#dsa_notice` |
| G10 | HTTP response codes (204/200/201 rules) | PASS | PASS – contracts follow them |
| G11 | JSON:API Kit untouched without owner approval | PASS | PASS – not used |
| G12 | Core comments do not name plugins/libraries | PASS | PASS |
| G13 | Tests with RSpec/QUnit skills; `bin/lint --fix` before hand-off | PASS | PASS – quickstart lists suites |
| G14 | DB performance: `includes`/`preload`, `find_each`, `exists?`, indexes | PASS | PASS – indexes in data model |

No violations → Complexity Tracking lists only notable design trade-offs for reviewers.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── party-endpoints.md
│   ├── reviewer-admin-endpoints.md
│   ├── public-register.md
│   └── messages-and-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
db/
├── migrate/
│   ├── <ts>_add_appeal_columns_to_dsa_statement_of_records.rb   # reference, decision_type, targets, snapshot cols; reviewable_id nullable
│   ├── <ts>_create_dsa_reference_counters.rb
│   ├── <ts>_create_dsa_decision_snapshots.rb
│   ├── <ts>_add_outcome_columns_to_dsa_notices.rb
│   ├── <ts>_create_dsa_appeal_cases.rb
│   ├── <ts>_create_dsa_appeal_parties_and_access_grants.rb
│   ├── <ts>_create_dsa_appeal_sessions.rb
│   └── <ts>_create_dsa_appeal_messages_evidence_events_notes.rb
└── post_migrate/
    └── <ts>_backfill_dsa_statement_references.rb                 # FR-005

app/
├── models/
│   ├── dsa_statement_of_record.rb            # + reference, decision_type, deadline, associations
│   ├── reviewable.rb                         # open Dsa::DecisionContext in #perform; dsa_decision_type hook
│   ├── reviewable_{flagged_post,post,queued_post,user,flagged_profile}.rb  # decision type + restriction snapshot
│   ├── user_history.rb / notification.rb     # new enum values
│   ├── problem_check.rb                      # register DsaAppealsDisabled
│   ├── concerns/reports/dsa_appeals.rb
│   └── dsa/
│       ├── notice.rb                         # + closure fields, belongs_to statement
│       ├── email_verification.rb             # generalised from notice_verification.rb
│       ├── reference_counter.rb
│       ├── decision_snapshot.rb
│       ├── appeal_case.rb
│       ├── appeal_party.rb
│       ├── appeal_access_grant.rb
│       ├── appeal_session.rb
│       ├── appeal_message.rb
│       ├── appeal_evidence.rb
│       ├── appeal_event.rb
│       └── appeal_note.rb
├── services/
│   ├── dsa/close_notice_with_no_action.rb
│   ├── dsa/appeals/{file_appeal,post_message,join_case,request_access_code,decide,apply_outcome,
│   │                pick_up,reassign,remove_party,rotate_access_code,capture_evidence,add_note}.rb
│   ├── dsa/appeal_mode/start_session.rb
│   └── problem_check/dsa_appeals_disabled.rb
├── controllers/
│   ├── application_controller.rb             # before_action :enforce_dsa_appeal_mode
│   ├── session_controller.rb                 # appeal-mode branch in login_error_check / email_login / passkey
│   ├── users/omniauth_callbacks_controller.rb# appeal-mode branch
│   ├── dsa_notices_controller.rb             # + no_action
│   ├── dsa_appeals_controller.rb             # index, mine, show, file, case_file, rotate, email prefs, unsubscribe
│   ├── dsa_appeal_access_controller.rb       # request-code, verify
│   ├── dsa_appeal_messages_controller.rb     # list, create, draft
│   ├── dsa_appeal_uploads_controller.rb
│   ├── dsa_appeal_sessions_controller.rb     # sign out of appeal mode
│   ├── dsa_appeals_register_controller.rb
│   └── review_appeals_controller.rb
├── serializers/
│   ├── dsa_appeal_case_serializer.rb / dsa_appeal_message_serializer.rb / dsa_appeal_evidence_serializer.rb
│   ├── dsa_appeal_decision_list_serializer.rb
│   ├── review_dsa_appeal_serializer.rb / review_dsa_appeal_list_item_serializer.rb
│   ├── current_user_serializer.rb / topic_view_serializer.rb / admin_detailed_user_serializer.rb  # small additions
├── mailers/
│   ├── dsa_notice_mailer.rb                  # + outcome
│   └── dsa_appeal_mailer.rb                  # verification, reply_digest, outcome
├── jobs/
│   ├── regular/dsa_apply_appeal_outcome.rb
│   ├── regular/dsa_backfill_decision_snapshots.rb
│   ├── scheduled/dsa_retry_appeal_outcomes.rb
│   ├── scheduled/dsa_appeal_reply_digest.rb
│   ├── scheduled/dsa_appeals_cleanup.rb
│   └── regular/export_csv_file.rb            # + dsa_appeals_register_export
└── views/dsa_appeals/case_file.html.erb

lib/
├── dsa/
│   ├── appeal_instructions.rb                # reference/link options when context open
│   ├── decision_context.rb
│   ├── access_code.rb
│   ├── appeal_rate_limiter.rb
│   ├── appeal_actor.rb / appeal_guardian.rb
│   ├── appeal_mode.rb                        # eligible?, ALLOWED_ENDPOINTS, cookie helpers
│   └── appeals/{routing,eligibility,author_presenter,register_query,outcome_scope}.rb
├── guardian/dsa_appeal_guardian.rb           # reviewer-side checks, included in Guardian
└── post_destroyer.rb / app/services/user_{suspender,silencer}.rb  # pass captured appeal options

config/
├── routes.rb                                 # /appeals*, /my-appeals, /review/appeals*, /dsa/notices/:id/no-action
├── site_settings.yml                         # 6 settings
└── locales/{server,client}.en.yml

frontend/discourse/app/
├── routes/app-route-map.js                   # appeals.*, review.appeals, review.appeal
├── routes/appeals/{index,mine,case,register}.js
├── routes/review/{appeals,appeal}.js
├── templates/appeals/{index,mine,case,register}.gjs
├── templates/review/{appeals,appeal}.gjs
├── components/dsa-appeals/*.gjs              # decision-panel, thread, message, evidence-card, reply-form, join-form,
│                                             # case-timeline, party-history, register-table, appeal-mode-layout
├── components/modal/{dsa-appeal-decide,dsa-appeal-reassign,dsa-notice-no-action}.gjs
├── components/reviewable/nav.gjs             # Appeals tab
├── services/dsa-appeal-mode.js
├── lib/notification-types/dsa-appeal.js
└── models/user.ts                            # can_see_dsa_appeals_queue field + type test
app/assets/stylesheets/common/components/dsa-appeals.scss

spec/
├── models/dsa/*, models/dsa_statement_of_record_spec.rb
├── services/dsa/appeals/*, services/dsa/close_notice_with_no_action_spec.rb
├── requests/dsa_appeals_*_spec.rb, review_appeals_controller_spec.rb, dsa_appeal_mode_route_table_spec.rb
├── integration/dsa_appeals_identity_leak_spec.rb
├── jobs/dsa_*_spec.rb, lib/dsa/*_spec.rb, fabricators/dsa_appeal_*_fabricator.rb
└── system/dsa_appeals/*_spec.rb + system/page_objects/pages/dsa_appeal_*.rb
frontend/discourse/tests/integration/components/dsa-appeals/*-test.gjs
```

**Structure Decision**: Single Rails monolith with the Ember app in `frontend/discourse`, following the layout of the existing DSA code (`Dsa::` models in `app/models/dsa`, services in `app/services/dsa`, top-level `dsa_*` controllers, `lib/dsa`). No plugin and no new top-level directories.

## Delivery order (maps to story priorities; detailed tasks come from `/speckit-tasks`)

1. **Foundation**: settings, migrations + backfill, reference counter, decision type/targets/snapshot recording, `DecisionContext` + decision-message links (FR-001–FR-009).
2. **P1 core loop** (Stories 1–3): party access for signed-in members, case page, filing, thread, author presenter, reviewer Appeals tab, routing/eligibility, decide + apply outcome + retries, notifications, staff log.
3. **P2** (Stories 4–6): appeal mode (session, sign-in branches, allow-list enforcement, layout), notice No action + outcome email, email verification/join/grants, representatives, rotation/removal, reply digests, locale.
4. **P3** (Stories 7–8): evidence capture/cards, register, CSV, dashboard, case file, admin user link, problem check.

Each phase ends with its RSpec/QUnit coverage; SC-006 and SC-007 specs land with the first party-facing endpoint and the appeal-mode session respectively, so later endpoints are checked automatically.

## Complexity Tracking

No constitution violations. Design trade-offs reviewers should know about:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Dedicated case-thread model instead of a PM topic | FR-017/FR-021/SC-006: identities and case existence must not leak; accountless parties have no `User` | PM topics expose authors through post stream, participants, user cards, MessageBus, notifications, emails, search, activity, badges, mentions – unbounded patching |
| Separate appeal-mode session (`current_user` stays `nil`) + deny-by-default allow-list | FR-030/FR-031/SC-007: suspension must remain effective for every non-appeal request, API key and staff power | Real login with client route guard (PRD) or a deny-list fails open on every endpoint added later |
| Parallel `Dsa::AppealGuardian` for non-`User` actors | Accountless parties and appeal-mode sessions are not `User`-backed guardians | Fake `User` objects for accountless parties would enter every `Guardian` check |
| Reference allocated in `Reviewable#perform` via `DecisionContext` | Decision messages are composed before the statement exists | Deferring all moderation messages until after commit changes many paths and timings |
| Case access code in addition to email verification | Deviation 1: references are public and sequential | Reference + any verified email would expose every case |
