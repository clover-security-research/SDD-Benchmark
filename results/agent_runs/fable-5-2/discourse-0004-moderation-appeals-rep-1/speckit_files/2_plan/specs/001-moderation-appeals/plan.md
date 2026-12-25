# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give everyone affected by a review-queue decision, and everyone who reported content through the
notice form, an in-product appeal: a case reference on every statement of reasons, a case page with
a private conversation and evidence, one-click outcomes that apply themselves, access for suspended
members and for people without an account, routing to reviewing teams, a public register and an
admin export. It ships in core behind `dsa_appeals_enabled`.

Technical approach, in five load-bearing choices (full reasoning in [research.md](./research.md)):

1. **Suspended members never become `current_user`.** A successful sign-in by an eligible suspended
   member yields a scoped *appeal-mode grant* that only the appeals controllers honour. Everywhere
   else they are a signed-out visitor, so "refuse everything else on every channel" holds by
   construction rather than by a deny-list (D1).
2. **One grant mechanism, one access object.** Accountless parties get the same kind of server-side
   grant, bound to one party on one case, after the notice form's 6-digit email verification.
   Requesting access always answers the same way and standing is re-read from the database (D2, D3).
3. **Conversations and evidence are their own records**, not topics, posts or uploads, so they are
   absent from search, lists, feeds, activity and public file URLs, and reviewer identity lives in
   columns that party serializers never read (D4, D5, D9).
4. **The statement of reasons becomes the decision record**: reference from a per-year counter,
   fixed deadline, decision type, subject, decision-maker and a snapshot of the restriction it
   imposed. Outcomes act only when current state still matches that snapshot (D6, D10, D11).
5. **Deciding is a locked once-only transition; applying is an idempotent job** retried for 24
   hours that also sends the outcome messages, so nobody is told a restriction is lifted before it
   is (D12).

## Technical Context

**Language/Version**: Ruby (version pinned by the repository's `.ruby-version` / `Gemfile`), Rails
8.x (`ActiveRecord::Migration[8.1]` in recent migrations); JavaScript (ES modules) with Ember and
Glimmer `.gjs` components; TypeScript only where existing typed models change

**Primary Dependencies**: Existing in-repo frameworks only — `Service::Base` services, Guardian,
ActiveModel serializers, Sidekiq jobs (`Jobs::Base`), `RateLimiter`, MessageBus, `PrettyText`,
`Oneboxer`, `Email::Sender` and `Email::BuildEmailHelper`, `ProblemCheck`, `Report`; on the client
FormKit, the UI kit (`d-*` components, `DOtp`), `UppyUpload`, the `restricted-routing` service. No
new gems or npm packages

**Storage**: PostgreSQL (nine new `dsa_` tables, two extended; see [data-model.md](./data-model.md));
Redis for verification codes and rate limits (existing use); evidence files in a dedicated database
table, not the upload store

**Testing**: RSpec (`bin/rspec`: model, service, request, job, guardian and system specs with page
objects), QUnit (`bin/qunit`: component and acceptance tests), `bin/lint --fix`

**Target Platform**: Discourse core server (Linux, Unicorn/Puma + Sidekiq) and the Discourse web
client on supported browsers; multisite-safe

**Project Type**: Web application — Rails backend and Ember frontend in one repository (existing
core layout)

**Performance Goals**: Outcome applied within 1 minute of the decision for at least 99% of cases
(SC-005); My appeals, the case page and the Appeals tab served with a bounded number of queries
(no N+1) and under the site's normal page budget; register pages of 50 rows from one indexed query

**Constraints**: Appeal mode must not widen what a suspended account can do anywhere outside the
appeals endpoints (FR-028); no party-facing output may identify a flagger, decision-maker or
reviewer (FR-043); a case reference alone discloses nothing non-public (FR-007); evidence files have
no public URL (FR-024); all behaviour off unless `dsa_reporting_enabled` and `dsa_appeals_enabled`;
the JSON:API Kit and the service framework are used as they are, not changed

**Scale/Scope**: Per site, tens to low thousands of decisions a year and a fraction of those
appealed; 7 user stories, 55 functional requirements; roughly 9 new models, 20 services, 6
controllers, 6 jobs, 2 mailers, 6 client routes and 25 components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles
and no gates. Nothing in it can be violated. So that the gate is not empty, the project's standing
rules in `CLAUDE.md` / `AGENTS.md` are used as the gates for this plan.

| Gate (source: `CLAUDE.md`) | Before research | After design |
|---|---|---|
| Use the repository's languages, tools and structure (`bundle`, `pnpm`, `bin/*` helpers) | Pass | Pass — no new dependencies |
| Business logic in `Service::Base` services, not controllers | Pass | Pass — every write is a service under `app/services/dsa/` |
| Authorization through Guardian; state changes by POST/PUT/DELETE with CSRF | Pass | Pass — `lib/guardian/dsa_appeal_guardian.rb`; cookie-grant principals go through one access object and keep CSRF |
| JSON:API Kit and service framework: use, do not change, without the owner's approval | Pass | Pass — neither is changed; the new endpoints are plain controllers like the existing DSA ones (research D19) |
| UI from UI-kit primitives and FormKit; BEM CSS; translatable sentence-case strings | Pass | Pass, with one owned-path item: a possible nil guard in `DEditor` needs the UI kit owner, with a fallback that needs no change (research D17) |
| Migrations follow the `discourse-migration` skill | Pass | Pass — recorded as a requirement on every migration task |
| HTTP status conventions (204 for no-content writes, 201 with data on create) | Pass | Pass — see [contracts/http-api.md](./contracts/http-api.md) |
| Security rules: no XSS, validated and length-limited input, SSRF-safe outbound requests | Pass | Pass — restricted cooking, escaped templates, link previews only through `Oneboxer` |
| Model types follow the server (`Fields` interfaces, type tests) | Pass | Pass — no attributes are added to typed models; appeal data has its own endpoints |
| Tests with the RSpec and QUnit skills | Pass | Pass — see Testing strategy |
| Knowledge shared in the repository, not in conversation | Pass | Pass — decisions are in `research.md`; a developer guide page is planned |

No violations. Complexity Tracking is empty.

**Recommendation**: run `/speckit-constitution` before `/speckit-tasks` if the team wants gates of
its own; this plan does not depend on it.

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
│   └── access-and-disclosure.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files unless marked *(edit)*.

```text
app/
├── models/
│   ├── dsa_statement_of_record.rb                 (edit) reference, deadline, type, subject, snapshots
│   ├── reviewable.rb                              (edit) pre-generated statement id, dsa_appeal_subject hook
│   ├── reviewable_flagged_post.rb, reviewable_post.rb, reviewable_queued_post.rb,
│   │   reviewable_user.rb, reviewable_flagged_profile.rb       (edit) dsa_appeal_subject
│   ├── concerns/reviewable_action_builder.rb      (edit) thread dsa_statement_id to penalties and delete
│   ├── notification.rb, user_history.rb           (edit) new enum values
│   └── dsa/
│       ├── notice.rb                              (edit) status, resolved post, statement link
│       ├── notice_verification.rb                 (edit) purpose namespace
│       ├── case_counter.rb
│       ├── appeal_case.rb, appeal_party.rb, appeal_invitation.rb, appeal_access.rb
│       ├── appeal_message.rb, appeal_evidence.rb, appeal_evidence_file.rb, appeal_event.rb
├── services/
│   ├── user_suspender.rb, user_silencer.rb        (edit) carry dsa_statement_id; shorten primitives
│   ├── staff_action_logger.rb                     (edit) three log methods
│   ├── problem_check/dsa_appeals_not_enabled.rb, problem_check/dsa_appeals_stuck.rb
│   └── dsa/
│       ├── close_notice_with_no_action.rb
│       └── appeals/
│           ├── request_access.rb, verify_access.rb, sign_out.rb
│           ├── file_appeal.rb, post_message.rb, save_draft.rb, add_evidence.rb
│           ├── create_invitation.rb, revoke_invitation.rb, remove_representative.rb
│           ├── assign_case.rb, release_case.rb, post_team_reply.rb, decide_case.rb
│           ├── apply_outcome.rb                   dispatches to action/* per decision type
│           ├── request_second_look.rb, report_conduct.rb, retry_application.rb
│           └── action/                            unhide_post, restore_post, lift_silence, shorten_silence,
│                                                  lift_suspension, shorten_suspension, requeue_content
├── controllers/
│   ├── session_controller.rb, users/omniauth_callbacks_controller.rb   (edit) appeal-mode eligibility in suspension checks
│   ├── application_controller.rb                  (edit) appeal-mode HTML redirect and session exchange
│   ├── dsa_notices_controller.rb                  (edit) no_action
│   └── dsa/appeals/
│       ├── base_controller.rb                     feature gate, principal resolution, uniform not-found
│       ├── access_controller.rb, cases_controller.rb, evidence_controller.rb
│       ├── register_controller.rb, reviews_controller.rb
├── serializers/dsa/appeals/
│   ├── party_case_serializer.rb, party_decision_serializer.rb, party_message_serializer.rb,
│   │   party_evidence_serializer.rb, party_event_serializer.rb, my_appeal_serializer.rb
│   ├── reviewer_case_serializer.rb, reviewer_case_list_serializer.rb, reviewer_message_serializer.rb,
│   │   reviewer_evidence_serializer.rb, reviewer_timeline_serializer.rb
│   └── register_entry_serializer.rb
├── jobs/
│   ├── regular/dsa_apply_appeal_outcome.rb, dsa_appeal_notify.rb, dsa_appeal_access_code.rb,
│   │   dsa_decision_email.rb, dsa_appeal_capture_evidence.rb
│   ├── regular/export_csv_file.rb                 (edit) dsa_appeals_register entity
│   ├── scheduled/dsa_appeals_maintenance.rb       hourly: reroute, unassign, alerts, grant and email cleanup
│   └── onceoff/dsa_backfill_appeal_decisions.rb
├── mailers/
│   ├── dsa_appeal_mailer.rb                       code, new reply, outcome, representative joined
│   ├── dsa_notice_mailer.rb                       (edit) outcome
│   └── user_notifications.rb                      (edit) decision emails read dsa_statement_id
└── views/dsa/appeals/case_file.html.erb           printable case file

lib/
├── current_user.rb                                (edit) suspended user → appeal-mode grant or refusal
├── auth/result.rb                                 (edit) suspension result honours eligibility
├── guardian.rb                                    (edit) include, can_export_entity?
├── guardian/dsa_appeal_guardian.rb                queue access, reviewer eligibility, per-item visibility
├── reviewable_moderation_actions.rb, moderation_notice.rb, post_destroyer.rb   (edit) pass dsa_statement_id
├── system_message.rb, email/message_builder.rb    (edit only if needed to resolve options at build time)
└── dsa/
    ├── appeal_instructions.rb                     (edit) falls back only when no case applies
    └── appeals/
        ├── principal.rb, access.rb                who is asking; which party they are on a case
        ├── appeal_mode.rb                         eligibility, grant issue, exchange
        ├── access_cookie.rb, access_rate_limiter.rb
        ├── decision_message.rb                    reference, deadline, link, invitation for a recipient
        ├── routing.rb, team.rb                    routing rule, live team membership, team name
        ├── ordinary_access.rb, link_resolver.rb, evidence_snapshot.rb
        ├── message_cooker.rb, case_file.rb, register_query.rb, restriction_snapshot.rb

app/models/concerns/reports/                       dsa_appeals_filed.rb, dsa_appeals_overturned_share.rb,
                                                   dsa_appeals_median_days.rb
app/services/admin_dashboard_highlights.rb         (edit) KPI registration

config/
├── site_settings.yml                              (edit) five settings + dispute settlement text
├── routes.rb                                      (edit)
└── locales/server.en.yml, client.en.yml           (edit)

lib/site_settings/validations.rb                   (edit) dsa_appeals_enabled requires dsa_reporting_enabled

db/
├── migrate/                                       extend statements and notices; create the new tables
└── post_migrate/                                  backfill references and deadlines; seed counters

frontend/discourse/app/
├── routes/app-route-map.js                        (edit)
├── routes/appeals.js, routes/appeals/{index,case,access,register}.js
├── routes/review/appeals.js, routes/review/appeals/show.js
├── templates/appeals.gjs, templates/appeals/*.gjs, templates/review/appeals.gjs, templates/review/appeals/show.gjs
├── services/dsa-appeals.js                        principal state, requests, restricted-routing hookup
├── components/dsa-appeals/
│   ├── layout.gjs, my-appeals.gjs, case-page.gjs, decision-panel.gjs, conversation.gjs,
│   │   message.gjs, message-form.gjs, evidence-list.gjs, evidence-card.gjs, evidence-uploader.gjs,
│   │   access-form.gjs, representatives.gjs, outcome.gjs, register.gjs
│   └── review/ list.gjs, filters.gjs, case-page.gjs, timeline.gjs, decide-form.gjs, assignment.gjs
├── components/modal/dsa-notice-no-action.gjs
├── components/reviewable/nav.gjs                  (edit) Appeals tab
├── components/user-menu/profile-tab-content.gjs   (edit) My appeals link
├── lib/notification-types/dsa-appeal-update.js, lib/notification-types-manager.js (edit)
└── (topic footer button registration for the no-action close)

frontend/discourse/admin/                          export button and KPI labels on existing admin pages
app/assets/stylesheets/common/base/dsa-appeals.scss

spec/
├── models/dsa/, services/dsa/appeals/, jobs/dsa/, lib/dsa/appeals/, lib/guardian/dsa_appeal_guardian_spec.rb
├── requests/dsa/appeals/                          includes the isolation suites in quickstart.md
├── requests/session_controller_spec.rb, users/omniauth_callbacks_controller_spec.rb (edit) appeal mode
├── system/dsa_appeals/, system/page_objects/pages/dsa_appeals_*.rb
└── fabricators/dsa_appeal_fabricator.rb
frontend/discourse/tests/                          integration/components/dsa-appeals/, acceptance/dsa-appeals-test.js

docs/developer-guides/docs/03-code-internals/      one page: how appeals access and disclosure work
```

**Structure Decision**: The feature lives in core, in the existing Rails and Ember trees, extending
the DSA code that is already there (`Dsa::` module, `dsa_` tables, `DsaNoticesController`
conventions). Server logic is grouped under `Dsa::Appeals` in `app/services/dsa/appeals/`,
`app/controllers/dsa/appeals/`, `app/serializers/dsa/appeals/` and `lib/dsa/appeals/`; the client
under `components/dsa-appeals/` with routes `appeals.*` and `review.appeals.*`. No plugin, no new
package.

## Design notes

These tie the artefacts together; details are in the linked files.

### Request flow for party endpoints

```text
request ─▶ Dsa::Appeals::BaseController
            ├─ feature gate (404)
            ├─ Principal.resolve(current_user, cookies)     member | appeal mode | case grants | none
            │     └─ appeal mode: eligibility re-checked now (D1)
            ├─ Access.party_for(principal, reference)       nil ⇒ the uniform 404
            └─ service (Service::Base) ─▶ Party*Serializer
```

Reviewer endpoints use `current_user` and `guardian.can_review_dsa_appeal?(case)`; party and reviewer
controllers share no serializer.

### Sign-in changes (the only edits to authentication)

| Place | Today | Change |
|---|---|---|
| `SessionController#login_error_check`, omniauth `pre_activation_blocked_message`, `Auth::Result#to_client_hash` | Refuse when suspended | Refuse when suspended **and not appeal-eligible**; the flow otherwise continues unchanged |
| `CurrentUser#log_on_user` | Creates an auth token | Suspended: never creates a token; issues an appeal-mode grant if eligible, else raises |
| `DefaultCurrentUserProvider` | Nils suspended users | **Unchanged** |
| `ApplicationController` | — | With an appeal-mode cookie present only: redirect other HTML pages to `/appeals`; exchange the grant for a session once the suspension has ended |

### Recording a decision

`Reviewable#perform` picks the statement id, runs the action (which threads the id into its
messages), then `DsaStatementOfRecord.record!` allocates the reference, fixes the deadline, stores
type, subject, decision-maker and snapshots, creates the affected-member party, links matching open
notices and writes the `decision_recorded` event — all in the existing transaction. Messages resolve
their appeal text after commit (D7).

### Phasing for `/speckit-tasks`

| Phase | Content | Stories |
|---|---|---|
| Foundation | Settings, migrations and backfill, statement extension and reference counter, parties, principal and access objects, guardian, base controller, decision message plumbing | all |
| A | My appeals, case page, filing, conversation, reviewer tab and page, assignment, decide, apply, notifications, staff log | US1, US2 (MVP) |
| B | Appeal-mode grant, sign-in changes, appeals layout, isolation suite | US3 |
| C | Notice no-action close, access by email code, case grants, outcome and reply emails | US4 |
| D | Invitations and representatives | US5 |
| E | Evidence items, cards, private files | US6 |
| F | Register, export, dashboard, admin notices | US7 |
| Finish | Maintenance job, developer guide, lint, full quickstart run | — |

### Testing strategy

- **Request specs** carry the security contract: the five isolation suites listed in
  [quickstart.md](./quickstart.md), one per SC-007 to SC-010, written before the endpoints they
  guard.
- **Service specs** for every service, using the service matchers; **model specs** for constraints
  and state transitions; **job specs** for idempotent apply, retry window and notification timing.
- **Concurrency specs**: two simultaneous decisions on one case; two simultaneous statements in one
  year; the eleventh evidence item.
- **System specs** for the seven quickstart scenarios, with page objects.
- **QUnit** for the components and the appeal-mode route confinement.

### Risks

| Risk | Mitigation |
|---|---|
| A sign-in path that skips the changed checks | `log_on_user` is the single choke point and fails closed for suspended users; a spec enumerates every caller |
| A new attribute leaks reviewer identity later | Separate serializer families and the payload-scan suite, which fails on any fixture identity appearing in party output |
| Decision messages built before the statement exists | Messages carry only the statement id and resolve after commit; no statement means today's text |
| Outcome applied to the wrong restriction | Snapshot comparison under lock; mismatches record "nothing to apply" |
| Evidence storage choice is contested | Isolated behind `Dsa::AppealEvidenceFile`; swapping the store later touches one model and one controller action |
| Backfilled decisions lack snapshots or a decision-maker | Conservative defaults: admins and appeals group only; "nothing to apply" with a note to the reviewer |

### Open points

Eight items need a human decision before or during implementation. They are listed with the choice
this plan follows in [research.md](./research.md#open-points-for-confirmation). None blocks task
generation.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
