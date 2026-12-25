# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` (no git branch exists; Spec Kit feature id only) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Add built-in appeals for moderation decisions (EU DSA Art. 20) to Discourse core, behind `dsa_appeals_enabled` (default off, requires `dsa_reporting_enabled`). Technical approach (details in [research.md](./research.md)):

- Extend the existing `DsaStatementOfRecord` with a unique, year-sequenced case reference and appeal deadline (backfilled); add new tables for appeal cases, parties, thread messages, evidence, case access grants, events, and an anonymised register view ([data-model.md](./data-model.md)).
- Keep the case thread in its own table (not Topic/Post), so it cannot leak through search, lists, feeds or profiles by construction (FR-034).
- Implement business logic as `Service::Base` services under `app/services/dsa/appeals/`, exposed by conventional Rails controllers/serializers ([contracts/](./contracts/)). The JSON:API Kit is **not** used or changed (see Constitution Check).
- Appeal mode for suspended members is enforced server-side in `ApplicationController` and `Guardian` (not only in the Ember layout): a session flag plus an allow-list of appeal endpoints; the suspended-login block in `SessionController#login_error_check` is relaxed for members with an appealable decision.
- Reviewer routing via category moderation groups/appeals group with decision-maker exclusion; outcomes applied by an idempotent, retrying job (24 h) that reuses `PostDestroyer`, `PostRecovery`/`Post#unhide!`, `UserSilencer`, `UserSuspender` inverses and the review queue.
- Frontend: new `appeals` Ember routes (My appeals, case page, public register), an appeals layout for appeal mode, a new Review → Appeals tab, admin dashboard summary and CSV export; built from ui-kit `d-*` primitives and FormKit.

## Technical Context

**Language/Version**: Ruby 3.3+ / Rails (repo version), TypeScript/JavaScript (Glimmer `.gjs`, Ember) on the existing pnpm toolchain

**Primary Dependencies**: Rails, `Service::Base`, Guardian, Sidekiq jobs, `RateLimiter`, `PrettyText`, `UploadReference`, existing `Dsa::*` notice verification (`Dsa::NoticeVerification`, `Dsa::NoticeRateLimiter`), Reviewable framework, FormKit, ui-kit

**Storage**: PostgreSQL (new migrations under `db/migrate`, per `.skills/discourse-migration`); Redis for rate limits and register cache

**Testing**: RSpec (`bin/rspec`; models, services, requests, jobs, system with page objects) and QUnit (`bin/qunit`; components, acceptance); per `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`

**Target Platform**: Linux server web app; modern browsers, mobile web

**Project Type**: Web application (Rails backend + Ember frontend in one monorepo, core)

**Performance Goals**: Outcome applied ≤5 min for 99% (SC-006); register reflects a decision ≤1 h (SC-009, anonymous cache); case page and My appeals use indexed lookups, no N+1

**Constraints**: No staff/flagger identity on any party-visible surface (FR-033); appeal-mode restriction enforced for raw JSON too (FR-019); reference non-enumerable (FR-011); rate limits on all accountless paths (FR-042); all strings translatable, sentence case; Dsa code stays generic in core comments

**Scale/Scope**: ~42 FRs, 7 user stories; up to ~10^4 cases/year on large sites; 10 evidence items and 20,000-char text per appeal

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so no project-specific constitutional gates exist. The binding rules are `CLAUDE.md`; gates derived from it:

| Gate | Status |
|---|---|
| JSON:API Kit: no framework change without owner (`@Flink`, CODEOWNERS) approval | PASS — feature uses classic controllers/serializers; no change under `lib/json_api_kit`, `app/controllers/json_api_kit`, `config/initializers/json_api_kit.rb`, `config/api_changes`. If a task later needs the Kit, stop and ask `@discourse/dev-xp`. |
| Business logic in `Service::Base` services | PASS — see Project Structure |
| Authorization through Guardian (`user.guardian`) | PASS — `Guardian::AppealGuardian` module + appeal-mode guard |
| Frontend uses ui-kit/FormKit/BEM, translatable sentence-case strings | PASS (planned) |
| Migrations follow `discourse-migration` skill (backfill in post-migration/job, no long locks) | PASS (planned) |
| Site settings follow `discourse-site-settings` skill | PASS (planned) |
| Security: CSRF, XSS (cooked via `PrettyText`, escaped), rate limits, no SSRF (evidence links are parsed, never fetched server-side except previews via existing oneboxing) | PASS (planned) |
| TypeScript Fields/type test updated when serializers change | PASS (planned, for `CurrentUser`) |

**Post-design re-check (after Phase 1)**: PASS — design adds no violations; Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── appeals-api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
app/models/
├── dsa_statement_of_record.rb            # + case reference, appeal deadline, decision type
└── dsa/appeals/
    ├── case.rb  party.rb  message.rb  evidence.rb  access.rb  event.rb  # tables dsa_appeal_*
app/services/dsa/appeals/
├── file_appeal.rb  post_message.rb  join_case.rb  remove_representative.rb
├── verify_case_access.rb  request_case_verification.rb
├── route_case.rb  reassign_case.rb  decide_case.rb  apply_outcome.rb
├── capture_evidence.rb  export_register.rb
app/controllers/
├── dsa/appeals_controller.rb             # members, parties (case page, messages, evidence)
├── dsa/appeal_access_controller.rb       # accountless: lookup, verify, join
├── dsa/appeals_register_controller.rb    # public register + admin CSV/stats
└── review_appeals_controller.rb          # reviewer queue, assign, decide
app/serializers/dsa/appeals/              # party-safe vs reviewer serializers (separate classes)
app/jobs/regular/dsa_apply_appeal_outcome.rb, scheduled/dsa_appeal_overdue_and_alerts.rb
app/mailers + app/views: case reply digest (hourly), outcome, accountless access emails
lib/dsa/appeals/{case_reference.rb,appeal_mode.rb,party_timeline.rb,attribution.rb}
lib/guardian/appeal_guardian.rb           # can_appeal?, can_view_appeal_case?, can_decide_appeal?
lib/dsa/appeal_instructions.rb            # extended: reference + link replaces email line
lib/reviewable_moderation_actions.rb, app/models/reviewable.rb, app/services/user_suspender.rb
                                          # hook points: record reference, message options, "no action"
app/controllers/session_controller.rb, application_controller.rb  # appeal mode
config/{routes.rb,site_settings.yml,locales/server.en.yml,locales/client.en.yml}
db/migrate/*_create_dsa_appeal_*.rb, db/post_migrate/*_backfill_dsa_case_references.rb
frontend/discourse/app/
├── routes/{appeals,appeal,appeals-register}.js  + templates (.gjs)
├── components/appeals/*                  # case page, decision panel, evidence card, composer
├── components/reviewable/appeals-*.gjs   # Review → Appeals tab, timeline integration
├── components/admin/appeals-*.gjs        # dashboard summary, export
└── data/                                 # WarpDrive models only if shared (see warpdrive skill)
spec/{models,services,requests,jobs,system,lib}/…dsa/appeals…  and frontend tests
```

**Structure Decision**: Single Discourse monorepo, core feature (Rails + Ember), namespaced under `Dsa::Appeals`, mirroring the existing `Dsa::` notice code. Party-safe and reviewer-facing representations use separate serializers so identity fields cannot be added by accident.

## Complexity Tracking

No constitution violations to justify. Notable but deliberate design choices (own thread table; server-side appeal mode) are explained in [research.md](./research.md).
