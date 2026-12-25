# Contract: Permissions and Services

**Feature**: [../spec.md](../spec.md) | **HTTP API**: [http-api.md](./http-api.md) | **Data model**: [../data-model.md](../data-model.md)

This is the internal contract between controllers, services and the permission layer. It names the public methods and the rule each one enforces; bodies are written during implementation.

## 1. Eligibility and roles

`TeamAccount#role_for(person)` → `:manager` | `:writer` | `nil`. Returns `nil` unless **all** hold:

| # | Condition | Requirement |
|---|-----------|-------------|
| E1 | `SiteSetting.enable_team_accounts` | FR-054 |
| E2 | `person` is a human user, active, not staged, not suspended, not silenced, approved when the site requires approval | FR-016 |
| E3 | `person` is not a team account and not an anonymous-mode shadow | FR-015 |
| E4 | The `person` object is not an impersonated identity (`is_impersonating`) and not a switched identity (`team_switch_manager` set) | FR-015 |
| E5 | The team account is active, not suspended, not silenced | US2 scenario 8 |
| E6 | If the team account is a moderator, `person.staff?` | FR-014 |
| E7 | `person` is in the team group (`:manager` if `group_users.owner`, else `:writer`) | FR-012 |

Never cached across requests.

## 2. Guardian (`lib/guardian/team_account_guardian.rb`)

| Method | True when |
|--------|-----------|
| `team_role(team)` | Delegates to `role_for(user)`. |
| `can_convert_to_team_account?(target)` | `is_admin?`, own session, target passes FR-006. |
| `can_revert_team_account?(team)` | `is_admin?`. |
| `can_post_as_team?(team, topic: nil, category: nil)` | Role present; the user can see the topic/category as themselves; destination is not a personal message. Does **not** consult the team account's permissions (the service does, to return the team's own reason). |
| `can_edit_as_team?(post)` | Post author has a team account; role present; `can_see?(post)` as themselves; regular post; manager, or review off; team account's guardian `can_edit_post?(post)`. |
| `can_switch_to_team?(team)` | Role is `:manager`; second-factor rule met (research R17). |
| `can_manage_team_settings?(team)` | `is_staff?` or role is `:manager`. |
| `can_review_team_post?(reviewable)` | `is_staff?`; or `team_review_only` and role is `:manager`. |
| `can_see_team_notifications?(team)` | Role present. |
| `can_see_team_post_writer?(post_or_attribution)` | `is_staff?`, or role present on the team identified by the attribution's `team_user_id`. |
| `acting_as_team_account?` | The guardian's user is a team account (switched session or team app connection). |

Existing methods changed:

| Method | Change |
|--------|--------|
| `can_issue_independent_credentials?` | False for a team account. |
| `can_delete_user?`, `can_anonymize_user?`, `can_merge_user?`, `can_grant_admin?` | False when the target is a team account. |
| `can_edit_username?`, `can_edit_email?`, self-delete/deactivate checks | False when the user is a team account. |
| `can_see_review_queue?` | Also true for a user who is a current manager of any team. |
| `can_edit_post?` | **Unchanged** (research R13). |

## 3. Services (`app/services/team_account/`, `Service::Base`)

Each service lists its policies in evaluation order. A failed policy stops the service; nothing is written.

### `TeamAccount::Convert`

- **Params**: `user_id`, `group_id` *or* `new_group_name`, `category_ids`, `confirmed`.
- **Policies**: feature on → actor is admin in own session → `confirmed` → target passes FR-006 (not admin, not system/bot, not shadow, not staged/suspended/inactive/unapproved, not the actor, not already a team account) → group passes FR-007 (not automatic, not backing another team, `public_admission` off) → under an advisory lock, team count below `max_team_accounts`.
- **Transaction** (inside the target's credential lock): create the group if new (no members, closed, members-only visibility) → remove credentials (research R8) → set placeholder email → create `team_accounts` and categories → staff action log.
- **After commit**: publish logout to the account's former sessions.

### `TeamAccount::Revert`

- **Params**: `user_id`, `confirmed`.
- **Policies**: actor is admin in own session → `confirmed` → team exists. (Not gated on the feature flag: an admin must be able to revert while the feature is off.)
- **Transaction**: reject pending `ReviewableTeamPost` items with reason → clear switch pointers → revoke team app connections → delete `team_accounts` and categories → staff action log.
- **After commit**: inform each affected writer; notify switched managers' browsers.

### `TeamAccount::CreatePost`

- **Params**: allowlist in [http-api.md §1](./http-api.md); `team_account_id`.
- **Policies**: contract valid (unknown parameter → invalid) → actor not acting as a team account and not impersonating → role present (generic refusal) → destination visible to the actor → destination not a personal message → per-person rate limit.
- **Step**: `NewPostManager.new(team_user, args.merge(team_writer: actor)).perform`; return its `NewPostResult`.
- **After**: advance the actor's draft sequence for `draft_key`.

### `TeamAccount::RevisePost`

- **Params**: allowlist in [http-api.md §1](./http-api.md); `post_id`, `team_account_id`.
- **Policies**: role present (generic refusal) → post visible to the actor → post authored by this team account, regular type → manager, or review off → team account's guardian allows the edit → title/tags only on a first post of a topic the team account started.
- **Step**: `PostRevisor#revise!(team_user, changes, guardian: team_user.guardian, team_editor: actor, force_new_version: true)`.

### `TeamAccount::Switch` / `TeamAccount::SwitchBack`

- **Policies (Switch)**: browser session (not API/user-API) → not impersonating, not switched → `can_switch_to_team?`.
- **Step**: inside `with_authenticated_session`, set the pointer on the current token; log.
- **SwitchBack**: clear the pointer on the current token; log. No parameter selects the destination.

### `TeamAccount::UpdateSettings`

- **Params**: `review_before_publish`, `category_ids`.
- **Policies**: `can_manage_team_settings?`.
- **Step**: update; log previous and new values.

### `TeamAccount::ListNotifications` / `TeamAccount::MarkNotificationsRead`

- **Policies**: `can_see_team_notifications?`.
- **Model**: the visible relation (research R15); mark-read operates only on ids inside it.

## 4. Core classes: required behaviour

| Class | Contract |
|-------|----------|
| `UserAuthToken#user` | Returns the team account (with `team_switch_manager` set) when the pointer is valid; otherwise the owner. An invalid pointer is cleared and reported so the request is refused once. |
| `UserAuthToken.generate!`, `Auth::DefaultCurrentUserProvider#log_on_user` | Raise for a team account. |
| `Auth::DefaultCurrentUserProvider` (user API key path) | A key for a team account authenticates only with a currently eligible recorded manager; otherwise revoke and refuse. |
| `Auth::DefaultCurrentUserProvider#lookup_api_user` | An admin API key cannot act as a team account. |
| `PostCreator` | For a team-account author: requires `opts[:team_writer]` or `user.team_switch_manager`; writes `team_post_attributions` in the same transaction; otherwise adds an error and creates nothing. |
| `PostRevisor` | For a team-account editor: requires `opts[:team_editor]` or `editor.team_switch_manager`; always creates a revision; writes `team_post_edit_attributions`. |
| `NewPostManager` | With `team_writer`: queued results are `ReviewableTeamPost`; site handlers run before the team review check; `team_review_only` set only by the team review check. |
| `ReviewableTeamPost` | Approve/reject only; approval re-checks (research R14); notifications go to `created_by`. |
| `Reviewable.viewable_by` | Team items: staff, or current managers when `team_review_only`; excluded from the category-moderator branch. |
| `TeamAccountCredentialGuard` | A team account cannot own: password, real or secondary email, second factor, security key/passkey, associated account, single sign-on record, email token, email-change request, user-bound admin API key, unmanaged user API key, MCP authorisation, anonymous shadow. |
| `Group` | Cannot enable `public_admission` or be destroyed while it backs a team account. |
| `UserDestroyer`, `UserAnonymizer`, `UserMerger`, `User#grant_admin!` | Refuse a team account. |
| `Email::Receiver`, `NotificationEmailer`, digest jobs | No inbound posting as, and no outbound mail for, a team account. |
| `WebHook` delivery | Writer added only for hooks with `include_team_writer`. |

## 5. Requirement coverage

| Requirements | Enforced by |
|--------------|-------------|
| FR-001 to FR-011 | `Convert`, `Revert`, `TeamAccount` validations, credential guard, `Group`/user guards |
| FR-012 to FR-018 | `role_for` (E1–E7), `Group` validation, existing group membership features |
| FR-019 | Composer author picker + `CurrentUserSerializer#team_accounts` |
| FR-020 to FR-026 | `CreatePost`, `PostCreator`, `NewPostManager`, existing API scope checks |
| FR-027 to FR-030 | `RevisePost`, `PostRevisor` |
| FR-031 to FR-036 | `UpdateSettings`, `NewPostManager`, `ReviewableTeamPost`, `Reviewable.viewable_by`, `RevisePost` policy, `Email::Receiver` |
| FR-037 to FR-043 | `Switch`, `SwitchBack`, `UserAuthToken#user`, provider key check, credential guard, Guardian changes |
| FR-044 to FR-047 | `ListNotifications`, `MarkNotificationsRead`, mail skips |
| FR-048 to FR-051 | Attribution tables, serializers, web hook flag |
| FR-052, FR-053 | Team page endpoint, `UpdateSettings` |
| FR-054 to FR-056 | Site settings, `UserHistory` actions, reports |
