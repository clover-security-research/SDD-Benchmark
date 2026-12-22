# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The feature adds built-in DSA Article 20 appeals to Discourse core, behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`).

**Decisions become cases.** Every appealable statement of reasons (`DsaStatementOfRecord`) gets:

- a gapless per-year case reference (`DSA-YYYY-NNNNNN`);
- a secret case access key;
- a decision kind;
- a frozen snapshot of the content taken before the action.

A fiber-local `Dsa::DecisionContext`, opened in `Reviewable#perform`, lets the existing decision messages print the reference, the deadline, the key and the link inside the same transaction that records the statement.

**Parties and the case thread.** Parties (the affected member, notice submitters and representatives) reach a case:

- while signed in, or
- with reference + access key + an emailed 6-digit code, reusing `Dsa::NoticeVerification`.

Each case owns one case thread. It is stored as a member-less private-message topic, and all access goes through case endpoints that anonymize staff as "the moderation team". Links to forum posts become permission-checked evidence snapshots.

**Review.** Reviewers work from a new **Appeals** tab in the review queue. Cases are routed to category moderation groups (content decisions) or the appeals group (account decisions), excluding conflicted users. Reviewers decide Uphold / Overturn / Modify; a retried system job applies the outcome and is limited to the restriction the appealed decision imposed.

**Suspended members.** Members still within their appeal window can sign in into an **appeal mode**. The server enforces it with a deny-by-default allowlist in `ApplicationController`.

**Transparency.** A public register and an admin CSV export complete the feature.

See [research.md](./research.md) for the 20 decisions behind this design.

## Technical Context

**Language/Version**: Ruby 3.3+ on Rails 8.x (migrations are `ActiveRecord::Migration[8.1]`, matching recent DSA migrations); JavaScript/Glimmer (`.gjs`) on Ember (Discourse frontend, `frontend/discourse`). TypeScript only where existing platform types are touched (the current-user `Fields` interface).

**Primary Dependencies**:

- Existing core only: the `Service::Base` service framework, `Guardian`, `PostCreator`/`PostDestroyer`, `UserSuspender`/`User::Suspend`, `User::Silence`/`UserSilencer`, `UploadCreator`, `PrettyText`, `RateLimiter`, `Jobs` (Sidekiq), `ProblemCheck`, `StaffActionLogger`;
- frontend: FormKit, the ui-kit `d-*` primitives, and `DEditor`.

There are no new gems or npm packages. The JSON:API Kit is not used and not changed.

**Storage**:

- PostgreSQL: 7 new tables, plus new columns on `dsa_statement_of_records` and `dsa_notices` (see [data-model.md](./data-model.md));
- Redis: verification codes (existing), rate limiters;
- an encrypted cookie for 30-day case access grants (token digests in Postgres).

**Testing**: RSpec (`bin/rspec`: model, service, request, job, migration, system with page objects) and QUnit (`bin/qunit`: component and integration tests). Lint with `bin/lint --fix`.

**Target Platform**: The Discourse web application (Linux server, modern evergreen browsers, mobile web).

**Project Type**: Web application, a monolith: Rails backend under `app/`, `lib/`, `config/`, `db/`, and the Ember frontend under `frontend/discourse/app/`.

**Performance Goals**:

- Appeal volume is low (tens to thousands a year per site).
- Statement recording adds ≤1 row-locked counter update and one snapshot per moderation action, at ≤5 ms p95 overhead in `Reviewable#perform`.
- The appeal-mode eligibility check is one indexed query per request, and only for suspended cookie sessions.
- Register pages: 50 rows, keyset-paginated, under 100 ms.

**Constraints**:

- **Anonymity**: zero staff identity in party-facing data (SC-006).
- **Server-side enforcement** of appeal mode, deny by default.
- **Zero-downtime deploys**: nullable columns first, a post-deploy backfill, `NOT NULL` in a later release.
- **Gapless reference numbers** per year.
- **Legal minimum** window of 180 days.
- Existing behaviour is unchanged when appeals are off.

**Scale/Scope**:

- 9 user stories and 46 functional requirements.
- About 25 new Ruby files (models, services, controllers, serializers, jobs, mailers, a problem check), about 15 modified core files, and about 20 new frontend files (routes, templates, components).
- 7 tables and 4 migrations.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no principles have been ratified. The gates below therefore come from the binding project rules in `CLAUDE.md` and the repository skills.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Business logic lives in `Service::Base` services, not controllers (CLAUDE.md "Services") | PASS | PASS | Every write is a service under `app/services/dsa/appeals/`. Controllers only map outcomes ([contracts/http-api.md](./contracts/http-api.md)). |
| G2 | Authorization through Guardian; `user.guardian`; state changes via POST/PUT/DELETE with CSRF (CLAUDE.md "Security") | PASS | PASS | `lib/guardian/dsa_appeal_guardian.rb` plus `Dsa::Appeals::CaseAccess`. All mutations are non-GET. |
| G3 | XSS-safe output: escaped templates, sanitized cooked HTML, no `innerHTML` | PASS | PASS | Snapshots and party cooked HTML are sanitized server-side (`AnonymizeCooked`). Templates use `{{}}`. `htmlSafe` only for server-sanitized cooked, as for posts today. |
| G4 | Input validated on server; length limits; strong params | PASS | PASS | Contracts in the services: 50–20,000 characters, ≤10 evidence items, reason required, date bounds, email/code formats. |
| G5 | Migrations follow `.skills/discourse-migration` (generators, no app code, pre/post split, no rows on fresh installs) | PASS | PASS | Research R18: pre-deploy schema, post-deploy SQL backfill, `NOT NULL` in a later release. |
| G6 | Site settings follow the `discourse-site-settings` skill; feature off by default | PASS | PASS | Research R17; validator ties the feature to `dsa_reporting_enabled`. |
| G7 | Frontend: ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings, no empty backing classes | PASS | PASS | [contracts/ui-and-messages.md](./contracts/ui-and-messages.md); admin UI follows the `discourse-admin-ui` skill. |
| G8 | Serializer changes update the model `Fields` interface and type test in the same change | PASS | PASS | `CurrentUserSerializer` adds `dsa_appeal_mode`, `can_review_dsa_appeals`; tracked as a required task. |
| G9 | JSON:API Kit changes need owner approval (CODEOWNERS `@Flink`) | PASS | PASS | No Kit usage or change (research table). |
| G10 | Core comments and docs don't name plugins or libraries | PASS | PASS | The appeal-mode allowlist denies plugin controllers by mechanism (inheritance), not by name. |
| G11 | DB performance: avoid N+1, use `find_each` for large sets, specify columns, index | PASS | PASS | Indexes are listed in the data model. Register and CSV use keyset and `find_each`. Thread serialization preloads posts, case posts and evidence. |
| G12 | HTTP codes: 201 for created, 204 for no-content actions, 200 with data | PASS | PASS | `POST …/posts` → 201, `DELETE …/parties/:id` → 204, decide → 200 with case. |
| G13 | Tests per the RSpec and QUnit skills | PASS | PASS | Research R20; [quickstart.md](./quickstart.md). |

**Result**: No violations. Two notable but justified pieces of cross-cutting complexity are recorded under Complexity Tracking.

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
│   └── ui-and-messages.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── application_controller.rb               # MOD: before_action :enforce_dsa_appeal_mode
│   ├── session_controller.rb                   # MOD: appeal-mode sign-in in login_error_check
│   ├── users/omniauth_callbacks_controller.rb  # MOD: appeal-mode sign-in
│   ├── dsa_notices_controller.rb               # MOD: #no_action
│   ├── dsa/appeals_controller.rb               # NEW: mine, show, access/*, posts, uploads, parties, case_file
│   ├── dsa/appeal_reviews_controller.rb        # NEW: index, show, posts, decide, assign
│   ├── dsa/appeals_register_controller.rb      # NEW: public register
│   └── admin/dsa_appeals_controller.rb         # NEW: summary, export.csv
├── models/
│   ├── dsa_statement_of_record.rb              # MOD: reference/key/kind/snapshot, scopes, record! via context
│   ├── reviewable.rb                           # MOD: open Dsa::DecisionContext around perform_<action>
│   ├── user_history.rb, notification.rb        # MOD: new enum values
│   └── dsa/
│       ├── notice.rb                           # MOD: target_post, statement link, closed_at
│       ├── decision_context.rb                 # NEW (non-AR)
│       ├── case_reference_counter.rb           # NEW
│       ├── appeal_case.rb, appeal_case_party.rb, appeal_case_access_grant.rb
│       ├── appeal_case_group.rb, appeal_case_post.rb, appeal_evidence.rb, appeal_case_event.rb  # NEW
├── services/
│   ├── dsa/close_notice_with_no_action.rb      # NEW
│   ├── dsa/submit_notice.rb                    # MOD: resolve target_post_id
│   ├── dsa/appeals/                            # NEW (Service::Base unless noted)
│   │   ├── file_appeal.rb, create_case_post.rb, create_reviewer_post.rb
│   │   ├── open_case_with_key.rb, request_access_code.rb, verify_access_code.rb
│   │   ├── remove_representative.rb, decide_case.rb, apply_outcome.rb, reassign_case.rb
│   │   ├── route_case.rb, capture_evidence.rb  # helpers called from services
│   └── problem_check/dsa_appeals_not_enabled.rb  # NEW
├── serializers/
│   ├── current_user_serializer.rb              # MOD: dsa_appeal_mode, can_review_dsa_appeals
│   ├── topic_view_serializer.rb                # MOD: dsa_notice for notice-group members
│   └── dsa/appeals/ (party_case, party_post, reviewer_case, reviewer_case_list, register_row)  # NEW
├── mailers/
│   ├── dsa_notice_mailer.rb                    # MOD: #outcome
│   ├── dsa_appeal_mailer.rb                    # NEW: access_code, digest, outcome
│   └── user_notifications.rb                   # MOD: case instructions; account_deleted
├── jobs/
│   ├── regular/apply_dsa_appeal_outcome.rb, dsa_appeal_mode_expiry.rb, dsa_notice_outcome.rb, notify_dsa_appeal_parties.rb  # NEW
│   └── scheduled/retry_dsa_appeal_outcomes.rb, dsa_appeal_digest.rb, clean_up_dsa_appeal_access_grants.rb  # NEW
└── views/ (case file HTML template)            # NEW
lib/
├── dsa/appeal_instructions.rb                  # MOD: case instructions branch
├── dsa/appeals/ (appeal_mode.rb, appeal_mode_allowlist.rb, case_access.rb, anonymize_cooked.rb,
│                 case_file_builder.rb, access_rate_limiter.rb, internal_link_resolver.rb)  # NEW
├── guardian/dsa_appeal_guardian.rb             # NEW, included in Guardian
├── auth/default_current_user_provider.rb       # MOD: appeal-mode current_user for cookie sessions
├── auth/result.rb, auth/managed_authenticator.rb  # MOD: appeal-mode sign-in
├── post_destroyer.rb, reviewable_moderation_actions.rb  # MOD: pass through case instructions
└── site_settings/validations.rb                # MOD: dsa_appeals_enabled requires reporting
app/services/user_silencer.rb                   # MOD: case instructions
config/
├── routes.rb                                   # MOD: /appeals (reference constraint /DSA-\d{4}-\d{6,}/), /review/appeals, /admin
├── site_settings.yml                           # MOD: 6 settings (research R17)
└── locales/server.en.yml, client.en.yml        # MOD: strings
db/
├── migrate/   (add appeal columns to statements + notices; create 7 tables)       # NEW
└── post_migrate/ (backfill references/keys/kinds/targets; later: NOT NULL)       # NEW

frontend/discourse/app/
├── routes/app-route-map.js                     # MOD: appeals, appeals.case, appeals.register, review.appeals, review.appeal
├── routes/appeals*.js, routes/review/appeal*.js   # NEW
├── templates/appeals*.gjs, templates/review/appeal*.gjs  # NEW
├── components/dsa-appeal/*.gjs                 # NEW (decision-panel, thread, evidence-card, editor, parties, access-form, decide-form, register-table, appeal-mode-layout)
├── components/reviewable/nav.gjs               # MOD: Appeals tab
├── lib/dsa-appeals/*.js                        # NEW: ajax helpers, case state
├── instance-initializers/dsa-appeal-mode.js    # NEW: route guard
├── models/user.ts (+ type test)                # MOD: Fields: dsa_appeal_mode, can_review_dsa_appeals
└── admin: frontend/discourse/admin/... config/appeals route + template  # NEW
app/assets/stylesheets/common/dsa-appeals.scss  # NEW (BEM)

spec/
├── models/dsa/*, models/dsa_statement_of_record_spec.rb
├── services/dsa/appeals/*, services/dsa/close_notice_with_no_action_spec.rb
├── requests/dsa/* (incl. appeal_mode_spec.rb deny-by-default sweep, appeal_anonymity_spec.rb)
├── jobs/*dsa_appeal*, mailers/dsa_appeal_mailer_spec.rb, migrations backfill spec
├── fabricators/dsa_appeal_*_fabricator.rb
└── system/dsa_appeals_spec.rb, dsa_appeal_mode_spec.rb, dsa_appeal_review_spec.rb (+ page_objects/pages/dsa_appeal_*.rb)
frontend/discourse/tests/integration/components/dsa-appeal/*-test.gjs
```

**Structure Decision**: Discourse core monolith. Backend code follows the existing DSA layout: models under `app/models/dsa/`, services under `app/services/dsa/`, helpers under `lib/dsa/`, and controllers in the `Dsa::` namespace with `requires_login` only where needed. Frontend code goes in `frontend/discourse/app` and reuses the review-queue shell for reviewers. No plugin: the spec requires core, and the feature extends core DSA models and core auth.

## Phase overview for `/speckit-tasks`

The phases are ordered by dependency and align with the spec priorities.

1. **Foundation**: the six settings and their validator; migrations and backfill; reference counter; `Dsa::DecisionContext`; `DsaStatementOfRecord` changes; `AppealInstructions` changes; decision messages (FR-001, 003–006, 042, 044, 046).
2. **US1 + US8 (P1)**:
   - cases, parties, case thread storage, `CaseAccess`/guardian;
   - party serializers and `AnonymizeCooked`;
   - My appeals, case page, filing, replies, silenced posting, uploads;
   - notifications; case file.
3. **US2 (P1)**: the Appeals tab, the reviewer case page with timeline, `DecideCase`, `ApplyOutcome` and its retries, staff logs, outcome notifications.
4. **US3 (P1)**: the appeal-mode sign-in paths, the current-user provider, the deny-by-default filter with the route sweep spec, the frontend guard and layout, and expiry.
5. **US7 (P2)**: routing, conflicts, assignment and reassignment. Basic routing to the appeals group already exists from phase 2.
6. **US4 + US5 (P2)**: **No action**, notice linking, the outcome email, the key/email/code access flow, grants, representatives and removal, digests, locale.
7. **US6 (P2)**: evidence capture and cards.
8. **US9 (P3)**: the register, the admin summary and the CSV export.
9. **Polish**: the problem check, `bin/lint --fix`, and the quickstart run-through.

## Complexity Tracking

> There are no constitution violations. The two cross-cutting changes below carry a high security or blast-radius impact, so they are recorded for reviewers.

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Changing `Auth::DefaultCurrentUserProvider` to resolve a suspended user (cookie sessions only, when eligible) | FR-019 requires suspended members to sign in with all their usual methods and stay signed in. | A separate token-only "appeal session" would duplicate session handling and still need the same server allowlist. Browser-only gating is rejected by the spec (Assumption "Appeal mode enforced on the server"). |
| A deny-by-default `ApplicationController` filter with an explicit allowlist | FR-021: everything outside the member's own cases must be refused, including plugin controllers that don't know about appeals. | Per-controller denials would miss current and future plugin endpoints. The route-sweep spec keeps the allowlist honest. |
| Storing the case thread as a member-less PM with system-authored staff posts | FR-035/SC-006 anonymity across every surface, plus reuse of cooking, uploads and drafts. | A custom message table would rebuild post infrastructure. A group-shared PM would leak reviewer identity through standard topic routes. |
