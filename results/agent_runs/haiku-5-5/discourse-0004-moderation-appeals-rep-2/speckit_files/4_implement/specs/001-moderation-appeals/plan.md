# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions and their rationale are in [research.md](./research.md). The data is in [data-model.md](./data-model.md). Interfaces are in [contracts/](./contracts/). Validation steps are in [quickstart.md](./quickstart.md).

## Summary

Add built-in appeals to Discourse's existing DSA reporting feature, in core and behind `dsa_appeals_enabled` (off by default, requires `dsa_reporting_enabled`). Every decision message carries a case reference and an **Appeal this decision** link instead of the mailbox line. Affected members, notice submitters and representatives work in one case thread with evidence cards. Suspended members sign in to an appeal-only mode. Reviewers decide appeals in the existing review queue under a new **Appeals** type, and outcomes are applied by the system with retries. A public register and a case file are also provided.

**Technical approach**: Rails service objects (`Service::Base`) for all business logic, extending the existing `Dsa::*` and `DsaStatementOfRecord` code. Appeals are a new `ReviewableAppeal` reviewable type, so the queue, notes, history and actions are reused. Appeal mode is derived per request rather than stored. Email verification reuses `Dsa::NoticeVerification`. Data goes into new PostgreSQL tables with migrations per `.skills/discourse-migration`. The frontend is Ember with `.gjs` components built from ui-kit primitives and FormKit.

## Technical Context

**Language/Version**: Ruby (Rails, as pinned in the repository `.ruby-version`); JavaScript and TypeScript (Ember/Glimmer, `.gjs`, `.gts`) with `pnpm`.

**Primary Dependencies**: Rails and ActiveRecord; `Service::Base` (`app/services`); Sidekiq jobs (`Jobs.enqueue`, `Jobs.enqueue_in`); Discourse `Reviewable` framework; `Dsa::NoticeVerification` (Redis); `StaffActionLogger`; `PrettyText` for cooking; `Oneboxer`; Ember, FormKit and ui-kit in `frontend/discourse`.

**Storage**: PostgreSQL. New tables and columns are listed in data-model.md. Redis for short-lived verification tokens (30 minutes).

**Testing**: RSpec (`bin/rspec`) for services, models, requests and system tests; QUnit (`bin/qunit`) for components and acceptance tests. Skills: `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Target Platform**: Discourse web application (Linux server, modern browsers). Mobile layout is required for appeal pages.

**Project Type**: Web application (Rails backend and Ember frontend in one repository, core feature, not a plugin).

**Performance Goals**: Case page and My appeals load within the existing core page budget. The public register endpoint is cacheable and runs on indexed columns (SC-001 and SC-002 are service targets, measured through reports, not request budgets). Outcome application completes within 24 hours (SC-008), with retries every 5 minutes.

**Constraints**:
- No new sign-in method (spec assumption). Suspended members use their usual methods.
- Evidence limit of 10 per case (FR-016). Explanation 50 to 20,000 characters (FR-015).
- Party-facing output never names a moderator, reviewer or reporter (FR-035, SC-004).
- The register has no usernames or content (FR-039, SC-009).
- Feature stays off unless the admin enables it (FR-043).
- Appeal mode permits only appeal surfaces; forum posting stays blocked (FR-022, FR-023).

**Scale/Scope**: Target users are members of sites with DSA reporting enabled that opt in. Expected volume is driven by suspensions and notice outcomes, not page traffic. The register and dashboard read from decision records and are indexed by date.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Note on source**: `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It has no ratified principles to check against. The gates below are taken from the repository's `CLAUDE.md` and project rules, which are the governing guidance in this codebase. Running `/speckit-constitution` later would make these gates formal. That step is out of scope here.

| Gate (source) | Status | How the design satisfies it |
|---|---|---|
| JSON:API Kit changes need owner approval (`CLAUDE.md`, CODEOWNERS `@Flink`) | PASS | No framework change. Uses the existing controller and serializer patterns. Nothing in `lib/json_api_kit` is touched. |
| Business logic in service objects (`CLAUDE.md`, services doc) | PASS | Each use case is a `Service::Base` class under `app/services/dsa_appeals/`. Controllers only map results. |
| Settings in `config/site_settings.yml` with i18n descriptions (`CLAUDE.md`, site-settings skill) | PASS | Four settings listed in contracts/settings-and-audit.md. |
| Migrations per `.skills/discourse-migration` | PASS, with work | Nullable columns first, concurrent indexes, backfill in `post_migrate` (data-model.md, migration notes). |
| Guardian for authorization; POST/PUT/DELETE for state changes; CSRF (`CLAUDE.md`, Security) | PASS | Every state change is a POST, PUT or DELETE. Reviewer checks go through `Reviewable.viewable_by` and `ReviewableAppeal#actions_for`, plus a server-side conflict check. |
| XSS: escaped output, sanitized cooking, no `innerHTML` (`CLAUDE.md`, Security) | PASS | Thread text is cooked by `PrettyText`. Evidence previews are sanitized. Templates use escaped `{{ }}`. |
| Outbound requests through `FinalDestination` and validated redirects (`CLAUDE.md`, SSRF) | PASS | External link previews go through `Oneboxer`, which already uses `FinalDestination`. No new outbound fetch is added. |
| HTTP status rules: 201 on create, 204 when no body, 200 with data (`CLAUDE.md`) | PASS | contracts/http-api.md assigns 201, 200, 202 and 204 per endpoint. |
| Frontend: ui-kit primitives, FormKit, BEM, sentence case, translatable placeholders (`CLAUDE.md`) | PASS, with work | Components are designed to use ui-kit and FormKit (research D15). Strings are i18n keys. |
| Model types follow the server (`CLAUDE.md`, TypeScript skill) | PASS, with work | `CurrentUserSerializer.appeal_mode` requires an update to its Fields interface and type test in the same change. |
| No plugin names in core comments or docs (`CLAUDE.md`) | PASS | This plan refers to the feature by its spec name and to DSA only as the regulation. |
| Tests written with the repository skills (`CLAUDE.md`) | PASS | Test plan in quickstart.md and the task list (next step). |
| Gate: unresolved clarifications must ERROR (speckit-plan Key rules) | PASS | research.md resolves every NEEDS CLARIFICATION. Open items O1 to O5 are verification tasks with fallbacks, not clarifications. |

**Result**: No gate fails. The unfilled constitution is recorded as a caveat above. Items marked "with work" are implementation tasks, not design violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file
├── research.md                   # Phase 0 decisions D1 to D16 and open items O1 to O5
├── data-model.md                 # Phase 1 tables, entities, transitions, privacy fields
├── quickstart.md                 # Phase 1 validation scenarios
├── contracts/
│   ├── http-api.md               # Endpoints, statuses, errors, serialization
│   └── settings-and-audit.md     # Settings, message wording, staff log, timeline, notifications
├── checklists/
│   └── requirements.md           # Spec quality checklist (existing)
└── tasks.md                      # Phase 2 output (/speckit-tasks, NOT created by this step)
```

### Source Code (repository root)

The feature is core code. It follows the existing DSA layout (`app/models/dsa/`, `app/services/dsa/`, `app/controllers/dsa_*`, `lib/dsa/`). New code is grouped under `dsa_appeals` where it is distinct.

```text
# Backend (Rails)
app/
├── models/
│   ├── dsa_appeal_case.rb                 # new: case, enums, validations (D2, D3)
│   ├── dsa_appeal_party.rb                # new (data-model)
│   ├── dsa_appeal_message.rb              # new (D11)
│   ├── dsa_appeal_evidence_item.rb        # new (D8)
│   ├── dsa_appeal_event.rb                # new (D10)
│   ├── dsa_appeal_access_grant.rb         # new (D6)
│   ├── dsa_case_reference_counter.rb      # new (D1)
│   ├── dsa_statement_of_record.rb         # changed: case_reference, affected_user_id, performed_by_id, dsa_notice_id; appealable scope
│   ├── reviewable.rb                      # changed: register ReviewableAppeal in types; viewable_by clause (D3)
│   ├── reviewable_appeal.rb               # new: STI reviewable, actions, conflict check (D2, D4)
│   ├── reviewable_flagged_post.rb         # changed: "no action" statement attributes for notice closure (D1, O1)
│   └── dsa/appeal_mode.rb                 # new: eligible?/active? (D7)
├── services/
│   ├── dsa/appeal_instructions.rb         # changed: appeal suffix when appeals enabled (contracts/settings)
│   ├── dsa_appeals/
│   │   ├── file_appeal.rb                 # new: validation, routing, assignment, events (D3, D4)
│   │   ├── request_access_code.rb         # new: anti-enumeration verification (D6)
│   │   ├── verify_access_code.rb          # new: grant creation (D6)
│   │   ├── join_case.rb                   # new: notice submitter vs representative (FR-011)
│   │   ├── post_message.rb                # new: thread messages and evidence (D8, D11)
│   │   ├── add_evidence.rb                # new: evidence limit, card snapshot (D8)
│   │   ├── decide_appeal.rb               # new: uphold/overturn/modify, conflict check (D9)
│   │   ├── reassign_case.rb               # new (FR-037)
│   │   └── apply_outcome.rb               # new: per decision type, idempotent (D9)
│   ├── dsa_statement_of_record/classify.rb  # unchanged logic; appealable after classification
│   └── user_suspender.rb                  # changed only if O3 requires a guard for Modify
├── controllers/
│   ├── dsa_appeals_controller.rb          # new: case JSON, file, mine, messages, evidence, join, filing
│   ├── dsa_appeals/access_controller.rb   # new: request-code, verify-code
│   ├── dsa_appeals/register_controller.rb # new: public register JSON
│   ├── admin/dsa_appeals_controller.rb    # new: dashboard JSON, register CSV
│   ├── reviewables_controller.rb          # changed: ReviewableAppeal filters (FR-026)
│   ├── session_controller.rb              # changed: login_error_check and failed_to_login (D7)
│   └── application_controller.rb          # changed: appeal-mode redirect and allowlist (D7)
├── serializers/
│   ├── current_user_serializer.rb         # changed: appeal_mode (include only when suspended)
│   ├── dsa_appeal_case_serializer.rb      # new: party allowlist and reviewer variant
│   └── reviewable_appeal_serializer.rb    # new
├── jobs/regular/
│   ├── dsa_appeal_outcome_apply.rb        # new: retry until first_attempt + 24h (D9)
│   └── dsa_appeal_member_email.rb         # new: non-account replies, at most once per hour (FR-050)
├── jobs/scheduled/
│   └── dsa_appeal_access_grant_cleanup.rb # new: daily (D6)
├── mailers/
│   └── dsa_appeal_mailer.rb               # new: party emails, same pattern as DsaNoticeMailer
├── services/admin_notices/                # changed: appeals suggestion problem check (FR-045)
└── views/ (if any) and templates for the case file: app/views/dsa_appeals/case_file.html.erb  # new

lib/
├── auth/default_current_user_provider.rb  # changed: appeal-mode current user, appeal surfaces only (D7)
├── auth/result.rb                         # changed: suspended result honours eligibility (D7, O2)
├── current_user.rb                        # changed: appeal-mode identity check (D7)
└── guardian/post_guardian.rb              # unchanged in behaviour: forum posting stays refused (D7)

config/
├── site_settings.yml                      # changed: four settings (contracts/settings-and-audit.md)
├── routes.rb                              # changed: /appeals/*, /admin/dsa/appeals/*, review routes
└── locales/server.en.yml, client.en.yml   # changed: strings, setting descriptions, email subjects

db/migrate/                                # new migrations, per .skills/discourse-migration
db/post_migrate/                           # backfill of case_reference for existing statements (FR-044)

# Frontend (Ember, frontend/discourse)
app/
├── routes/
│   ├── appeals.js, appeals/index.js       # My appeals
│   ├── appeals/case.js                    # case page
│   ├── appeals/join.js                    # join by reference
│   ├── appeals/register.js                # public register
│   └── admin-dsa-appeals.js               # admin dashboard and export (admin.dsa.appeals)
├── templates/                             # route templates (.gjs)
├── components/
│   ├── dsa-appeals/
│   │   ├── my-appeals-list.gjs
│   │   ├── case-page.gjs                  # Decision panel, thread, evidence cards, status
│   │   ├── decision-panel.gjs
│   │   ├── thread.gjs                     # message list with role labels
│   │   ├── evidence-card.gjs              # forum-link card
│   │   ├── evidence-form.gjs              # FormKit: upload, external link, forum link
│   │   ├── file-appeal-form.gjs           # FormKit: explanation and evidence (50 to 20,000 chars)
│   │   ├── access-code-form.gjs           # FormKit: reference, email, code
│   │   ├── join-form.gjs
│   │   ├── register-table.gjs             # d-table, filters by year and outcome
│   │   └── dashboard.gjs
│   ├── reviewable/appeal.gjs              # queue item for ReviewableAppeal
│   └── reviewable/appeal-timeline.gjs     # reviewer timeline (FR-036)
├── services/dsa-appeal-mode.js            # appeal-mode layout switch (D7, FR-023)
├── lib/load-*.js                          # not needed: no new npm module
├── form-kit/                              # reused, no change
├── ui-kit/                                # reused primitives (d-button, d-table, d-page-header, etc.)
├── models/current-user.ts (or equivalent) # changed: appeal_mode Fields entry and type test
└── styles/… (BEM blocks: .dsa-appeals__*)

# Tests
spec/
├── models/dsa_appeal_case_spec.rb
├── models/dsa_statement_of_record_spec.rb          # changed: reference assignment, appealable scope
├── models/reviewable_appeal_spec.rb
├── services/dsa_appeals/*_spec.rb                  # one per service
├── services/dsa/appeal_mode_spec.rb
├── requests/dsa_appeals_controller_spec.rb
├── requests/dsa_appeals/access_controller_spec.rb
├── requests/dsa_appeals/register_controller_spec.rb
├── requests/session_controller_spec.rb             # changed: suspended sign-in with and without eligibility
├── lib/auth/default_current_user_provider_spec.rb  # changed: appeal mode
├── jobs/regular/dsa_appeal_outcome_apply_spec.rb
├── jobs/scheduled/dsa_appeal_access_grant_cleanup_spec.rb
└── system/dsa_appeals/                             # flows from User Stories 1 to 8

frontend/discourse/tests/
├── integration/components/dsa-appeal-*-test.gjs    # component tests
├── integration/components/reviewable-appeal-test.gjs
└── acceptance/dsa-appeals-test.gjs                 # routes and appeal mode layout
```

**Structure Decision**: One feature in core, built from the existing DSA modules. Appeals reuse the reviewable framework, the verification and rate-limit code, and the mailer and staff log patterns. New code groups under `dsa_appeals` for services, controllers and components, and sits next to the existing `Dsa::*` code where it extends it. There is no separate app or plugin, because the spec ships the feature in core behind a setting.

## Implementation Sequence

This is the order the task generator should follow. It is not a task list.

1. **Foundations**: settings, migrations (nullable columns, counter table, new tables), `DsaCaseReferenceCounter`, reference assignment in `DsaStatementOfRecord.record!`, backfill in `post_migrate`. Resolve O1 (notice link) before the notice path is coded.
2. **Decision messages**: `Dsa::AppealInstructions` switches to the appeal suffix; admin notice; decision outcome signature (FR-003, FR-045, FR-047).
3. **Cases and queue**: `DsaAppealCase`, `ReviewableAppeal`, routing and assignment, conflict check, `viewable_by` clause, queue filters, decide and reassign services, staff log and timeline events (User Story 3, FR-026 to FR-031, FR-036, FR-037, FR-046).
4. **Outcome application**: `ApplyOutcome` per decision type, retry job, 24-hour failure flag, "not yet applied" state (FR-030, FR-032, SC-008). Resolve O3 first.
5. **Member filing and My appeals**: filing service and endpoints, My appeals, case page, explanation form, evidence limit (User Stories 1 and 6, FR-013 to FR-020).
6. **Suspended members**: `Dsa::AppealMode`, sign-in changes, current-user provider, appeal-mode redirect and allowlist, appeal layout (User Story 2, FR-021 to FR-025). Resolve O2 across sign-in methods first.
7. **Visitors, notice submitters and representatives**: access code request and verify, access grants, join, thread messages with role labels, non-account email (User Stories 4 and 5, FR-006 to FR-012, FR-050). Resolve O1 for notice submitters.
8. **Public register, export, dashboard and case file**: register endpoint and page, CSV and dashboard, case file (User Stories 7 and 8, FR-039 to FR-042, FR-048).
9. **Polish**: browser-language strings (FR-049), dispute-settlement links, accessibility and mobile checks, the `CurrentUserSerializer` type test.

Each step ends with its RSpec and QUnit tests and a lint pass (`bin/lint --fix` on changed files), per the repository rules.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Notice-to-decision link is missing (O1), so notice submitters cannot be found | Resolve early in step 1. Fallback: record `dsa_notice_id` at closure. Scenario 5 in quickstart stays blocked until then. |
| A sign-in path bypasses the suspension check (O2) | Test each method (password, email link, email code, passkey, OAuth/OIDC) against the appeal-mode rule. |
| Modify lets the expiry job lift a suspension early (O3) | Guard in the job, or cancel the scheduled job on modify. Covered by a regression spec. |
| Appeal-mode allowlist is too narrow and blocks normal client boot | Include the bootstrap endpoints in the allowlist and test a suspended session loads My appeals without console errors. |
| Party identities leak through the thread or emails | Explicit serializer allowlists, role labels, and a spec per surface (SC-004). |
| Concurrent decisions in one year assign duplicate references | Counter row updated with `INSERT ... ON CONFLICT ... RETURNING` in the decision transaction, with a unique index on `case_reference`. |
| Unverified visitors enumerate cases | Identical responses (`202` and `404`); codes only to parties for "open"; existing verification rate limits. |

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No gate is violated. The following added complexity is justified by the spec and is listed here so a reviewer can challenge it.

| Added complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| Seven new tables (cases, parties, messages, evidence, events, access grants, reference counter) | The spec needs one case per decision, several party roles, a shared thread, evidence limits, a timeline, and 30-day browser access | Storing everything in JSON on the statement would make the 10-item limit, role rules and access expiry hard to enforce and audit |
| Reviewable subtype for appeals | FR-026 asks for an Appeals tab in the existing review queue; the queue, notes, history and actions already exist | A separate queue would duplicate the review UI and the note and history behaviour |
| Derived appeal mode (no stored state) | FR-024 says the mode ends on several events, including the window passing without a request | Storing a mode flag would need a job for every event that can end it, and would drift |
| Dedicated thread table instead of a PM | Role-based name rules (FR-034, FR-035) and email-only parties cannot be expressed with PM participants | A PM per case would reveal participants and reporter identity through notifications |
| Retry job with a 24-hour window | FR-032 and SC-008 require retries for up to 24 hours, then a visible failure state | Relying on the default job retry would not give the 24-hour bound or the admin flag |
