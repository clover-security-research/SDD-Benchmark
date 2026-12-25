# Contract: Internal services and Guardian — Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md)

Business logic lives in `Service::Base` classes under `app/services/team_accounts/` (repo rule, `.skills/discourse-service-authoring`). Controllers only parse params and render. Permission checks are `Guardian` methods. Guardians are called as `user.guardian` (repo shorthand). No `Guardian.new(user)` in new code.

## 1. Guardian methods (`lib/guardian/team_account_guardian.rb`, included in `Guardian`)

| Method | True when | Used by |
|--------|-----------|---------|
| `can_manage_team_accounts?` | Admin, and the feature is enabled. | Convert, revert, category edits. |
| `can_manage_team?(team_account)` | The viewer is a live owner (manager) of the team's group, or staff. | Review setting, switching eligibility, moderation of team settings. |
| `can_post_as_team?(team_account)` | The viewer is a live member or owner of the team's group. | Author picker; `ResolveAuthor`. |
| `can_post_as_team_in?(team_account, category)` | `can_post_as_team?` and the category is one of the team's categories. | `ResolveAuthor` (FR-013). |
| `can_switch_to_team?(team_account)` | The viewer is a live owner of the team's group (not only a writer). | Switch endpoint, user menu (FR-032). |
| `can_see_team_writers?(team_account)` | The viewer is a live owner of the team's group, or staff. | "Written by", post history writers, Team tab writer names (FR-042 to FR-044). |
| `can_edit_team_post?(post)` | The post has an attribution row, `can_post_as_team?` for its team, and `team_account.guardian.can_edit_post?(post)` is true. | Post edit permission (FR-019, FR-020, FR-023). |
| `can_see_team_notifications?(team_account)` | `can_post_as_team?`. | Team tab and mark-read (FR-038, FR-039, US6 scenario 5). |

Each method reads group membership live, so removing a person takes effect on their next request (FR-011, SC-006). None of them cache a membership result across requests.

## 2. User helpers (`app/models/user.rb`)

| Member | Meaning |
|--------|---------|
| `team_account?` | A `team_accounts` row exists for this user. Used by the login gate (D3). |
| `team_account` | The team account row, if any. |
| `teams_as_writer` / `teams_as_manager` | Live team accounts the user writes for or manages, from group membership. Used by the current-user payload and the badge (FR-040). |

## 3. Services

Each service returns a `Service::Base` result with a named failure key. Services never raise for business refusals.

### `TeamAccounts::Convert` (FR-001, FR-002, FR-003, FR-005, FR-007, FR-008, FR-046)

- **Params**: `user_id`, `group_id` or `create_group`, `category_ids`, `guardian`.
- **Guard**: `can_manage_team_accounts?`.
- **Steps**: check the account is not an admin (D5); check the group is not linked; take a transaction-scoped advisory lock and check the cap (`team_accounts_max_count`); create the group if asked (`support-team`); remove password, second factors, security keys and the account's own sessions; replace the primary email with the group's `incoming_email` or a no-reply placeholder; insert `team_accounts`; insert `team_account_categories`; log the conversion with `StaffActionLogger`.
- **Failures**: `:permission_denied`, `:account_is_admin`, `:account_already_team`, `:group_already_linked`, `:team_limit_reached`, `:group_name_taken`, `:invalid`.
- **Result**: the `TeamAccount`.

### `TeamAccounts::Revert` (FR-006, FR-046)

- **Params**: `team_account`, `new_email`, `guardian`.
- **Guard**: `can_manage_team_accounts?`.
- **Steps**: end switched sessions for the team (`switched_user_id` cleared); reject pending queued posts for the team with writers notified; remove the `team_accounts` row (attribution rows are kept); set the supplied email as primary (validated as a normal account email, A-15); send a password reset to that address; log the reversion.
- **Failures**: `:permission_denied`, `:invalid_email`, `:email_in_use`.

### `TeamAccounts::Update` (FR-024, FR-009 setup)

- **Params**: `team_account`, `review_before_publish` (optional), `category_ids` (optional), `guardian`.
- **Guard**: `review_before_publish` requires `can_manage_team?`; `category_ids` requires `can_manage_team_accounts?`.
- **Steps**: update the setting; replace the category links; log a review-setting change with `StaffActionLogger` (FR-046).
- **Failures**: `:permission_denied`, `:invalid`.

### `TeamAccounts::ResolveAuthor` (FR-012, FR-013, FR-014, FR-017)

- **Params**: `requester`, `as_team_account_id`, `category` (the target topic's category, or the category of the new topic).
- **Guard**: `requester.guardian.can_post_as_team_in?(team_account, category)`.
- **Result**: the team account's `User` to use as `user` in `NewPostManager`, plus the writer to record. Returns `:no_author` when the id is absent, so the caller posts as the requester.
- **Failures**: `:permission_denied` (not a writer or manager), `:not_team_category`, `:no_longer_team_member`, `:team_suspended`.
- **Note**: the caller then runs `NewPostManager` with `user` = team account, so the team account's guardian, rate limits and slow mode apply (FR-014 to FR-016).

### `TeamAccounts::RecordAttribution` (FR-018)

- **Params**: `post`, `team_account`, `writer`.
- **Steps**: insert the attribution row inside the post-creation transaction.
- **Failures**: `:duplicate` (post already has an attribution).

### `TeamAccounts::Switch` and `TeamAccounts::SwitchBack` (FR-032 to FR-037)

- **Switch params**: `token` (the manager's current `UserAuthToken`), `team_account`, `guardian`.
- **Switch guard**: `can_switch_to_team?`; the team account is not suspended or silenced.
- **Switch steps**: set `switched_user_id` on the manager's token (switching to another team first clears it); log the switch in the user's history.
- **SwitchBack params**: `token`. **Steps**: clear `switched_user_id`.
- **Failures**: `:permission_denied`, `:team_suspended`, `:not_switched`.

### `UserAuthToken#user` (changed behaviour, research D4)

- If `switched_user_id` is set and the token's `user_id` is still a live owner of that team, return the team account (marked as switched, with `switched_by` = manager). Otherwise return the manager (FR-037).
- Runs on every request. Must not add a query for ordinary (non-switched) tokens: the check is skipped when `switched_user_id` is `NULL`.

### Queued-post hooks (FR-025 to FR-029, research D7)

- `NewPostManager.post_needs_approval?` returns `:team_review` when the author is a team account, `review_before_publish` is on, and the writer is not a manager. Checked before `:skip`.
- The queued `ReviewableQueuedPost` gets `target_created_by` = team account and `created_by` = writer.
- `ReviewableQueuedPost#perform_reject_post` notifies `created_by` (the writer) when the target is a team account (FR-028).
- Penalty actions are excluded for team targets in the action builder (D7).

### Notification routing (FR-041)

- Team notification email: resolved to the team group's `incoming_email`; if none, no email is sent. Writers are never emailed for team notifications.

## 4. Events and logging

| Event | Recorded by | Visible in |
|-------|-------------|------------|
| Conversion | `StaffActionLogger` (`log_team_account_convert`) | Staff action log (FR-046) |
| Reversion | `StaffActionLogger` (`log_team_account_revert`) | Staff action log (FR-046) |
| Review setting change | `StaffActionLogger` (`log_team_account_review_change`) | Staff action log (FR-046) |
| Membership and owner change | Existing `GroupActionLogger` / `GroupHistory` | Group's existing action log (FR-047) |
| Switch and switch back | `UserHistory` (new action keys) | Admin user history |
| Queued post decision | Existing reviewable history | Review queue |
