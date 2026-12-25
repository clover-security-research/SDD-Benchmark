# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions made without a user to answer are recorded in [research.md](research.md) (R1-R18). Entities are in [data-model.md](data-model.md), contracts in [contracts/](contracts/), and the validation guide in [quickstart.md](quickstart.md).

## Summary

Add built-in appeals for moderation decisions to Discourse core, following DSA Article 20. Every recorded statement of reasons gets a case reference. An affected member, notice submitter or representative can file an appeal, add evidence, and follow a shared thread with the reviewer. Reviewers decide with Uphold, Overturn or Modify, and the outcome applies itself with a bounded 24-hour retry. Suspended members sign in to **My appeals** in an appeal mode. A public register and an admin CSV export come from one query object.

The technical approach reuses what exists. The statement of reasons (`DsaStatementOfRecord`), the notice verification and its rate limiter, the single appeal-instruction seam (`Dsa::AppealInstructions`), `Reviewable` for queue, notes and history, `PostCreator` for the thread, and the existing user and post actions for applying outcomes. Core changes that need the most care are: the session login path and appeal-mode redirect (R8), a group-based visibility branch in `Reviewable.viewable_by` (R6), a new notice reviewable for "No action" (R5), and a party-facing timeline kept separate from the reviewer timeline (R15). The rest of the change is new code in the `dsa_*` and `Dsa::` namespaces.

## Technical Context

**Language/Version**: Ruby (Rails, Discourse core) on the backend; JavaScript and TypeScript with Glimmer `.gjs`/`.gts` templates on the frontend.

**Primary Dependencies**: Rails ActiveRecord, `Service::Base` service objects, `Reviewable` STI, `Jobs::Base` (Sidekiq), `PostCreator`, `Guardian`, Ember and Glimmer with FormKit and ui-kit primitives.

**Storage**: PostgreSQL (new tables and columns, see data-model.md). Redis for verification codes and rate limits, following `Dsa::NoticeVerification` and `RateLimiter`.

**Testing**: RSpec for models, services, requests and jobs (`bin/rspec`); QUnit for components and acceptance (`bin/qunit`); `bin/lint --fix` before handoff.

**Target Platform**: Discourse web application on Linux servers, with the Ember single-page app served to browsers. Parties without an account use the case page in a browser with no sign-in.

**Project Type**: Web application (Rails API and HTML controllers with an Ember frontend), in core.

**Performance Goals**: Outcome applied within one hour of decision in at least 99% of cases (SC-008). Median time to decision under 5 days on partner sites and 90% decided within 14 days (SC-001, SC-002). These are operational targets; the code guarantees the retry and visibility, not the reviewer's speed. The public register is served from the anonymous cache (FR-040).

**Constraints**:
- Appeal window defaults to 180 days and cannot be set below 180 (FR-004).
- Outcome retry for 24 hours, then admins alerted (FR-027).
- No moderator, reviewer or flagger identity in any party-facing surface (FR-035 to FR-037, SC-007).
- Appeals are off by default and require the statement-of-reasons feature (FR-043).
- Do not change `lib/json_api_kit`, which is owned by `@Flink` (CODEOWNERS).
- `viewable_by` is a hot query and must not regress for staff.

**Scale/Scope**: The spec gives no volume figure. The design assumes the scale of partner sites, which is thousands of decisions per year at most, and it indexes for that. Scale is an assumption, not a clarification.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (research F18). It has no ratified principles, so no constitutional gate applies. `CLAUDE.md` is applied as the governing guidance instead.

**Before Phase 0**: PASS, with notes.

| CLAUDE.md rule | How this plan meets it |
|---|---|
| Business logic in service objects (`Service::Base`) | Filing, joining, deciding and applying an outcome are service objects with contracts (`Dsa::Appeal::File`, `Dsa::Appeal::Join`, `Dsa::Appeal::Decide`, `Dsa::Appeal::ApplyOutcome`). Controllers stay thin. |
| Guardian for authorisation | New `Guardian` methods: `can_file_dsa_appeal?`, `can_view_dsa_appeal?`, `can_decide_dsa_appeal?` (decision-maker check, FR-030). |
| JSON:API Kit not changed | Endpoints use the `DsaNoticesController` pattern (R16). |
| HTTP status codes | 201 on create with data, 200 on read, 422 validation, 403 decision-maker, 404 unknown or unauthorised case, 429 rate limit (contracts). |
| XSS, no `innerHTML`, sanitised content | Thread content goes through `cook`. The frontend uses `{{}}`. Snapshots store text and cooked output from core. |
| Migrations per `.skills/discourse-migration` | Schema in `db/migrate`; backfill and large-table indexes in `db/post_migrate`, concurrent indexes. |
| Translatable strings | All party and reviewer messages use `I18n`. Sentence case. |
| ui-kit primitives and FormKit | New UI uses `d-*` components, FormKit for filing and decision forms, `DPageHeader` for admin pages (admin-ui skill). |
| Comments only where needed | Plan records decisions in research.md rather than comments in code. |
| Persist knowledge for all developers | Decisions are in `research.md`, which is committed with the spec. |

**Gate result**: PASS. Open risks are listed in research.md (open items 1-6).

**After Phase 1**: PASS, re-checked against data-model.md and the contracts. The new Reviewable types and the `viewable_by` branch are justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: findings and decisions R1-R18
├── data-model.md        # Phase 1 output: tables, enums, state transitions
├── quickstart.md        # Phase 1 output: end-to-end validation guide
├── contracts/
│   ├── appeals-http.md                   # Party, reviewer and notice endpoints
│   └── public-register-and-export.md     # Register, CSV export, dashboard
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks). Not created by /speckit-plan.
```

### Source Code (repository root)

Core Discourse, not a plugin (R1). Paths marked *new* are created by this feature. Paths without the marker already exist.

```text
app/
├── models/
│   ├── dsa_statement_of_record.rb          # changed: case_reference, decision_type, notice_id, appealable_until
│   ├── dsa_case_reference_counter.rb       # new
│   ├── dsa/
│   │   ├── notice.rb                       # existing: notice reviewable link (R5)
│   │   ├── appeal.rb                       # new: DsaAppeal (case)
│   │   ├── appeal_party.rb                 # new
│   │   ├── appeal_evidence.rb              # new
│   │   └── appeal_timeline_event.rb        # new
│   ├── reviewable_dsa_appeal.rb            # new: Reviewable STI subclass (queue, decisions)
│   └── reviewable_dsa_notice.rb            # new: Reviewable STI subclass (No action, R5)
├── services/
│   └── dsa/
│       ├── submit_notice.rb                # changed: creates ReviewableDsaNotice (R5)
│       └── appeal/                         # new
│           ├── file.rb                     # File an appeal, route it, create thread post
│           ├── join.rb                     # Verify email and join as party (FR-010)
│           ├── add_evidence.rb             # Snapshot forum links (FR-015)
│           ├── decide.rb                   # Uphold / Overturn / Modify (FR-023 to FR-025)
│           ├── apply_outcome.rb            # Apply via existing actions (FR-026, FR-027)
│           ├── route.rb                    # Category groups, appeals group, admins (FR-031, FR-030)
│           ├── case_reference.rb           # DSA-<year>-<six digits> (FR-001)
│           ├── verification.rb             # 6-digit code, rate limits (R9)
│           └── register_query.rb           # Shared by register and export (R13)
├── jobs/
│   └── regular/
│       ├── dsa_appeal_apply_outcome.rb     # new: re-enqueues for 24h (R11)
│       ├── dsa_appeal_verification.rb      # new: code email
│       └── dsa_appeal_digest.rb            # new: at most hourly digests (R12)
├── mailers/
│   └── dsa_appeal_mailer.rb                # new: code, outcome, digest (party template, FR-037)
├── controllers/
│   ├── dsa_appeals_controller.rb           # new: party endpoints (contracts/appeals-http.md)
│   └── admin/
│       └── dsa_appeals_controller.rb       # new: CSV export and dashboard (R13, R14)
└── serializers/
    ├── reviewable_dsa_appeal_serializer.rb # new: reviewer view
    ├── dsa_appeal_party_serializer.rb      # new: party view (no staff identity, FR-036)
    └── current_user_serializer.rb          # changed: in_appeal_mode

lib/
├── dsa/
│   ├── appeal_instructions.rb              # changed: appeal link when enabled (F6)
│   ├── appeal_mode.rb                      # new: eligibility for appeal mode (FR-019, FR-021)
│   └── appeal_rate_limiter.rb              # new: verification limits (R9)
├── guardian/
│   └── dsa_appeal_guardian.rb              # new: can_file / can_view / can_decide
├── reviewable/ (none new)
├── current_user.rb                         # changed: appeal-mode flag, keep F12 for other routes
└── middleware/ (none new)

app/controllers/
├── session_controller.rb                   # changed: login_error_check allows appeal mode (F11)
└── application_controller.rb               # changed: appeal-mode redirect concern (FR-020)

app/models/reviewable.rb                    # changed: viewable_by branch for appeals group (R6, F8)
app/models/post.rb, lib/post_destroyer.rb   # unchanged: reuse hide!, unhide!, recover (F14)

config/
├── site_settings.yml                       # changed: dsa_appeals_* settings (R2)
├── routes.rb                               # changed: /dsa/appeals*, /admin/dsa/appeals*, /review/... (existing perform)
└── locales/server.en.yml, client.en.yml    # changed: strings (translatable)

db/
├── migrate/                                # new migrations: counters, appeals, parties, evidence, events, statement columns
└── post_migrate/                           # new: case_reference backfill (FR-046), concurrent indexes

frontend/discourse/app/
├── routes/
│   ├── dsa-appeals.js                      # new: My appeals (appeal-mode layout)
│   ├── dsa-appeal-case.js                  # new: case page (party and verified access)
│   └── dsa-appeals-register.js             # new: public register
├── templates/
│   ├── dsa-appeals.gjs                     # new
│   ├── dsa-appeal-case.gjs                 # new: Decision panel, thread, evidence cards, status
│   └── dsa-appeals-register.gjs            # new
├── components/
│   ├── dsa-appeal/                         # new: decision-panel, evidence-card, thread, file-form, verify-form
│   ├── dsa-appeal-appeal-mode-layout.gjs   # new: replaces header, sidebar, nav (FR-020)
│   ├── reviewable/dsa-appeal.gjs           # new: reviewer item and Appeals tab (FR-022)
│   └── reviewable/dsa-notice.gjs           # new: No action action (R5)
├── services/
│   └── reviewable-dsa.js                   # existing: extended for appeal decisions
└── admin/ (admin route and template)       # new: /admin/dsa/appeals dashboard (R14)

frontend/discourse/tests/
├── acceptance/dsa-appeals-test.js          # new
└── integration/components/dsa-appeal/      # new

spec/
├── models/                                 # dsa_appeal_spec.rb, reviewable_dsa_appeal_spec.rb, dsa_statement_of_record_spec.rb (changed)
├── services/dsa/appeal/                    # service specs per service
├── requests/                               # dsa_appeals_controller_spec.rb, dsa_appeals_register_spec.rb
├── jobs/regular/                           # dsa_appeal_apply_outcome_spec.rb
├── lib/dsa/appeal_mode_spec.rb
└── system/                                 # optional end-to-end for US1 and US2
```

**Structure Decision**: Core Discourse. The Rails backend follows the existing `dsa_*` controllers and `Dsa::` namespace. The frontend follows the existing `report-illegal-content` route and `review` tree. Business logic is in `app/services/dsa/appeal/`, consistent with the `Service::Base` rule in CLAUDE.md. The thread is a private message created with `PostCreator`, like `Dsa::Notice.create_with_post!`, and the case page does not depend on the topic page (R10).

## Design notes by area

**Cases and routing.** A decision is a `DsaStatementOfRecord`. An appeal is a `DsaAppeal` (one per decision) and a `ReviewableDsaAppeal` for the queue (R3). Routing is set at filing (R7). The appeals group is made visible through a new branch of `Reviewable.viewable_by` that matches `routed_group_id`, because `reviewable_by_group_id` is ignored by the model (R6, research F9).

**Suspended members.** Login accepts a suspended member when they have an appealable decision or an open case, and sets appeal mode for the request (R8). An allowlist of routes is the only thing reachable in appeal mode.

**Outcomes.** Decide writes the outcome, then `ApplyOutcome` calls the existing user and post actions directly. The 24-hour retry is a fixed-interval re-enqueue, not Sidekiq's default backoff (R11).

**Parties and access.** Notice submitters and representatives verify email with a 6-digit code (R9). The verified cookie is 30 days and is checked against the party row on each request.

**Evidence.** A forum link is checked for visibility at save time. The snapshot is captured once and never updated (R10).

**Identity separation.** The reviewer timeline and the party timeline are separate projections of one write path (R15). The party projection never reads staff or flagger identity.

**Register and export.** One query object (`Dsa::Appeal::RegisterQuery`) drives the register, the CSV and the dashboard (R13). The register is served from the anonymous cache.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two new `Reviewable` STI types (`ReviewableDsaAppeal`, `ReviewableDsaNotice`) | Queue, assignment, notes, scores and history for appeals and for "No action" (FR-002, FR-022, FR-033, FR-034). The notice needs a close state that does not exist today (research F3). | A standalone queue duplicates the reviewer UI. A PM-only notice has no structured close state. |
| New branch in `Reviewable.viewable_by` for the appeals group | The appeals group cannot see appeals today, because `viewable_by` returns none for non-staff and `reviewable_by_group_id` is ignored (research F8, F9). FR-031 needs the group to see routed cases. | Restoring `reviewable_by_group_id` touches unrelated queues. A synthetic category pollutes category data. |
| A login exception for suspended members (appeal mode) | FR-019 and SC-005 require sign-in and a restricted session. The suspended-account error is the current behaviour (research F11). | Granting a special group changes permissions broadly and outlives the suspension. |
| Party timeline as a second projection | FR-035 to FR-037 and SC-007 require a party view with no staff identity, while FR-034 requires the full reviewer timeline. | Filtering the reviewer timeline at render time risks leaking identity on any bug. |

## Phase 0 and Phase 1 outputs

- **Phase 0**: [research.md](research.md). Findings F1-F19 and decisions R1-R18. All `NEEDS CLARIFICATION` items from Technical Context are resolved; none remained after research, because each was decided and recorded.
- **Phase 1**: [data-model.md](data-model.md), [contracts/appeals-http.md](contracts/appeals-http.md), [contracts/public-register-and-export.md](contracts/public-register-and-export.md), [quickstart.md](quickstart.md).
- **Open items carried to tasks**: research.md, "Open items for the implementation phase" (six items: setting names against PRD §11, notice triage scope, appeals-group visibility and query count, upload access for parties without accounts, deleted-account address retention and Article 21 link list, verification rate-limit tuning).
