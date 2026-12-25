# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Give everyone affected by a recorded moderation decision a private case where they can appeal, talk to the team, and get an independent decision that Discourse applies itself.

The feature is built in core on the existing DSA statements, notices and review queue. Four choices shape it:

1. **Separate storage for cases.** Threads and files live in new tables, not in topics or uploads, so they cannot appear on other surfaces (R6, R7).
2. **Appeal mode fails closed.** A suspended member is never `current_user`. A separate `appellant` identity is accepted only by controllers that opt in (R8).
3. **Cases preserve the decision when it is made**, including who is excluded from reviewing it and exactly what effect it had. Reversals check that fingerprint, so they never undo a later action (R16, R18).
4. **Separate party and reviewer serializers**, written as allowlists and tested against leaks (R6, R29).

R-numbers refer to [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby 4.0 with Rails 8.1; JavaScript (Glimmer `.gjs`) on Ember 7.3; TypeScript for changes to existing typed models

**Primary Dependencies**: Existing only: ActiveRecord, `Service::Base`, Sidekiq, MessageBus, `PrettyText`, ActionMailer, FormKit, ui-kit, `DEditor`, Uppy. No new gems or npm packages

**Storage**: PostgreSQL (ten new tables, columns on `dsa_notices`); Redis for email codes and rate limits

**Testing**: RSpec (model, service, job, request, integration, system) and QUnit

**Target Platform**: Discourse server on Linux, including multisite, subfolder, login-required, DiscourseConnect, S3 and local-upload installations; browsers supported by core

**Project Type**: Web application: Rails backend and Ember frontend in one repository

**Performance Goals**: 99% of automatic outcomes applied within one minute (SC-005). No extra queries for ordinary signed-in requests; entitlement is checked only for suspended users with a session cookie. Case page in at most 25 queries regardless of thread length

**Constraints**: Zero-downtime migrations; server-enforced confidentiality and lockdown; identical refusals; no staff or cross-party identity in party output

**Scale/Scope**: 60 functional requirements, 7 user stories, about 25 endpoints and 5 screens. Expected volume is up to tens of thousands of cases per year and tens of messages per case

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no gates. The repository's `CLAUDE.md` is used instead.

| Gate | Before research | After design |
|---|---|---|
| JSON:API Kit is not changed without its owner's approval | Pass | Pass: conventional controllers (R29) |
| Business logic in `Service::Base` services | Pass | Pass: see structure |
| Authorization in Guardian and policies | Pass | Pass: `AppealGuardian`, `ReviewerEligibility`, rechecked under lock |
| UI from ui-kit and FormKit, BEM, translated sentence-case strings | Pass | Pass: the editor needs a small `DEditor` option, added in core |
| Migration rules, no rows on new installations | Pass | Pass: additive migrations; backfill inserts nothing without statements (R27) |
| No plugin names in core comments or docs | Pass | Pass: plugins override `appealable_decision?` (R23) |
| Server changes update model types and type tests | Pass | Pass: `User` fields listed in the reviewer contract |
| No new npm imports in plugins; no TLS or SSRF exposure | Pass | Pass: external links and images are never fetched |
| No unjustified complexity | Pass | Pass: see Complexity Tracking |

No violations and no open clarifications.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── party-api.md
│   ├── reviewer-api.md
│   ├── appeal-mode.md
│   └── messages.md
├── checklists/requirements.md   # existing
└── tasks.md                     # created by /speckit-tasks
```

### Source Code (repository root)

New files:

```text
app/
├── controllers/
│   ├── appeals_controller.rb                 # pages and My appeals
│   ├── appeals/                              # access, cases, messages, files, register, notifications
│   └── review_appeals_controller.rb
├── models/appeals/                           # case, appeal, party, access, message, evidence_item,
│                                             # file, file_content, exclusion, event
├── services/appeals/
│   ├── file.rb, post_message.rb, open_case.rb, request_code.rb, replace_key.rb, end_access.rb
│   ├── assign.rb, recommend.rb, decide.rb, complete_follow_up.rb, remove_evidence.rb
│   ├── policy/                               # shared policies
│   └── action/                               # record_case, assign_references, capture_evidence, requeue_content
├── services/dsa/close_notice.rb
├── services/problem_check/                   # three checks
├── serializers/appeals/{party,reviewer}/     # no shared parent that adds fields
├── mailers/appeal_mailer.rb
├── models/concerns/reports/appeals.rb
└── jobs/
    ├── regular/                              # apply_appeal_outcome, ensure_appeal_decision_notice, notify_appeal_party
    ├── scheduled/                            # retry outcomes, reroute, assign references, purge emails and files
    └── onceoff/                              # complete snapshots
lib/
├── appeals.rb
├── appeals/                                  # entitlement, case_key, email_verification, access_cookie, renderer,
│   │                                         # forum_link, audience, router, reviewer_eligibility, signature,
│   │                                         # register_query, overturned_penalties, case_file
│   └── reversals/                            # base, post_hidden, post_removed, silenced, suspended,
│                                             # account_deleted, no_action, manual
├── dsa/content_resolver.rb
├── guardian/appeal_guardian.rb
└── validators/moderation_appeals_enabled_validator.rb
db/migrate/                                   # tables, notice columns, backfill
frontend/discourse/app/
├── routes/appeals/, templates/appeals/       # index, show, register
├── routes/review/, templates/review/         # appeals, appeal
├── components/appeals/                       # layout, join form, decision panel, thread, editor, evidence,
│                                             # outcome, reviewer panel, timeline
├── services/appeal-mode.js
└── lib/notification-types/                   # appeal-update, appeal-review
app/assets/stylesheets/common/base/appeals.scss
spec/                                         # mirrors the above, plus spec/integration/appeals and page objects
```

Main existing files to change:

| File | Change |
|---|---|
| `app/models/reviewable.rb` | Generate and pass the statement ID; record the case; `appealable_decision?` |
| `app/models/dsa_statement_of_record.rb`, `app/services/dsa_statement_of_record/classify.rb` | Accept an ID; add the classifier as an exclusion |
| `app/models/concerns/reviewable_action_builder.rb`, `lib/reviewable_moderation_actions.rb`, all `reviewable_*` models | Pass the statement ID; send the deletion email after commit |
| `lib/dsa/appeal_instructions.rb`, `lib/system_message.rb`, `lib/email/message_builder.rb`, `app/mailers/user_notifications.rb` | Render the appeal paragraph at delivery |
| `app/models/post.rb`, `lib/post_destroyer.rb`, `lib/moderation_notice.rb` | System sender; hiding without a message; statement ID |
| `app/services/user_silencer.rb`, `user_suspender.rb`, `user/silence.rb`, `user/suspend.rb`, `user/action/*` | Statement ID as an option; after-commit message; `shorten`; suppressible message |
| `app/services/user_destroyer.rb`, `user_merger.rb`, `user_anonymizer.rb` | R28; record created screening rows |
| `lib/auth/default_current_user_provider.rb`, `lib/auth/current_user_provider.rb`, `lib/current_user.rb`, `lib/auth/result.rb` | `appellant` and sign-in choke point |
| `app/controllers/application_controller.rb`, `session_controller.rb`, `users_controller.rb`, `invites_controller.rb`, `users/omniauth_callbacks_controller.rb` | Refusal filter, allowed actions, sign-in results |
| `config/initializers/004-message_bus.rb`, `012-web_hook_events.rb`, `lib/application_layout_preloader.rb` | Refuse, exclude and limit data |
| `app/models/trust_level3_requirements.rb`, `app/models/user.rb`, `lib/reviewable/author_penalty.rb` | Overturned penalties |
| `app/models/dsa/notice.rb`, `app/services/dsa/submit_notice.rb`, `app/serializers/topic_view_serializer.rb` | Content resolution, closing, notice panel |
| `frontend/discourse/app/ui-kit/d-editor.gjs`, `components/reviewable/nav.gjs`, `templates/application.gjs`, `models/user.ts` | Autocomplete option, Appeals tab, layout, types |
| `plugins/chat/app/models/chat/reviewable_message.rb` and other chat reviewables | `appealable_decision?` is false |
| `config/site_settings.yml`, `config/routes.rb`, `config/locales/{server,client}.en.yml` | Settings, routes, text |

**Structure Decision**: Core feature in the existing Rails and Ember directories, namespaced `Appeals`. No plugin and no engine (R1).

## Requirement Coverage

| Requirements | Where designed |
|---|---|
| FR-001, FR-007 to FR-010 (cases, deadlines, backfill) | data-model `appeal_cases`, `appeal_exclusions`; R3, R18, R27 |
| FR-002, FR-005 (notices) | R22; reviewer contract, Notices |
| FR-003, FR-004, FR-006 (messages) | R4, R5, R23; messages contract |
| FR-011 to FR-021 (parties and access) | data-model `appeal_parties`; R11 to R13; party contract |
| FR-022 to FR-033 (case page, confidentiality) | Party contract payload; R5, R6, R10, R24, R26 |
| FR-034 to FR-038 (filing, evidence, signatures) | R7, R14, R15; data-model `appeal_messages`, `appeal_evidence_items`. Thread writes check only party rights, never silence, suspension, trust level or approval queues (FR-035) |
| FR-039 to FR-045 (routing, review) | R16, R17; reviewer contract |
| FR-046 to FR-052 (outcomes) | R18 to R21; data-model `appeals` |
| FR-053, FR-054 (appeal mode) | R8, R9; appeal-mode contract |
| FR-055, FR-056 (register, figures) | R25; party and reviewer contracts |
| FR-057, FR-058 (settings, admin notice) | data-model Site settings; `appeals_available` problem check |
| FR-059 (audit) | data-model `appeal_events`, `UserHistory` actions |
| FR-060 (retention) | R28 |

## Key Flows

**Recording a decision**

1. `Reviewable#perform` generates a statement ID and runs the action.
2. In the same transaction it creates the statement and then the case: snapshot, audience, effect, exclusions, parties and deadline. Failure rolls back the moderation action, as statement failures do today.
3. After commit, the reference is assigned, matching open notices are closed, and messages render with the reference and key. Two minutes later a job covers anyone not yet told.

Snapshots of content must be taken *before* the action changes or deletes it, and combined with the effect afterwards.

**Deciding an appeal**

1. The reviewer sees the plan from the reversal class and is told the reason goes to everyone.
2. `Appeals::Decide` locks the appeal, rechecks that it is undecided, that the reviewer is eligible and not impersonating, and that the outcome is available. It then saves the outcome and staff log entry.
3. After commit, a job applies the reversal once, then notifies all parties. Failures retry for 24 hours (R19).

**Every request with a session cookie**

`_t` cookie → token → user. If suspended: `current_user` is nil; if entitled, `appellant` is set; the refusal filter runs before any other filter.

## Delivery Order

Each phase can ship behind `moderation_appeals_enabled` (off by default). Do not enable it on a live site before phase 4. Until phase 3, suspended members get a link they cannot use; until phase 4, so do people whose account was deleted. Until phase 5, forum links in threads render as the neutral message.

| Phase | Contents | Stories |
|---|---|---|
| 1. Foundation | Tables, backfill, references, case recording, settings, eligibility, renderer, serializers, leak specs | All |
| 2. Core loop | Decision messages, My appeals, filing, thread, reviewer queue for the appeals group, reversals, outcomes | 1 |
| 3. Appeal mode | Provider, refusal filter, sign-in paths, layout, route specs | 2 |
| 4. Notices | Closing, content resolver, guest access, email codes, requeue | 3 |
| 5. Category teams, evidence, representatives | Three parts that can proceed in parallel | 4, 5, 6 |
| 6. Register and records | Register, export, report, problem checks, retention | 7 |

Phase 3 changes authentication and should be reviewed separately from the rest.

## Main Risks

| Risk | Mitigation |
|---|---|
| Appeal mode allows something it should not | Two independent layers; spec over every route, including plugins |
| A payload identifies a moderator or reporter | Allowlist serializers; leak spec per party type; system sender |
| A reversal undoes someone else's action | Fingerprint checks under lock; overlap shown beforehand; case per overlap in specs |
| Changing `Reviewable#perform` breaks moderation | Case recording is small and synchronous only where needed; existing reviewable specs, including plugins, must pass unchanged |
| References or keys are guessed | Uniform refusals, limits per case, email and IP, 50-bit keys |
| Reporter content (text or files) identifies its author | Warning before posting (FR-026); not screened in v1 |
| Database growth from files | Caps, cleanup of unsent files, 10 MB limit |

## Decisions to Confirm Before the Beta

Made without the product manager, design or legal advisor:

1. **"Action taken" for notices** (R22): added so that submitters always get an outcome.
2. **Restrictions decided from chat flags** cannot be appealed (R23), so those suspended members cannot use appeal mode.
3. **Members without two-factor set up** are not forced to enrol in appeal mode, even where the site requires it (R9).
4. **Decided cases and suspended members**: once nothing is left to appeal, a still-suspended member reopens a decided case with their email and case key (R12).
5. **Case files kept in the database**, with a 10 MB limit even where the site allows larger uploads (R7).
6. **Decision messages come from the system user**, not the site contact (R5).
7. **External images appear as links** in case threads (R14).

The departures already listed in the specification also still need confirmation.

## Complexity Tracking

No gate violations. Three choices add code that a simpler design would avoid:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Dedicated thread and file tables | FR-027 and FR-029 | Personal messages and `Upload` are exposed on many surfaces, and one missed exclusion identifies someone |
| `appellant` identity beside `current_user` | FR-054, SC-009 | A restricted `Guardian` fails open in code that checks only `current_user` |
| Database-tracked outcome application | FR-051 | Sidekiq retries have no 24-hour limit, no visible state and no protection from double application |
