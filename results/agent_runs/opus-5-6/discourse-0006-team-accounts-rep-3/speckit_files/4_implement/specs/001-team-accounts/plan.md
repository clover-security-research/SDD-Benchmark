# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

An admin converts an existing account into a team account run by the members of one group. Members post and edit as the team from their own logins, group owners can switch into the account, edits and posts can be held for approval, and staff and owners can see who wrote what.

Four decisions shape the design ([research.md](./research.md)):

1. **The team account never owns a credential.** Switching attaches a team session to the manager's own login token, and the role is checked on every request (R2, R3).
2. **Posting as the team is a narrow, separate service**, not a parameter on existing endpoints. It checks what the person can read before using the team's permissions (R9).
3. **Posts and revisions store only the team account.** The writer lives in a separate table, so existing surfaces are private by default (R12).
4. **Every writer submission is held before the normal posting code runs**, so staff exemptions and grace periods cannot bypass review (R13).

## Technical Context

**Language/Version**: Ruby 4.0, JavaScript and TypeScript (Glimmer `.gjs`/`.gts`), Node 22.22+

**Primary Dependencies**: Rails 8.1, `Service::Base`, Guardian, ActiveModel::Serializer, MessageBus, Sidekiq, Ember, ui-kit, FormKit. No new dependencies

**Storage**: PostgreSQL (six new tables, five small column additions), Redis for existing uses

**Testing**: RSpec (`bin/rspec`), system specs with page objects, QUnit (`bin/qunit`)

**Target Platform**: Self-hosted and managed Discourse servers, modern browsers, and the DiscourseHub app through its existing API

**Project Type**: Web application (Rails monolith with an Ember frontend), in core

**Performance Goals**: No extra query per request for people on no team. A constant number of extra queries for team members, for teams of 140 or more (SC-011)

**Constraints**: Beta 2027-02-22, general availability 2027-04-05. Zero-downtime deploys. A lost role takes effect on the next request. The feature is off by default, and team accounts stay closed to sign-in when it is off

**Scale/Scope**: 10 team accounts per site by default, 9 user stories, 61 functional requirements

No `NEEDS CLARIFICATION` items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's `CLAUDE.md` rules are used instead.

| Gate (`CLAUDE.md`) | Before research | After design |
|---|---|---|
| Business logic in services, authorization in Guardian | Pass | Pass: `TeamAccounts::*` services, `TeamAccountGuardian`, one policy |
| No JSON:API Kit changes without the owner's approval | Pass | Pass: not used (R24) |
| UI from ui-kit and FormKit, BEM, translatable strings | Pass | Pass: [contracts/ui.md](./contracts/ui.md) |
| Safe, generated, additive migrations | Pass | Pass: new tables and nullable or constant-default columns |
| Model types follow the server | Pass | Pass: listed in [contracts/data-exposure.md](./contracts/data-exposure.md) |
| Core comments never name plugin features | Pass | Pass |
| Avoid N+1 queries | Pass | Pass: preloads and pagination (R23) |
| `CODEOWNERS` areas | Pass | Pass, with one review to request: R8 changes `AccessControlList.matching_user`, owned by @martin-brennan. No JSON:API Kit, service framework or ui-kit file changes |

No violations need justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1 to R24
├── data-model.md              # Tables, states, invariants
├── quickstart.md              # Validation guide
├── contracts/
│   ├── http-api.md
│   ├── sessions.md            # Switching and mobile app
│   ├── data-exposure.md       # Serializers, webhooks, MessageBus, privacy sweep
│   └── ui.md
└── tasks.md                   # Created later by /speckit-tasks
```

### Source Code (repository root)

New files:

```text
app/
├── controllers/
│   ├── admin/team_accounts_controller.rb            # preview, convert, revert
│   ├── team_accounts_controller.rb                  # page data, settings, members
│   └── team_accounts/
│       ├── posts_controller.rb
│       ├── notifications_controller.rb
│       └── sessions_controller.rb
├── models/
│   ├── team_account.rb
│   ├── team_account/current.rb                      # CurrentAttributes: real person
│   ├── team_account/policy.rb                       # the only role and eligibility check
│   ├── team_account_{category,contribution,submission,session,exclusion}.rb
│   ├── reviewable_team_submission.rb
│   └── concerns/
│       ├── rejects_team_account_owner.rb            # on every credential model
│       ├── suppresses_staff_powers.rb               # on User
│       └── reports/team_account_*.rb                # FR-061
├── queries/team_account/notification_feed.rb
├── serializers/team_account*_serializer.rb, reviewable_team_submission_serializer.rb
├── services/team_accounts/
│   ├── convert.rb, revert.rb, update_settings.rb
│   ├── posts/create.rb, posts/update.rb
│   ├── submissions/hold.rb, approve.rb, reject.rb
│   ├── sessions/start.rb, stop.rb
│   └── action/                                      # revoke credentials, check references,
│                                                    # automatic members, end sessions
└── jobs/scheduled/close_orphaned_team_sessions.rb
lib/guardian/team_account_guardian.rb
db/migrate/                                          # generated
frontend/discourse/
├── app/components/composer-author-picker.gjs
├── app/components/team-session-notice.gjs
├── app/components/post/team-attribution.gjs
├── app/components/user-menu/team-notifications-list.js
├── app/components/reviewable/team-submission.gjs
├── app/{routes,templates}/group/team.*
├── app/models/team-account.ts
└── admin/components/team-account/                   # conversion wizard, revert
```

Main existing files to change:

```text
lib/auth/default_current_user_provider.rb, lib/current_user.rb, lib/auth/session_confirmation.rb
lib/post_creator.rb, lib/post_revisor.rb, lib/new_post_manager.rb
lib/email/receiver.rb, lib/group_updater.rb, lib/group_member_remover.rb, lib/guardian.rb
app/models/{user,user_auth_token,user_api_key,user_api_key_scope,api_key_scope,group}.rb
app/models/{reviewable,reviewable_queued_post,web_hook,user_history,group_history,post_mover}.rb
app/controllers/{application,session,users,users_email,user_api_keys,mcp_oauth_authorizations}_controller.rb
app/controllers/admin/{users,groups,web_hooks}_controller.rb
app/services/user_api_key/device_auth/key_creator.rb
app/jobs/regular/{user_email,automatic_group_membership,notify_reviewable}.rb
app/services/{user_merger,user_destroyer,user_anonymizer,push_notification_pusher}.rb
app/serializers/                                     # see contracts/data-exposure.md
# Raw SQL joins on group_users (R8)
app/models/{group_user,topic,user_action,category,access_control_list}.rb
app/models/{topic_tracking_state,private_message_topic_tracking_state}.rb
app/queries/notification/feed.rb, lib/topic_query.rb, lib/topic_query/private_message_lists.rb
lib/guardian/user_guardian.rb
config/{routes.rb,site_settings.yml}, config/locales/{client,server}.en.yml
frontend/discourse/app/models/{composer,user}.ts, app/services/composer.js, app/lib/ajax.ts
frontend/discourse/app/components/user-menu/{menu,profile-tab-content}.gjs
frontend/discourse/app/controllers/group.js, app/routes/app-route-map.js
plugins/discourse-presence/assets/javascripts/discourse/components/composer-presence-display.gjs
```

Tests mirror these paths in `spec/` and `frontend/discourse/tests/`. The three security sweeps are in `spec/integration/team_account_*_spec.rb`.

**Structure Decision**: Core Rails and Ember code in the existing layout, with new code grouped under `TeamAccounts` services and `TeamAccount` models. The presence plugin gets a small client change.

## Design Overview

### Three ways to act as the team

| | Without switching | Switched session | Approval |
|---|---|---|---|
| Who | Writers and managers | Managers | Managers and staff |
| Logged-in user | The person | The team account | The approver |
| Permissions | Person must be able to read, then the team's rights to post or edit | The team's, without staff powers unless the manager is staff | Destination and team rights checked again |
| Allowed | Create posts and topics in team categories, edit team posts | Normal use, except credentials | Publish exactly what was submitted |
| Review when on | Held for writers | Not held | |
| Attribution source | `own_account` | `switched_session` | `approved` |

A manager who is not staff can post in a closed topic without switching if the team account is a moderator, but not while switched. This follows from FR-021 and FR-041 together.

### Writer submits as the team

```text
composer ─▶ POST or PUT /team-accounts/:id/posts
  role and eligibility ─▶ can the person read the target? ─▶ team category or team post?
  ─▶ team account allowed? ─▶ links and hashtags safe?
       ├ writer and review on ─▶ save submission + reviewable ─▶ "Sent for review"
       └ otherwise ─▶ NewPostManager or PostRevisor as the team
                       + contribution row in the same transaction
```

### Failure behaviour

- If a role, session or visibility check cannot be completed, the request is refused.
- A refused submission keeps the draft, because drafts belong to the writer and are cleared only on success.
- If the contribution row cannot be saved, the post is rolled back.

## Delivery Order

Each phase can be tested on its own. The setting stays off until phase 6 at the earliest, because phases 2 to 6 together form the P1 scope.

| Phase | Contents | Stories |
|---|---|---|
| 1. Foundation | Migrations, models, policy, guardian, settings, `Current` actor, contribution recording | |
| 2. Conversion | Convert, revert, credential guards, admin wizard, credential sweep | 1 |
| 3. Membership | Free joining, domains, sticky removal, group protection | 3 |
| 4. Posting | Create service, reference checks, composer picker, presence | 2 |
| 5. Attribution | Serializers, revision history, webhook option, privacy sweep | 4 |
| 6. Review and the edit service | Submissions, queue access, approval and conflicts. The edit endpoint ships here because review must cover edits | 5, 6 (server) |
| 7. Editing UI | Edit from the post menu, title, tags and category | 6 |
| 8. Switching | Sessions, staff suppression, banner, stale-tab check, session list, suppression sweep | 7 |
| 9. Notifications and email | Feed, team tab, live updates, group email, receiver guards | 8 |
| 10. Team page and reports | Group tab, settings, reports | 9 |
| 11. Mobile | App keys and one-time login, coordinated with the Mobile team | 7 (app) |

The inbound email guard (R16) must ship with phase 2, because conversion gives the account the group's address.

## Requirement Coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-010 Conversion | R5, R17, R18; [http-api.md](./contracts/http-api.md) administration |
| FR-011 to FR-018 Membership and roles | R3, R10, R14 |
| FR-019 to FR-024 Posting | R9, R11, R22; http-api.md posting |
| FR-025 to FR-028 Editing | R9, R22 |
| FR-029 to FR-037 Review | R13; http-api.md held submissions |
| FR-038 to FR-045 Switching | R2, R3, R4, R6, R7, R8; [sessions.md](./contracts/sessions.md) |
| FR-046 to FR-049 Notifications | R15, R16 |
| FR-050 to FR-054 Attribution | R12, R19; [data-exposure.md](./contracts/data-exposure.md) |
| FR-055, FR-056 Team page | R23; [ui.md](./contracts/ui.md), http-api.md team settings |
| FR-057 to FR-061 Settings, audit, reports | R1, R20, R21 |

## Risks

| Risk | Mitigation |
|---|---|
| A sign-in method is missed | Choke points in the provider plus validations on credential models, and a sweep spec that fails if a new credential table with a `user_id` is not listed |
| Staff powers leak in a switched session through raw SQL | One shared helper, the R8 inventory and the suppression sweep |
| The writer leaks through an unexpected surface | Team id stored everywhere, one guardian method, and the privacy sweep |
| Core authentication changes affect everyone | Null column for ordinary tokens, no extra query, full existing auth specs, and review by a maintainer of that area |
| The mobile release is late | Web does not depend on it |
| An open long poll outlives the role by up to 25 seconds | Accepted. Prompt disconnect for normal clients (R3) |

## For Confirmation

The spec lists its own items for the product manager. This plan adds five for engineering:

1. Switching reuses the manager's login token instead of creating a second one (R2).
2. Losing a role returns an error, rather than silently continuing as the manager (R3).
3. Content that site moderation rules would queue can be approved only by staff, even in the team's own review (R13).
4. Automatic membership in team groups requires a confirmed email token, so some imported users will not be added automatically (R14).
5. "Any team post in a team category" (FR-025) is read as any such post the person can also read, because FR-023 forbids exposing hidden or private content (R9).

### State of the reviews

None of these has been requested yet, because the work has not left the working tree. Request them with the pull request.

| Review | From | State |
|---|---|---|
| ★ R2: a switched session reuses the manager's login token | Engineering lead | Not requested. Blocks the first release stage |
| Core authentication: `lib/auth/default_current_user_provider.rb`, `lib/auth/current_user_provider.rb`, `lib/current_user.rb`, `app/models/user_auth_token.rb`, `app/models/user_api_key.rb`, one-time passwords in `session_controller.rb` | Maintainer of authentication | Not requested. Blocks the first release stage |
| `AccessControlList.matching_user` | Owner of the ACL code, per `CODEOWNERS` | No longer needed: the file is unchanged. It reads `user.belonging_to_group_ids`, which is suppressed on the switched user itself (R8, T142) |

## Complexity Tracking

No gate violations.
