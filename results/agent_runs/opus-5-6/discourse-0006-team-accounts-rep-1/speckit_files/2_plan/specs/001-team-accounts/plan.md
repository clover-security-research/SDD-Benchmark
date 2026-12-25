# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

A shared account becomes a **team account**: it keeps its identity and history, loses every way to sign in, and is operated by the members of one group. Members ("writers") can post and edit as the team in chosen categories, optionally with review. Group owners ("managers") can also switch into it. Readers see only the team; the team's managers and staff can see who wrote each post.

The approach, in core and behind `team_accounts_enabled`:

- **An acting context** (which team, which person) travels on the team's `User` instance. Without it, that account can neither authenticate nor publish, so a missed code path fails rather than leaks.
- **Switching** extends the manager's own session token, as impersonation does today, and checks the role on every request.
- **Moderator powers** are removed from the borrowed instance unless the person is staff.
- **Review** uses a new reviewable type. **Attribution** is in its own table and never in default output.
- **Notifications** are the team account's own, filtered per viewer.

Reasons and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby on Rails 8.1 as pinned in `Gemfile.lock`; JavaScript (`.gjs`) for features, TypeScript for platform code

**Primary Dependencies**: Existing only: ActiveRecord, `Service::Base`, Guardian, MessageBus, Sidekiq, Ember, FormKit, ui-kit. No new packages

**Storage**: PostgreSQL (3 new tables, 6 tables with new columns); Redis for existing locks, rate limits and MessageBus

**Testing**: RSpec (model, service, request, integration, system with page objects); QUnit (unit, integration, acceptance); TypeScript type tests

**Target Platform**: Discourse server on Linux; supported desktop and mobile browsers; DiscourseHub

**Project Type**: Web application: Rails backend with an Ember frontend in one repository

**Performance Goals**: No extra query for anonymous topic views; at most two for signed-in readers of pages with team posts; role check of one indexed query per acting request (SC-011)

**Constraints**: Roles checked on the server for every request; zero-downtime migrations; accounts stay locked with the feature off; all text translatable; keyboard and screen-reader use

**Scale/Scope**: 10 teams per site by default, at least 140 writers each; 68 requirements, 8 user stories

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and defines no gates. The rules in the repository's `CLAUDE.md` are used instead.

| Rule | Before research | After design |
|---|---|---|
| JSON:API Kit is not changed without its owner | Pass | Pass – ordinary JSON endpoints ([R15](./research.md#r15-api-style)) |
| Files owned by others (`CODEOWNERS`) | Pass | Pass – none edited ([R16](./research.md#r16-files-with-other-owners)) |
| Business logic in services; controllers thin; rate limits in controllers | Pass | Pass – `app/services/team_accounts/` |
| Guardian for authorization | Pass | Pass – `TeamAccountGuardian` over one policy object |
| Safe migrations, made with generators | Pass | Pass – additive; the draft index change is in two steps ([data model](./data-model.md#changed-tables)) |
| ui-kit, FormKit, BEM, sentence case, translations | Pass | Pass – [UI contract](./contracts/ui.md) |
| Model `Fields` and type tests match serializers | Pass | Pass – part of each phase that changes a serializer |
| No N+1 queries | Pass | Pass – attribution preloaded for the page |
| Correct 200/201/202/204 use | Pass | Pass – [HTTP contract](./contracts/http-api.md) |
| Core comments do not name plugins; comments explain why | Pass | Pass – to check in review |

No violations. The amount of change to authentication and permission code is justified under [Complexity Tracking](#complexity-tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions
├── data-model.md        # Tables, states, roles
├── quickstart.md        # How to validate
├── contracts/
│   ├── authorization.md # Who may do what; places to protect
│   ├── http-api.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; the others are changed.

```text
app/
├── controllers/
│   ├── team_accounts_controller.rb                  +
│   ├── admin/team_accounts_controller.rb            +
│   ├── application_controller.rb                    # 2FA checks on the person; identity header
│   ├── posts_controller.rb                          # team_account_id
│   ├── reviewables_controller.rb                    # managers, conflicts
│   ├── presence_controller.rb                       # membership seam
│   └── users_controller.rb, session_controller.rb, user_api_keys_controller.rb
├── models/
│   ├── team_account.rb                              +
│   ├── team_account_category.rb                     +
│   ├── team_account_attribution.rb                  +
│   ├── team_account/                                +
│   │   ├── access.rb                                # roles
│   │   ├── acting_context.rb
│   │   ├── attribution_visibility.rb
│   │   ├── borrowed_identity.rb
│   │   └── publish_gate.rb
│   ├── reviewable_team_submission.rb                +
│   ├── concerns/refuses_team_accounts.rb            +
│   ├── concerns/reports/team_account_*.rb           +
│   ├── user.rb, user_auth_token.rb, user_api_key.rb, group.rb, draft.rb,
│   │   draft_sequence.rb, reviewable.rb, notification.rb, web_hook.rb,
│   │   post_mover.rb, user_history.rb, group_history.rb
│   └── category.rb, topic.rb, tag.rb, user_action.rb, topic_tracking_state.rb,
│       private_message_topic_tracking_state.rb      # membership seams
├── queries/notification/
│   ├── feed.rb
│   └── team_feed.rb                                 +
├── services/team_accounts/                          +
│   ├── convert.rb, revert.rb, update.rb
│   ├── create_post.rb, edit_post.rb, load_post.rb
│   ├── switch.rb, switch_back.rb, end_session.rb
│   └── withdraw_submission.rb, mark_notifications_read.rb
├── services/{user_destroyer,user_merger,user_anonymizer,notification_emailer,staff_action_logger}.rb
├── serializers/team_account_*.rb                    +
├── serializers/{post,post_revision,current_user,topic_view_details,admin_detailed_user}_serializer.rb
└── jobs/regular/
    ├── end_team_access.rb                           +
    └── user_email.rb, notify_reviewable.rb, automatic_group_membership.rb
lib/
├── auth/default_current_user_provider.rb, current_user.rb
├── guardian/team_account_guardian.rb                +
├── guardian/{user,group,post,topic}_guardian.rb, guardian.rb
├── new_post_manager.rb, post_creator.rb, post_revisor.rb, topic_view.rb
├── topic_query.rb, topic_query/private_message_lists.rb
└── group_updater.rb, email/receiver.rb
config/{routes.rb,site_settings.yml,locales/client.en.yml,locales/server.en.yml}
db/migrate/, db/post_migrate/

frontend/discourse/
├── app/
│   ├── components/composer-author-chooser.gjs       +
│   ├── components/team-account-notice.gjs           +
│   ├── components/team-account/                     +
│   ├── components/reviewable/team-submission.gjs    +
│   ├── components/{glimmer-site-header.gjs,composer-actions.gjs,user-menu/menu.gjs}
│   ├── routes/group/team.js, templates/group/team.gjs   +
│   ├── services/team-accounts.js                    +
│   ├── models/{composer,post,user}.ts, lib/ajax.ts
│   └── routes/app-route-map.js, controllers/group.js, templates/group.gjs
├── admin/components/team-account/                   +
├── admin/templates/admin-user/
├── type-tests/models/
└── tests/{unit,integration,acceptance}/
app/assets/stylesheets/common/                       # BEM blocks for the new components
plugins/discourse-presence/                          # do not enter while composing as a team

spec/
├── fabricators/team_account_fabricator.rb           +
├── models/, services/team_accounts/, requests/, jobs/, lib/
├── integration/team_account_{lockout,leak_matrix,attribution_privacy}_spec.rb   +
└── system/team_accounts/, system/page_objects/
docs/developer-guides/docs/                          # a page on the acting context
```

**Structure Decision**: Existing Discourse core layout. The feature lives in core rather than a plugin because the lock on sign-in must survive the feature being off ([R1](./research.md#r1-core-or-plugin)).

## Implementation Phases

Each phase can be merged on its own with the setting off. Tests are written in the same phase as the code they cover.

| # | Phase | Contents | Done when |
|---|---|---|---|
| 1 | Foundation | Settings, tables, models, `Access`, acting context, `TeamAccountGuardian` | Role rules are tested, including suspended, unapproved and nested-team cases |
| 2 | Lockout | Provider and login checks, credential guards, email matching, incoming email, `PublishGate` | Lockout spec passes with the setting on **and** off |
| 3 | Convert and revert (US1, US8) | Services, group rules, admin UI, logs, limit | Conversion is atomic; reversion works end to end |
| 4 | Restricted identity | `BorrowedIdentity`, `WriterGuardian`, membership seams | Leak matrix passes |
| 5 | Post and edit as team (US2, US4) | Services, API, attribution, composer, drafts, presence, webhooks | Attribution privacy spec passes |
| 6 | Review (US3) | Reviewable, queue access, conflicts, writer notices | No writer change is public without an approval |
| 7 | Team tab (US6) | Settings, members, recent posts | Managers handle staffing without an admin |
| 8 | Switching (US5) | Token, banner, tab safety, session list, log, app keys | Role loss ends access on the next request |
| 9 | Notifications (US7) | Feeds, badge, email, push | Writers see nothing about private messages |
| 10 | Release | Reports, developer docs, accessibility and performance checks | [Quickstart](./quickstart.md) passes in full |

**Order matters**: phases 1, 2 and 4 come before anything that lets a person act. Do not enable the setting on a real site until phase 6 is complete: until then, a team that needs review has no protection. The review setting and the author choice must be released together.

## Requirement Coverage

| Requirements | Design | Phase |
|---|---|---|
| FR-001–012 Conversion and reversion | [Data model](./data-model.md#conversion-rules), [R9](./research.md#r9-locking-the-account), [R12](./research.md#r12-group-rules) | 1, 3 |
| FR-013–016 Lockout | [R9](./research.md#r9-locking-the-account) | 2 |
| FR-017–024 Roles and groups | [Roles](./data-model.md#roles), [R12](./research.md#r12-group-rules) | 1, 3, 7 |
| FR-025–028 Limits on acting | [R4](./research.md#r4-withholding-moderator-powers-fr-026), [authorization](./contracts/authorization.md) | 4, 8 |
| FR-029–035 Posting | [R5](./research.md#r5-posting-and-editing-as-the-team), [R14](./research.md#r14-drafts-and-live-indicators), [UI](./contracts/ui.md#composer-author-choice) | 5 |
| FR-036–039 Editing | [R5](./research.md#r5-posting-and-editing-as-the-team), [R6](./research.md#r6-edit-time-limits-a-conflict-inside-the-spec) | 5 |
| FR-040–045 Review | [R7](./research.md#r7-review-before-publish) | 6 |
| FR-046–052 Switching | [R3](./research.md#r3-switching-extend-the-token-not-a-second-login), [R10](./research.md#r10-mobile-app-connection-fr-047) | 8 |
| FR-053–056 Notifications | [R11](./research.md#r11-notifications) | 9 |
| FR-057–060 Attribution | [R8](./research.md#r8-attribution) | 5, 6 |
| FR-061–062 Team tab, categories | [UI](./contracts/ui.md#group-page-team-tab) | 7 |
| FR-063 API | [HTTP contract](./contracts/http-api.md) | 2, 5 |
| FR-064–065, FR-067 Logs, metrics | [R13](./research.md#r13-logging-and-metrics) | 3, 7, 8, 10 |
| FR-066 On/off setting | [R1](./research.md#r1-core-or-plugin), [R3](./research.md#r3-switching-extend-the-token-not-a-second-login) | 1, 2, 8 |
| FR-068 Translation, accessibility | [UI contract](./contracts/ui.md) | All |

## Risks

| Risk | Mitigation |
|---|---|
| A plugin, or core code added later, joins groups by raw user id and shows staff content to a switched manager | Leak matrix spec, developer guide page; the affected case is limited to teams that are moderators |
| Code reloads the team's `User` and drops the context | Publishing is refused without it; attribution is never silently missing |
| `User` and session changes affect every request | Ordinary cookie sessions do an extra lookup only when a team column is set or the user id is in the cached set |
| Conversion breaks an automation that posts as the account | Warning before confirming; clear error in the log |
| Cached set of team ids is stale in another process | It only decides display and the cookie-session shortcut, and conversion deletes those sessions anyway. Login, API keys, shared sessions and `PublishGate` read the database |

## Open Items

None of these blocks starting work. The plan follows the stated default until someone decides otherwise.

1. **Edit time limit (product)**: FR-038 and User Story 4 disagree about editing posts that are months old. Default: the limit applies, and the UI shows it ([R6](./research.md#r6-edit-time-limits-a-conflict-inside-the-spec)). Decide before phase 5.
2. **PRD departures (product)**: the spec asks product to confirm its table of differences before the build starts.
3. **DiscourseHub**: the app must accept a key without the `one_time_password` permission. Needed before phase 8 is complete.
4. **Ending a session**: when one manager ends another's switched session, that person is signed out in that browser, not returned to their own account. Returning them would let an old page post under their own name.
5. **General availability**: the setting's default changes to on, planned for 2027-04-05. Sites without converted accounts see only the new admin option.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `BorrowedIdentity` overrides plus changes to raw SQL scopes | FR-026 keeps the moderator status but withholds its powers | Removing the status at conversion contradicts FR-002; checking only in Guardian leaves private messages reachable |
| Checks at login, on credential models and at publishing | SC-004 and SC-006 require zero exceptions | One check at login misses admin API keys, background jobs and plugins |
| Separate reviewable type | Held edits, hidden writer, limited actions | `ReviewableQueuedPost` cannot represent edits and would expose penalties and deletion |
| Extra column on drafts and draft sequences | FR-035 in switched sessions | A key suffix exceeds the 40-character limit and breaks topic parsing |
