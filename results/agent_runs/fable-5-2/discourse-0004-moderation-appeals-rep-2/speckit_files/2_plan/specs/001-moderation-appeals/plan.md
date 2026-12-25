# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give every moderation decision recorded as a statement of reasons, and every notice closed with no action, a case (`DSA-<year>-<6 digits>`) that its parties can appeal inside Discourse, that an independent reviewer decides under a new **Review → Appeals** tab, and whose outcome the system applies by itself.

Technical approach, from [research.md](./research.md):

- A `dsa_cases` row is written in the same transaction as the statement in `Reviewable#perform`, recording who decided, the target, the content as decided and exactly what the action changed. `dsa_appeals` (unique per case) carries the appeal state.
- Conversations, evidence and files live in dedicated tables, never in topics or posts, so no existing surface (search, lists, feeds, digests, webhooks, mentions) can carry them.
- Party, reviewer and register data are rendered by separate serializer families; party serializers have no staff or other-party attributes at all.
- A suspended member is never `current_user`. A separate `appeal_mode_user`, derived per request from the browser session only, is honoured by the appeals party controllers alone; everything else stays anonymous and is additionally refused.
- People without an account get a case-bound email code and a 30-day, single-case browser grant. The reference is never a credential.
- Outcomes are applied by an idempotent job that reverses only state still attributable to the decision under appeal.
- Conventional controllers, `Service::Base` services and `ApplicationSerializer`s. No change to the JSON:API Kit.

## Technical Context

**Language/Version**: Ruby (version pinned by the repository's Gemfile) on Rails (existing migrations target ActiveRecord 8.1); JavaScript/TypeScript with Ember 7.3 and Glimmer components (`.gjs`); Node ≥ 22.22

**Primary Dependencies**: Rails, ActiveRecord, Sidekiq 7 (`Jobs::Base`), `Service::Base` service framework, ActiveModel serializers (`ApplicationSerializer`), `Guardian`, `RateLimiter`, `SiteSetting`, `Email::Sender` / `Email::BuildEmailHelper`, `UploadCreator`, `Oneboxer` / `FinalDestination`; frontend ui-kit (`d-*`), FormKit, `ajax`, PreloadStore. No new gems or npm packages.

**Storage**: PostgreSQL (8 new tables, 6 new columns on `dsa_notices`, enum additions); Redis for short-lived access codes and rate limits; existing upload store for evidence files

**Testing**: RSpec (`bin/rspec`: model, service, guardian, request, job, mailer and system specs with page objects), QUnit (`bin/qunit`), `bin/lint`

**Target Platform**: Discourse core (Linux server, Docker deployments); evergreen desktop and mobile browsers

**Project Type**: Web application: Rails backend with an Ember frontend in one repository

**Performance Goals**: Appeal-mode eligibility adds at most one indexed query, and only on requests whose session belongs to a suspended account; reference allocation adds one upsert per decision; register and queue lists are paginated and index-backed; 99% of outcomes applied within 5 minutes of the decision (SC-005)

**Constraints**: Off by default; active only with `dsa_appeals_enabled` and `dsa_reporting_enabled`. Zero-downtime migrations (pre-deploy additive only, no application code in migrations). Appeal mode is an allow-list enforced server-side on every request. Party-facing payloads, emails and the case file carry no staff identity and no other party's data. Uniform responses for unknown and unauthorized cases. All display strings translatable, sentence case. No changes under the JSON:API Kit paths in `CODEOWNERS`.

**Scale/Scope**: Sites from one moderator to thousands of decisions per year; 7 user stories, 68 functional requirements; about 20 endpoints, 14 services, 5 jobs, 2 mailers, 6 site settings, 5 Ember routes

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. It was left untouched (ratifying a constitution is `/speckit-constitution`'s job). The binding project rules are those in the repository's agent guide (`CLAUDE.md` / `AGENTS.md`); they are used as the gates here.

| Gate (source: project guide) | Pre-research | Post-design |
|---|---|---|
| Use existing languages, frameworks, structure and conventions | PASS | PASS: Rails + Ember in core, existing `Dsa` namespace extended |
| JSON:API Kit is not changed without the owner's approval | PASS | PASS: the Kit is neither used nor changed (research D14) |
| Business logic in `Service::Base` services, not controllers | PASS | PASS: every command is a service; controllers map outcomes to responses |
| Authorization through `Guardian`; state changes by POST/PUT/DELETE with CSRF | PASS | PASS: `lib/guardian/dsa_appeal_guardian.rb`; see `contracts/authorization.md` |
| Input validated server-side with length limits | PASS | PASS: service contracts carry every limit in FR-021 and the contracts |
| Migrations follow the migration skill (generators, no app code, additive pre-deploy) | PASS | PASS: additive tables and columns; backfill by SQL plus a once-off job |
| Site settings follow the settings skill (validator for dependent settings, `client` only when needed) | PASS | PASS: research D12 |
| UI from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings | PASS | PASS: research D16 |
| HTTP status conventions (201 create, 204 no body, 200 with data) | PASS | PASS: reflected in the contracts |
| Outbound requests through `FinalDestination`; no weakened TLS | PASS | PASS: link previews reuse the onebox pipeline; no new HTTP client |
| N+1 avoidance, indexes, batches | PASS | PASS: indexes listed in the data model; lists preload |
| Tests with the RSpec and QUnit skills; lint once at the end | PASS | PASS: see quickstart |
| Server payload changes for an existing frontend model update its `Fields` interface | PASS | PASS: no existing model's payload changes |
| Knowledge persisted for all developers | PASS | PASS: a developer guide page is part of the structure below |

No violations; Complexity Tracking is empty.

## Design Overview

### Phasing (maps to the spec's priorities)

| Phase | Delivers | Stories |
|---|---|---|
| A. Foundations | Settings and `Dsa::Appeals.active?`; `dsa_cases`, counters, decision capture in `Reviewable#perform`; reference in decision messages; backfill | FR-001–007, FR-064–065 |
| B. Member appeal | Parties, messages, evidence uploads and links, drafts, My appeals, case page, case file, member notifications | US1, US6 (basic) |
| C. Reviewing | Appeals tab, routing, independence, reply, assign and reassign, decide, outcome application, staff log, alerts | US2 |
| D. Appeal mode | Provider `appeal_mode_user`, sign-in branches, request guard, appeals layout, appeal-mode notifications and sign-out | US3 |
| E. No-account parties | Notice target resolution, status, No action, outcome email; email-code access and grants; reply emails and unsubscribe; locale | US4 |
| F. Representatives | Naming, joining, removing | US5 |
| G. Evidence cards | Forum-link capture with visibility rules; external previews | US6 |
| H. Transparency | Register, export with cell escaping, report, problem check | US7 |

A and B+C are the minimum viable slice. D depends on A–C. E–H are independent of each other once A–C exist.

### Integration points in existing code

| File | Change |
|---|---|
| `app/models/reviewable.rb` (`perform`) | Open a decision context and allocate the reference before the action; snapshot target state before and after; create the case and the affected-member party with the statement; link matching open notices |
| `lib/dsa/appeal_instructions.rb` | Return the case paragraph when a case is known and appeals are active; otherwise unchanged |
| `app/mailers/user_notifications.rb` (`account_suspended`, `account_deleted`) | Look up the case and pass it to the appeal instructions |
| `app/controllers/session_controller.rb` (`login_error_check`, `failed_to_login`, `login`) | Suspended branch: continue only when appeal mode is available; respond with the appeals redirect |
| `app/controllers/users/omniauth_callbacks_controller.rb` (`pre_activation_blocked_message`), `lib/auth/result.rb` (`to_client_hash`) | Same branch for social sign-in |
| `lib/auth/default_current_user_provider.rb`, `lib/current_user.rb` | Add `appeal_mode_user`; the existing suspended safeguard is unchanged |
| `app/controllers/application_controller.rb` | First `before_action`: refuse or redirect appeal-mode requests unless the controller declared `allow_in_appeal_mode` |
| `app/services/user_destroyer.rb` | Before deleting a user with cases inside their window: keep an email digest on the party; record screened-entry ids for a deletion decision |
| `app/models/dsa/notice.rb`, `app/services/dsa/submit_notice.rb` | Resolve and store the target; status and case link |
| `app/models/notification.rb`, `app/models/user_history.rb`, `app/services/staff_action_logger.rb` | New notification type and staff actions |
| `app/jobs/regular/export_csv_file.rb`, `lib/guardian.rb` (`can_export_entity?`) | New admin-only entity; cell escaping |
| `app/models/report.rb`, `app/models/problem_check.rb` | Register the report and the problem check |
| `config/site_settings.yml`, `lib/site_settings/validations.rb`, `config/locales/{server,client}.en.yml`, `config/routes.rb` | Settings, validators, strings, routes (`:reference` constrained to `/DSA-\d{4}-\d{6}/`) |
| `frontend/discourse/app/routes/app-route-map.js`, `components/reviewable/nav.gjs`, `services/restricted-routing.js`, `controllers/application.js`, login components | Routes, Appeals tab, appeal-mode redirect and layout, post-sign-in redirect |

### Services (`Service::Base`)

`Dsa::Appeal::File`, `Dsa::Appeal::Reply`, `Dsa::Appeal::TeamReply`, `Dsa::Appeal::Assign`, `Dsa::Appeal::Reassign`, `Dsa::Appeal::Decide`, `Dsa::Appeal::RetryApplication`, `Dsa::CaseAccess::RequestCode`, `Dsa::CaseAccess::Verify`, `Dsa::CaseParty::AddRepresentative`, `Dsa::CaseParty::RemoveRepresentative`, `Dsa::Evidence::Upload`, `Dsa::Appeal::SaveDraft`, `Dsa::Notice::CloseWithNoAction`.

Supporting classes: `Dsa::Appeals` (activation, eligibility), `Dsa::DecisionContext`, `Dsa::Case::Recorder` (state diff and case creation), `Dsa::Appeal::Router`, `Dsa::Appeal::OutcomeApplier` (one applier per measure type), `Dsa::Evidence::Capturer`, `Dsa::CaseAccessCode`, `Dsa::CaseFile`, `Dsa::RegisterQuery`, `Dsa::TeamName`.

### Jobs

`Jobs::ApplyDsaAppealOutcome` (regular, retried for 24 hours, at-most-once effect), `Jobs::DsaCaseAccessCode` (sends a code only to an associated address), `Jobs::DsaAppealPartyEmail` (reply, outcome, invitation; hourly throttle), `Jobs::CaptureDsaEvidence`, `Jobs::BackfillDsaCases` (once-off), plus a scheduled `Jobs::DsaAppealsMaintenance` (purge expired grants and pending evidence, clear stale email digests, alert on unassignable appeals and failed applications).

### Risks to watch during implementation

| Risk | Mitigation |
|---|---|
| A login path grants a session to a suspended user before all checks ran | One spec per login method (password, passkey, email link, OTP, login code, invite code, DiscourseConnect, social, with and without 2FA) asserting order and the ineligible case |
| A controller outside the allow-list answers an appeal-mode request | Request spec iterating representative routes plus a spec that fails if any controller other than the appeals party controllers declares `allow_in_appeal_mode` |
| Staff or other-party data added to a party serializer later | Serializer specs asserting the exact attribute set; raw-payload privacy sweep in system specs |
| Outcome application racing a new moderation action | Row locks on appeal and target; marker comparison inside the same transaction |
| Reference allocation contention on busy sites | Single-row upsert held only for the moderation transaction; measured in a concurrency spec |
| Decision messages built outside `Reviewable#perform` | Fallback to the email line when no case is known; spec for each of the nine call sites |

### Open points for human confirmation

Planning made these calls without a reviewer; they are detailed in [research.md](./research.md) (D5, D7, D11, D17) and do not change the structure of the plan: login side effects in appeal mode; evidence files on sites without secure uploads; automatic linking of notices to decisions by target; no reply emails to suspended members. The nine departures from the PRD listed in the spec's Assumptions remain unconfirmed and this plan is built on them.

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
│   ├── public-and-admin.md
│   └── authorization.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── dsa/appeals/                 # party endpoints (the only allow_in_appeal_mode controllers)
│   │   ├── base_controller.rb       #   feature gate, acting-party resolution, uniform refusal
│   │   ├── cases_controller.rb
│   │   ├── access_controller.rb
│   │   ├── messages_controller.rb
│   │   ├── evidence_controller.rb
│   │   ├── representatives_controller.rb
│   │   ├── notifications_controller.rb
│   │   ├── session_controller.rb
│   │   ├── email_preferences_controller.rb
│   │   └── register_controller.rb
│   ├── review/appeals_controller.rb # reviewer endpoints
│   └── dsa_notices_controller.rb    # + no_action
├── models/dsa/
│   ├── case.rb  case_counter.rb  appeal.rb  case_party.rb  case_access.rb
│   ├── appeal_message.rb  appeal_evidence_item.rb  appeal_draft.rb  case_event.rb
│   ├── case_access_code.rb          # Redis
│   └── notice.rb                    # extended
├── models/concerns/reports/dsa_appeals.rb
├── serializers/dsa/
│   ├── party_case_serializer.rb  party_case_list_serializer.rb
│   ├── party_message_serializer.rb  party_evidence_serializer.rb
│   ├── reviewer_appeal_serializer.rb  reviewer_appeal_list_serializer.rb
│   ├── reviewer_conversation_serializer.rb  reviewer_evidence_serializer.rb
│   └── register_entry_serializer.rb
├── services/dsa/
│   ├── appeal/        # file, reply, team_reply, assign, reassign, decide, retry_application, save_draft
│   ├── case_access/   # request_code, verify
│   ├── case_party/    # add_representative, remove_representative
│   ├── evidence/      # upload
│   └── notice/        # close_with_no_action
├── services/problem_check/dsa_appeals_not_enabled.rb
├── jobs/regular/      # apply_dsa_appeal_outcome, dsa_case_access_code, dsa_appeal_party_email, capture_dsa_evidence
├── jobs/onceoff/backfill_dsa_cases.rb
├── jobs/scheduled/dsa_appeals_maintenance.rb
├── mailers/dsa_appeal_mailer.rb
└── views/                # email templates follow the existing dsa_notice_mailer pattern

lib/
├── dsa/
│   ├── appeals.rb  decision_context.rb  appeal_instructions.rb (changed)
│   ├── case/recorder.rb
│   ├── appeal/router.rb  appeal/outcome_applier.rb  appeal/outcome_appliers/*.rb
│   ├── evidence/capturer.rb
│   ├── case_file.rb  register_query.rb  team_name.rb  appeal_rate_limiter.rb
│   └── csv_cell.rb
├── guardian/dsa_appeal_guardian.rb
└── auth/default_current_user_provider.rb (changed)

db/migrate/               # create tables, add notice columns, backfill references (SQL only)
config/                   # site_settings.yml, routes.rb, locales/server.en.yml, locales/client.en.yml

frontend/discourse/app/
├── routes/appeals/{index,case,register}.js
├── routes/review/appeals/{index,show}.js
├── templates/appeals/*.gjs  templates/review/appeals/*.gjs
├── components/dsa-appeals/
│   ├── case-list.gjs  case-entry-form.gjs  case-page.gjs  decision-panel.gjs
│   ├── conversation.gjs  appeal-form.gjs  evidence-picker.gjs  evidence-card.gjs
│   ├── representatives.gjs  appeal-layout.gjs  register-table.gjs
│   └── review/{queue.gjs,case.gjs,timeline.gjs,decide-form.gjs,reassign-modal.gjs}
├── components/dsa-notice-no-action.gjs
├── services/appeal-session.js
├── lib/notification-types/dsa-appeal-update.js
└── (changed) routes/app-route-map.js, components/reviewable/nav.gjs,
    services/restricted-routing.js, controllers/application.js

app/assets/stylesheets/common/components/dsa-appeals.scss

spec/
├── models/dsa/  services/dsa/  lib/dsa/  lib/guardian/dsa_appeal_guardian_spec.rb
├── requests/dsa/appeals/  requests/review/appeals_controller_spec.rb
├── jobs/  mailers/  serializers/dsa/
├── system/dsa_appeals/  system/page_objects/pages/dsa_appeal*.rb
└── fabricators/dsa_*_fabricator.rb

frontend/discourse/tests/{integration/components/dsa-appeals,acceptance,unit/services}/

docs/developer-guides/docs/03-code-internals/   # one page: appeals architecture and the appeal-mode allow-list rule
```

**Structure Decision**: Single repository, Rails backend plus Ember frontend, all in core under the existing `Dsa` namespace and its existing directories (`app/models/dsa`, `app/services/dsa`, `lib/dsa`). Party endpoints are grouped under `app/controllers/dsa/appeals/` so that the appeal-mode allow-list is one directory with one base controller; reviewer endpoints sit beside the review queue under `/review/appeals`. No plugin changes are required: plugin reviewables get cases through the hook in `Reviewable#perform`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
