# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature adds built-in DSA Article 20 appeals to core Discourse, building on the existing DSA reporting code: `DsaStatementOfRecord`, `Dsa::Notice` and notice email verification, and `Dsa::AppealInstructions`.

**Recording decisions.** Every recorded decision gets a transactional, per-year case reference (`DSA-<year>-<n>`), an appealable-until date, a derived HMAC access code and decision metadata: type, affected user, category, original moderator and a snapshot. Decision messages swap the appeal-email line for a case link. A thread-local pending-decision context lets messages built during `Reviewable#perform` carry the reference before the statement row exists.

**Cases.** Parties reach a case through their account (affected member), a verified email that matches a linked notice (notice submitter), or email verification plus the access code (representative). Accountless access is held in a 30-day, per-case grant cookie. The case thread is a hidden private-message topic with a new subtype that is reachable only through case endpoints. Every party-facing response is built by identity-masking serializers, so staff appear as "<Site|Category> moderation team".

**Reviewing.** Reviewers work from a new **Review → Appeals** tab. Cases are routed to category moderation groups or the appeals group, and guardian rules enforce independence. The Uphold, Overturn and Modify outcomes are applied idempotently by a retrying system job through the existing staff actions.

**Suspended members.** They get a server-enforced, default-deny **appeal mode**. It is implemented in `Auth::DefaultCurrentUserProvider`, `SessionController`/omniauth and an `ApplicationController` allowlist, and re-evaluated on every request.

**Transparency.** A public register, an admin CSV export entity, a dashboard report, two admin problem checks and new staff-log actions complete the feature. Everything is behind `dsa_appeals_enabled`, which is off by default and requires `dsa_reporting_enabled`.

## Technical Context

**Language/Version**: Ruby 3.3+ on Rails 8 (backend). JavaScript (Ember/Glimmer `.gjs`) for business-logic UI, per CLAUDE.md "TS for platform-level, JS for business logic".

**Primary Dependencies**: The existing Discourse stack: `Service::Base` services, ActiveModel serializers, Guardian, `PostCreator`/`PostDestroyer`, `UserSuspender`/`UserSilencer`, `StaffActionLogger`, Sidekiq jobs, `RateLimiter`, `Dsa::NoticeVerification`, `ProblemCheck`, `Report`, `Jobs::ExportCsvFile`. Frontend: FormKit, ui-kit (`DButton`, `DOtp`, `DModal`, `DPageHeader`), BEM SCSS. No new gems or npm packages. The JSON:API Kit is **not** used (research R2).

**Storage**: PostgreSQL. One extended table (`dsa_statement_of_records`, `dsa_notices`) and eight new tables, listed in [data-model.md](./data-model.md). Redis for verification codes, rate limits and the reply-email batching key.

**Testing**: RSpec (`bin/rspec`: models, services, requests, jobs, mailers, system specs with page objects). QUnit (`bin/qunit`: component and acceptance tests). `bin/lint --fix`. Use the skills `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-service-authoring`, `discourse-migration`, `discourse-site-settings`, `discourse-frontend-conventions`, `discourse-writing-html-css` and `discourse-admin-ui`.

**Target Platform**: Linux server (Discourse web + Sidekiq) and modern evergreen browsers (desktop and mobile layouts).

**Project Type**: A web application (a Rails monolith with an Ember frontend in `frontend/discourse`) inside a single repository.

**Performance Goals**:

- Outcome applied within 1 minute of the decision in normal operation (SC-004), using a default-queue job enqueued after commit.
- Appeal-mode eligibility costs at most one indexed `EXISTS` query per request, run only for suspended users.
- Appeals tab and register queries are index-backed and paginated (30 and 50 per page).
- No new work on normal request paths for non-suspended users, apart from one hash lookup in the allowlist filter when appeal mode is off.

**Constraints**:

- Zero identity leaks to parties (SC-005).
- Zero non-allowlisted successful requests in appeal mode (SC-006).
- Reference uniqueness under concurrency.
- Zero-downtime migrations (pre-deploy only, additive). `reviewable_id` becomes nullable, which is safe.
- All display strings translatable, in sentence case.
- No outbound HTTP beyond existing onebox/link-preview handling (FinalDestination already enforced there).

**Scale/Scope**:

- About 8 user stories, 48 FRs, 9 tables.
- Roughly 10 services, 3 controllers, 4 jobs, 1 mailer, 2 problem checks, 1 report and 1 CSV entity on the backend.
- About 8 routes and 15 components on the frontend.
- Expected volume is small (hundreds to low thousands of decisions per site per year). The design allows more than 999,999 references per year.

No **NEEDS CLARIFICATION** items remain. All open points were decided in [research.md](./research.md) (R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project principles. The gates below come from the repository's binding guide, `CLAUDE.md`. They were evaluated before Phase 0 and **re-evaluated after Phase 1 design**.

| # | Gate (source: CLAUDE.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Understand context before changing a large codebase | PASS | PASS | Baseline table in research.md, mapped to concrete files and lines |
| G2 | JSON:API Kit is not changed without owner approval | PASS | PASS | The Kit is unused and untouched (R2) |
| G3 | Business logic is in `Service::Base` services, not controllers | PASS | PASS | `Dsa::FileAppeal`, `ReplyToAppealCase`, `JoinAppealCase`, `PickUpAppealCase`, `ReassignAppealCase`, `DecideAppeal`, `RecordNoActionDecision`, and so on |
| G4 | Authorization is in Guardian; use `user.guardian` | PASS | PASS | `lib/guardian/dsa_appeal_guardian.rb` module (reviewer-api.md). The case-access resolver is used only for accountless grants. |
| G5 | Security: POST/PUT/DELETE for state changes, CSRF, strong params, length limits, no `{{{ }}}`/`innerHTML` | PASS | PASS | Contracts define verbs and limits. Cooked HTML is rendered through `htmlSafe` of server-sanitised cooked text, as for posts. The cookie is encrypted and httponly. |
| G6 | UI uses ui-kit primitives and FormKit, BEM CSS, translatable sentence-case strings | PASS | PASS | R21; i18n keys in contracts |
| G7 | Migrations follow the `discourse-migration` skill (generators, no app code, structure.sql) | PASS | PASS | Additive pre-deploy migrations. Backfill in an onceoff job (R7). |
| G8 | Site settings follow the `discourse-site-settings` skill | PASS | PASS | contracts/settings.md |
| G9 | HTTP codes follow the CLAUDE.md table (201 create, 204 no content, 200 with data) | PASS | PASS | Contracts: 201 for appeal and reply, 204 for forgetting a grant, 202 for the async code request |
| G10 | Performance: no N+1 (`includes`/`preload`), `find_each` for backfill, `exists?` | PASS | PASS | Eligibility uses `EXISTS`. Serializers preload posts, evidence and parties. The backfill uses `find_each`. |
| G11 | Core comments and docs never name plugin features or specific libraries | PASS | PASS | No plugin coupling. Chat exclusion is by reviewable type. |
| G12 | When the server JSON for a frontend model changes, update its `Fields` type | PASS | PASS | `CurrentUserSerializer#appeal_mode` and `TopicViewSerializer#dsa_notice` must update their typed field interfaces and type tests where they exist. Recorded as a task requirement. |
| G13 | Spec Kit documents keep their file names and format | PASS | PASS | Only template files and names are used |

**Result**: all gates pass, and there are no violations to justify. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── party-api.md
│   ├── reviewer-api.md
│   ├── appeal-mode.md
│   ├── register-and-export.md
│   ├── settings.md
│   └── messages-and-notifications.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
db/migrate/                                   # generated with bin/rails g migration (additive, pre-deploy)
├── *_add_appeal_columns_to_dsa_statement_of_records.rb   # + reviewable_id nullable, indexes
├── *_create_dsa_case_reference_counters.rb
├── *_create_dsa_statement_notices.rb
├── *_add_outcome_to_dsa_notices.rb
├── *_create_dsa_appeal_cases.rb                          # + routed_groups
├── *_create_dsa_appeal_parties.rb                        # + access_grants
└── *_create_dsa_appeal_case_threads.rb                   # case_posts, evidence_items, case_events
db/structure.sql                              # regenerated

app/models/
├── dsa_statement_of_record.rb                # extended: reference/window/type/snapshot, record! changes
└── dsa/
    ├── notice.rb                             # extended: closed_at/outcome, statements association
    ├── appeal_case.rb  appeal_party.rb  appeal_access_grant.rb
    ├── appeal_case_routed_group.rb  appeal_case_post.rb
    ├── appeal_evidence_item.rb  appeal_case_event.rb  statement_notice.rb
app/models/reviewable.rb                      # perform wraps action in Dsa::PendingDecision
app/models/reviewable_*.rb, concerns/reviewable_action_builder.rb  # pass affected email/target data to record!
app/models/user_history.rb                    # appeal_decided / appeal_outcome_applied / appeal_reassigned
app/models/notification.rb                    # dsa_appeal_update type
app/models/concerns/reports/dsa_appeals.rb    # dashboard report
app/models/problem_check.rb                   # register checks

app/services/dsa/
├── file_appeal.rb  reply_to_appeal_case.rb  request_appeal_access.rb  join_appeal_case.rb
├── pick_up_appeal_case.rb  reassign_appeal_case.rb  decide_appeal.rb  record_no_action_decision.rb
app/services/problem_check/dsa_appeals_available.rb, dsa_appeal_outcome_failures.rb
app/services/staff_action_logger.rb           # log_appeal_decided / _outcome_applied / _reassigned

lib/dsa/
├── appeals.rb                  # enabled?, team signature
├── appeal_instructions.rb      # extended (link vs email)
├── pending_decision.rb         # thread-local reservation (R4)
├── case_reference.rb           # allocator + normaliser (R3)
├── case_access_code.rb         # HMAC code (R5)
├── case_access.rb              # resolves party/grant/reviewer for a request
├── decision_type.rb            # payload → type
├── appeal_eligibility.rb       # appeal-mode eligibility
├── appeal_mode.rb              # allowlist + enforcement helper
├── appeal_routing.rb           # routing + eligible reviewers (R13)
├── appeal_outcomes.rb          # allowed outcomes, Modify validation
├── appeal_outcome_applier.rb   # per-type application + later-action detection (R14)
├── appeal_evidence_extractor.rb
├── appeal_rate_limiter.rb
└── appeals_register_query.rb
lib/guardian/dsa_appeal_guardian.rb           # included in lib/guardian.rb
lib/guardian/topic_guardian.rb                # deny dsa_appeal_case subtype
lib/topic_subtype.rb                          # register dsa_appeal_case, dsa_notice
lib/auth/default_current_user_provider.rb     # appeal-mode safeguard
lib/search.rb, lib/topic_query*.rb, app/models/user_action.rb (manager), posts#latest  # subtype exclusions
lib/reviewable_moderation_actions.rb, lib/post_destroyer.rb, app/services/user_silencer.rb,
app/services/user_suspender.rb, app/mailers/user_notifications.rb   # pass reference through

app/controllers/
├── dsa_appeals_controller.rb                 # party API (contracts/party-api.md)
├── dsa_appeal_reviews_controller.rb          # reviewer API
├── dsa_appeals_register_controller.rb        # public register
├── dsa_notices_controller.rb                 # + no_action
├── application_controller.rb                 # enforce_appeal_mode
├── session_controller.rb, users/omniauth_callbacks_controller.rb  # appeal-mode sign-in
├── uploads_controller.rb, export_csv_controller.rb (via guardian)
app/serializers/dsa/
├── appeal_case_party_serializer.rb  appeal_case_reviewer_serializer.rb
├── appeal_case_post_serializer.rb  appeal_evidence_item_serializer.rb
├── appeal_case_list_item_serializer.rb  appeals_register_row_serializer.rb
app/serializers/current_user_serializer.rb, topic_view_serializer.rb
app/mailers/dsa_appeal_mailer.rb, dsa_notice_mailer.rb (+ no_action_outcome)
app/views/dsa_appeals/case_file.html.erb
app/jobs/regular/dsa_apply_appeal_outcome.rb, dsa_appeal_party_digest.rb, dsa_notify_appeal_case.rb
app/jobs/scheduled/dsa_appeal_access_grant_cleanup.rb
app/jobs/onceoff/backfill_dsa_case_references.rb
app/jobs/regular/export_csv_file.rb           # dsa_appeals_register entity
config/routes.rb, config/site_settings.yml, config/locales/server.en.yml, config/locales/client.en.yml

frontend/discourse/app/
├── routes/app-route-map.js                   # appeals, my-appeals, appeals-register, review.appeals/appeal
├── routes/appeals/{index,case}.js, routes/my-appeals.js, routes/appeals-register.js
├── routes/review/{appeals,appeal}.js
├── templates/appeals/*.gjs, templates/my-appeals.gjs, templates/appeals-register.gjs,
│   templates/review/{appeals,appeal}.gjs
├── components/dsa-appeals/
│   ├── layout.gjs  decision-panel.gjs  case-status.gjs  case-thread.gjs  case-post.gjs
│   ├── evidence-card.gjs  submission-form.gjs  join-form.gjs  my-appeals-list.gjs
│   ├── register-table.gjs  dispute-bodies.gjs  reviewer-case-list.gjs
│   ├── reviewer-timeline.gjs  reviewer-actions.gjs
│   └── modal/decide-appeal.gjs, modal/reassign-appeal.gjs
├── components/reviewable/nav.gjs             # Appeals tab
├── services/appeal-mode.js
├── lib/notification-types/dsa-appeal-update.js
├── instance-initializers/dsa-notice-no-action.js  # topic footer button
└── templates/application.gjs                 # appeal-mode layout switch
frontend/discourse/admin/components/admin-reports.gjs   # dsa_appeals in moderation list
app/assets/stylesheets/common/dsa-appeals.scss (BEM: .dsa-appeal-*)

spec/
├── models/dsa/*, models/dsa_statement_of_record_spec.rb
├── lib/dsa/*_spec.rb, lib/guardian/dsa_appeal_guardian_spec.rb, lib/auth/default_current_user_provider_spec.rb
├── services/dsa/*_spec.rb, services/problem_check/dsa_*_spec.rb
├── requests/dsa_appeals_controller_spec.rb, dsa_appeal_reviews_controller_spec.rb,
│   dsa_appeals_register_controller_spec.rb, dsa_appeal_mode_spec.rb, dsa_appeals_identity_leak_spec.rb
├── jobs/*dsa*_spec.rb, mailers/dsa_appeal_mailer_spec.rb
├── fabricators/dsa_appeal_*_fabricator.rb
└── system/dsa_appeals/*_spec.rb + system/page_objects/pages/dsa_appeal_*.rb
frontend/discourse/tests/integration/components/dsa-appeals/*-test.gjs
frontend/discourse/tests/acceptance/dsa-appeals-*-test.js
```

**Structure Decision**: Everything goes in core, in the existing monolith layout (`app/`, `lib/`, `config/`, `db/`, `spec/`, `frontend/discourse/`), next to the existing DSA code and following its `Dsa::` namespace and `Dsa*Controller` naming. There is no plugin and no new top-level project (R1).

## Phase summary

- **Phase 0 (complete)**: [research.md](./research.md), with decisions R1 to R22 and no open clarifications. It also records two interpretations of the spec:
  - accountless grants are suspended while appeals are disabled, while account-based access persists (R20);
  - "no action" decisions have no appealing affected member (R12).
- **Phase 1 (complete)**: [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md). The Constitution Check was re-run after design, and all gates pass.
- **Phase 2**: run `/speckit-tasks`. Suggested ordering:
  1. foundation: settings, migrations, references, pending decision, message links and backfill;
  2. US1 + US2 together (filing, thread, review, decide, apply);
  3. US3 appeal mode;
  4. US4/US5 accountless access;
  5. US6 routing;
  6. US7 register, export and dashboard;
  7. US8 case file;
  8. cross-cutting identity-leak and appeal-mode sweeps.

## Key risks

| Risk | Mitigation |
|---|---|
| A leak through a generic surface (webhooks, plugin `post_created` listeners, search, user activity, admin PM views) | Thread posts are created with `skip_events`/`skip_jobs`, subtype exclusions are applied in search, TopicQuery, UserAction and posts#latest, and the guardian denies the subtype. The identity-leak request spec covers this. |
| An appeal-mode bypass through an endpoint outside `ApplicationController`, or one added later | Default-deny allowlist, nil MessageBus lookups, and a route-sweep spec that fails on any new route |
| Message timing: the reference is needed before the statement exists | `Dsa::PendingDecision` reservation, with the reference and date passed explicitly to deferred mail jobs (R4) |
| Upload privacy when `secure_uploads` is off | Same semantics as PM uploads today, plus an admin hint (R10) |
| Outcome conflicts with later actions | Later-action detection sets `already_satisfied` or `superseded` and never undoes later actions (R14) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. This section is intentionally empty.
