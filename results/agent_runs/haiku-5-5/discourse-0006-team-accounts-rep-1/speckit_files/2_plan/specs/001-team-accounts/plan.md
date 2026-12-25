# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` (the checkout is at detached HEAD `b69b9c02e63`; the branch name is recorded here but has not been created) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions and their alternatives are in [research.md](./research.md).

## Summary

Turn an existing community account into a team account that a group of people can post, edit, switch into and review from their own logins, without a shared password. A team account is linked to one existing group (members are writers, owners are managers) and a set of categories. Writers and managers act for the team through a `team_account_id` on the standard post endpoints; the post is created by the team account through `PostCreator`, with the writer recorded as `acting_user` and as an attribution row. Review before publish reuses the existing `ReviewableQueuedPost` flow. Managers switch a browser login into the team account through a session-marker table modelled on anonymous-mode sessions, so that switched sessions keep ordinary session lifetime rather than impersonation limits. The feature is built in Discourse core and gated by an upcoming-change setting that is off in beta and on at 2027.4 general availability.

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`: `ruby "~> 4.0.0"`); JavaScript/TypeScript with Glimmer (`.gjs`/`.gts`) on Ember 7.3 (`frontend/discourse/package.json`)

**Primary Dependencies**: Rails (Discourse core), ActiveRecord, `Service::Base` (service objects), Guardian modules in `lib/guardian/`, `PostCreator`/`PostRevisor`, `ReviewableQueuedPost`, `GroupActionLogger`, `StaffActionLogger`, FormKit, ui-kit (`d-*`), WarpDrive where a model is needed

**Storage**: PostgreSQL (four new tables: `team_accounts`, `team_account_categories`, `team_post_attributions`, `team_account_switches`; no changes to existing table shapes). Redis is unchanged.

**Testing**: RSpec (`bin/rspec`) for models, guardian, services, requests and system tests; QUnit (`bin/qunit`) for components and acceptance tests. Lint with `bin/lint --fix` after implementation.

**Target Platform**: Discourse web application (Linux server), browsers, and the DiscourseHub mobile app via the existing user API key flow

**Project Type**: Web application (Rails backend and Ember frontend in one repository), delivered as Discourse core

**Performance Goals**: Access changes take effect on the next page load (spec Assumptions). Team checks add at most a small number of indexed lookups per request (team by user, membership by group and user). Team Tab reads are paginated.

**Constraints**: Team accounts must never be signed into by password, email login, social login or SSO (FR-004). Switched sessions keep ordinary session lifetime, not impersonation limits (FR-034). Admin impersonation is unchanged. No change to the JSON:API Kit (owned by `@Flink`). All user-visible strings are translatable with placeholders. Sentence case. Writer-visibility rule applied server-side, not only in the UI (FR-040).

**Scale/Scope**: Up to `team_accounts_max_count` (default 10) team accounts per site (FR-007). No per-team writer cap; groups of about 140 members are supported (spec Assumptions). Categories per team are a small set.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`) and has no ratified principles. No constitution gate can be evaluated. In its place, the repository's `CLAUDE.md` rules were applied as the gates:

| Rule (CLAUDE.md) | Status | How the plan meets it |
|---|---|---|
| Understand context before changes | Pass | Phase 0 read `PostCreator`, `PostRevisor`, `ReviewableQueuedPost`, `UserAuthToken`, `AnonymousModeSession`, `Group`, `GroupActionLogger`, Guardian modules, and the impersonation notice. |
| JSON:API Kit changes need owner approval | Pass | No Kit change is planned. Endpoints use the existing `*.json` surface (research §14). If a task finds a Kit change is needed, stop and direct the engineer to `@discourse/dev-xp`. |
| Business logic in services | Pass | Convert, revert, settings update, switch and switch-back are `Service::Base` services (research §12). |
| Use `user.guardian`, not `Guardian.new(user)` | Pass | Permission checks use the `user.guardian` shorthand. |
| Migrations follow `discourse-migration` skill | Pending | Applies at task time, before any migration is written. |
| UI built from ui-kit and FormKit; BEM CSS; translatable strings | Pass (planned) | Frontend approach in research §17. |
| Upcoming changes for flags | Pass | `team_accounts_enabled` follows the `discourse-upcoming-changes` skill (research §2). |
| HTTP status conventions | Pass | Contract uses 201 for create, 200 for confirmation data, 204 for mark-read (contracts). |
| Security: Guardian checks, POST/PUT/DELETE for state change, strong params | Pass | Every state change is a POST/PUT/DELETE gated by Guardian; team parameters are validated server-side. |
| Services and business logic kept out of controllers | Pass | Controllers only parse and render. |

**Gate result**: PASS for all applicable repository rules. The migration rule remains pending until tasks.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output (decisions, rationale, alternatives)
├── data-model.md        # Phase 1 output (tables, relationships, states)
├── quickstart.md        # Phase 1 output (end-to-end validation guide)
├── contracts/
│   └── team-accounts-http.md   # Phase 1 output (HTTP/API surface)
├── spec.md              # Feature specification (input)
├── checklists/          # Existing checklists
└── tasks.md             # Phase 2 output (/speckit-tasks; NOT created here)
```

### Source Code (repository root)

Discourse core layout, chosen per research §1. New and changed paths are listed; unlisted paths are unchanged.

```text
db/migrate/
└── <timestamp>_create_team_accounts.rb         # new: four tables, FKs, indexes (see data-model.md)

app/models/
├── team_account.rb                             # new: team state, membership readers, validations
├── team_account_category.rb                    # new
├── team_post_attribution.rb                    # new
├── team_account_switch.rb                      # new: session marker, exchange on switch
├── user.rb                                     # changed: team_account?, team account helpers; no password login
└── user_auth_token.rb                          # changed: user resolves to team account when a switch row exists

app/services/team_accounts/
├── convert.rb                                  # new: conversion (FR-001 to FR-008)
├── revert.rb                                   # new: revert (FR-006)
├── update_settings.rb                          # new: categories and review setting (FR-012, FR-024)
├── switch.rb                                   # new: manager switch (FR-031)
└── switch_back.rb                              # new: switch back (FR-033)

lib/guardian/
├── team_account_guardian.rb                    # new: can_act_for_team_account?, can_manage_team_account?,
│                                               #      can_see_team_post_writer?, can_switch_to_team_account?
├── post_guardian.rb                            # changed: can_edit_post? allows team writers and managers

lib/
├── post_creator.rb                             # changed: team author via team_account_id; attribution row;
│                                               #          queue when review on (uses ReviewablePost path)
├── post_revisor.rb                             # changed only if grace-period check needs it (research §10)
└── auth/ (or the existing auth entry points)   # changed: refuse team accounts at password, email link,
                                                #          OmniAuth and DiscourseConnect entry points (FR-004)

app/controllers/
├── admin/team_accounts_controller.rb           # new: convert (POST), revert (DELETE)
├── team_accounts_controller.rb                 # new: show and update for managers and staff
├── team_account_switches_controller.rb         # new: switch (POST), switch back (POST)
├── posts_controller.rb                         # changed: accept team_account_id on create
└── notifications_controller.rb                 # changed: team_account_id filter; mark-read for team

app/serializers/
├── post_serializer.rb                          # changed: team_written_by for managers and staff only
└── current_user_serializer.rb                  # changed: team_account_switch while switched

app/models/reviewable_queued_post.rb            # changed only if the approval path needs the team's guardian

config/
├── site_settings.yml                           # changed: team_accounts_enabled (upcoming change), team_accounts_max_count
├── locales/server.en.yml                       # changed: team_accounts.* keys
└── routes.rb                                   # changed: admin and team routes from contracts

frontend/discourse/app/
├── components/team-accounts/                   # new: group Team tab, settings form, switch banner, Switch to item
├── components/composer/                        # changed: author picker (team categories only), remembered last author
├── components/                                 # changed: notification menu Team tab; badge count
├── lib/                                        # changed only if a new dependency must be exposed for plugins
└── data/                                       # new WarpDrive model only if needed (discourse-warpdrive-models)

spec/
├── models/team_account_spec.rb                 # new
├── models/team_account_switch_spec.rb          # new
├── services/team_accounts/                     # new: convert, revert, update_settings, switch, switch_back
├── lib/guardian/team_account_guardian_spec.rb  # new
├── requests/team_accounts_controller_spec.rb   # new
├── requests/admin/team_accounts_controller_spec.rb  # new
└── system/team_accounts/                       # new: writer posts as team, review queue, switching banner

frontend/discourse/tests/
├── integration/components/team-accounts/       # new: picker, Team tab, banner
└── acceptance/team-accounts-test.js            # new: writer and manager flows
```

**Structure Decision**: Discourse core, with server logic in `app/services/team_accounts/`, `lib/guardian/` and `lib/post_creator.rb`, persistence in four new tables, the switched-session marker modelled on `anonymous_mode_sessions`, and frontend components in `frontend/discourse/app/components/team-accounts/`. The JSON:API Kit is not modified. Full rationale is in research §1 to §17.

## Phase 0 Output

[research.md](./research.md). Every technical unknown was resolved. No `NEEDS CLARIFICATION` markers remain. The spec's own open choices (attribution visibility, edit queueing, last-author memory, rejection notice, approval-time permission check) follow the decisions recorded in the spec's Assumptions and are not re-decided here.

## Phase 1 Output

- [data-model.md](./data-model.md): four new tables, reused tables, derived roles, validation rules, state transitions.
- [contracts/team-accounts-http.md](./contracts/team-accounts-http.md): admin convert and revert, team settings, switching, posting and editing as the team, notifications, webhooks and API.
- [quickstart.md](./quickstart.md): eight end-to-end scenarios covering every user story, and the automated checks to run.

No agent context file was updated; the repository's knowledge lives in `CLAUDE.md` and `docs/`, which this plan does not change.

## Post-Design Constitution Check

Re-checked after Phase 1. The design introduces no new violations of the CLAUDE.md rules listed above. The data model adds four tables where a reuse was considered; the justification is in Complexity Tracking.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution has no ratified principles, so there are no constitution violations. The items below are complexity the design adds, with the reason each simpler option was rejected.

| Added complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| Four new tables (`team_accounts`, `team_account_categories`, `team_post_attributions`, `team_account_switches`) | Team state, scoped categories, persistent attribution after a writer leaves, and a per-login switch marker each need a foreign key and a unique constraint | Custom fields on `users`/`groups` have no foreign keys or uniqueness and cannot be indexed for these lookups (research §3, §8) |
| Separate switched-session table instead of reusing `impersonated_user_id` | FR-034 and the spec's Assumptions require ordinary session lifetime and limits, while admin impersonation keeps its own shorter expiry | Reusing impersonation columns would inherit the admin-only guardian check and the short expiry, which violates FR-034 (research §5) |
| Attribution side table instead of a `posts` column | The team must stay the post's `user_id`, and the writer must survive their removal from the team | A `posts` column touches the largest table and every post serializer (research §8) |
| Auth refusal checks at each entry point, not one choke point | FR-004 lists four methods that enter through different code paths | A single check in token creation misses flows that fail before a token is created (research §6) |
