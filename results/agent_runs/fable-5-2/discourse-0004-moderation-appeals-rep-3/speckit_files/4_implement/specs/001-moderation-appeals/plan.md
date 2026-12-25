# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give everyone affected by a moderation decision, and everyone who reported
content through the notice form, an appeal inside the forum: a case reference
per decision, a case page with a confidential conversation and evidence,
independent review with Uphold / Overturn / Modify outcomes that apply
themselves, sign-in for suspended members limited to their appeals, a public
register and an admin export. In core, behind `dsa_appeals_enabled`.

Technical approach, from [research.md](./research.md):

- A new `dsa_decisions` record per statement of reasons (and per "no action"
  notice closure) carries the reference, deadline, snapshot and the facts
  needed to undo exactly that decision. It is created inside the existing
  `Reviewable#perform` transaction.
- Cases, parties, submissions, evidence, events, accesses and drafts are
  dedicated tables, not topics and posts, so the conversation is absent from
  search, lists, feeds, notifications and integrations by construction.
- One access decision (`Dsa::Appeals::CaseAccess`) serves every way of
  reaching a case and gives one uniform "not found".
- Party and reviewer payloads come from separate serializers; party
  serializers are allow-lists with no staff attribute.
- A suspended member never becomes `current_user`. They are carried as a
  separate "appeal member" that only the appeals endpoints read, with an
  allow-list filter on every other controller as a second layer.
- Eligibility to review is evaluated at the time of each action: routed team
  membership, personal permission for that kind of decision, and exclusions.
- Outcomes are applied by an idempotent job that compares current state with
  markers stored when the decision was taken.

## Technical Context

**Language/Version**: Ruby 4.0 (Rails 8.1) for the server; JavaScript and Glimmer (`.gjs`) on Ember 7.3 for the interface

**Primary Dependencies**: Existing only: `Service::Base` services, ActiveModel serializers, Guardian, Sidekiq jobs, MessageBus, `PrettyText`, `Oneboxer`, `UploadCreator`, FormKit and ui-kit components. No new gem or npm package

**Storage**: PostgreSQL (10 new tables, 6 new columns on `dsa_notices`); Redis for verification codes and rate limits; the site's existing upload store for evidence files

**Testing**: RSpec (model, service, request, system, integrity specs), QUnit for interface components, `bin/lint`

**Target Platform**: Discourse core, Linux server, current browsers

**Project Type**: Web application (Rails server plus Ember interface in one repository)

**Performance Goals**: Case and list pages respond like existing review-queue pages. The appeal-access check adds one indexed query per request, and only for requests carrying a suspended member's session. No added queries for ordinary members or anonymous visitors

**Constraints**: Zero-downtime migrations (pre-deploy only, SQL-only backfill, no rows on fresh installs). No change to the JSON:API Kit. No staff identity and no other side's data in anything a party receives. Identical responses for unknown and inaccessible references. Site-enforced appeal mode for every client and credential

**Scale/Scope**: Appeals are a small fraction of review items (tens to low thousands a year per site). About 6 new screens, about 25 endpoints, about 30 services, changes to sign-in, the current-user provider, the review perform path, 9 decision-message call sites and notice handling

No unknowns remain in this section. Decisions taken without a stakeholder
are listed in [research.md](./research.md); the ones that most need
confirmation are repeated under "Decisions needing confirmation" below.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it
defines no principles and no gates. The project's standing rules in
`CLAUDE.md` are used as the gates instead.

| Gate (source: `CLAUDE.md`) | Before research | After design |
|---|---|---|
| JSON:API Kit is not changed without its owner's approval | Pass | Pass: the feature uses classic controllers and does not touch `lib/json_api_kit`, `app/controllers/json_api_kit` or the related paths in `CODEOWNERS` (research R21) |
| Business logic in services (`Service::Base`), not controllers | Pass | Pass: every endpoint in [contracts/http-api.md](./contracts/http-api.md) delegates to a service |
| Authorisation through Guardian; state changes by POST/PUT/DELETE with CSRF | Pass | Pass: eligibility uses existing guardian methods; anonymous access uses the standard CSRF token |
| Migrations follow `.skills/discourse-migration` | Pass | Pass: generators, pre-deploy only, SQL-only backfill, nothing inserted on a fresh install |
| Interface built from ui-kit and FormKit, BEM, translatable sentence-case strings | Pass | Pass ([contracts/ui-routes.md](./contracts/ui-routes.md)) |
| Model `Fields` types follow what the server sends | Pass | Pass: the only change to an existing typed model is the notice state on the topic view, updated in the same change |
| HTTP status conventions (204 / 200 / 201) | Pass | Pass ([contracts/http-api.md](./contracts/http-api.md)) |
| Outbound requests and SSRF protections | Pass | Pass: link previews only through the existing onebox engine |
| No new knowledge silos | Pass | Pass: the appeal-mode allow-list and the party/reviewer serializer split are documented in the developer guides as part of the work |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R22
├── data-model.md        # Phase 1: tables, rules, state transitions
├── quickstart.md        # Phase 1: end-to-end validation
├── contracts/
│   ├── http-api.md              # endpoints and payload rules
│   ├── settings-and-messages.md # settings, messages, mail, notifications, logs, rate limits
│   └── ui-routes.md             # interface routes and screens
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
app/
├── models/dsa/
│   ├── decision.rb                    # + decision/current.rb (scoped current decision)
│   ├── appeal_case.rb  appeal_party.rb  appeal_access.rb
│   ├── appeal_submission.rb  appeal_evidence_item.rb
│   ├── appeal_event.rb  appeal_draft.rb
│   ├── notice.rb                      # changed: closing state
│   └── notice_verification.rb         # changed: shared with appeals
├── models/
│   ├── reviewable.rb                  # changed: prepare/finalize around perform; FR-060 guard
│   ├── reviewable_*.rb, concerns/reviewable_action_builder.rb   # changed: dsa_decision_kind
│   ├── notification.rb  user_history.rb                         # changed: new type / actions
│   └── concerns/reports/dsa_appeals.rb
├── services/dsa/
│   ├── close_notice.rb
│   └── appeals/
│       ├── request_access.rb  verify_access.rb  end_access.rb
│       ├── file_appeal.rb  post_reply.rb  save_draft.rb  upload_evidence.rb
│       ├── remove_representative.rb  reset_representative_code.rb
│       ├── assign.rb  post_team_reply.rb  decide.rb  apply_outcome.rb
│       ├── withhold_content.rb  route.rb
│       └── action/                    # one class per outcome effect
├── controllers/dsa/appeals/
│   ├── base_controller.rb             # viewer resolution, uniform not found
│   ├── cases_controller.rb  submissions_controller.rb  drafts_controller.rb
│   ├── evidence_controller.rb  access_controller.rb  representatives_controller.rb
│   ├── case_files_controller.rb  register_controller.rb  mine_controller.rb
│   └── review_controller.rb
├── controllers/
│   ├── application_controller.rb      # changed: appeal-mode filter, allow_in_appeal_mode
│   ├── session_controller.rb  users/omniauth_callbacks_controller.rb   # changed: sign-in
│   ├── dsa_notices_controller.rb      # changed: close
│   └── admin/dsa_appeals_controller.rb   # CSV export
├── serializers/dsa/appeals/
│   ├── party/                         # allow-list serializers, no staff attributes
│   └── reviewer/
├── mailers/dsa_appeal_mailer.rb       # + dsa_notice_mailer.rb changed: outcome
├── jobs/regular/                      # apply outcome, access code, reply mail, outcome mail, link preview
├── jobs/scheduled/                    # reroute, maintenance (expiry, digest purge), decision catch-up
├── services/problem_check/dsa_appeal_email_in_use.rb
└── views/dsa/appeals/case_file.html.erb

lib/
├── dsa/
│   ├── appeal_instructions.rb         # changed: reference/link/code text
│   └── appeals/
│       ├── case_access.rb  viewer.rb  access.rb       # the access decision; appeal access for suspended members
│       ├── eligibility.rb  routing.rb  exclusions.rb
│       ├── representative_code.rb  evidence_visibility.rb
│       ├── register_query.rb  team_label.rb  rate_limits.rb
├── auth/default_current_user_provider.rb   # changed: appeal member
├── auth/result.rb  current_user.rb         # changed
├── upload_creator.rb                       # changed: private (random key, no de-duplication) option
├── guardian/                               # changed: small helpers used by eligibility
└── site_settings/validations.rb            # changed

config/
├── routes.rb  site_settings.yml
├── initializers/004-message_bus.rb  012-web_hook_events.rb    # changed
└── locales/server.en.yml  client.en.yml

db/migrate/                                 # two pre-deploy migrations (tables; SQL backfill)

frontend/discourse/app/
├── routes/app-route-map.js                 # changed
├── routes/appeals/  templates/appeals/     # index, mine, show, register
├── routes/review/  templates/review/       # appeals, appeals-show
├── components/dsa-appeals/                 # decision panel, conversation, evidence card,
│                                           # composer, access form, reviewer outcome form, layout
├── components/reviewable/nav.gjs           # changed: Appeals tab
├── components/dsa-notice-close.gjs
├── lib/notification-types/dsa-appeal.js
├── services/restricted-routing.js          # changed: appeal-mode rule
├── controllers/login.js, instance-initializers/auth-complete.js   # changed
└── stylesheets (appeals)

spec/
├── models/dsa/  services/dsa/  lib/dsa/  requests/dsa/  mailers/  jobs/
├── integrity/appeal_mode_allowlist_spec.rb
├── system/dsa_appeals/  + page objects
└── fabricators/
frontend/discourse/tests/                   # component and unit tests
docs/developer-guides/                      # appeal mode and serializer rules
```

**Structure Decision**: The feature lives in core beside the existing DSA
code, following its naming (`Dsa::` namespace, `dsa_` tables and settings,
`app/services/dsa`, `lib/dsa`). Server and interface are in the same
repository, in the existing `app/`, `lib/`, `config/`, `db/`, `spec/` and
`frontend/discourse/app/` trees. No plugin and no new top-level directory.

## Delivery order

The order follows the spec's priorities; each stage leaves the site working
with the setting off.

| Stage | Contents | Stories |
|---|---|---|
| 1. Foundation | settings and validators; tables; `Dsa::Decision` with references, deadlines, snapshot, markers; prepare/finalize in `Reviewable#perform`; backfill; new message text | 10, part of 1 |
| 2. Access core | `CaseAccess`, viewer, party and reviewer serializer families, uniform not found, rate limits | all |
| 3. Member loop | My appeals, case page, file and reply, drafts, notifications; routing, eligibility, exclusions; Appeals tab, reviewer page, team replies, assignment; decide; apply for `post_hidden` and Uphold | 1, 3 |
| 4. Appeal mode | appeal member in the provider, sign-in relaxations, controller filter and allow-list, message bus refusal, appeals layout | 2 |
| 5. Outcomes | remaining effects, markers checks, retries, "not applied" alerts, staff log | 7 |
| 6. Accountless | notice closing and outcome mail; access request/verify; case-access cookie; reply and outcome mail; `no_action` overturn | 4 |
| 7. Evidence | private uploads and authorised download; evidence cards; link previews | 5 |
| 8. Representatives | codes, join, remove, reset | 6 |
| 9. Records and transparency | case file; register; export; report; problem check | 8, 9, 10 |

Stage 4 is developed on top of stage 3 but both are P1 and ship together; the
setting stays off until the security verification below passes.

## Security verification

These suites are part of the feature, not optional hardening. Each maps to a
success criterion that the spec states as "zero" or "100%".

| Suite | Proves | Criteria |
|---|---|---|
| Appeal-mode allow-list (integrity spec enumerating every `ApplicationController` descendant, in the style of `spec/lib/read_only_mixin_spec.rb`) | the exact set of actions reachable in appeal mode; no controller skips the filter | SC-008, FR-040 |
| Appeal-mode request specs | representative requests of every kind (read topic, post, message, like, profile, search, user list, upload, API key creation, notifications, drafts, message bus, API key and user API key credentials, MCP) are refused; sign-in order of checks is unchanged; transitions in FR-044 | SC-008, FR-039, FR-041 |
| Party payload scan | for every party endpoint, mail, notification and case file, the output contains none of the usernames, names, ids, avatar or profile paths of the decision-maker, classifier, reviewers, assignees or flaggers, and no internal event or note | SC-006, FR-024, FR-026 |
| Cross-side isolation | with two sides and representatives, no side's output contains the other's submissions, evidence, names, emails, identifiers, event counts or timestamps | SC-006, FR-018 |
| Enumeration uniformity | unknown, malformed and inaccessible references, non-entitled addresses and wrong codes give byte-identical responses and send no mail | SC-009, FR-015, FR-016 |
| Independence and permission | decision-maker, classifier, flagger, reporter, party (including by matching email) and admins in those roles cannot list, open, reply, be assigned or decide; category moderators cannot reach account cases; removal from a team takes effect on the next request | SC-007, FR-047, FR-048 |
| Outcome safety | each row of the outcome table; later or different measures are untouched; Modify cannot lengthen; applying twice changes nothing; 24-hour failure path | SC-005, FR-054 to FR-058 |
| Evidence visibility | cards for posts the submitter or the viewer cannot see are withheld, with the same output as a non-existent post; files are not retrievable without case access, after removal, or by storage address in any response | SC-010, FR-031 to FR-034 |
| Conversation containment | a filed case with mentions, quotes and links produces no notification, search entry, link record, web hook event, statistic or badge | FR-036, FR-037 |

## Decisions needing confirmation

Taken without a stakeholder; none blocks implementation. Full reasoning is in
[research.md](./research.md).

1. **Coverage (R4)**: six decision kinds are appealable in the product. Edits,
   queued-post rejections, avatar and profile-content removals, automated tool
   actions and chat or post-voting content keep the email route. SC-001 reads
   as "100% of decisions"; this plan meets it for the kinds the spec's outcome
   table defines.
2. **Notice closing (R5)**: adds "Action taken" (linking a notice to existing
   decisions) alongside the required "No action", because nothing else records
   which notices led to a decision (FR-008).
3. **Case file format (R18)**: a self-contained HTML document, not PDF, to
   avoid a new dependency.
4. **Live updates**: parties' case pages refresh on load and on a timer; no
   message bus channel is opened for parties in this release. Reviewers get
   count updates only.
5. **Outcome mail and "stop emails" (R17)**: the stop link silences reply
   notices; the outcome is still emailed.
6. **Residual exposure (R11, R15, R22)**: non-secure upload files and static
   assets remain reachable in appeal mode as for any signed-out visitor;
   evidence bytes on the local store sit at an undisclosed random path; admins
   who are parties can still read admin-only logs.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
