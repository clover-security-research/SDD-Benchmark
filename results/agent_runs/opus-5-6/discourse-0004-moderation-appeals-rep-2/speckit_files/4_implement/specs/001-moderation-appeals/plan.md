# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Give people affected by a moderation decision, and people whose report led to no action, a way to appeal inside Discourse. Every recorded decision becomes a case with a public reference. Parties file and discuss on a private case page, an independent reviewer decides, and the outcome applies itself.

The approach, with reasons in [research.md](./research.md):

- **Cases** are new `dsa_*` tables beside the statement of reasons, written in the same transaction as the decision. Messages go out after commit, so they can carry the reference (R2–R4).
- **Case threads** are their own table, not posts or private messages, so they cannot reach search, webhooks, feeds or plugins (R8).
- **Appeal mode** keeps `current_user` nil for suspended members. Only the appeals controllers know who they are, and everything not allowlisted is refused (R10).
- **Parties and reviewers** get separate serializers, so the party version has no field that could name a moderator (R13).
- **Outcomes** are recorded once and applied separately by a retryable job that touches only the restriction under appeal (R15).

## Technical Context

**Language/Version**: Ruby and Rails 8.1, as pinned in the repository; JavaScript/Glimmer (`.gjs`) on Ember 7.3; Node 22.22+

**Primary Dependencies**: Existing only: `Service::Base`, Guardian, Sidekiq jobs, ActionMailer with `Email::BuildEmailHelper`, `PrettyText`, `UploadCreator`, `RateLimiter`, ui-kit, FormKit. No new gems or npm packages

**Storage**: PostgreSQL (9 new tables, 2 changed), Redis (email codes and rate limits), existing upload store (local or S3)

**Testing**: RSpec (model, service, request, job, mailer, system), QUnit

**Target Platform**: Discourse web application, desktop and mobile, including multisite and subfolder installs

**Project Type**: Web application: Rails backend and Ember frontend in one repository

**Performance Goals**: 99% of outcomes applied within 1 minute (SC-005). No extra query for requests by members who are not suspended. Register pages answer from indexed queries

**Constraints**: Off by default with no visible change when off (FR-071). Zero-downtime deploy. No staff or reporter identity in any party response. No shared caching of case pages

**Scale/Scope**: 71 functional requirements, 8 user stories, 5 pages. Volume is low: at most tens of thousands of cases a year on a large site

## Constitution Check

*GATE: passed before Phase 0 and again after Phase 1.*

`.specify/memory/constitution.md` is an unfilled template and sets no rules. The repository's `CLAUDE.md` is used as the gate, as the spec directs.

| Rule | Status | How the design meets it |
|---|---|---|
| No framework change to the JSON:API Kit without owner approval | Pass | Not used and not changed |
| Business logic in `Service::Base` services | Pass | Controllers only map results to responses |
| Authorization in Guardian, plus controller checks | Pass | `Dsa::CaseGuardian` module and `Dsa::CaseViewer` |
| ui-kit and FormKit, BEM, translatable strings | Pass | No new shared primitives planned |
| Core never names plugins or libraries | Pass | Overridable `Reviewable` methods, overridden inside each plugin |
| Migrations: generators, no application code, safe order | Pass | SQL backfill, post-deploy catch-up, fresh installs gain no rows |
| Site settings: validators, descriptions | Pass | [research R19](./research.md#r19-settings) |
| Outbound requests through `FinalDestination` | Pass | External previews use the existing `Oneboxer` external path |
| Correct status codes | Pass | [contracts/http-api.md](./contracts/http-api.md) |
| Model `Fields` types follow serializer changes | Pass | Updated with `CurrentUserSerializer` |

**After design**: no new violations. Four departures from the simplest option are listed under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions and alternatives
├── data-model.md        # Tables, states, retention
├── quickstart.md        # Validation guide
├── contracts/
│   ├── http-api.md
│   ├── appeal-mode.md
│   ├── messages.md
│   └── ui.md
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── dsa_appeals_controller.rb            # My appeals, case page, filing, thread
│   ├── dsa_case_access_controller.rb        # Join by reference, code and email
│   ├── dsa_case_evidence_controller.rb      # Evidence and files
│   ├── dsa_appeals_register_controller.rb
│   ├── review_appeals_controller.rb         # Appeals tab, claim, assign, decide
│   ├── admin/dsa_appeals_controller.rb      # CSV export
│   ├── dsa_notices_controller.rb            # + close, decisions
│   ├── application_controller.rb            # + enforce_appeal_mode
│   ├── session_controller.rb, users/omniauth_callbacks_controller.rb
│   └── uploads_controller.rb                # Never serve case files
├── models/
│   ├── dsa/{case,appeal,case_party,case_access,case_message,evidence_item,case_event,case_verification}.rb
│   ├── dsa/notice.rb, dsa_statement_of_record.rb, reviewable.rb, post.rb, user.rb
│   ├── trust_level3_requirements.rb, notification.rb
│   └── concerns/reports/moderation_appeals.rb
├── services/dsa/
│   ├── appeal/{file,claim,assign,decide}.rb
│   ├── case/{request_access,verify_access,post_message,attach_evidence,reissue_code,remove_representative}.rb
│   └── close_notice.rb
├── services/problem_check/                  # No reviewer, outcome not applied, suggestion to enable
├── serializers/dsa/{party_case,reviewer_case,case_summary,appeal_list_item,register_entry}_serializer.rb
├── mailers/dsa_case_mailer.rb
├── jobs/regular/{dsa_decision_message,dsa_apply_appeal_outcome,dsa_case_reply_email,dsa_case_outcome_email,dsa_notice_outcome}.rb
├── jobs/scheduled/{retry_appeal_outcomes,reroute_appeals,clean_up_dsa_cases}.rb
└── views/dsa_appeals/case_file.html.erb

lib/
├── dsa/{decision_context,decision_type,appeal_instructions,appeal_mode,appeal_router,conflict_of_interest,
│        case_viewer,evidence_visibility,restriction_ledger,apply_outcome,reported_content,signature,
│        access_code,register_query,access_rate_limiter}.rb
├── guardian/dsa_case_guardian.rb
├── auth/default_current_user_provider.rb, current_user.rb
├── upload_creator.rb, upload_security.rb, post_destroyer.rb, system_message.rb
└── site_settings/validations.rb

config/
├── initializers/004-message_bus.rb          # Refuse appeal-mode sessions
├── routes.rb, site_settings.yml
└── locales/{client,server}.en.yml

db/
├── migrate/                                 # Tables, columns, backfill
└── post_migrate/                            # Catch-up backfill

frontend/discourse/
├── app/
│   ├── routes/{appeals,review/appeals}…, templates/…, controllers/…
│   ├── components/appeals/                  # Decision panel, thread, evidence, composer, decide form, notice close
│   ├── components/appeal-mode-layout.gjs
│   ├── components/reviewable/nav.gjs        # + Appeals tab
│   ├── templates/application.gjs            # Choose layout
│   └── lib/notification-types/moderation-appeal.js
└── tests/{integration,acceptance}/

app/assets/stylesheets/common/base/appeals.scss

plugins/{chat,discourse-ai,discourse-post-voting,live}/   # Override the two Reviewable methods where needed

spec/{models,services,lib,requests,jobs,mailers,system}/…
```

**Structure Decision**: Extend core's existing backend and frontend directories, using the `Dsa` namespace that DSA reporting already has. Class names under `app/services/dsa/case` and `app/services/dsa/appeal` nest inside the `Dsa::Case` and `Dsa::Appeal` models, as `DsaStatementOfRecord::Classify` does today.

## Requirement coverage

| Requirements | Designed in |
|---|---|
| FR-001 to FR-010: cases, references, messages | R2–R7, R17, R18; [messages.md](./contracts/messages.md) |
| FR-011 to FR-020: parties and access | R6, R12, R13; [http-api.md](./contracts/http-api.md#access) |
| FR-021 to FR-029: case page and thread | R8, R11, R13; [ui.md](./contracts/ui.md) |
| FR-030 to FR-037: filing and evidence | R9, R13, R22; [data-model.md](./data-model.md) |
| FR-038 to FR-044: suspended and silenced members | R8, R10; [appeal-mode.md](./contracts/appeal-mode.md) |
| FR-045 to FR-052: review and routing | R14, R15; [http-api.md](./contracts/http-api.md#reviewer-endpoints) |
| FR-053 to FR-059: outcomes | R15, R16; [data-model.md](./data-model.md#allowed-outcomes) |
| FR-060 to FR-064: protecting moderators, case file | R11, R13, R21; [messages.md](./contracts/messages.md) |
| FR-065 to FR-071: register, settings, logs | R19, R20; [messages.md](./contracts/messages.md#logs) |

## Delivery order

Each step can be merged with the setting off. `/speckit-tasks` breaks these down.

| Step | Delivers | Stories | Depends on |
|---|---|---|---|
| 1. Foundation | Tables, backfill, decision context, case recording, settings, `CaseViewer`, conflict rules | – | – |
| 2. Appeal | Decision messages, My appeals, case page, filing, thread, files and links | US1 | 1 |
| 3. Review | Routing, Appeals tab, decide, apply, retries, history marks | US2 | 2 |
| 4. Appeal mode | Provider, allowlist, sign-in, layout | US3 | 2 |
| 5. Accountless access | Email codes, cookies, limits; then notice closing and "no action" cases | US4 | 3 |
| 6. Representatives | Joining by code, listing, removing | US5 | 5 |
| 7. Evidence cards | Snapshots and visibility | US6 | 2 |
| 8. Register, export, reports | | US7 | 3 |
| 9. Case file | | US8 | 7 |
| 10. Hardening | Retention, erasure, admin alerts, pre-release reviews | – | All |

Steps 1–3 are the minimum viable product; a public release also needs step 4, since suspended members are the largest group of appellants. Until step 7, a forum link appears as a plain link.

## Main risks

| Risk | Handling |
|---|---|
| Appeal mode opens a gap for suspended members | `current_user` stays nil, exact allowlist, and a spec over every route including plugins |
| A staff or reporter name leaks to a party | Separate serializers, event data allowlist, and a disclosure spec that plants unique names and searches every party response, email and file |
| Changing message order breaks existing messages | With appeals off, senders keep the current path. Existing specs must pass unchanged |
| An outcome ends the wrong restriction | `RestrictionLedger` is tested on its own with overlapping, expired, lifted and shortened cases |
| Plugins override `perform_*` or send their own messages | The context wraps `perform`, and a message without a recorded case falls back to today's line |
| Case files reachable on local storage by URL | Random names, URL never disclosed, generic endpoints refuse. Residual risk noted in R9 |

## Points to confirm before release

None blocks implementation.

1. **Access code only in the emailed copy** of a decision message (R6). FR-005 and FR-014 conflict for stored on-site messages.
2. **An extra message for decisions that notify nobody today**, such as confirming an automatic hide (R7).
3. **180-day erasure** of party emails (R22), already flagged in the spec.
4. The spec's own [departures from the PRD](./spec.md#decisions-that-depart-from-the-prd) still need sign-off.

## Complexity Tracking

| Departure | Why needed | Simpler alternative rejected because |
|---|---|---|
| Own thread table instead of a private message | FR-026 bars the thread from every other surface | Each existing and future surface or plugin would need its own exclusion |
| Second identity (`appeal_user`) in the auth provider | FR-039 to FR-041 need default refusal, checked per request | A flag on `current_user` relies on every existing check remembering it |
| Two case serializers with overlapping fields | FR-060, FR-061 | Conditional attributes turn one forgotten condition into a disclosure |
| Request-scoped `DecisionContext` | Messages are sent before the decision exists | Service contracts drop unknown parameters and plugins override the actions |
