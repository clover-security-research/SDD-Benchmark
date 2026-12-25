# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` (per `setup-plan.sh`; the working tree is on a detached HEAD, and no branch was created) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Research**: [research.md](./research.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/) | **Quickstart**: [quickstart.md](./quickstart.md)

## Summary

Add built-in appeals to Discourse core, behind `dsa_appeals_enabled` (which requires `dsa_reporting_enabled`).

- Every appealable decision (post hidden, post removed, silenced, suspended, account deleted, notice "no action") gets a
  reference `DSA-<year>-<6 digits>`, assigned atomically when the statement of reasons is recorded.
- Affected members, notice submitters and representatives open the case through a single case page. Signed-in members
  go straight in; everyone else verifies an email with the notice form's 6-digit code flow.
- Suspended members in appeal mode can sign in and reach My appeals, instead of being refused.
- Reviewers decide cases (Uphold, Overturn, Modify) in the existing review queue, through a new Appeals filter. The
  outcome is applied by a retrying job.
- The public register, the admin CSV export, the dashboard, and the case file read the same case data.

**Technical approach.** Each case is a `dsa_appeals` row created with the decision. Its review-queue item is a
`ReviewableDsaAppeal` (a Reviewable whose target is the case), so queue, claim, notes, history and optimistic
versioning are reused. Party-facing data (thread, evidence snapshots, parties, access) lives in dedicated tables and is
served by party-facing controllers that never expose staff identities. The notice verification store is generalised so
the notice form and appeals share one code flow. Research resolved the design questions, but some items need an owner's answer or a first-task trace before they can be
closed. They are listed under Risks and Open Items below (notably R4, notice linkage, and R10, upload access).

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`, `ruby "~> 4.0.0"`); JavaScript and TypeScript (Glimmer `.gjs`/`.gts` templates)

**Primary Dependencies**: Rails (Discourse core), Sidekiq jobs (`app/jobs/regular`), Redis (verification store, rate limits), Ember 7.3 (`ember-source ~7.3.0`) with WarpDrive/`ember-data` for models, FormKit (`frontend/discourse/app/form-kit`), ui-kit primitives (`frontend/discourse/app/ui-kit`), `PrettyText` for cooking, `Service::Base` for business logic

**Storage**: PostgreSQL (new tables `dsa_appeals`, `dsa_appeal_parties`, `dsa_appeal_posts`, `dsa_appeal_evidence`, `dsa_case_sequences`; additive columns on `dsa_statement_of_records`); Redis for verification codes, rate limits and the party-email throttle; uploads for evidence files

**Testing**: RSpec (`bin/rspec`, models, services, requests, jobs, mailers, system tests); QUnit (`bin/qunit`, components and acceptance tests); `bin/lint --fix` before handing off

**Target Platform**: Discourse web application (server-rendered Ember SPA plus JSON API); supports the Foundation and Horizon themes; email for accountless parties

**Project Type**: Web application (Rails backend plus Ember frontend), inside the Discourse core monorepo

**Performance Goals**: Decision to member effect within 5 minutes under normal operation (SC-005); register served from the anonymous cache; case page loads in one request for the case data (SC-007 reviewers never leave the case page)

**Constraints**: Party-facing responses never contain moderator, flagger or reviewer identities (FR-014, SC-009); appeal window never below 180 days (FR-043); 30-day browser access grant (FR-010); 24-hour outcome retry window (FR-031); accountless emails at most hourly per case (FR-050); zero-downtime migrations (`.skills/discourse-migration`); no framework change to the JSON:API Kit

**Scale/Scope**: The spec gives no volume figure. The design relies on indexed queries per case and per year, so volume does not change the structure; 10 evidence items per appeal; register filtered by year and outcome

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no
ratified principles, so it provides no gates. The repository's `CLAUDE.md` is applied as the gate set instead:

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Architect-mode analysis (CLAUDE.md, Default Mode) | PASS | Architecture, trade-offs and alternatives recorded in research.md |
| JSON:API Kit changes need owner approval (CLAUDE.md, JSON:API Kit; CODEOWNERS) | PASS | No Kit change proposed; plain controllers and services |
| Business logic in `Service::Base` services (CLAUDE.md, Services) | PASS | `DsaAppeals::*` services; controllers only translate results |
| Guardian for authorisation (CLAUDE.md, Security) | PASS | `lib/guardian/dsa_appeal_guardian.rb`; conflict-of-interest check in `Guardian#can_decide_dsa_appeal?` |
| Site settings in `config/site_settings.yml`, i18n descriptions (CLAUDE.md, Site Settings) | PASS | Five settings in `experimental` area; validators for dependency and minimum |
| Migrations per `.skills/discourse-migration`; no app code in migrations (CLAUDE.md, Migrations) | PASS | Additive pre-deploy; SQL-only backfill post-deploy |
| FormKit for forms, ui-kit for controls, BEM CSS, sentence case, translatable strings (CLAUDE.md, JavaScript and UI) | PASS | Planned in the frontend structure; checked in review |
| No `innerHTML`, escaped output, sanitized cooked content (CLAUDE.md, Security, XSS) | PASS | Thread and evidence rendered from `PrettyText.cook` output and escaped text |
| HTTP status rules: 201 on create, 204 only where no body needed (CLAUDE.md, HTTP Response Codes) | PASS | Contract in `contracts/http-api.md` follows these |
| Comments only for non-obvious "why" (CLAUDE.md, Comments) | PASS | Design rationale lives in research.md, not in code comments |
| Core code does not name plugin features in comments (CLAUDE.md) | PASS | Mechanisms described, not plugins |
| Outbound URL fetching through `FinalDestination` (CLAUDE.md, SSRF) | PASS | Server never fetches a user-supplied URL; external link previews use the existing onebox pipeline |

**Result**: no violations. Complexity Tracking below records the design choices that add structure, with their justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output (decisions R1–R20, risks)
├── data-model.md        # Phase 1 output (entities, columns, state)
├── quickstart.md        # Phase 1 output (validation scenarios)
├── contracts/
│   ├── http-api.md      # Phase 1 output (endpoints)
│   └── messages-and-logs.md  # Phase 1 output (messages, staff log, events)
├── checklists/
│   └── requirements.md  # Existing
└── tasks.md             # Created by /speckit-tasks (NOT created by /speckit-plan)
```

### Source Code (repository root)

The repository is the Discourse core monorepo. Paths marked **new** do not exist yet; paths marked **changed** exist
and are modified. Exact file names are confirmed when each task is implemented.

```text
# Models and reviewables
app/models/dsa_appeal.rb                      # new: the case (R1)
app/models/dsa_appeal_party.rb                # new
app/models/dsa_appeal_post.rb                 # new: thread posts and filings
app/models/dsa_appeal_evidence.rb             # new: evidence cards and snapshots
app/models/dsa_case_sequence.rb               # new: per-year reference counter (R2)
app/models/reviewable_dsa_appeal.rb           # new: review-queue item for a case (R1)
app/models/reviewable_dsa_notice.rb           # new: notice reviewable, OPEN RISK R4
app/models/dsa_statement_of_record.rb         # changed: reference, decision_type, performed_by_id, window; calls RecordCase
app/models/dsa/notice_verification.rb         # changed: purpose-scoped keys (R7)
app/models/reviewable_user.rb                 # changed: statement attributes carry decision_type (R3)
app/models/reviewable_flagged_post.rb         # changed: decision_type on existing statement attributes
app/models/reviewable_queued_post.rb          # changed: decision_type for rejected queued posts (R3)
app/models/notification.rb                    # changed: add dsa_appeal_update type

# Services (Service::Base)
app/services/dsa_appeals/record_case.rb       # new: allocate reference, create case (R2, R3)
app/services/dsa_appeals/file_appeal.rb       # new: FR-016, FR-004, FR-006
app/services/dsa_appeals/join_case.rb         # new: FR-009, FR-011
app/services/dsa_appeals/post_to_thread.rb    # new: FR-021
app/services/dsa_appeals/attach_evidence.rb   # new: FR-017, FR-018, 10-item limit
app/services/dsa_appeals/decide.rb            # new: FR-029, FR-035, Modify rules
app/services/dsa_appeals/apply_outcome.rb     # new: FR-030, FR-031 (R6)
app/services/dsa_appeals/reassign.rb          # new: FR-034
app/services/dsa_appeals/presenter.rb         # new: party-facing projection (R17)
app/services/dsa_appeals/case_file.rb         # new: FR-038
app/services/dsa_appeals/register.rb          # new: FR-039
app/services/dsa_appeals/export.rb            # new: FR-040
app/services/dsa_appeals/dashboard.rb         # new: FR-041
app/services/dsa/request_notice_verification.rb  # changed: purpose parameter (R7)
app/services/dsa/verify_notice_email.rb       # changed: purpose parameter (R7)
app/services/user_suspender.rb                # changed: reschedule expiry on Modify (R6)
app/services/user_silencer.rb                 # changed: reschedule expiry on Modify (R6)

# Libraries, guardians, jobs, mail, controllers
lib/guardian/dsa_appeal_guardian.rb           # new: can_file/can_decide/can_view (FR-015)
lib/dsa/appeal_settlement_bodies.rb           # new: fixed list, FR-048 (R16)
lib/dsa/appeal_access_grant.rb                # new: signed 30-day grant cookie (R8)
lib/dsa/appeal_mode.rb                        # new: derived appeal-mode check (R9)
lib/dsa/appeal_instructions.rb                # changed: suppress email line when appeals enabled (FR-003)
lib/reviewable_moderation_actions.rb          # changed: add appeal link and reference to message options (FR-003)
lib/current_user.rb                           # changed if R9 trace shows the gate lives here
app/controllers/session_controller.rb         # changed: login_error_check allows appeal mode (FR-022)
app/controllers/application_controller.rb     # changed: appeal-mode redirect and layout flag (FR-024)
app/controllers/dsa_appeals_controller.rb     # new: party-facing endpoints
app/controllers/my_appeals_controller.rb      # new: GET /my/appeals.json
app/controllers/admin/dsa_appeals_controller.rb  # new: dashboard and CSV export
app/controllers/reviewables_controller.rb     # changed: timeline endpoint for reviewers (FR-036)
app/jobs/regular/dsa_appeal_apply_outcome.rb  # new: retrying job (R6)
app/jobs/regular/dsa_appeal_party_email.rb    # new: throttled party email (R11)
app/mailers/dsa_appeal_mailer.rb              # new: party update and outcome emails
app/models/admin_notice.rb                    # changed usage: FR-045 site notice (no schema change)
config/routes.rb                              # changed: /dsa/appeals/*, /my/appeals.json, admin and register routes
config/site_settings.yml                      # changed: five dsa_appeal* settings (R14)
config/locales/server.en.yml                  # changed: site_settings.*, dsa_appeals.*, system_messages.*
config/locales/client.en.yml                  # changed: client strings for the appeals UI

# Migrations
db/migrate/<timestamp>_create_dsa_appeals.rb              # new: case, parties, posts, evidence, sequences (additive)
db/migrate/<timestamp>_add_appeal_columns_to_dsa_statement_of_records.rb  # new: nullable columns, concurrent indexes
db/post_migrate/<timestamp>_backfill_dsa_appeal_references.rb  # new: SQL-only backfill (R20)
db/post_migrate/<timestamp>_constrain_dsa_statement_references.rb  # new: NOT NULL / unique after backfill

# Frontend (frontend/discourse/app)
routes/appeals.js                             # new: lookup page (/appeals)
routes/appeals/case.js                        # new: case page (/appeals/:reference)
routes/my-appeals.js                          # new: My appeals (/my/appeals)
routes/appeals-register.js                    # new: public register
routes/admin-dsa-appeals.js                   # new: admin dashboard (name confirmed when implemented)
templates/appeals.gjs, templates/appeals/case.gjs, templates/my-appeals.gjs
components/dsa-appeals/lookup-form.gjs        # new: reference entry, FormKit
components/dsa-appeals/verify-form.gjs        # new or shared with dsa-notice-form (R7)
components/dsa-appeals/case-page.gjs          # new: Decision panel, thread, evidence, status
components/dsa-appeals/decision-panel.gjs     # new: FR-013
components/dsa-appeals/thread.gjs             # new: FR-012, FR-021
components/dsa-appeals/evidence-card.gjs      # new: FR-017 to FR-020
components/dsa-appeals/file-appeal-form.gjs   # new: FR-016, FormKit
components/dsa-appeals/settlement-links.gjs   # new: FR-048
components/dsa-appeals/register-table.gjs     # new: d-table (FR-039)
components/dsa-appeals/dashboard.gjs          # new: FR-041
components/reviewable/dsa-appeal.gjs          # new: queue item for ReviewableDsaAppeal
components/reviewable/dsa-notice.gjs          # new: queue item for ReviewableDsaNotice
components/modal/dsa-appeal-decision.gjs      # new: Uphold/Overturn/Modify with reason
components/modal/dsa-appeal-reassign.gjs      # new: FR-034
components/appeals-layout.gjs                 # new: replaces header, sidebar and navigation (FR-024)
components/notifications/dsa-appeal-update.gjs  # new: member notification rendering
models/                                       # WarpDrive model for the case, per .skills/discourse-warpdrive-models (if a model is needed)
stylesheets (core, BEM)                       # new partial for dsa-appeals (confirmed when implemented)
```

**Tests**

```text
spec/models/dsa_statement_of_record_spec.rb         # extended: reference, decision_type, window
spec/models/reviewable_dsa_appeal_spec.rb           # new
spec/models/reviewable_dsa_notice_spec.rb           # new
spec/services/dsa_appeals/*_spec.rb                 # new, one per service
spec/services/dsa/*_spec.rb                         # regression for shared verification
spec/lib/dsa/appeal_access_grant_spec.rb            # new
spec/lib/dsa/appeal_mode_spec.rb                    # new
spec/jobs/regular/dsa_appeal_apply_outcome_spec.rb  # new: retry deadline
spec/jobs/regular/dsa_appeal_party_email_spec.rb    # new: throttle
spec/mailers/dsa_appeal_mailer_spec.rb              # new
spec/requests/dsa_appeals_controller_spec.rb        # new
spec/requests/my_appeals_controller_spec.rb         # new
spec/requests/admin/dsa_appeals_controller_spec.rb  # new
spec/requests/dsa_notices_controller_spec.rb        # existing regression
spec/system/dsa_appeal_mode_spec.rb                 # new: sign-in, redirect, layout
frontend/discourse/tests/integration/components/dsa-appeals/*-test.gjs   # new
frontend/discourse/tests/acceptance/dsa-appeals-test.js                  # new
```

**Structure Decision**: Core monorepo, following the existing DSA layout: `app/services/dsa*` for services, `lib/dsa/` for
helpers, `app/models/dsa*` for models, `app/controllers/dsa_*` for controllers, `frontend/discourse/app/components/dsa-*` for
UI, and `frontend/discourse/app/components/reviewable/*` for queue items. Business logic goes in `Service::Base` services,
so controllers only map results to responses. The case is a separate table from the Reviewable (R1), and the Reviewable is
the queue item.

## Implementation phases (input to tasks)

Phases are ordered by dependency. `/speckit-tasks` turns them into dependency-ordered tasks. Each phase ends with its
quickstart scenario passing.

1. **Foundation**: settings and validators; migrations (additive, then SQL backfill, then constraints); `RecordCase` and the
   per-year sequence; `decision_type`, `performed_by_id` and window stored on statements; `DsaStatementOfRecord.record!`
   calls `RecordCase` for appealable types only (R2, R3, R5, R20). **Scenario 7.**
2. **Notice linkage (blocked on R4 owner answer)**: `ReviewableDsaNotice` created on submission; `no_action` statement;
   notice parties. User Story 4 needs this. **Scenario 4, step 1–2.**
3. **Messages (FR-003)**: reference and "Appeal this decision" link in decision messages; email line suppressed when
   appeals are enabled. **Scenario 1.**
4. **Party access**: verification generalised (R7); access grant cookie (R8); lookup with neutral not-found; join rules
   (FR-011); case page data with the presenter (R17). **Scenarios 4 and 5.**
5. **Filing, thread and evidence**: `FileAppeal`, `PostToThread`, `AttachEvidence` with snapshots (R10); uploads through
   the case-scoped endpoint (R10 OPEN RISK). **Scenario 2, steps 4–5.**
6. **Appeal mode**: sign-in gate (R9); My appeals; redirects and layout. **Scenario 2, steps 1–3, 6–7.**
7. **Review and outcomes**: `ReviewableDsaAppeal` actions; `Decide`; `ApplyOutcome` with retry (R6); suspension and
   silence rescheduling; notifications and party email (R11); reassignment; timeline. **Scenario 3.**
8. **Case file, register, export, dashboard, FR-045 admin notice, settlement links**. **Scenario 6.**

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution has no ratified principles, so there are no constitution violations. The table records the structural
choices that add moving parts, so a reviewer can see why each one exists.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Case row (`dsa_appeals`) plus a `ReviewableDsaAppeal` queue item (two rows per case) | The queue needs claim, notes, history, versioning and filters; the case needs party data and a bigint target | Statement UUIDs cannot be a Reviewable target (`target_id` is bigint); putting party data on Reviewable would blur its generic fields (R1) |
| `ReviewableDsaNotice` (new reviewable type for notices) | FR-002 and FR-011 need notices to be closable and linkable, and no core path exists today | Recording "no action" without a notice reviewable would make FR-002 untestable; see R4 OPEN RISK |
| Dedicated thread tables instead of a Discourse topic | Accountless parties cannot be topic participants, and a PM would show staff identities | A private topic would expose staff identity and cannot include accountless parties (R10) |
| Signed access cookie instead of a server-side grant store | No extra store; expiry is enforced by the verifier | Redis grants could be evicted and lose access silently; a signed cookie cannot be revoked, which is accepted for v1 (R8) |
| Per-year counter table for references | Consecutive, unique numbers under concurrency | `MAX()+1` races under concurrent decisions; a Postgres sequence per year needs dynamic DDL (R2) |

## Risks and open items

These come from research.md. Each one is a decision or an owner answer the team needs, not a blocker for the design as a whole:

- **R4 (blocking for FR-002, FR-011, User Story 4)**: how notices enter the review queue is not in core. The plan assumes `ReviewableDsaNotice`.
- **R10 (security-sensitive)**: accountless and representative uploads have no existing access mechanism.
- **R9 (trace first)**: the suspended-session request path must be traced before appeal mode is built.
- **R3**: queued-post rejection is mapped to "post removed"; the spec owner should confirm.
- **R2**: notice references (`DSA-<id>`) and case references (`DSA-<year>-<6 digits>`) look alike; the notice format is unchanged.
- **Legal**: settlement-body list (R16), representative access (spec risk 16).
