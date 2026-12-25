# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` (no git branch created; working tree stays on its current branch) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Add in-app appeals for DSA moderation decisions to Discourse core, behind `dsa_appeals_enabled` (off by default, inert unless `dsa_reporting_enabled`). Each existing `DsaStatementOfRecord` gains a case reference (`DSA-<year>-<6 digits>`), an access code and an appeal deadline. A new `DsaAppeal` case owns parties, a private case conversation, evidence snapshots, a timeline and an outcome. Outcomes are applied by a background job that reuses the existing suspend/silence/recover/hide behaviours. Server-side work is Rails (Service::Base services, Guardian, standard controllers); the UI is Ember/Glimmer (My appeals, case page, review-queue "Appeals" tab, register, admin export). Suspended-user "appeal mode" is enforced in the Rails request pipeline, not only in the client router.

## Technical Context

**Language/Version**: Ruby (Rails, per repo `.ruby-version`/Gemfile); JavaScript/Glimmer `.gjs` for UI (TypeScript only for platform-level code)

**Primary Dependencies**: Rails, `Service::Base`, Guardian, Sidekiq jobs (`Jobs::Base`), existing `Dsa::*` notice verification services and `Dsa::NoticeRateLimiter`, `UserSuspender`/`UserSilencer`/`PostDestroyer`/`PostRecovery`, Reviewable framework, UploadCreator/secure uploads, Notifications, `Emails::` mailers, FormKit and ui-kit (`d-*`) on the frontend. **Not** JSON:API Kit (see Constitution Check)

**Storage**: PostgreSQL. New tables `dsa_appeals`, `dsa_appeal_parties`, `dsa_appeal_accesses`, `dsa_appeal_posts`, `dsa_appeal_evidence`, `dsa_appeal_events`; new columns on `dsa_statement_of_records`; one-row-per-year counter table `dsa_case_reference_counters`. Uploads via the existing uploads table, marked secure

**Testing**: RSpec (`bin/rspec`): model, service, request, job, guardian and system specs (page objects); QUnit (`bin/qunit`) for components and the route guard

**Target Platform**: Discourse web app (Linux server, modern browsers, mobile web)

**Project Type**: web-service + SPA frontend in the existing monolith (core, not a plugin; spec says "ships in core")

**Performance Goals**: Case page and My appeals at normal Discourse page latency; register paginated and served from one indexed query; outcome application within 1 hour for ≥99% (SC-007)

**Constraints**: Reference allocation gap-free and duplicate-free under concurrency; no identity leakage to parties on any surface (FR-013); appeal-mode restriction enforced server side; accountless access limited to one case; all strings translatable, sentence case; backwards compatible when the setting is off

**Scale/Scope**: Thousands of decisions per site per year; ~7 new models, ~12 services, 5 controllers, ~8 frontend routes/components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no Spec Kit gates to violate. The binding rules are therefore the repository's `CLAUDE.md`, treated as the constitution for this plan:

| Rule (CLAUDE.md) | Status |
|---|---|
| Business logic in `Service::Base` services, thin controllers | PASS: all actions are services (see Project Structure) |
| Guardian for authorization; `user.guardian` shorthand | PASS: `AppealGuardian` extension plus an explicit party-access object for accountless parties |
| JSON:API Kit is owned by `@Flink`/dev-xp; do not change the framework without the owner's approval | PASS: the feature uses standard controllers and serializers and does **not** touch `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb` or `config/api_changes/`. If implementation finds a Kit need, stop and ask the engineer to contact `@discourse/dev-xp` |
| Migrations via `discourse-migration` skill | PASS: planned; tasks must load the skill first |
| Site settings via `discourse-site-settings` skill, admin-only, in `config/site_settings.yml` | PASS |
| UI from ui-kit, FormKit, BEM, translatable sentence-case strings | PASS |
| In core, no plugin or library names in comments/docs | PASS: noted for implementation |
| HTTP codes (201 create, 204 no-body, 200 with body) | PASS: reflected in contracts |
| Security: XSS escaping, CSRF, SSRF (`FinalDestination`) for external evidence links | PASS: external links are not fetched server-side beyond existing onebox, which already uses FinalDestination |
| RSpec/QUnit skills, `bin/lint --fix` before handoff | PASS: in quickstart |

Post-design re-check (after Phase 1): still PASS. No complexity violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── appeals-api.md        # member, party and reviewer endpoints
│   └── register-and-export.md  # public register, CSV, case file
└── tasks.md              # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
app/models/
├── dsa_appeal.rb                  # case: status, team, assignee, outcome
├── dsa_appeal_party.rb            # role, user or verified email digest
├── dsa_appeal_access.rb           # 30-day browser grant (hashed token)
├── dsa_appeal_post.rb             # case-conversation post (not a Topic/Post)
├── dsa_appeal_evidence.rb         # immutable snapshot / upload / link
├── dsa_appeal_event.rb            # timeline with `party_visible` flag
└── dsa_case_reference_counter.rb  # per-UTC-year counter (row lock)
app/services/dsa_appeal/
├── allocate_reference.rb  file.rb  join.rb  verify_access.rb  post_message.rb
├── capture_evidence.rb  route.rb  assign.rb  decide.rb  apply_outcome.rb
├── remove_party.rb  build_case_file.rb  export_register.rb
app/controllers/
├── dsa_appeals_controller.rb          # parties: show, create appeal, posts, join, case file
├── dsa_appeals_register_controller.rb # public register (+ HTML shell)
├── admin/dsa_appeals_controller.rb    # CSV export, totals, reassign
└── review/appeals via existing ReviewablesController-style route: dsa_appeals_review_controller.rb
app/serializers/dsa_appeal_party_serializer.rb dsa_appeal_reviewer_serializer.rb dsa_appeal_register_entry_serializer.rb
app/jobs/regular/dsa_apply_appeal_outcome.rb  dsa_send_appeal_reply_email.rb
app/jobs/scheduled/dsa_appeal_overdue_check.rb  dsa_appeal_outcome_failure_alert.rb
lib/dsa/appeal_instructions.rb  (extend: reference, deadline, link)
lib/dsa/appeal_mode.rb          # request restriction; used by ApplicationController
lib/guardian/appeal_guardian.rb # can_file_appeal?, can_review_appeal?, can_decide_appeal?
config/routes.rb, config/site_settings.yml, config/locales/{server,client}.en.yml
db/migrate/…  (tables, columns, backfill of references/windows)
frontend/discourse/app/routes/{my-appeals,dsa-appeal,dsa-appeals-register,review/appeals}.js
frontend/discourse/app/components/dsa-appeal/*.gjs   # case page, thread, evidence card, decision panel, form
frontend/discourse/app/templates/…  # dedicated appeals layout (no header/sidebar)
frontend/discourse/app/data/ (WarpDrive models for appeal, per discourse-warpdrive-models skill)
frontend/discourse/tests/{unit,integration,acceptance}/…
spec/{models,services/dsa_appeal,requests,jobs,lib,system}/…
```

**Structure Decision**: Core Rails + Ember monolith structure. Existing `Dsa::` services live in `app/services/dsa/`; the new feature uses a sibling `DsaAppeal::` namespace (as `DsaStatementOfRecord::` does) with a model-per-concept layout. The case conversation is a dedicated table, not a Topic, because topics/posts leak through listings, search, and moderation tooling (FR-014).

## Complexity Tracking

No constitution violations. Deliberate deviations from spec/PRD are recorded in research.md (access code, party-masked thread, server-side appeal mode).
