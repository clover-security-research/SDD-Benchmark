# Research: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

No `[NEEDS CLARIFICATION]` markers were left in the spec, so Phase 0 resolves the
design questions the spec leaves open and the repository facts the design depends on.
Nobody was available to answer, so each decision below was made here. Each one is
recorded with its rationale and the alternatives rejected. Decisions marked **Confirm**
are the ones most worth a product or engineering review before build.

## Repository facts the design relies on

| Area | Existing mechanism (file) | Consequence |
|------|---------------------------|-------------|
| Session tokens | `UserAuthToken` with `user_id` (the logged-in person), `impersonated_user_id`, `impersonation_expires_at` (`app/models/user_auth_token.rb`) | A switched browser can be expressed as a token owned by the manager, pointing at the team account. |
| Admin impersonation | `Guardian#can_impersonate?` requires admin; `GlobalSetting.allow_impersonation`; `experimental_impersonation_time_limit_minutes` (default 15); `ImpersonatorConstraint` uses `is_impersonating` (`lib/guardian.rb`, `lib/impersonator_constraint.rb`) | Reusing these would be wrong for team switching (see D4). |
| Persona exchange | `AnonymousModeSession.exchange!` moves a token pointer to a successor token and retires the old one (`app/models/anonymous_mode_session.rb`) | Shows the repo already handles a second persona on one browser login; the switch design follows the same token-ownership principle. |
| Post creation | `PostsController#create` → `NewPostManager.new(user, params)` → `PostCreator` (`app/controllers/posts_controller.rb`, `lib/new_post_manager.rb`, `lib/post_creator.rb`). `PostCreator` already accepts `guardian:` and `acting_user:` options. | Posting as the team can run the existing pipeline with the team account as `user`. |
| Post-creation modifier | `DiscoursePluginRegistry.apply_modifier(:posts_controller_create_user, …)` in `PostsController#create` | Available, but core should resolve the author explicitly rather than rely on a plugin modifier (D5). |
| Review queue | `ReviewableQueuedPost` (`app/models/reviewable_queued_post.rb`); approval calls `PostCreator.new(target_created_by, …)`; `NewPostManager.post_needs_approval?` returns a reason symbol and is extensible with `add_handler` | Team review can reuse the queue; approval naturally publishes as `target_created_by`. |
| First decision wins | `Reviewable#perform` runs `increment_version!` and `validate_action!`, which raises `InvalidAction` when the action is no longer offered for a non-pending item (`app/models/reviewable.rb`) | Meets FR-029 without new locking code, to be confirmed by a concurrency spec (see risks). |
| Edit permission | `Guardian#can_edit_post?(post)` evaluates the current user against the post (`lib/guardian/post_guardian.rb`) | Calling it with the team account's guardian applies the team's time limit, grace and lock rules (FR-020). |
| Revision editor | `PostRevisor#revise!(editor, fields, opts)` accepts `guardian:` and sets `post.last_editor_id` / `acting_user` to the editor (`lib/post_revisor.rb`) | The writer can be recorded as editor while the team guardian decides permission (FR-019, FR-022). **Confirm** that the post-history view reads the editor, not only the author (see risks). |
| Group ownership | `group_users.owner` boolean; `Group#add`; `GroupHistory` and `GroupActionLogger` record membership changes (`app/models/group_user.rb`, `app/services/group_action_logger.rb`) | Managers = owners and writers = members with no new roster (FR-009). Membership features are unchanged (FR-010). |
| Group email | `Group#incoming_email` with validation (`app/models/group.rb`) | Team notification email routing (FR-041). |
| Notifications | `Notification.types`; unread counts exposed in `CurrentUserSerializer` (`app/models/notification.rb`, `app/serializers/current_user_serializer.rb`) | Team tab and badge extend existing notification reads. |
| Staff log | `StaffActionLogger` methods per action, `UserHistory` action enum (`app/services/staff_action_logger.rb`, `app/models/user_history.rb`) | Add conversion, reversion and review-setting entries (FR-046). |
| Feature rollout | Upcoming-changes framework: `upcoming_change:` block in `config/site_settings.yml` (see `.skills/discourse-upcoming-changes`) | Satisfies FR-045 (admin-editable, off in beta, on at GA). |
| Stack | Ruby on Rails (`Gemfile.lock`), Ember `~7.3.0` with `.gjs/.gts` components (`frontend/discourse/package.json`), QUnit and RSpec | Plan uses the repo's own stack. |
| Repo rules | `CLAUDE.md`: services for business logic (`Service::Base`), ui-kit primitives, FormKit, BEM, migrations per `.skills/discourse-migration`, `bin/lint --fix` before hand-off | Applied in the plan (see Constitution Check in `plan.md`). |
| JSON:API Kit | Owned by the Flink team per `CODEOWNERS` | Not used and not changed by this feature. No framework change is needed, so no Kit approval is required. |
| Constitution | `.specify/memory/constitution.md` is still the unfilled template | No constitution gates exist. The repo `CLAUDE.md` rules are used as the gate set instead. |
| Sign-in: session creation chokepoint (T002) | `CurrentUser#log_on_user` (`lib/current_user.rb:17`) calls `DefaultCurrentUserProvider#log_on_user` (`lib/auth/default_current_user_provider.rb:370`), which is the only caller of `UserAuthToken.generate!` for log-on | A login gate placed here would cover every path, but each path still needs its own refusal response (see D3). |
| Sign-in: password, SSO and email code (T002) | `SessionController#create` (`app/controllers/session_controller.rb:390`) and `#login` (line 1557, also used by second-factor and passkey); `#login_sso_user` (387) via `#sso_login` (221); `#email_login` (521, log-on at 545); `#create_login_code` (554, sends the code) and `#login_with_login_code` (1232, logs on); `#one_time_password` (609); `#second_factor_auth_perform` (687); `#become` (184) | Refusal reuses the existing `login_not_approved_for?` pattern (line 952). Full enumeration is T021. |
| Sign-in: password reset and activation (T002) | `SessionController#redeem_password_reset_code` (784) and `enqueue_password_reset_for_user` (1664); `UsersController#logon_after_password_reset` (`app/controllers/users_controller.rb:1105`); `UsersController#perform_account_activation` (1273); `UserActivator#activate` (`app/services/user_activator.rb:79`); `InvitesController#perform_accept_invitation` (`app/controllers/invites_controller.rb:451`) | Each logs on through `log_on_user`, so the chokepoint covers them; the reset and activation paths also need refusal before a token is issued. |
| Sign-in: social and OAuth (T002) | `Users::OmniauthCallbacksController#finish_login` (`app/controllers/users/omniauth_callbacks_controller.rb:457`); also `app/controllers/users/associate_accounts_controller.rb` and `app/controllers/users/discourse_id_controller.rb` | Associated accounts stay in place and are refused at the gate (D3). `associate_accounts_controller.rb` and `discourse_id_controller.rb` in the same folder do not call `log_on_user` (checked). |
| User API key (T002) | `UserApiKeysController` (`app/controllers/user_api_keys_controller.rb`) and `UserApiKeyClientsController` (`app/controllers/user_api_key_clients_controller.rb`) | Mobile connection for the team account is recorded here (D10, phase 7). |
| Group page (T002) | Routes `frontend/discourse/app/routes/group.js` and `frontend/discourse/app/routes/group/` (`activity`, `manage`, `members`, `messages`, `permissions`, `requests`); templates `frontend/discourse/app/templates/group.gjs` and `frontend/discourse/app/templates/group/` (`activity`, `index`, `manage`, `messages`, `permissions`, `requests`). Server: `app/controllers/groups_controller.rb` | A Team tab adds a route and template beside these. |
| Admin user page (T002) | Route `frontend/discourse/admin/routes/admin-user.js` (with `admin-user/index.js`, `badges.js`, `tl3-requirements.js`); template `frontend/discourse/admin/templates/admin-user.gjs` and `admin-user/index.gjs`; components under `frontend/discourse/admin/components/` | Convert and revert controls go on this page. The admin route tree is in `frontend/discourse/admin/`, not `app/`. |
| Post serializers (T002) | `app/serializers/post_serializer.rb` (`include_*?` conditional attributes, `user_id`, `edit_reason`); `app/serializers/post_revision_serializer.rb` (`username` and `display_username` read from the revision's `user`) | The writer is added to both only for managers and staff (D12). |
| Revision editor (T002, D8 check) | `PostRevisor#update_revision` sets `revision.user_id = @post.last_editor_id` (`lib/post_revisor.rb:767`), and `@post.last_editor_id = @editor.id` (line 630) | Passing the writer as `editor` to `revise!` makes the revision show the writer. Risk 2 is largely resolved; see D8. |
| Notification email (T002) | Sender job `app/jobs/regular/user_email.rb` (`Jobs::UserEmail`, which calls `UserNotifications.public_send`); mailer `app/mailers/user_notifications.rb`; group mail `app/mailers/group_smtp_mailer.rb` (uses `post.topic.first_post.incoming_email`) | Team email routing (D11) goes in the job path; the group mailer already reads group-level incoming email. |
| Token resolution (T002) | `UserAuthToken#user` is `impersonated_user || acting_user` (`app/models/user_auth_token.rb:58`); the per-request lookup is `UserAuthToken.lookup` called from `lib/auth/default_current_user_provider.rb` | The `switched_user_id` check belongs in `#user`, before the impersonation branch (D4). |
| Automatic groups (T002, D2 check) | `groups.automatic` boolean (`db/structure.sql`); only `Group.refresh_automatic_group!` (`app/models/group.rb:595`) creates rows with `automatic: true`, and those are the system groups. Custom groups with `automatic_membership_email_domains` stay `automatic: false` | See D2. |
| Owner and membership logging (T002, D13 check) | `GroupOwnerManager` logs owner add and remove (`lib/group_owner_manager.rb:31`, `:46`); `GroupActionLogger#log_group_creation` logs initial owners (`app/services/group_action_logger.rb:61`) | See D13. |

## Build patterns (T003)

- **Guardian mixins**: one module per area in `lib/guardian/<area>_guardian.rb` (for example `module PostGuardian` in `lib/guardian/post_guardian.rb`, `module GroupGuardian` in `lib/guardian/group_guardian.rb`). Each file has `# frozen_string_literal: true`, a one-line `# mixin for ...` comment, and no class body. `lib/guardian.rb` adds a `require "guardian/<area>_guardian"` line in alphabetical order (with the other requires near the top) and an `include <Area>Guardian` line in the include block. The new `TeamAccountGuardian` follows this pattern.
- **Guardian method style**: methods begin with `authenticated?` where `@user` may be nil. `is_admin?`, `is_staff?` and `is_moderator?` call `@user.<flag>` directly and fail on anonymous guardians, so a new method must guard first. `GroupGuardian#can_edit_group?` shows the existing "live owner" check: `group.group_users.exists?(user:, owner: true)`.
- **Fabricators**: one file per model in `spec/fabricators/<model>_fabricator.rb`, named `Fabricator(:<model>)`. Associations are declared as bare names (`user`, `group`, `category`) and resolved by Fabrication. Parent fabricators are extended with `from:` (for example `Fabricator(:public_group, from: :group)`). The `group`, `group_user`, `category_group`, `post` (`post_fabricator.rb`), `topic` (`topic_fabricator.rb`) and `user` (`user_fabricator.rb`, with `:admin` and `:moderator` variants) fabricators are the ones to copy. Attributes that depend on another attribute use a block with `|attrs|` (for example `topic { |attrs| Fabricate(:topic, user: attrs[:user]) }`).
- **Guardian specs**: `spec/lib/guardian/<area>_guardian_spec.rb` with `RSpec.describe <Area>Guardian do`. Setup uses `fab!` for shared records.
- **Model specs**: `spec/models/<model>_spec.rb` with `RSpec.describe <Model> do` and `fab!` setup.

## Decisions

### D1. Placement: core application, behind an upcoming-change flag
- **Decision**: Implement in core (`app/`, `lib/`, `config/`, `frontend/discourse/app/`), not in a plugin. Gate the whole feature with one `upcoming_change` site setting (`enable_team_accounts`, status `beta`, hidden from the client only where the upcoming-change rules say so).
- **Rationale**: The feature changes core login, session, posting, guardian, notification and group-page behaviour. A plugin would need hooks in the login refusal, token lookup and `NewPostManager` paths that core does not expose. The upcoming-change flag gives the admin-editable switch FR-045 requires.
- **Alternatives considered**: A plugin with its own settings (rejected: it would need several new core hooks and would be harder to make a guaranteed sign-in refusal). A hard-coded flag with no admin control (rejected: FR-045).

### D2. Team account identity: keep the existing user row, add a link table
- **Decision**: A team account is the existing `users` row. A new `team_accounts` table links one `user_id` to one `group_id` (both unique), and holds `review_before_publish`, `converted_by_id`, and timestamps.
- **Rationale**: FR-002 and SC-009 require the identifier, username, history, badges and staff status to be unchanged. A new user row would break all of these.
- **Alternatives considered**: A new "team" user type column on `users` (rejected: it would mix a type flag into every user query and still need a link to the group). A separate team table with its own identity (rejected: it would duplicate posts and notifications).

- **Check result (T002, for T008)**: Group automatic status is the `groups.automatic` boolean. Only the system groups (`Group.refresh_automatic_group!`) are created with `automatic: true`, and built-in groups are among them. Custom groups with automatic-domain joining are not automatic. So `TeamAccount` should refuse `group.automatic` and does not need a separate built-in id check. `Group.builtin` lists only four names and is not the right test.

### D3. Sign-in refusal at every entry point, plus a model predicate
- **Decision**: Add `User#team_account?` (true when a `team_accounts` row exists). Refuse sign-in when it is true at every path: password login, email login codes, one-time password, password reset redemption, social/OAuth callbacks, and SSO login. Conversion removes `UserPassword`, `user_second_factors`, security keys and `UserAuthToken` rows for the account. Associated social accounts are **not** deleted: they are refused at the login gate, so a revert restores them (FR-004, edge case "old password-reset or social link").
- **Rationale**: Removing only the password would leave email login, social login and SSO working (FR-004). Refusing at the gate keeps revert possible without data loss.
- **Alternatives considered**: Delete all associated accounts (rejected: data loss on revert, and FR-002 keeps identity). Refuse only in `SessionController#create` (rejected: misses the email, social and SSO paths).
- **Confirm**: The exact list of entry points must be enumerated by the implementer and each one covered by a request spec (see risks).

**Enumeration (T021, build check).** Found by grepping `log_on_user` and `UserAuthToken.generate!` (the only log-on chokepoint is `DefaultCurrentUserProvider#log_on_user`), then reading each caller. Line numbers are in the files as of this build. "Gate" is the refusal that applies before any session is created.

| # | Sign-in path | Entry point (file) | Gate | Covered by |
|---|--------------|--------------------|------|------------|
| 1 | Password | `SessionController#create` (`app/controllers/session_controller.rb`) → `login` | `login_error_check` before `login` | `session_controller_team_spec.rb` (password) |
| 2 | Email login link | `SessionController#email_login` | `login_not_approved_for?` then `login_error_check` | spec (email login code and link) |
| 3 | Email login code | `#login_with_login_code` via `#process_verified_login_code`; invite login code via `#process_verified_invite_login_code` | `login_error_check` | spec (email login code) |
| 4 | One-time password (user API key) | `SessionController#one_time_password` | `login_error_check` | spec (one-time password) |
| 5 | Second factor | `#second_factor_auth_perform` completes a challenge; it does not log on by itself. A challenge is only issued from gated paths (1 to 3) | Gate in 1 to 3 | spec (second factor refused at password step) |
| 6 | Passkey (security key first factor) | `#passkey_login` → `login` | `login_not_approved_for?` and `login_error_check` | not separately specced (same gate as 1) |
| 7 | Password reset | `#forgot_password` → `#enqueue_password_reset_for_user` (no reset email sent); `#redeem_password_reset_code` (refused); `UsersController#logon_after_password_reset` (refused, `@login_error`) | Gate in each of the three | spec (password reset redemption) |
| 8 | Account activation | `UsersController#perform_account_activation` (refused, 403); `UserActivator` (`app/services/user_activator.rb`) `LoginActivator` is reached only after the OmniAuth gate (row 9) | Gate in the controller and row 9 | spec not separately specced (activation is for new signups) |
| 9 | OmniAuth callback | `Users::OmniauthCallbacksController#complete` and `#complete_second_factor` via `#pre_activation_blocked_message`; `#finish_login` | `pre_activation_blocked_message` sets `failed` | spec (OmniAuth callback) |
| 10 | DiscourseConnect / SSO | `SessionController#sso_login` returns at `login_error_check` before `#login_sso_user` | `login_error_check` (403 SSO error) | spec (DiscourseConnect) |
| 11 | Invitation redemption | `InvitesController#perform_accept_invitation` (logs on only when not redeeming and the user can access the forum) | `!user.team_account?` in the log-on condition | not specced (new accounts only) |
| 12 | Anonymous mode toggle | `UsersController#toggle_anon` (needs an authenticated identity; team accounts cannot hold one after conversion) | Skipped in `with_authenticated_session` block | not specced |
| 13 | Dev-only `become` | `SessionController#become` (development and test only) | None; not reachable in production | not applicable |

Not sign-in paths (checked, no log-on): `Users::AssociateAccountsController`, `Users::DiscourseIdController`, `UserApiKeysController`, `UserApiKeyClientsController`. Mobile connection uses row 4.

### D4. Switching: a token owned by the manager, with a dedicated pointer column
- **Decision**: Add a nullable `switched_user_id` (indexed where not null) to `user_auth_tokens`. A switched browser is the manager's own token (`user_id` = manager) with `switched_user_id` = team account. `UserAuthToken#user` returns the switched team account when the pointer is set and the manager still passes the team-manager check, otherwise the manager. Lifetime, "remember me", session count limit and last-seen behaviour are the token's normal ones; no `impersonation_expires_at` is used.
- **Rationale**:
  - FR-036 needs the session list to show the manager as the starter: `user_id` already does this.
  - FR-035 needs the normal lifetime rules: the impersonation expiry (15 minutes, experimental) would break them.
  - FR-037 needs a per-request re-check: `UserAuthToken#user` runs on every request, so removing the manager's ownership takes effect on the next request.
  - Reusing `impersonated_user_id` would tie team switching to `Guardian#can_impersonate?` (admin-only), `GlobalSetting.allow_impersonation`, and the 15-minute limit. It would also set `is_impersonating`, which `ImpersonatorConstraint` treats as admin-level access to admin routes.
- **Alternatives considered**: Sign in to the team account with its own token (rejected: violates FR-004). Reuse impersonation fields (rejected above).

### D5. Admin privilege while switched
- **Decision**: Do not allow admin accounts to be converted (the admin accounts are refused with a clear message). Moderator and other staff accounts keep their staff status (FR-002). A switched session never sets `is_impersonating`, so `ImpersonatorConstraint` and admin-only routes stay closed. Admin-only checks (`current_user.admin?`) therefore stay false for the switched session.
- **Rationale**: Without this, a manager who switches into an admin team account gains admin powers through a team role. Moderator status is kept as the spec requires. The spec is silent on admins, so this is a judgement call.
- **Confirm**: Product should confirm that admin accounts cannot be converted and that moderator-level powers are intended to carry over while switched.

### D6. Posting as the team: the team account is the author, the writer is recorded for attribution
- **Decision**: On `POST /posts` (and new-topic creation through the same path), when the request names a team account as author, `TeamAccounts::ResolveAuthor` checks that the requester is a live writer or manager of that team (group membership checked on each request) and that the topic's category is a team category (FR-013). If so, `NewPostManager` / `PostCreator` runs with `user` = team account and the team account's own guardian and rate limiters (FR-014, FR-015, FR-016). The writer is recorded in a `team_post_attributions` row (`post_id` unique, `team_account_id`, `writer_user_id`) (FR-018). `acting_user` is not used for attribution, to avoid changing the meaning of `acting_user` in the whisper and history paths.
- **Rationale**: The existing pipeline then handles counts, notifications, slow mode, permissions and rate limits as the team account (FR-014 to FR-016). A separate attribution table is queryable and clearly scoped to team posts (Key Entity "Team post attribution").
- **Alternatives considered**: Reuse the `posts_controller_create_user` modifier from a plugin (rejected: it is an extension point, not core behaviour, and does not do the membership and category checks). Store the writer in a post custom field (rejected: no index, awkward for the team tab and attribution queries).
- **Client detail**: The author choice is kept in the browser per topic (A-03). No server record.

### D7. Review before publish: reuse the reviewable queue
- **Decision**: Add a `team_review` reason to `NewPostManager.post_needs_approval?` (checked before `:skip`). It applies when the author is a team account, `review_before_publish` is on, and the writer is not a manager of the team. The queued item is a `ReviewableQueuedPost` whose `target_created_by` is the team account (so approval publishes through `PostCreator` as the team, FR-027), and whose `created_by` is the writer (FR-028, Key Entity "Queued team post"). Managers are not queued (FR-026). Staff can always act on the item, which covers the no-owner fallback (A-08). Reject notifies the writer (`created_by`) instead of the team account. Penalty actions (silence, suspend) are not offered for team-targeted items.
- **Rationale**: The queue, its UI and its permissions already exist. Approval reuses `perform_approve_post`, so the post is published "at the time of approval" (FR-027). Penalties are withheld because a writer's mistake should not silence or suspend the whole team account.
- **Alternatives considered**: A new queue table (rejected: duplicates `reviewables`, its UI and its audit trail). Holding the post in a draft-like state (rejected: it cannot be approved by others and loses the post-creation path).
- **Confirm**: Whether team-targeted items should hide penalty actions (decided here as yes).

### D8. Editing as the team
- **Decision**: Add `Guardian#can_edit_team_post?(post)`, which returns true when the post has a team attribution row, the viewer is a live writer or manager of that team, and `Guardian.new(team_account).can_edit_post?(post)` is true. Edits run through `PostRevisor#revise!(writer, fields, guardian: team_account.guardian)`, so the team's time limit, grace period and lock rules apply (FR-020) and the writer is recorded as the editor (FR-022). Edit permission does not look at the current category (FR-023). Queued review does not apply to edits (FR-030, FR-031).
- **Rationale**: Reuses the existing `PostRevisor` `guardian:` option. The team guardian decides permission and the writer is recorded as the editor.
- **Confirm**: Revision display must show the editor (writer) to managers and staff, not only the author. See risks.

- **Check result (T002)**: `PostRevisor#update_revision` sets `revision.user_id` from `post.last_editor_id` (`lib/post_revisor.rb:767`), and `last_editor_id` is set from the `editor` passed to `revise!` (line 630). Revisions therefore show the writer when the writer is passed as editor, and the team's guardian is passed through `guardian:` (line 297). Visibility to managers and staff is still to be applied in `PostRevisionSerializer` (D12). Product confirmation of the visibility rule remains open.

### D9. Team categories: a join table, no new ACL
- **Decision**: `team_account_categories` (`team_account_id`, `category_id`, unique pair) lists the categories where writers may choose the team as author. Permission to post and see in those categories stays with the team account's own groups and trust level (FR-016 and the "closed topic or restricted category" scenario).
- **Rationale**: The spec says the team account's own permissions decide, so the team category is only an author-choice allow-list, not a grant. An ACL target would add a permission model the spec does not ask for.
- **Alternatives considered**: `AccessControlList` target per team (rejected: the ACL framework is for owner/permission targets, and this feature needs no ownership model beyond the group). Adding the team account to category groups (rejected: it would change everything the account can do, not just authoring).

### D10. Switching flow and endpoints
- **Decision**: Managers only (FR-032). Web: a "Switch to [team]" item in the user menu, shown to managers of the team. A switched browser shows a persistent banner naming the team with a switch-back control (FR-034). Switch-back returns the manager's own token (`switched_user_id` cleared). Switching to another team first returns to the manager's own account (edge case). Mobile: a manager can connect the team's mobile app while switched; the connection is recorded against the team account, using the existing user API key mechanism (FR-033). Mobile switching is the last phase because it needs the most new work.
- **Rationale**: Keeps one switched session per browser, which the spec requires, and reuses the token model from D4.
- **Alternatives considered**: A separate switched cookie (rejected: a second session store to keep in sync with revocation and remember-me). Client-only switching (rejected: the server must attribute actions to the team account).

### D11. Team notifications, badge and email
- **Decision**: The Team tab lists `Notification` rows for the team account, filtered to teams where the viewer is a live writer or manager (FR-038, FR-005). Marking read applies to the team's notification, so it is read for every member (FR-039). The menu badge adds team unread counts to the viewer's own unread count, computed in one query over the viewer's teams (FR-040). Team notification email goes to the group's `incoming_email` when set, and is suppressed otherwise, never to individual writers (FR-041).
- **Rationale**: Reuses the existing notification model and the serializer's unread count. Routing email to the incoming address matches the no-reply/incoming-email replacement in FR-003.
- **Confirm**: Suppressing email when no incoming address is configured is a judgement call. The spec's "goes to the incoming email if one is configured" reads as "not sent otherwise".

### D12. Attribution and visibility
- **Decision**: "Written by" under a team post, and the writer on each revision, are visible to managers and staff only (FR-042, FR-043; A-01). The team group's Team tab lists writers, managers, team categories, the review setting and recent team posts; writer names on the posts are shown to the same people. Serializers add the writer only when the viewer passes the check, and topic post streams preload attributions to avoid N+1 queries.
- **Rationale**: The spec resolves the PRD conflict to the stricter reading (A-01). A preload keeps topic loads flat.

### D13. Membership changes
- **Decision**: No new roster. Writers are members and managers are owners of the team group. Every permission check reads group membership live, so a removal takes effect on the next request (FR-011, SC-006). Existing features (add from group page, membership requests, free join/leave, email-domain auto-join) are used unchanged (FR-010). Owner changes and membership changes are recorded in the group's existing history (FR-047). **Confirm** during build that `GroupHistory` records owner promotion and demotion, not only membership add and remove.
- **Check result (T002)**: Owner promotion and demotion through `GroupOwnerManager` are logged in `GroupHistory` (`make_user_group_owner` and `remove_user_as_group_owner`, `lib/group_owner_manager.rb:31` and `:46`). Initial owners are logged on group creation (`GroupActionLogger#log_group_creation`). Not logged: `Group#add_owner` (`app/models/group.rb:964`), which writes `owner: true` directly and is used only by `lib/discourse_dev`. Membership add and remove are logged by the caller (for example `GroupMemberAdder`, `GroupActionLogger#log_add_user_to_group`), not by `GroupManager#add`. So the team's membership writes need a logging check in the build phase that covers every caller, not only the owner path.
- **Result (T095)**: Confirmed by reading `lib/group_owner_manager.rb`. `GroupOwnerManager.add` logs `make_user_group_owner` and `GroupOwnerManager.remove` logs `remove_user_as_group_owner`. The team code does not call `Group#add_owner`, so no unlogged owner path is reachable from the team feature. No logging was added. Membership add and remove are logged by the existing callers (`GroupSelfMembership`, `GroupMembershipRequestHandler`, `Jobs::AutomaticGroupMembership`, `GroupMemberRemover`), which the spec in `spec/lib/team_membership_spec.rb` exercises.

### D14. Conversion, reversion and the cap
- **Decision**:
  - Conversion (`TeamAccounts::Convert`) is one transaction. It checks admin rights, rejects admin accounts (D5), checks the group is not already linked (FR-005), and checks the cap (FR-008). The cap check and insert run under a transaction-scoped advisory lock so two admins cannot exceed it.
  - The cap is a site setting `team_accounts_max_count`, default 10.
  - "Create a new team group" makes a group named `support-team`. If that name is taken, the admin must pick an existing group, and the conversion asks for a different choice rather than renaming.
  - Reversion (`TeamAccounts::Revert`) ends all switched sessions, rejects the team's pending queued posts with writers notified (edge case), removes the team row, and requires a new email address (validated as a normal account email). It then sends a password reset to that address (FR-006, A-15).
  - A team account cannot be deleted while linked. Deletion is refused until it is reverted, so posts are not orphaned (decision, not in the spec).
- **Rationale**: The advisory lock is the simplest race-free cap, and reverting before deleting keeps the audit trail.

### D15. Audit
- **Decision**: New `StaffActionLogger` methods for conversion, reversion and review-setting changes (FR-046), following the existing `log_*` conventions. Each records the admin and the team account.

## Risks and open items

1. **Login refusal coverage** (D3): every auth path must be enumerated and tested. Missing one lets a converted account sign in. Mitigation: one predicate in the shared gate, plus a request spec per path.
2. **Revision editor** (D8): if post history reads only the post author, revisions made by writers would show the team, not the writer. Verify in `PostRevisor` and `PostRevision` during build; if needed, record the writer in `team_post_attributions` per revision.
   - **Result (T054)**: No per-revision column is needed. `PostRevisor#create_revision` and `#update_revision` set `PostRevision.user_id` from `post.last_editor_id` (`lib/post_revisor.rb:750`, `:767`), and `last_editor_id` is the `editor` passed to `revise!` (line 630). Passing the writer as editor records the writer on the revision. The check that remains is in `PostRevisionSerializer`: it reads `username` and `avatar_template` from that same revision user, so the writer would show to everyone. T055 fixes this by showing the team as the revision author and exposing the writer (`team_writer`) to managers and staff only.
3. **Approval penalties** (D7): withheld for team items by design. Confirm the reviewable action builder hides them.
4. **First-decision race** (FR-029): relies on `Reviewable` versioning. Needs a concurrency spec with two approvals.
5. **Mobile switching** (D10): the largest unknown. Scoped as the last phase, with its own tasks.
6. **Staff account privilege** (D5): confirm with product.
7. **Upcoming-change registration**: the flag must follow the upcoming-changes rules (status, impact, audience) and the translation rules.
8. **Constitution**: unfilled template, so no principle-level check was possible. The repo `CLAUDE.md` rules were applied instead.

## Verification status

Recorded at the end of the Final Phase (T117 and T118). Environment: no Ruby, bundler, PostgreSQL or Redis, so the Ruby checks and the running-site walkthrough could not be run.

- **Automated specs (quickstart "Automated checks")**: not run. `bin/rspec` needs Ruby and the test database. The listed spec files exist and were written, but none has passed yet.
- **QUnit (quickstart "Automated checks")**: not run. `bin/qunit` needs the Ruby-backed test harness. The two listed component tests exist, and the other new QUnit files have not run either.
- **Type check (`pnpm lint:types`)**: the full run cannot complete in this environment. The content mapper for `.gjs` files starts `node` and fails, so no semantic errors are reported for any `.gjs` file, including unchanged ones. A partial check of the changed `.ts` files and type tests (without the mapper) reported no errors from this feature.
- **Lint**: eslint and prettier pass on the new and changed JS, TS and gjs files. ember-template-lint is not installed here. `bin/lint --fix` (Ruby, syntax tree and RuboCop) was not run.
- **Quickstart walkthrough (Scenarios 1 to 8 and the edge cases)**: not run. It needs a running local site with the four test accounts, so each scenario's outcome is still open.

Before this feature is merged, run the Automated checks and the walkthrough on a machine with the development stack, then record the results here.
