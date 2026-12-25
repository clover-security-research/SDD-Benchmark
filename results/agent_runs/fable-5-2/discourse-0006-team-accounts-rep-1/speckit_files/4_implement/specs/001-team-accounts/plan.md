# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Team Accounts lets an admin convert an existing account into a shared identity tied to a group. Group members (writers) post and edit as the account from their own sign-in; group owners (managers) can also switch into the account, hold writers' content for approval, and connect the mobile app. The community sees one author; the team and staff can see who wrote each post.

Technical approach, in one paragraph: a `team_accounts` row links a user to a group and is the only thing that makes an account a team account. Roles are read from `group_users` on every action. A team account holds no credentials, enforced at conversion, at `log_on_user`, and by each credential model. Switching reuses the existing delegated-token mechanism (the one admin impersonation uses) on the manager's own session token and is re-validated on every request. Posting and editing as the team keep `current_user` as the writer and pass the existing creators a composite guardian in which only "may this be posted/edited here" comes from the team account and everything else needs both identities to agree. The writer is recorded in a dedicated attribution table, never in public author or editor columns. Review before publish is a new reviewable type in the existing review queue. Everything is built in core with conventional controllers, `Service::Base` services, serializers and Glimmer components.

Decisions and their evidence are in [research.md](./research.md); storage in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Ruby `~> 4.0` (Rails 8.1) for the server; JavaScript and TypeScript on Ember 7.3 with Glimmer `.gjs`/`.gts` components for the client; Node `^22.22 || ^24.13 || >=26`

**Primary Dependencies**: Rails, ActiveModel serializers, the in-repo `Service::Base` service framework, Guardian authorization (`lib/guardian`), Sidekiq jobs, MessageBus; on the client the in-repo ui-kit (`d-*` components), FormKit, and the existing composer, user-menu, review and group routes. No new gems or npm packages

**Storage**: PostgreSQL (4 new tables, 4 new columns on 3 existing tables, 1 new `reviewables` STI type) and Redis (existing rate limiter and MessageBus only)

**Testing**: RSpec through `bin/rspec` (model, service, lib, request and system specs with fabricators and page objects); QUnit through `bin/qunit`; `pnpm lint:types` for type tests; `bin/lint`

**Target Platform**: Discourse server on Linux; web client on supported desktop and mobile browsers; the DiscourseHub mobile app through the existing user API key flow

**Project Type**: Web application: Rails monolith with an Ember single-page client in the same repository

**Performance Goals**: No additional query on any request when the feature is off or the user holds no team role beyond one indexed existence check at bootstrap; at most 3 additional indexed queries per request for a switched session; no N+1 when rendering "written by" on a topic page (attributions preloaded per page of posts); posting as the team adds at most 4 queries to a normal post creation

**Constraints**: Zero-downtime deploys (additive pre-deploy migrations only); every authorization decision made server-side from current database state on each request; no change to the JSON:API Kit; no change to admin impersonation or anonymous mode behaviour; writer identity must not appear in any response, payload or message outside the team and staff; feature off by default

**Scale/Scope**: Up to `max_team_accounts` teams per site (default 10); teams of up to a few hundred people (the spec cites 140 writers); 10 user stories, 52 functional requirements; roughly 4 new models, 1 new reviewable type, 12 services, 3 controllers, 15 new endpoints, about 20 touched core files on the server and about 15 new components on the client

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified constitutional principles to check against. Ratifying one is a separate Spec Kit step and was not done here. The gates below are taken from the project instructions checked into the repository (`CLAUDE.md`), which are binding for this work.

| # | Gate (source: `CLAUDE.md`) | Before research | After design |
|---|---|---|---|
| G1 | **JSON:API Kit**: no change to the Kit without its owner's approval | PASS | PASS. No file under the Kit paths in `CODEOWNERS` is touched; new endpoints are conventional controllers (research R18) |
| G2 | **Services**: business logic extracted from controllers into `Service::Base` services | PASS | PASS. Convert, revert, summary, switch, post-as, edit-as, settings update, notification read are services under `app/services/team_accounts/` |
| G3 | **Authorization**: Guardian classes, `user.guardian` shorthand, state changes only by POST/PUT/DELETE with CSRF | PASS | PASS. One Guardian mixin; contract in [contracts/authorization.md](./contracts/authorization.md) |
| G4 | **Input**: server-side validation, strong parameters, length limits | PASS | PASS. Service contracts validate every input; `as_team_account_id` is the only new parameter on existing endpoints |
| G5 | **XSS**: escaped output only, no `innerHTML` | PASS | PASS. New templates use `{{}}`; excerpts reuse existing sanitised renderers |
| G6 | **HTTP status codes**: 204 for actions without a body, 201 for creation, 200 with data | PASS | PASS. See [contracts/http-api.md](./contracts/http-api.md) |
| G7 | **Database**: no N+1, bulk operations, indexes; migrations through the migration skill and generators | PASS | PASS. Indexes listed in [data-model.md](./data-model.md); migrations additive and pre-deploy |
| G8 | **Frontend**: ui-kit primitives, FormKit for forms, BEM, no empty backing classes, translatable sentence-case strings, frontend conventions skill | PASS | PASS (research R19) |
| G9 | **Types**: serializer changes update the model's `Fields` interface and type test in the same change | PASS | PASS. Listed in the contracts and in the structure below |
| G10 | **Testing**: RSpec and QUnit written with the repository's testing skills | PASS | PASS. Suites listed in [quickstart.md](./quickstart.md) |
| G11 | **Comments**: self-documenting code; core comments do not name plugins | PASS | PASS |
| G12 | **Email/TLS/SSRF**: no weakened TLS; outbound requests through `FinalDestination` | PASS | PASS. No new outbound HTTP; mail goes through the existing sender |
| G13 | **Knowledge sharing**: persist information for all developers | PASS | PASS. Decisions are in this directory; a developer guide page is part of the structure below |
| G14 | **Toolset**: `pnpm`, `bundle`, `bin/` helpers; lint once at the end | PASS | PASS |

No gate is violated, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   └── authorization.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; existing files that change are marked `~`.

```text
app/
├── models/
│   ├── + team_account.rb
│   ├── + team_account_category.rb
│   ├── + team_post_attribution.rb
│   ├── + team_account_session.rb
│   ├── + reviewable_team_post.rb
│   ├── ~ user.rb                      # team_account association, team_account?, team_actor accessor
│   ├── ~ user_auth_token.rb           # #user resolves a passing switch
│   ├── ~ user_api_key.rb              # acting_user, allowed scopes for team connections
│   ├── ~ group.rb, group_user.rb      # lifecycle and joining guards
│   ├── ~ reviewable.rb                # viewable_by admits team managers for ReviewableTeamPost
│   ├── ~ user_history.rb              # four new actions
│   ├── ~ web_hook.rb                  # include_team_post_writer
│   └── ~ user_password.rb, user_second_factor.rb, user_security_key.rb, user_associated_account.rb,
│         single_sign_on_record.rb, email_token.rb, email_change_request.rb, user_email.rb, api_key.rb,
│         mcp_oauth_authorization.rb   # refuse credentials for a team account
├── services/team_accounts/
│   ├── + conversion_summary.rb, convert.rb, revert.rb
│   ├── + role.rb, switch_policy.rb, acting_context.rb
│   ├── + create_post.rb, edit_post.rb
│   ├── + start_switch.rb, end_switch.rb
│   ├── + update_settings.rb
│   └── + list_notifications.rb, mark_notifications_read.rb
├── services/
│   └── ~ staff_action_logger.rb, user_destroyer.rb, user_merger.rb, user_anonymizer.rb,
│         push_notification_pusher.rb, hub_push_notification_pusher.rb
├── controllers/
│   ├── + team_accounts_controller.rb          # switch, sessions, notifications
│   ├── + admin/team_accounts_controller.rb    # summary, convert, revert
│   ├── ~ groups_controller.rb                 # team tab read/update, joining guards
│   ├── ~ posts_controller.rb                  # as_team_account_id on create/update, attributions
│   ├── ~ session_controller.rb, users_controller.rb, user_api_keys_controller.rb,
│   │     users/omniauth_callbacks_controller.rb   # sign-in refusals, FR-039 guard
│   └── + concerns/team_switch_restrictions.rb
├── serializers/
│   ├── + team_account_serializer.rb, team_account_session_serializer.rb,
│   │     team_post_attribution_serializer.rb, reviewable_team_post_serializer.rb
│   └── ~ current_user_serializer.rb, post_serializer.rb, post_revision_serializer.rb,
│         web_hook_post_serializer.rb, admin_detailed_user_serializer.rb, group_show_serializer.rb,
│         the serializer that lists a user's connected apps
├── mailers/
│   └── + team_account_notification_mailer.rb
├── views/team_account_notification_mailer/    # + plain and HTML templates
└── jobs/regular/
    └── ~ user_email.rb, emit_web_hook_event.rb

lib/
├── guardian/
│   └── + team_account_guardian.rb     # included from ~ lib/guardian.rb
├── team_accounts/
│   └── + acting_guardian.rb           # composite guardian (research R7)
├── auth/
│   └── ~ default_current_user_provider.rb   # log_on_user refusal, app-key policy, API-key refusal
├── ~ post_creator.rb, topic_creator.rb, post_revisor.rb, new_post_manager.rb   # team_writer, attribution
├── ~ validators/post_validator.rb     # clamped acting user for team posts
├── ~ topic_view.rb                    # preload attributions
└── ~ email/receiver.rb                # discard team notification mail

config/
├── ~ routes.rb
├── ~ site_settings.yml                # four settings (research R15)
└── locales/ ~ server.en.yml, client.en.yml

db/migrate/                            # + generated, additive, pre-deploy
├── create_team_accounts
├── create_team_account_categories
├── create_team_post_attributions
├── create_team_account_sessions
├── add_team_account_to_user_auth_tokens
├── add_acting_user_to_user_api_keys
└── add_include_team_post_writer_to_web_hooks

frontend/discourse/app/
├── components/
│   ├── composer/ + team-author-picker.gjs
│   ├── post/ + team-writer.gjs                 # "Written by @alice"
│   ├── + team-switch-notice.gjs                # banner, next to impersonation-notice.gjs
│   ├── user-menu/ + team-notifications-list.js, ~ menu.gjs, ~ profile-tab-content.gjs
│   ├── + group-team-settings-form.gjs, group-team-recent-posts.gjs, group-team-members.gjs
│   ├── reviewable/ + team-post.gjs
│   ├── user-preferences/ + team-sessions.gjs
│   └── ~ composer-container.gjs, glimmer-site-header.gjs
├── routes/ + group-team.js, ~ app-route-map.js
├── templates/ + group/team.gjs
├── services/ + team-accounts.js               # author choice per topic, totals, MessageBus ping
└── models/ ~ composer.ts, user.ts, post.ts   # Fields interfaces and type tests

frontend/discourse/admin/
└── components/ + team-account-convert-modal.gjs, team-account-revert-modal.gjs,
                ~ admin-user page actions, ~ web hook form

frontend/discourse/tests/
├── integration/components/ + team-author-picker-test.gjs, team-writer-test.gjs, team-switch-notice-test.gjs
└── acceptance/ + team-accounts-composer-test.js, team-accounts-user-menu-test.js

plugins/discourse-presence/
└── ~ assets/javascripts/discourse/components/composer-presence-display.gjs   # no presence while composing as a team

spec/
├── fabricators/ + team_account_fabricator.rb, team_post_attribution_fabricator.rb
├── models/ + team_account_spec.rb, team_post_attribution_spec.rb, team_account_session_spec.rb,
│            reviewable_team_post_spec.rb
├── services/team_accounts/ + one spec per service
├── lib/guardian/ + team_account_guardian_spec.rb
├── lib/team_accounts/ + acting_guardian_spec.rb
├── requests/ + team_accounts_controller_spec.rb, admin/team_accounts_controller_spec.rb
├── requests/team_accounts/ + the eight guarantee specs listed in quickstart.md
├── system/team_accounts/ + convert_spec.rb, post_as_team_spec.rb, review_spec.rb, switch_spec.rb,
│                           team_tab_spec.rb
└── system/page_objects/ + pages and components for the above

docs/developer-guides/docs/03-code-internals/
└── + 34-team-accounts.md              # how roles, switching, acting guardian and attribution work
```

**Structure Decision**: Core feature inside the existing Rails + Ember monolith, using its existing directories. Server code goes in `app/`, `lib/`, `config/` and `db/migrate/`; client code in `frontend/discourse/app/` and `frontend/discourse/admin/`; tests beside the existing suites in `spec/` and `frontend/discourse/tests/`. One bundled plugin (`plugins/discourse-presence`) gets a small client change. Nothing is added under the JSON:API Kit paths.

## Design notes for implementation

These are the points where the simple implementation would be wrong. Each is explained in [research.md](./research.md).

1. **Identity while acting as the team** (R7). `current_user` stays the writer. Do not substitute the team account as the request user (for example through the `posts_controller_create_user` modifier): that would hand the writer every permission of the account and lose the writer.
2. **Composite guardian defaults to "both must agree"** (R7). Only the posting and edit-eligibility predicates come from the team account. Add a spec that fails if a new boolean predicate on `Guardian` is answered from the team account alone.
3. **Privilege reads outside the guardian** (R7). `PostValidator` and `PostCreator` read `acting_user.staff?` / `@user.staff?` directly. For team posts these must see the lower of the two standings.
4. **Editor columns are public** (R8). `PostRevisor` is called with the team account as editor; the person goes only to `team_post_attributions`. Grace-period edits still write an attribution row.
5. **Webhook payloads are built with a system guardian** (R9). `team_writer` must be stripped in `WebHookPostSerializer` and added back per hook in the delivery job only when the hook opted in.
6. **No credentials is an invariant, not a cleanup** (R5). The credential models refuse team accounts, in addition to the conversion purge and the controller guard for FR-039.
7. **Switching never issues a credential for the team account** (R4). It marks the manager's own token and is re-evaluated in `UserAuthToken#user` on every request. `log_on_user` refuses team accounts unconditionally.
8. **Push is server-initiated** (R14). The switch policy runs before each push to a team app connection, not only on incoming requests.
9. **Counts are per viewer** (R12). Never publish team notification counts on a shared channel; publish a contentless ping and let each client fetch its own totals.
10. **Team reviewables are not ordinary queued posts** (R10). No "reject and suspend/silence/delete user" actions, no `skip_guardian` on approval, hidden from category group moderators.
11. **Confirmation is bound to what was shown** (R6). Conversion requires the summary digest and recomputes it under the lock.
12. **Uniform refusal** (R7). The first failing policy step must be the same for "no such team" and "not on the team".

## Suggested delivery order

Ordered so each increment is independently testable and the security foundations land before any capability that depends on them. `/speckit-tasks` turns this into tasks.

| Step | Scope | Stories |
|---|---|---|
| 1 | Settings, tables, models, `Role`, Guardian mixin, credential invariants, `log_on_user` and recovery refusals | foundation |
| 2 | Conversion summary, convert, revert, admin UI, staff action log, group and account lifecycle guards | US1, US10, US3 (guards) |
| 3 | Acting guardian, post as team, attribution on create, composer picker, presence suppression, per-person rate limit | US2, US3 |
| 4 | "Written by" in serializers and UI, attribution history, webhook opt-in, privacy specs | US4 |
| 5 | Edit as team, attribution on edit | US5 |
| 6 | `ReviewableTeamPost`, queue visibility, approve/reject, held edits, review UI | US6 |
| 7 | Switch policy, token resolution, session records, banner, FR-039 guard, team app connection, push checks | US7 |
| 8 | Team notifications endpoints and tab, shared-mailbox mailer, receiver guard | US8 |
| 9 | Team tab on the group page, settings update | US9 |
| 10 | Developer guide page, full quickstart run, lint | all |

## Open points carried forward

None block planning. They are recorded so the next steps do not rediscover them.

- **Verify during implementation**: confirming a password-reset token activates an inactive account (research R6). If not, revert needs another existing mechanism to keep the account unusable until the new address is confirmed.
- **Identity-provider group membership** is treated as an automatic way of joining (research R6). This goes slightly beyond the three ways the spec names and should be confirmed with the product manager.
- **Global API key acting as a team account is refused** (research R5), following FR-009. Sites that automate posts as their official account through the admin API will need a different arrangement; this should be confirmed before beta.
- **One pending edit per post** on review-on teams (research R10). The spec allows the fallback of restricting edits to managers if holding edits proves infeasible; the plan holds them.
- **DiscourseHub**: any change in the app itself is outside this repository and needs the Mobile team (spec assumption).
- **Constitution**: not ratified; gates came from `CLAUDE.md` (research R20).
- The spec's "Decisions that differ from the PRD" still await confirmation by the product manager and engineering lead; this plan implements the spec as written.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
