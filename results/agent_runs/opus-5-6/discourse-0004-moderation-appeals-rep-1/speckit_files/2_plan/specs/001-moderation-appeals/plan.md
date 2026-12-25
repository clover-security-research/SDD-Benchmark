# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Members and people who reported content can appeal a recorded moderation decision. An independent reviewer decides, and Discourse applies the outcome. The feature ships in core behind `dsa_appeals_enabled`, off by default.

The approach builds on the existing DSA code:

- **Decisions**: `DsaStatementOfRecord` gains a case reference, decision-makers, affected account, content snapshot and a fingerprint of what the decision changed. All are captured in `Reviewable#perform`.
- **Cases**: new tables hold cases, sides, parties, conversations, evidence and events. Conversations are not private messages, so nothing is exposed by default.
- **Suspended members**: `current_user` stays nil. A separate `appeal_mode_user` can reach an allowlist of actions and nothing else.
- **Outcomes**: a background job undoes only what the appealed decision did, by comparing the fingerprint first.

The reasons are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby and Rails as pinned in the repository; JavaScript (`.gjs`) on Ember 7.3; Node 22.22 or later

**Primary Dependencies**: Existing only: `Service::Base`, Guardian, Sidekiq jobs, `PrettyText`, FormKit, ui-kit (`DEditor`, `DOtp`, `DResponsiveTable`). No new gems or packages

**Storage**: PostgreSQL (see [data-model.md](./data-model.md); includes evidence bytes); Redis for email codes and rate limits

**Testing**: RSpec (model, service, request, job, mailer, system) and QUnit

**Target Platform**: Discourse server and web client, desktop and mobile, single and multisite, with or without a subfolder

**Project Type**: Web application: Rails backend with an Ember client in one repository

**Performance Goals**: 99% of outcomes applied within 5 minutes; no added queries for signed-in members who are not suspended; case page and reviewer list without N+1 queries

**Constraints**: Behaviour unchanged when off; zero-downtime migrations; no staff identity in any party response; every request authorised on the server

**Scale/Scope**: 69 requirements, 8 stories, 10 new tables, about 8 screens. Low volume: tens of thousands of decisions per site per year at most, far fewer appeals

No `NEEDS CLARIFICATION` items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `CLAUDE.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Business logic in services, thin controllers | Pass | Pass: one service per action; rate limits stay in controllers |
| Guardian for authorisation; no trust in the client | Pass | Pass: [access-control.md](./contracts/access-control.md), checked per request |
| Safe migrations, created with generators | Pass | Pass: additive only; data filled by a job |
| ui-kit, FormKit, BEM, translatable sentence-case text | Pass | Pass: no `ui-kit` or `form-kit` changes |
| JSON:API Kit not changed without owner approval | Pass | Pass: not used (R20) |
| SSRF: outbound URLs validated | Pass | Pass: previews go through `Oneboxer` and `FinalDestination` |
| No N+1 queries; bulk work in batches | Pass | Pass: preloading in query objects; file bytes in a separate table |
| Tests follow the repository's skills | Pass | Pass: see Testing |
| Knowledge persisted for all developers | Pass | Pass: developer guide page included |

No violations. Two choices that depart from the obvious route are listed under Complexity Tracking.

## Design

### Recording a decision

```text
Reviewable#perform
  ├─ generate statement id; take content snapshot            (reporting on)
  ├─ transaction: run action ─▶ messages carry the statement id
  │               record statement + affected account + effect
  └─ after commit: number the case ─▶ link notices ─▶ render messages
                   5 min later: generic message if none was sent
```

Reviewable types may override `dsa_decision_subject(result:)` to name the affected account and content. The default uses `target_user` and `target_post`. `ReviewableAiToolAction` needs the override, and chat content is marked `chat`.

### Appeal and outcome

```text
party files ─▶ case routed ─▶ reviewer picks up ─▶ decides ─▶ job applies ─▶ parties notified
                  │                                    │
     re-routed when teams change          permission and exclusion checked under lock
```

### Services

All under `app/services/dsa/`, using `Service::Base`.

| Area | Services |
|---|---|
| Decisions | `Notice::CloseWithNoAction`, `Notice::LinkDecision`, `Notice::SendOutcome` |
| Access | `Appeals::RequestVerification`, `Appeals::JoinCase`, `Appeals::EndAccess`, `Appeals::RemoveRepresentative` |
| Party | `Appeals::SubmitAppeal`, `Appeals::Reply`, `Appeals::UploadEvidence`, `Appeals::DiscardEvidence` |
| Reviewer | `Appeals::Assign`, `Appeals::Release`, `Appeals::SendTeamReply`, `Appeals::Decide`, `Appeals::RetryOutcome`, `Appeals::CompleteFollowUp`, `Appeals::RemoveEvidence` |

`Dsa::Notice` is an existing model class, so services nested under it follow the pattern of `DsaStatementOfRecord::Classify`.

Plain objects under `lib/dsa/`: `CaseReference`, `ContentSnapshot`, `DecisionEffect`, `AppealMode`, `AppealVerification`, `AppealRateLimiter`, and `Appeals::{Router, Eligibility, OutcomeApplier, EvidenceCard, MessageCooker, TeamSignature, CaseFile, RegisterQuery}`. `OutcomeApplier` has one small strategy class per decision kind.

### Changes to existing behaviour

These carry the regression risk and need the closest review.

| File | Change |
|---|---|
| `app/models/reviewable.rb`, `reviewable_action_builder.rb` | capture, statement id, deferred account-deleted email |
| `lib/dsa/appeal_instructions.rb`, `lib/system_message.rb`, `lib/moderation_notice.rb`, `lib/email/message_builder.rb`, `app/mailers/user_notifications.rb` | resolve the appeal suffix when rendering |
| `app/services/user_silencer.rb`, `user_suspender.rb` | message after commit when a decision id is present; new `shorten` |
| `app/models/post.rb` | `notify: false` on `hide!` |
| `lib/auth/default_current_user_provider.rb`, `lib/current_user.rb` | `appeal_mode_user`, sign-in and token rotation |
| `app/controllers/application_controller.rb`, `config/initializers/004-message_bus.rb` | appeal mode gate |
| `session_controller.rb`, `omniauth_callbacks_controller.rb`, `lib/auth/result.rb` | eligible suspended members may sign in |
| `user_destroyer.rb`, `user_anonymizer.rb`, `user_merger.rb` | extend to case data |
| `config/initializers/filter_parameter_logging.rb` | filter `access_code` |

### Client

- **Party pages** work without `currentUser`: `/appeals`, `/appeals/case/:reference`, `/my/appeals`, `/appeals/register`.
- **Reviewer pages**: `/review/appeals` and its case page, with a new tab in `reviewable/nav.gjs`.
- **Appeal mode**: boot data sets `appealMode`. The application template then shows a small header with the site name, My appeals and Sign out, and hides header, sidebar, search, composer and plugin outlets. This is presentation only; the server enforces the rules.
- **Notice panel** for staff on the notice message, and a dashboard section for admins.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── access-control.md
│   ├── http-api.md
│   └── messages.md
├── checklists/requirements.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
app/
├── controllers/          dsa_appeals, dsa_my_appeals, dsa_appeal_reviews,
│                         dsa_notice_decisions, admin/dsa_appeals
├── models/dsa/           appeal_case, appeal_side, appeal_party, appeal_access, appeal_message,
│                         appeal_evidence, appeal_file_content, appeal_event, decision_notice
├── services/dsa/         notice/*, appeals/*
├── services/problem_check/
├── serializers/dsa/      party/* and reviewer/*, kept apart
├── mailers/              dsa_appeal_mailer.rb
├── jobs/regular/         apply_dsa_appeal_outcome, notify_dsa_decision, dsa_appeal_emails,
│                         reroute_dsa_appeals
├── jobs/scheduled/       dsa_appeals_sweep (outcomes, routing, emails due), clean_up_dsa_appeals
├── jobs/onceoff/         backfill_dsa_decisions
├── views/dsa_appeals/    case_file.html.erb
└── assets/stylesheets/common/base/dsa-appeals.scss
lib/
├── dsa/                  objects listed under Services
└── guardian/             dsa_appeal_guardian.rb
config/                   routes, site_settings, locales, initializers
db/migrate/
frontend/discourse/
├── app/routes, controllers, templates    appeals/*, my-appeals, review/appeals/*
├── app/components/dsa-appeals/           case-page, decision-panel, conversation, evidence-*,
│                                         message-form, verification, outcome-form, timeline
├── app/lib/notification-types/dsa-appeal.js
└── admin/components/dashboard/           appeals section
spec/                                     mirrors the above; spec/system/dsa_appeals/
docs/developer-guides/docs/03-code-internals/34-moderation-appeals.md
```

**Structure Decision**: Core, not a plugin, because the feature changes authentication, moderation and DSA code that lives in core. Files follow the existing `Dsa` namespace.

## Delivery Order

Each step can be merged on its own and is inactive until the setting is on.

| Step | Content | Stories |
|---|---|---|
| 1 | Capture decisions, numbering, backfill, settings | groundwork |
| 2 | Sides, cases, conversation, member pages, decision messages | 1 |
| 3 | Routing, reviewer pages, deciding, applying outcomes | 2 |
| 4 | Appeal mode | 3 |
| 5 | Email verification and case access; "No action"; notice links and outcome emails | 4 |
| 6 | Representatives | 5 |
| 7 | Files, links and evidence cards | 6 |
| 8 | Case file | 7 |
| 9 | Register, export, dashboard, admin notices, developer guide | 8 |

- Steps 1–4 are the minimum viable product and belong in the beta of 8 February 2027.
- Until step 7, the appeal form accepts text only and pasted forum links stay plain links. FR-047 therefore holds from step 2.
- Deleted-account members need email verification, so they can appeal from step 5.
- Step 1 should ship early: decisions taken before it have only an approximate snapshot.

## Testing

| Risk | Test |
|---|---|
| Staff or other-side identity leaks (SC-007) | Build one case with distinctive names for every hidden person, then search all party JSON, HTML, emails, notifications and the case file for them |
| Appeal mode gap (SC-010) | Iterate over all routes, plugins included, against the allowlist |
| Reference alone opens a case (SC-009) | Compare full responses for unknown, wrong-code and unmatched attempts |
| Wrong restriction lifted (FR-058) | Every kind: unchanged, already ended, replaced, moderated again, applied twice |
| Self-review (SC-008) | Every exclusion reason, for moderators and admins |
| Races | Two decisions at once; filing at the deadline; removal during a request |
| Regression when off | Existing DSA, session, silencer, suspender and reviewable specs unchanged |

End-to-end checks are in [quickstart.md](./quickstart.md). This planning environment has no Ruby, PostgreSQL or Redis, so nothing has been run; findings come from reading the code.

## Open Risks

| Risk | Handling |
|---|---|
| D1–D8 in the spec lack product sign-off | Confirm before step 2. D2 (separate conversations) and D6 (appeal mode) are costly to reverse |
| Decisions made outside the review queue have no statement and cannot be appealed | Out of scope in the spec; product and legal must confirm |
| Evidence in the database grows on sites with high upload limits | Per-side limits; confirm with infrastructure (R8) |
| Sites with a custom current-user provider | No appeal mode there; document it |
| `Reviewable#perform` is used by many plugins | Defaults need no plugin change; run plugin specs |
| Retention period for snapshots and emails is undecided | Trust & Safety to set before GA |

## Complexity Tracking

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own conversation tables instead of private messages | Half the parties have no account, and no identity may leak (FR-028, FR-030) | Private messages expose participants through many core and plugin paths, each needing its own filter |
| Evidence bytes in PostgreSQL instead of `Upload` | Direct file addresses must be refused on every storage setup (FR-048) | nginx serves local uploads without authorisation; secure uploads need S3 |
