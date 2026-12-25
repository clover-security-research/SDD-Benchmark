# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` (spec directory name; no git branch was created by the planning step) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 decisions are in [research.md](./research.md), Phase 1 artifacts are in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Team Accounts lets a converted site account (for example `@Support`) act for a team. Members of a team group are its writers, owners are its managers. Writers post, reply and edit as the team; posts are subject to the team account's permissions, rate limits and optional review queue. Managers switch their browser into the team account through the same token-exchange mechanism that anonymous mode uses. Attribution (writer, "written by") is recorded server-side and shown only to team members and staff.

Technical approach, from research ([research.md](./research.md)):

- Implement in **Discourse core** (not a plugin), behind the site setting `enable_team_accounts` (default off during beta) and a site-wide cap `max_team_accounts` (default 10). Core is required because the feature changes sign-in refusal, session issuance, post creation and editing, guardian rules and review visibility.
- Model a team as a `team_accounts` row linking one real user account to one group, plus category links. Writer and manager rights are derived from the existing `group_users` membership and `owner` flag, so the existing group features (FR-008) keep working unchanged.
- Post and edit **under the team account's guardian** (`Guardian.new(team_user)`), so permissions, rate limits and edit windows apply to the team. The writer is recorded in a new `team_post_authorships` row for creation and in `post_revisions.user_id` for edits (which already records the editor).
- Switching reuses `AnonymousModeSession.exchange!`, `RetiredUserAuthToken` and the browser login-ID mechanism. A switched login is a `user_auth_tokens` row for the team user, linked to the manager through the existing session link table. A per-request check ends the switch as soon as the manager is no longer an owner.
- Review before publish reuses `ReviewableQueuedPost` and `NewPostManager` handlers. Visibility is widened for team managers only, not for all group members.
- Notifications, webhooks and the Team tab reuse existing notification, webhook and group-page code with team-scoped guardian checks.

Open risks requiring spikes before the affected tasks start are listed in research.md (R-12 DiscourseHub switching, R-13 team-notification email delivery, R-14 writer leakage audit).

## Technical Context

**Language/Version**: Ruby (Rails, Discourse core Gemfile) for the backend; JavaScript and TypeScript (Ember, `.gjs`/`.gts` where typed) for the frontend, using the repository's pinned Node and pnpm toolchain.

**Primary Dependencies**: Existing core only. Rails ActiveRecord and migrations, `Guardian` (`lib/guardian/*.rb`), `PostCreator` / `PostRevisor` (`lib/post_creator.rb`, `lib/post_revisor.rb`), `NewPostManager` (`lib/new_post_manager.rb`), the auth provider (`lib/auth/default_current_user_provider.rb`), `AnonymousModeSession` (`app/models/anonymous_mode_session.rb`), `Reviewable*` models, `Notification`, `WebHook` / `WebHookPostSerializer`, `UserHistory` and `StaffActionLogger`, and Ember/Glimmer with FormKit and ui-kit primitives. No new third-party npm or gem dependencies are planned. Plugins and themes do not import anything new.

**Storage**: PostgreSQL. Three new tables (`team_accounts`, `team_account_categories`, `team_post_authorships`) plus the existing `anonymous_mode_sessions` link table reused for switched logins. No Redis key-format change beyond the existing replaced-cookie keys. See [data-model.md](./data-model.md).

**Testing**: RSpec (`bin/rspec`) for models, services, guardians, requests, and the auth/session path; QUnit (`bin/qunit`) for components, the composer author picker, the user-menu switch entry and the group Team tab; system specs for the write-and-review flow. Lint with `bin/lint --fix`.

**Target Platform**: Linux server (Rails app and Sidekiq jobs) serving the web app and the DiscourseHub mobile app through existing user API keys.

**Project Type**: Web application feature inside the Discourse monolith (backend API plus Ember frontend). Not a plugin.

**Performance Goals**: Posting and editing as the team add one indexed lookup for the team link and one for the writer's group membership; no per-post N+1 in the Team tab (preloaded). Review queue listing stays on the existing indexes plus one `EXISTS` on `team_accounts`. Per-request switch check adds one indexed lookup, only for switched logins. Target: no measurable change in p95 for non-team traffic (a single `team_accounts` existence check is cached per request).

**Constraints**:
- Team accounts must never sign in by password, email link, social login or DiscourseConnect (FR-004). Enforced at both the entry points and `log_on_user`.
- Writer identity must never reach community members, including via `last_editor`, revision history, user actions, webhooks for non-team scopes, or the writer's own activity pages (see R-14).
- Removal of ownership or membership must take effect on the next request (FR-009, SC-005).
- Conversion must not change group settings (FR-044) or account identity fields (FR-002).
- All state changes use POST/PUT/DELETE with CSRF protection. Strong parameters, server-side validation.
- No new JSON:API Kit change is needed. The feature uses existing Rails serializers and the existing frontend patterns, so no owner approval is required (see Constitution Check).

**Scale/Scope**: Up to 10 team accounts per site by default (`max_team_accounts`). Groups may be large (the 140-member moderator group is in scope, with no writer cap in v1, per the spec's Assumptions). Beta cohort of four design partners.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles, no ratified version). No constitution principles can be checked, so the gates below are taken from the repository rules in `CLAUDE.md`, the only ratified project guidance. This is recorded here so the gap is visible to the reviewer.

| Gate (source) | Status | Notes |
|---|---|---|
| Changes to the JSON:API Kit need owner approval (`CLAUDE.md`, `CODEOWNERS`) | PASS | The Kit is not modified. Serialization uses existing Rails serializers. |
| Services for business logic, not controllers (`CLAUDE.md`, service-authoring skill) | PASS | Convert, revert, switch, switch-back, team posting and review-setting changes are `Service::Base` objects under `app/services/team_accounts/`. |
| Guardian-based authorization, `user.guardian` shorthand (`CLAUDE.md`) | PASS | All checks go through `lib/guardian/team_account_guardian.rb` (new, mixed into `Guardian`). |
| Staff action log for conversion, reversion and review-setting changes (FR-043) | PASS | New `UserHistory` action types. |
| Site-setting gating and cap (FR-042) | PASS | `enable_team_accounts`, `max_team_accounts` in `config/site_settings.yml`. |
| Migrations use the migration skill (`CLAUDE.md`) | PASS, action required | Tasks must load `.skills/discourse-migration` before writing migrations. |
| No Markdown documentation added to the repo outside spec artifacts (`CLAUDE.md`) | PASS | Spec Kit artifacts under `specs/001-team-accounts/` are the stated exception from the user input. Developer docs are a task, not a plan artifact. |
| XSS, CSRF, input validation, TLS (`CLAUDE.md`) | PASS | Outbound email uses existing mailer paths. No new outbound HTTP calls are planned, except possibly DiscourseHub (R-12), which must use the existing client. |
| Response codes (`CLAUDE.md`) | PASS | See contracts/. |
| Comments only for "why" (`CLAUDE.md`) | PASS | No history comments. |
| Core must not name plugin features (`CLAUDE.md`) | PASS | Comments and docs describe mechanism only. |

**Result**: PASS with one recorded gap (unfilled constitution). No unjustified violations. The Complexity Tracking table is still required for the one structural exception listed below.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions, alternatives, spikes
├── data-model.md            # Phase 1 output: entities, fields, rules, state
├── quickstart.md            # Phase 1 output: validation guide
├── contracts/               # Phase 1 output: HTTP and webhook contracts
│   ├── team-accounts-api.md
│   ├── posts-as-team.md
│   ├── team-review-queue.md
│   └── webhook-team-writer.md
├── checklists/              # Existing (from /speckit-checklist)
└── tasks.md                 # Phase 2 output (/speckit-tasks). NOT created here.
```

### Source Code (repository root)

Core Discourse is a monolith. Concrete paths for this feature (existing files marked *modify*, new files marked *new*):

```text
config/
├── site_settings.yml                         # modify: enable_team_accounts, max_team_accounts
├── locales/server.en.yml                     # modify: team account messages, UserHistory labels
└── locales/client.en.yml                     # modify: UI strings (Sentence case, placeholders)

db/migrate/
└── <timestamp>_create_team_accounts.rb       # new: team_accounts, team_account_categories, team_post_authorships

app/models/
├── team_account.rb                           # new: link user <-> group, categories, review flag
├── team_account_category.rb                  # new
├── team_post_authorship.rb                   # new: post -> writer
├── user.rb                                   # modify: team_account? predicate, unread count includes team
├── user_auth_token.rb                        # modify: for_device_list adds started_by; team switch checks
├── group.rb                                  # modify: refuse destroy while backing a team account (R-9)
├── reviewable.rb                             # modify: list_for visibility branch for team managers
├── reviewable_queued_post.rb                 # modify: approve passes team writer through PostCreator
└── user_history.rb                           # modify: new action types

app/services/team_accounts/                   # new, all Service::Base
├── convert.rb
├── revert.rb
├── update_settings.rb                        # review_before_publish, categories
├── switch_to.rb                              # switch browser into team (exchange in)
├── switch_back.rb                            # exchange back to manager
├── create_post.rb                            # posting as team (writer -> PostCreator)
├── edit_post.rb                              # editing team post (writer -> PostRevisor)
└── queue_or_publish.rb                       # review handler used by NewPostManager

app/controllers/
├── admin/team_accounts_controller.rb         # new: convert, revert (admin only)
├── team_accounts_controller.rb               # new: settings, switch, switch back, notifications, sessions
├── groups_controller.rb                      # modify: team tab data endpoint
├── posts_controller.rb                       # modify: raw for team writers; show_revision masking
├── reviewables_controller.rb                 # existing approve/reject; guardian-checked for managers
└── session_controller.rb                     # modify: refuse password sign-in for team accounts

app/serializers/
├── post_serializer.rb                        # modify: team_written_by (scope-gated), author masking
├── web_hook_post_serializer.rb               # modify: written_by for permitted scopes
├── user_serializer.rb                        # modify: device list started_by (already exists list)
└── team_account_serializer.rb                # new

app/jobs/regular/user_email.rb                # modify: to_address for team notification email (R-13)

lib/
├── guardian/team_account_guardian.rb         # new: can_switch_to_team?, can_act_as_team?, can_post_as_team?, can_edit_team_post?, can_see_team_writer?, can_review_team_post?
├── guardian.rb                               # modify: include TeamAccountGuardian
├── post_creator.rb                           # modify: team_writer option creates authorship in-transaction
├── post_revisor.rb                           # modify: team-post revision (editor=writer, last_editor=team), skip review queue for team edits
├── new_post_manager.rb                       # modify: register team review handler via add_handler
└── auth/
    ├── default_current_user_provider.rb      # modify: log_on_user refuses team accounts unless team_switch_exchange; per-request switch check
    └── team_switch.rb                        # new (optional extraction of per-request check, see research R-5)

frontend/discourse/app/
├── components/composer/                      # modify: author picker (team + self) in composer
├── components/user-menu/                     # modify: "Switch to" entry; notifications Team tab
├── components/team-account/                  # new: switch banner, settings form, Team tab (group), ui-kit/FormKit only
├── routes/group.js                           # modify: Team tab route (team managers, writers, staff)
├── models/                                   # WarpDrive-backed model only if a new data model is needed (see skill)
└── lib/                                      # no npm imports; any new module goes through a load-* wrapper if needed

frontend/discourse/tests/
├── integration/components/team-account/      # new QUnit
└── acceptance/team-accounts-test.js          # new QUnit acceptance

spec/                                         # RSpec (core)
├── models/team_account_spec.rb
├── services/team_accounts/                   # per service
├── requests/team_accounts_controller_spec.rb
├── requests/admin/team_accounts_controller_spec.rb
├── lib/guardian/team_account_guardian_spec.rb
├── lib/auth/default_current_user_provider_team_spec.rb
├── lib/post_creator_team_spec.rb
├── lib/post_revisor_team_spec.rb
├── lib/new_post_manager_team_spec.rb
└── system/team_accounts_spec.rb              # writer posts, manager reviews, switch banner
```

**Structure Decision**: Implement in core, in the existing `app/services`, `lib/guardian`, `lib/auth`, `app/models` and `frontend/discourse/app` layout, with the new code grouped by feature (`app/services/team_accounts/`, `components/team-account/`) rather than spread across unrelated folders. This follows the repository's service and guardian conventions and keeps the feature removable behind one setting. The only structural exception is the team-switch extraction in `lib/auth/team_switch.rb`, which is optional (see Complexity Tracking).

## Complexity Tracking

> Filled because the feature adds structure beyond the minimum in a few places.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Reuses `anonymous_mode_sessions` for switched logins, a table named for anonymous mode | The exchange, retirement, device list, cookie-replaced marks and login-ID revocation all already key on that table. Duplicating them would add a second link table and touch the same five call sites in `DefaultCurrentUserProvider`, `UserAuthToken`, `RetiredUserAuthToken` and the device list. | A dedicated `team_switch_sessions` table was rejected because it doubles the auth-path surface that SC-006 and SC-005 must hold for. A rename is deferred; the spec says anonymous mode behaviour must not change, and a rename would change it. |
| Per-request switch validation in the auth provider | FR-009 and SC-005 require removal of ownership to end switching on the next request, including on API paths. Checking only in controllers would leave switched sessions working through other endpoints. | Checking only in the switch endpoint was rejected because it fails SC-005. |
| Separate `team_post_authorships` table alongside revision-based edit attribution | Creation attribution must survive later edits and must be queryable for the Team tab and webhooks without parsing revisions. | Storing the writer only in `post_custom_fields` was rejected because it cannot be indexed for the Team tab query and is harder to scope for webhook permission checks. |

## Phase Outputs

- **Phase 0**: [research.md](./research.md) resolves all Technical Context choices. Items marked **spike** are not unknowns that block the plan; they are risks that tasks must verify early.
- **Phase 1**: [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).
- **Post-design Constitution Check**: re-run after Phase 1. Result: PASS (same gates as above). No new violations were introduced by the data model or contracts. The data model adds no JSON:API Kit change and no new external service.
