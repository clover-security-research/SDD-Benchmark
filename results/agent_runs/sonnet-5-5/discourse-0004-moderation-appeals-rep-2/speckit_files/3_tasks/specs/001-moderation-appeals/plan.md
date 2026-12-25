# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Built-in appeals for DSA moderation decisions, shipped in Discourse core behind `dsa_appeals_enabled` (requires `dsa_reporting_enabled`). Approach, extending the existing `DsaStatementOfRecord` / `Dsa::Notice` code:

- **Decision = statement of record.** Add a reference (`DSA-<year>-<6 digits>`), decision type, appeal deadline, decided-at, origin category and a party-safe snapshot to `dsa_statement_of_records`. References come from a per-year counter row incremented atomically inside `record!`. A "No action" notice closure becomes a new reviewable action that records a statement.
- **Case = new tables, not topics.** `dsa_appeal_cases`, `dsa_appeal_parties`, `dsa_appeal_posts` (append-only conversation), `dsa_appeal_evidence`, `dsa_appeal_accesses` (30-day browser access), `dsa_appeal_events` (reviewer-only timeline). A dedicated store keeps the conversation out of search, feeds, sitemaps and notifications by construction (FR-012) and makes append-only (FR-013) and party-safe serialization (FR-033..035) simple.
- **Business logic in `Service::Base` services** under `app/services/dsa/appeal/…` (file, post, join, verify, decide, apply outcome, reassign, hide post, remove representative, export). Outcome application is a retrying job that acts as the system user (FR-027..029).
- **Authorisation in Guardian** (`DsaAppealGuardian`-style mixin) plus a party-context object for accountless parties; decision-maker and party exclusion enforced in one place.
- **Appeal mode** is a server-side allowlist in `ApplicationController` driven by a session flag set at login for suspended users with an appealable decision (FR-019..022).
- **Party-safe views** are separate serializers fed by a purpose-built `PartyView` presenter; the reviewer timeline is a different serializer behind reviewer Guardian checks.
- **Frontend**: Ember routes/components under `frontend/discourse/app` (My appeals, case page, `/appeals` join page, appeal-mode layout, public register, review Appeals tab, admin export/summary), built from ui-kit primitives, FormKit and the standard editor.

## Technical Context

**Language/Version**: Ruby 3.3+ / Rails 8.1 (migrations are `Migration[8.1]`), TypeScript/JavaScript (Ember Octane, Glimmer `.gjs`), SCSS

**Primary Dependencies**: Existing Discourse internals: `Service::Base`, Guardian, Reviewable, `UserSilencer`/`UserSuspender`, `PostDestroyer`/`PostRecovery`, `PostActionCreator`-adjacent hide/unhide, `UploadCreator`, `RateLimiter`, `Jobs`, `StaffActionLogger`, `Dsa::NoticeVerification` (6-digit code), `SystemMessage`, MessageBus, FormKit, ui-kit, WarpDrive models. No new gems.

**Storage**: PostgreSQL. New tables listed in [data-model.md](./data-model.md); additive columns on `dsa_statement_of_records`; Redis only for rate limits (`RateLimiter`). Uploads via the existing upload store.

**Testing**: RSpec (models, services, requests, jobs, system via page objects), QUnit (components/routes/acceptance with pretender). See `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Target Platform**: Discourse web app (Linux server, evergreen browsers, mobile web).

**Project Type**: Web application (Rails backend + Ember frontend in one monorepo; no plugin: ships in core).

**Performance Goals**: Case page and My appeals respond comparably to other single-resource endpoints (no N+1; preloaded serializers). Register is anonymous and cached (anon cache). Outcome applied ≥99% within 1 hour (SC-006): job enqueued immediately after commit, retries for 24 h.

**Constraints**: Server-enforced appeal mode; no party-visible leak of moderator, reviewer or flagger identity; reference alone grants nothing and does not reveal existence; append-only submissions; 50–20,000 char explanation; ≤10 evidence items per submission; retry window 24 h; access lasts 30 days from verification.

**Scale/Scope**: Per site, thousands of decisions per year; cases are a small fraction. Register paginated by year/outcome. ~10 user stories, 45 FRs, ~7 new tables, ~12 services, ~8 controllers, ~10 frontend routes.

**Unknowns**: none remain; all resolved in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there is nothing project-specific to gate on. In its place the binding project rules in `CLAUDE.md` and the repo skills are used as the gates:

| Gate (source) | Status |
|---|---|
| Business logic in `Service::Base` services, thin controllers (CLAUDE.md Services) | PASS – all case logic is in services |
| Guardian for authorisation; `user.guardian` shorthand (Security) | PASS – new Guardian mixin; party context for accountless |
| State changes via POST/PUT/DELETE with CSRF (Security) | PASS; accountless endpoints use session-bound CSRF, no cookie auth bypass |
| Validate client + server, length limits (Security) | PASS – contract validations 50–20,000, ≤10 evidence |
| XSS: no `{{{}}}`/`innerHTML`, cook/sanitize (Security) | PASS – posts cooked; case file escapes; CSV neutralised |
| JSON:API Kit is owner-controlled (CLAUDE.md) | PASS – feature **does not use or change** the Kit; plain controllers/serializers like `dsa_notices`. No `CODEOWNERS` Kit paths touched. |
| HTTP codes (204/200/201) | PASS – see contracts |
| Migrations skill; additive, no destructive change | PASS – see data-model |
| Site settings skill; `dsa_*` area `experimental` like siblings | PASS |
| Translatable strings, sentence case, BEM, ui-kit, FormKit, no empty backing classes | PASS (frontend plan) |
| Comments terse; in core never name plugin features/libs | PASS – chat statements handled by mechanism (`appealable` flag), not by naming the plugin |
| Types for platform-level frontend; Model `Fields` update when serializers change | Applies to new WarpDrive models; tracked in tasks |
| Lint once at the end (`bin/lint --fix`) | Tracked for implementation |

No violations → Complexity Tracking is empty. **Re-check after Phase 1 design: PASS** (design adds no Kit change, no plugin, no new dependency; the only structural addition is a dedicated case store, justified in research R1).

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── party-endpoints.md       # member + accountless/representative HTTP contract
│   ├── reviewer-admin-endpoints.md
│   ├── public-register.md
│   └── appeal-mode-allowlist.md
├── checklists/requirements.md
└── tasks.md                     # created later by /speckit-tasks
```

### Source Code (repository root)

```text
db/migrate/                                   # additive: statement columns, case tables, counters, backfill
config/site_settings.yml                      # dsa_appeals_* settings
config/locales/{server,client}.en.yml         # all strings
config/routes.rb

app/models/dsa/appeal_{case,party,post,evidence,access,event}.rb
app/models/dsa/reference_counter.rb
app/models/dsa_statement_of_record.rb         # reference, deadline, decision_type
app/models/reviewable.rb                      # "no action" hook; record! wiring

app/services/dsa/appeal/                      # file, post_reply, add_evidence, join, request_code, verify_code,
                                              # decide, reassign, hide_post, remove_representative, route_case
app/services/dsa/close_notice_no_action.rb
app/jobs/regular/dsa_apply_appeal_outcome.rb  # retries up to 24h
app/jobs/regular/dsa_appeal_digest.rb         # hourly accountless digest
app/jobs/scheduled/dsa_appeal_backfill.rb     # or one-off post-migration job
app/mailers/dsa_appeal_mailer.rb
app/controllers/dsa_appeals_controller.rb     # party pages + data
app/controllers/dsa_appeal_posts_controller.rb
app/controllers/dsa_appeal_access_controller.rb
app/controllers/dsa_appeals_register_controller.rb
app/controllers/admin/dsa_appeals_controller.rb
app/controllers/reviewables_… / dsa_appeal_reviews_controller.rb
app/controllers/concerns/appeal_mode.rb       # allowlist enforcement
lib/dsa/{appeal_instructions,appeal_party_view,appeal_outcome,appeal_case_file,reference}.rb
lib/guardian/dsa_appeal_guardian.rb
app/serializers/dsa_appeal_*_serializer.rb    # party-safe vs reviewer serializers kept separate

frontend/discourse/app/
├── routes/{my-appeals,appeal-case,appeals,appeals-register}.js
├── components/dsa-appeals/                   # decision panel, thread, composer, evidence card, join form
├── data/models/dsa-appeal-*.ts               # WarpDrive models + type tests
├── routes/review/appeals / admin routes      # reviewer queue tab, timeline, export
└── (SCSS) frontend/discourse/app/styles/…    # BEM

spec/{models,services,requests,jobs,lib,system}/…   # mirrored, plus page objects and fabricators
frontend/discourse/tests/{unit,integration,acceptance}/…
```

**Structure Decision**: Single Discourse monorepo, core feature (not a plugin), mirroring the sibling `Dsa::*` namespace (`app/services/dsa`, `app/models/dsa`, `lib/dsa`) and `dsa_notices` controller conventions.

## Complexity Tracking

No constitution violations to justify.
